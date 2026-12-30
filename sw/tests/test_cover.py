# Instruction cases of docs/spec/verif_plan.md 10 (iss_cover.py) one by one, with their results: every guard on every
# guarded instruction, every event kept or overrun, every pin action, every conditional jump, the FIFO limits, every
# undefined word.
import copy

import pytest

import harness  # noqa: F401  (puts sw/ on the path)
from jspe_asm import INSTR, decode, encode
from jspe_iss import Chip

pytestmark = pytest.mark.nolint                                  # state is preset, no instruction writes it

EVENTS = ["rise_p0", "rise_p1", "rise_p2", "rise_p3", "fall_p0", "fall_p1", "fall_p2", "fall_p3", "tick", "tock"]
GUARDS = {"always": 0, "tick": 1, "tock": 2, "hrx": 3, "htx": 4, "c0": 5, "c1": 6, **{n: 8 + k for k, n in enumerate(EVENTS[:8])}}
ACT_A = {"drive0": 1, "drive1": 2, "z": 3, "d": 4, "out": 5, "q": 6, "f": 7}
BIND = [0x0B0A, 0x0D0C]                                          # p0 to p3 = uio2 to uio5
AT = 0x40


def chip(words, late=0):
    # engine 0 runs `words` from AT; every register holds its own value
    c = Chip()
    c.mem = [encode("mov", rd=0, rs=0)] * 512
    for k, w in enumerate(words):
        c.mem[AT + k] = w
    e = c.eng[0]
    e.R, e.S, e.P, e.C, e.L = [0x1234, 0x0055, 0x0070], 0x00A6, 300, 5, 0x100
    e.cfg[3], e.cfg[4] = BIND
    e.cfg[5] = 0xA << 8                                          # cell 0 = level of p0, cell 1 = level of p1, no watcher
    e.cfg[6] = 0xA << 8 | 1
    for k in range(4):
        c.pad[10 + k] = 1 << 6 | k                               # uio2 to uio5 belong to engine 0
    c.exec_word(0, encode("jmpa", addr=AT))
    c.pulse(0, "run")
    return c


def levels(guard):
    # pin levels before and after the event
    if guard.startswith("fall"):
        return 15, 15 & ~(1 << int(guard[-1]))
    return 0, 1 << int(guard[-1]) if guard[0] in "rc" else 0


def words(name, g):
    if name.startswith("pin"):
        rr = {"none": 0, "rep": 1, "head": 2, "tail": 3}[name[4:]]
        w = encode("pin", pa=2, aa=5 if rr == 0 else 4, pb=1, ab=3, s=int(rr != 0), rr=rr, g=g)
        tail = encode("pin", s=1, rr=3, g=7)
        return [w, tail] if rr == 2 else [w]
    f = {"mov": dict(rd=1, rs=0), "push": dict(rs=0), "pushh": dict(rs=0), "pull": dict(rd=1), "pullh": dict(rd=1), "tset": dict(rs=2),
         "sset": dict(n=3), "sclr": dict(n=2), "watch": dict(m=0), "evt": dict(c=9), "jlo": dict(pin=3, rel=9), "jhi": dict(pin=3, rel=9)}
    return [encode(name, g=g, **f.get(name, {}))]


def state(c):
    e = c.eng[0]
    keep = {k: v for k, v in e.__dict__.items() if k not in ("fires", "arms", "redirs", "trace", "late", "F", "D", "waiting", "IR", "HR", "cover_wait", "cover_mem")}
    return keep, [None if w is None else w & ~15 for w in (e.IR, e.HR)], [q.q for q in c.rx + c.tx], c.sig, c.uo, c.uio_out, c.uio_oe


NAMES = ["pin none", "pin rep", "pin head", "pin tail"] + [n for n, i in INSTR.items() if i["format"] in ("JP", "GM")]


@pytest.mark.parametrize("guard", GUARDS)
def test_a_guard_decides_when_and_not_what(guard):
    g = GUARDS[guard]
    before, after = levels(guard)
    for name in NAMES:
        for phase in range(4):
            c = chip(words(name, g))
            e = c.eng[0]
            e.trace, c.sig = True, 0xFF & ~(1 << 3)
            if guard != "hrx":
                c.rx[0].q = [0xC7]                               # pull on an empty FIFO sets OVR
            if guard == "htx":
                c.tx_block[0] = True
                c.tx[0].q = [1, 2, 3, 4]
            for _ in range(24 + phase):                          # armed and waiting
                c.step(0x08, before << 2)
            if guard != "always":
                assert e.irv and e.waiting and e.PC == AT and not e.fires, (guard, name)
            # the event, and the clock in which the guard must see it: two flops of the synchronizer, or the next clock
            t = c.cycle
            due = t + 2
            if guard in ("tick", "tock"):
                e.T, e.trun = (9 if guard == "tick" else 9 + e.C), 1
                due = t + 9
            elif guard == "hrx":
                c.host_in[0].append(0x5A)
                due = t + 1
            elif guard == "htx":
                c.tx_block[0] = False
                due = t + 1
            if guard == "always":
                assert e.fires[0][1] == AT
                continue
            while c.cycle < due:
                c.step(0x08, after << 2)
                assert not e.fires, (guard, name, c.cycle - t)
            free = copy.deepcopy(c)                              # the same clock with the same word, unguarded
            free.eng[0].IR &= ~15
            for x in (c, free):
                x.step(0x08, after << 2)
            assert [f[:3] for f in e.fires] == [(due, AT, False)], (guard, name)
            assert state(c) == state(free), (guard, name)
            for _ in range(12):
                c.step(0x08, after << 2)
            assert e.ovr == 0 and not e.trap, (guard, name)


@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize("times", [0, 1, 2])
def test_an_event_while_busy_is_kept_once(event, times):
    # arch.md 6: an event during a store is latched and the next guard uses it; a second one is lost and sets OVR
    g = GUARDS[event]
    c = chip([encode("st", rs=0, rb=2, mode=0), encode("smp", g=g)])
    c.slotmap = 0x55                                             # engine 0 gets no slot: the store waits as long as the test likes
    e = c.eng[0]
    e.IR, e.irv, e.PC, e.FP, e.pfv, e.flight = c.mem[AT], 1, AT, AT + 1, 0, None
    before, after = levels(event)
    for _ in range(6):
        c.step(0x08, before << 2)
    assert e.run and e.memop, "the store has to wait"
    for _ in range(times):
        if event in ("tick", "tock"):
            e.T, e.trun, e.tone = (3 if event == "tick" else 3 + e.C), 1, 1
            for _ in range(6):
                c.step(0x08, 0)
            e.trun = 0
        else:
            for lv in (after, before):
                for _ in range(4):
                    c.step(0x08, lv << 2)
    k = EVENTS.index(event)
    assert (e.F[k], e.D[k], e.ovr) == (int(times > 0), int(times > 1), 0)
    e.trace, c.slotmap = True, 0xE4
    for _ in range(30):
        c.step(0x08, before << 2)
    smp = [f for f in e.fires if f[3] == "smp"]
    if times == 0:
        assert not smp and e.waiting and e.ovr == 0
        return
    armed = next(cy for cy, pc, _ in e.arms if pc == AT + 1)
    assert [(f[0], f[2]) for f in smp] == [(armed, True)]        # in its first clock, from the flag
    assert e.ovr == int(times == 2)


def test_every_hole_of_the_encoding_traps():
    # all 3 416 undefined words, not one per class: the engine stops in the clock the word would have fired
    n = 0
    c = chip([])
    e = c.eng[0]
    for w in range(0xC000, 0x10000):
        if decode(w)[0] is not None:
            continue
        n += 1
        e.trap = 0
        regs = (e.R[:], e.S, e.P, e.C, e.L, c.sig)
        c.exec_word(0, w)
        assert e.trap == 1 and e.run == 0 and not e.xm, hex(w)
        assert regs == (e.R[:], e.S, e.P, e.C, e.L, c.sig), hex(w)
    assert n == 3416


FLAGS = ("z", "c", "b", "par", "run", "w", "rx", "tx", "c0", "c1", "ovr", "mis")


def set_flags(c, on):
    # each source of a conditional jump at its own value; returns the pin levels that the cells and MIS need
    e = c.eng[0]
    e.Z, e.Cy, e.B, e.PAR, e.ovr = (int(n in on) for n in ("z", "c", "b", "par", "ovr"))
    e.cfg[1] = 5 << 4
    e.RUN, e.N = 5 if "run" in on else 4, 3 if "w" in on else 0
    c.rx[0].q = [0x11] if "rx" in on else []
    c.tx[0].q = [] if "tx" in on else [1, 2, 3, 4]
    c.tx_block[0] = "tx" not in on
    e.cfg[0] = 3 << 5 | 7                                        # MIS: the pin of `shin` (p3) against the last bit sent
    e.LD = 0
    return ("c0" in on) | ("c1" in on) << 1 | ("mis" in on) << 3


@pytest.mark.parametrize("flag", FLAGS)
def test_a_jump_looks_at_its_own_flag_only(flag):
    # the flag alone set, then the flag alone clear: both forms of the jump, and where the engine goes on
    for on in ({flag}, set(FLAGS) - {flag}):
        for name, want in (("j" + flag, flag in on), ("jn" + flag, flag not in on)):
            c = chip([encode("mov", rd=0, rs=0)] * 40)
            e = c.eng[0]
            pins = set_flags(c, on) << 2
            for _ in range(12):
                set_flags(c, on)
                c.step(0x08, pins)
            e.trace, pc = True, e.PC
            e.IR, e.irv, e.HR, e.PC, e.FP, e.pfv, e.flight = encode(name, rel=9), 1, None, pc, (pc + 1) & 511, 0, None
            set_flags(c, on)
            c.step(0x08, pins)
            assert e.fires[-1][1:2] == (pc,) and e.PC == (pc + 10 if want else pc + 1), (name, sorted(on))


@pytest.mark.parametrize("name", NAMES)
def test_never_waits_until_the_engine_is_stopped(name):
    c = chip(words(name, 7))
    e = c.eng[0]
    e.trace = True
    for k in range(400):                                         # every pin edge, a byte, the timer
        if k == 100:
            c.host_in[0].append(0x5A)
        if k == 200:
            e.T, e.trun = 20, 1
        c.step(0x08, (k // 5 % 16) << 2)
    assert e.run and e.PC == AT and e.waiting and not e.fires
    c.pulse(0, "stop")
    c.step(0x08, 0)
    c.step(0x08, 0)
    assert not e.run and not e.fires


@pytest.mark.parametrize("name", ["push", "pushh", "evt"])
def test_a_full_tx_fifo_drops_the_byte(name):
    c = chip([encode(name, **({"c": 9} if name == "evt" else {"rs": 0})), encode("halt")])
    c.tx_block[0] = True
    c.tx[0].q = [1, 2, 3, 4]
    for _ in range(12):
        c.step(0x08, 0)
    assert c.eng[0].halted and c.eng[0].ovr == 1 and c.tx[0].q == [1, 2, 3, 4]


@pytest.mark.parametrize("name", ["pull", "pullh"])
def test_an_empty_rx_fifo_leaves_the_register(name):
    c = chip([encode(name, rd=1), encode("halt")])
    before = c.eng[0].R[1]
    for _ in range(12):
        c.step(0x08, 0)
    assert c.eng[0].halted and c.eng[0].ovr == 1 and c.eng[0].R[1] == before


@pytest.mark.parametrize("msb", [0, 1])
@pytest.mark.parametrize("pin", range(4))
def test_every_action_of_part_a_on_every_pin(pin, msb):
    # what the pad does after one instruction, and after the next shift: only `f` goes on following the data bit
    s = 0x80 if msb else 0x40                                    # the data bit, and its opposite behind it
    level = {"drive0": 0, "drive1": 1, "z": None, "d": msb, "out": msb, "q": 1, "f": msb}
    for name, aa in ACT_A.items():
        for shift in (0, 1):
            c = chip([encode("pin", pa=pin, aa=aa)] + [encode("pin", s=1)] * shift + [encode("halt")])
            e = c.eng[0]
            e.S, e.PAR = s, 1
            e.oe[pin], e.val[pin] = int(name == "z"), 1          # z has to let go of a driven pin
            for _ in range(24):
                c.step(0x08, 0)
            bit = 1 << (2 + pin)
            want = 1 - msb if name == "f" and shift else level[name]
            assert e.halted and bool(c.uio_oe & bit) == (want is not None), (name, shift)
            assert want is None or bool(c.uio_out & bit) == bool(want), (name, shift)
            after = s << 1 | 1 if name == "out" else s           # `out` shifts a 1 in, shin the pin's 0
            assert e.S & 0xFF == (after << shift) & 0xFF, (name, shift)


@pytest.mark.parametrize("pin", range(4))
@pytest.mark.parametrize("level", [0, 1])
@pytest.mark.parametrize("s", [0x96, 0x69])
def test_out_together_with_shin_shifts_once(pin, level, s):
    # isa.md 8.1: the sample is shifted in first, then `out` acts as `d`: the pin gets the new data bit
    c = chip([encode("pin", pa=pin, aa=ACT_A["out"], s=1), encode("halt")])
    e = c.eng[0]
    e.cfg[0] = 7 | ((pin + 1) % 4) << 5                          # sample another pin than the driven one
    e.S = s
    for _ in range(24):
        c.step(0x08, level << (2 + (pin + 1) % 4))
    assert e.halted and e.S == (s << 1 & 0xFF) | level
    assert c.uio_oe & 1 << (2 + pin) and c.uio_out >> (2 + pin) & 1 == s >> 6 & 1
