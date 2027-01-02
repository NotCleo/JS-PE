# em4100 (pool row 5: EM4100 RFID): docs/spec/programs/em4100.s against partner models written from the frame format, not
# from the program (criteria 1 and 2 of docs/06_flexibility_trial.md). BIT = 400 is the scaled build (25600 / 64).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT
from trial_em4100_model import TagSignal, frame_bits, decode, parse

sys.path.insert(0, os.path.join(ROOT, "host"))
import trial_layers as tl                                             # noqa: E402

BIT = 400
IDS = [0x0102030405, 0x123456789A, 0x0000000000, 0xFFFFFFFFFF, 0x1B00FF551B, 0x8000000001]


def items(c, e):
    return [("ev", v & 63) if v & 0x100 else v for _, v in c.host_out[e]]


def clean(c):
    assert not any(g.ovr or g.trap or g.halted for g in c.eng)


class Pad:
    def __init__(self):
        self.lv, self.ed = 0, []

    def step(self, ch):
        v = ch.uo >> 6 & 1
        if v != self.lv:
            self.lv = v
            self.ed.append((ch.cycle, v))


def read(sig, bit=BIT, phase=0, n=None):
    c = boot(prog("em4100", BIT=bit), phase)
    t0 = c.cycle
    simulate(c, int(n or sig.end + 3 * bit), lambda t, ch: (0x08 | sig.level(t - t0) << 5, 0xFF))
    return c


def test_host_frame_equals_the_memory_map():
    assert all(tl.em_bits(i) == frame_bits(i) for i in IDS)


# ---------------- tag
@pytest.mark.parametrize("ident", IDS)
def test_tag_repeats_its_frame(ident):
    c, p = boot(prog("em4100", BIT=BIT)), Pad()
    c.host_in[0] += tl.em_frame(ident)
    simulate(c, 64 * BIT * 3 + 400, lambda t, ch: (p.step(ch), (0x08, 0xFF))[1])
    bits = [b for _, b in decode(p.ed, BIT)]
    assert parse(bits)[:2] == [ident] * 2
    assert {round((b - a) / (BIT / 2), 3) for (a, _), (b, _) in zip(p.ed, p.ed[1:])} <= {1.0, 2.0}     # no seam
    clean(c)


def test_inverted_line():
    # INV = 1: both ends with 1 = high then low; the reader reads the tag pad, the pad is decoded inverted
    c, p = boot(prog("em4100", BIT=BIT, INV=1)), Pad()
    c.host_in[0] += tl.em_frame(IDS[1])
    simulate(c, 64 * BIT * 3 + 400, lambda t, ch: (p.step(ch), (0x08 | (ch.uo >> 6 & 1) << 5, 0xFF))[1])
    ed = [(t, 1 - v) for t, v in p.ed]
    assert ed[0][1] == 0                                              # idle high
    assert parse([b for _, b in decode(ed[1:], BIT)])[:2] == [IDS[1]] * 2
    assert tl.em_ids(items(c, 1)) == ([IDS[1]] * 2, 0)
    clean(c)


def test_tag_takes_a_new_id_at_a_frame_end():
    c, p = boot(prog("em4100", BIT=BIT)), Pad()
    c.host_in[0] += tl.em_frame(IDS[0])
    sent = []

    def inputs(t, ch):
        p.step(ch)
        if ch.cycle > 64 * BIT + 5000 and not sent:
            sent.append(1)
            ch.host_in[0] += tl.em_frame(IDS[1])
        return 0x08, 0xFF
    simulate(c, 64 * BIT * 4 + 400, inputs)
    first = decode(p.ed, BIT)
    assert parse([b for _, b in first]) == [IDS[0]] * 2
    k = next(i for i, e in enumerate(p.ed) if e[0] > first[-1][0] and e[1] == 1)
    assert parse([b for _, b in decode(p.ed[k:], BIT)])[0] == IDS[1]
    clean(c)


# ---------------- reader
@pytest.mark.parametrize("ident", IDS)
@pytest.mark.parametrize("phase", range(4))
def test_reader(ident, phase):
    c = read(TagSignal(frame_bits(ident) * 3, BIT, 777.3), phase=phase)
    assert tl.em_ids(items(c, 1)) == ([ident] * 2, 0)                 # the first frame has no 0 before its header
    clean(c)


@pytest.mark.parametrize("seed", range(12))
def test_reader_rate_jitter_duty_and_start_anywhere(seed):
    r = random.Random(seed)
    ident = r.getrandbits(40)
    f, k = frame_bits(ident) * 4, r.randrange(64)
    sig = TagSignal(f[k:], BIT * r.uniform(0.98, 1.02), 300 + r.random(), r, jitter=0.05 * BIT, skew=r.uniform(-0.1, 0.1) * BIT,
                    idle=r.randrange(2))
    c = read(sig, phase=seed % 4)
    ids, bad = tl.em_ids(items(c, 1))
    assert ids == [ident] * 3 and bad == 0, (ids, bad, k)             # k = 0: three of four, else three whole frames
    clean(c)


@pytest.mark.parametrize("pos", [9, 13, 30, 58, 59, 62, 63])
def test_reader_rejects_a_wrong_bit(pos):
    # one bit of the second frame inverted: data, row parity, column parity, stop bit
    f = frame_bits(IDS[1]) * 4
    f[64 + pos] ^= 1
    c = read(TagSignal(f, BIT, 500))
    ids, bad = tl.em_ids(items(c, 1))
    assert ids == [IDS[1]] * 2 and bad == 1
    clean(c)


def test_reader_tag_removed_inside_a_frame_and_back():
    f = frame_bits(IDS[4])
    a = TagSignal(f + f[:40], BIT, 500)
    b = TagSignal(f * 2, BIT, a.end + 7 * BIT + 33, idle=a.ed[-1][1])
    c = boot(prog("em4100", BIT=BIT))
    t0 = c.cycle
    simulate(c, int(b.end + 3 * BIT), lambda t, ch: (0x08 | (a if t - t0 < a.end else b).level(t - t0) << 5, 0xFF))
    assert tl.em_ids(items(c, 1)) == ([IDS[4]], 1) and ("ev", 2) in items(c, 1)
    clean(c)


@pytest.mark.slow
def test_real_rate_tag_to_reader():
    # RF/64 at 125 kHz, 512 us per bit at 50 MHz: the default build, tag pad wired to the reader
    c, p = boot(prog("em4100"), trace=False), Pad()
    c.host_in[0] += tl.em_frame(IDS[1])

    def inputs(t, ch):
        p.step(ch)
        return 0x08 | (ch.uo >> 6 & 1) << 5, 0xFF
    simulate(c, int(25600 * 64 * 2.02), inputs)
    assert tl.em_ids(items(c, 1)) == ([IDS[1]], 0)
    assert {b[0] - a[0] for a, b in zip(p.ed, p.ed[1:])} == {12800, 25600}
    clean(c)
