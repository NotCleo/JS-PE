# lpc (pool row 13: Low Pin Count bus): docs/spec/programs/lpc.s against a peripheral model written from the LPC
# specification, not from the program (criteria 1 and 2 of docs/FLEXIBILITY_TRIAL.md); the bus is also read by the
# reference decoder trial_lpc_ref.py.
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT
from trial_lpc_model import Peripheral
from trial_lpc_ref import decode

sys.path.insert(0, os.path.join(ROOT, "host"))
import trial_layers as tl                                             # noqa: E402


def items(c, e=0):
    return [("ev", v & 63) if v & 0x100 else v for _, v in c.host_out[e]]


def clean(c):
    assert not any(g.ovr or g.trap or g.halted for g in c.eng)


class Run:
    def __init__(self, p, phase=0, **defs):
        self.p, self.log, self.kinds, self.done = p, [], "", 0
        self.c = boot(prog("lpc", **defs), phase)

    def wire(self, t, ch):
        o, e = ch.uio_out, ch.uio_oe
        ck, fr = o >> 4 & 1, o >> 5 & 1
        lad = self.p.step(ch.cycle, ck, fr, e & 15, o & 15)
        if not self.log or self.log[-1][1:] != (ck, fr, lad):
            self.log.append((ch.cycle, ck, fr, lad))
        return 0x08, 0xC0 | fr << 5 | ck << 4 | lad

    def __call__(self, *cmds, n=30000):
        # ("w", addr, data) / ("r", addr): all sent at once; returns their results
        for x in cmds:
            self.c.host_in[0] += tl.lpc_write(*x[1:]) if x[0] == "w" else tl.lpc_read(x[1])
            self.kinds += x[0]
        want = len(self.kinds)
        simulate(self.c, n, self.wire, until=lambda ch: len(tl.lpc_results(items(ch), self.kinds)) >= want)
        simulate(self.c, 1000, self.wire)
        r = tl.lpc_results(items(self.c), self.kinds)
        assert len(r) == want, items(self.c)
        r, self.done = r[self.done:], want
        return r


@pytest.mark.parametrize("phase", range(4))
def test_write_and_read_with_wait_states(phase):
    waits = {"w": [5, 5, 0], "r": [6, 6, 6, 6, 0]}
    p = Peripheral(syncs=lambda k, a: waits[k])
    r = Run(p, phase)
    assert r(("w", 0x037A, 0xC5), ("r", 0x037A), ("r", 0x0378)) == [("ok", None), ("ok", 0xC5), ("ok", 0xFF)]
    assert p.cycles == [("w", 0x037A, 0xC5, "done"), ("r", 0x037A, 0xC5, "done"), ("r", 0x0378, 0xFF, "done")]
    assert not p.viol and set(p.periods[2:]) == {64}, (p.viol, set(p.periods))
    assert decode(r.log) == ["I/O write 0x037a data 0xc5 sync 550", "I/O read 0x037a sync 66660 data 0xc5",
                             "I/O read 0x0378 sync 66660 data 0xff"]
    assert r.c.uio_oe & 15 == 0                                       # LAD released between cycles
    clean(r.c)


@pytest.mark.parametrize("seed", range(6))
def test_random_cycles(seed):
    r = random.Random(seed)
    p = Peripheral(0x1B00 if seed else 0x0000, 0x100, lambda k, a: r.choices([5, 6], k=r.randrange(9)) + [0], tval=r.uniform(0.1, 0.9))
    run, ref, cmds, want = Run(p, seed % 4), {}, [], []
    for _ in range(12):
        a, d = p.base + r.randrange(4) * 0x55, r.getrandbits(8)
        if r.random() < 0.5:
            cmds.append(("w", a, d))
            ref[a] = d
            want.append(("ok", None))
        else:
            cmds.append(("r", a))
            want.append(("ok", ref.get(a, 0xFF)))
    assert run(*cmds) == want and not p.viol, p.viol
    assert [x.split(" sync")[0] for x in decode(run.log)] == [
        "I/O write 0x%04x data 0x%02x" % x[1:] if x[0] == "w" else "I/O read 0x%04x" % x[1] for x in cmds]
    clean(run.c)


def test_sync_error_and_no_device():
    p = Peripheral(syncs=lambda k, a: [5, 10] if a == 0x037F else [0])
    p.regs = {0x037F: 0x3C, 0x0379: 0xA7}
    r = Run(p)
    got = r(("r", 0x037F), ("w", 0x0200, 0x11), ("r", 0x0200), ("r", 0x0379), ("w", 0x037F, 0x22))
    assert got == [("error", 0x3C), ("none", None), ("none", None), ("ok", 0xA7), ("error", None)]
    assert p.aborts == 2 and not p.viol, (p.aborts, p.viol)
    assert decode(r.log) == ["I/O read 0x037f sync 5a data 0x3c", "I/O write 0x0200 data 0x11 no end", "abort",
                             "I/O read 0x0200 no end", "abort", "I/O read 0x0379 sync 0 data 0xa7",
                             "I/O write 0x037f data 0x22 sync 5a"]
    clean(r.c)


def test_endless_wait_is_aborted():
    p = Peripheral(syncs=lambda k, a: [6] * 1000 if a == 0x0378 else [6] * 250 + [0])
    p.regs = {0x0379: 0x42}
    r = Run(p)
    assert r(("r", 0x0379), ("r", 0x0378), ("r", 0x0379), n=100000) == [("ok", 0x42), ("long", None), ("ok", 0x42)]
    assert p.aborts == 1 and not p.viol, p.viol
    clean(r.c)
