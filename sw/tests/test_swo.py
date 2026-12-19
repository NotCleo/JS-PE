# SWO (PROTOCOL_MATRIX 1.6): ITM trace over NRZ (UART 8N1, LSB first) received by uart_rx.s unchanged, and over
# Manchester (start bit, LSB first) received by swo_man.s; packets decoded by host/debug.py itm_decode against an
# independent packet encoder.
import bisect
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT
from models import UartSender

sys.path.insert(0, os.path.join(ROOT, "host"))
import debug                                                          # noqa: E402


def itm_stream(r, n):
    # packets and their bytes, written from the ITM packet format (sync, overflow, instrumentation, timestamps)
    pk, by = [("sync",)], [0, 0, 0, 0, 0, 0x80]
    for _ in range(n):
        k = r.randrange(5)
        if k < 3:
            size = r.choice((1, 2, 4))
            port, v = r.randrange(32), r.getrandbits(8 * size)
            src = "hw" if k == 2 else "sw"
            by += [port << 3 | (4 if src == "hw" else 0) | {1: 1, 2: 2, 4: 3}[size]] + [v >> (8 * i) & 255
                                                                                      for i in range(size)]
            pk.append((src, port, v))
        elif k == 3:
            v = r.randrange(1, 7)
            by.append(v << 4)
            pk.append(("ts", v))
        else:
            v = r.getrandbits(20)
            b = [0xC0]
            x = v
            while True:
                b.append((x & 0x7F) | (0x80 if x >> 7 else 0))
                x >>= 7
                if not x:
                    break
            by += b
            pk.append(("ts", v))
    by.append(0x70)
    pk.append(("overflow",))
    return pk, by


def swo_run(baud, rate, slot, seed, n=40):
    r = random.Random(seed)
    pk, by = itm_stream(r, n)
    img = prog("uart_rx", BAUD=baud)
    c = boot(img, slot)
    s = UartSender(50e6 / baud * (1 + rate), by, t0=c.cycle + 20 + slot * 0.3)
    simulate(c, int(s.end) + 200, lambda t, ch: (s.level(t) << 7 | 8, 0))
    return c, pk, by


@pytest.mark.parametrize("baud,rate,slot", [(1000000, 0.02, 0), (2000000, -0.02, 1), (3125000, 0.02, 2),
                                            (115200, -0.02, 3)])
def test_swo_nrz_itm(baud, rate, slot):
    c, pk, by = swo_run(baud, rate, slot, baud + slot, 40 if baud > 200000 else 10)
    got = [v for _, v in c.host_out[1]]
    assert got == by and debug.itm_decode(bytes(got)) == pk and c.eng[1].ovr == 0


def test_swo_nrz_too_fast_refused():
    # negative: 4.17 Mbaud (BIT 12) is above uart_rx's 3.3 Mbaud limit; the assembler's deadline check refuses it
    from jspe_asm import AsmError
    with pytest.raises(AsmError, match="deadline"):
        prog("uart_rx", BAUD=4166666)


# ---------------- Manchester (swo_man.s)
class SwoManSender:
    # ARM TPIU Manchester: idle low; per frame one start bit (1), then the bytes LSB first, then idle low.
    # pol 0: a 1 is high then low; pol 1: low then high. Half-bit levels, so frames can carry faults:
    # frames = [(gap in bits before the frame, bytes, opts)]; opts: cut = bits sent (start bit included),
    # cv = index of a bit (start = 0) sent without its mid-bit transition. jitter(k) shifts all edges of bit k;
    # glitches = [(t from t0, width)] high pulses.
    def __init__(self, bit, frames, pol=0, t0=40.0, jitter=None, glitches=()):
        ch, t, k = [], t0, 0
        for gap, data, o in frames:
            t += gap * bit
            bits = [1] + [b >> i & 1 for b in data for i in range(8)]
            bits = bits[:o.get("cut", len(bits))]
            for i, b in enumerate(bits):
                j = jitter(k) if jitter else 0.0
                k += 1
                h1 = b ^ pol
                h2 = h1 if o.get("cv") == i else 1 - h1
                ch += [(t + j, h1), (t + bit / 2 + j, h2)]
                t += bit
            ch.append((t, 0))
        for tg, w in glitches:
            ch += [(t0 + tg, 1), (t0 + tg + w, 0)]
        ch.sort()
        self.t, self.v = [c[0] for c in ch], [c[1] for c in ch]
        self.end = t

    def level(self, t):
        i = bisect.bisect_right(self.t, t)
        return self.v[i - 1] if i else 0


def man_gap(bit):
    # header spacing rule: idle from the end of a frame to the next start bit >= 3/4 bit + 8 clk (+1 clk margin)
    return 0.75 + 9.0 / bit


def man_run(bit, frames, pol=0, rate=0.0, slot=0, jitter=None, glitches=(), defs=None):
    c = boot(prog("swo_man", **dict({"BIT": bit, "POL": pol}, **(defs or {}))), slot)
    s = SwoManSender(bit * (1 + rate), frames, pol, t0=c.cycle + 40 + slot * 0.3, jitter=jitter, glitches=glitches)
    simulate(c, int(s.end) + 4 * bit, lambda t, ch: (s.level(t) << 7 | 8, 0))
    return c, [v for _, v in c.host_out[1]]


def split_frames(r, by, mingap):
    out, i = [], 0
    while i < len(by):
        n = r.randint(1, 8)
        out.append((mingap + r.random() * 3, by[i:i + n], {}))
        i += n
    return out


@pytest.mark.parametrize("bit,rate,slot,pol", [(50, 0.02, 0, 0), (25, -0.02, 1, 1), (17, 0.02, 2, 0),
                                               (12, -0.02, 3, 1), (12, 0.02, 0, 0), (200, 0.02, 1, 0)])
def test_swo_man_itm(bit, rate, slot, pol):
    r = random.Random(bit * 10 + slot)
    pk, by = itm_stream(r, 30)
    c, got = man_run(bit, split_frames(r, by, 1.5), pol, rate, slot)
    assert got == by and debug.itm_decode(bytes(got)) == pk and c.eng[1].ovr == 0 and not c.eng[1].trap


@pytest.mark.parametrize("bit,slot,pol", [(12, 0, 0), (17, 1, 1), (50, 3, 0)])
def test_swo_man_min_gap(bit, slot, pol):
    # one-byte frames at the header's minimum idle (both last-bit values), +-2 %
    by = [0x80, 0x01, 0xFF, 0x7F, 0x00, 0xA5]
    for rate in (0.02, -0.02):
        fr = [(2 if i == 0 else man_gap(bit), [b], {}) for i, b in enumerate(by)]
        assert man_run(bit, fr, pol, rate, slot)[1] == by


@pytest.mark.parametrize("bit,slot", [(50, 0), (20, 2), (12, 1)])
def test_swo_man_jitter(bit, slot):
    # each bit's edges shifted by up to +-(BIT/4 - 2)/2 (mid-bit edge to mid-bit edge: BIT +- (BIT/4 - 2)), +-2 %
    r = random.Random(bit)
    jm = (bit / 4 - 2) / 2
    by = [r.getrandbits(8) for _ in range(40)]
    for rate in (0.02, -0.02):
        c, got = man_run(bit, split_frames(r, by, 1.5), 0, rate, slot, jitter=lambda k: r.uniform(-jm, jm))
        assert got == by and c.eng[1].ovr == 0


@pytest.mark.parametrize("bit,slot,pol", [(50, 1, 0), (20, 3, 1)])
def test_swo_man_errors(bit, slot, pol):
    # negative: glitches on the idle line (3 clk, half a bit) give nothing; a frame cut after 1 byte + 4 bits
    # gives the byte only; a code violation in the second byte of a frame: the first byte arrives, the frame
    # ends there (at most one junk byte from a relock), the next frame after idle is clean
    good = [0xA5, 0x3C]
    frames = [(2, good, {}), (6, [0x11, 0x22], {"cut": 13}), (3, [0x5A, 0x77, 0x88], {"cv": 11}),
              (3, good, {})]
    c, got = man_run(bit, frames, pol, 0.0, slot, glitches=[(21 * bit, 3), (23 * bit, bit / 2)])   # in the 6-bit gap
    assert got[:4] == good + [0x11, 0x5A] and got[-2:] == good and len(got) <= 7, got
    assert c.eng[1].ovr == 0 and not c.eng[1].trap
    c, got = man_run(bit, [(2, good, {})], 1 - pol, 0.0, slot, defs={"POL": pol})
    assert got != good                          # the other convention is not decoded by mistake


def test_swo_man_too_fast_refused():
    # negative: BIT 11 (4.5 Mbit/s): the first data tock (3/4 bit = 8 clk) would come before its guard is armed
    # (<= 9 clk after the start bit's mid-bit fall); the assembler's deadline check refuses it
    from jspe_asm import AsmError
    with pytest.raises(AsmError, match="deadline"):
        prog("swo_man", BIT=11)


def man_scenario(img, ph, pp, bit=17):
    # T5: frames at the minimum spacing with +-2 % and jitter (BIT/4 - 2)/2, glitches, a cut frame (timeout paths)
    r = random.Random(ph * 4 + pp)
    c = boot(img, ph)
    jm = (bit / 4 - 2) / 2
    by = [r.getrandbits(8) for _ in range(12)]
    fr = [(3 if i == 0 else man_gap(bit), by[i:i + 3], {}) for i in range(0, 12, 3)] + [(3, [0x11, 0x22], {"cut": 12})]
    s = SwoManSender(bit * (1 + (0.02 if pp & 1 else -0.02)), fr, t0=c.cycle + 40 + pp * 0.25,
                     jitter=lambda k: r.uniform(-jm, jm), glitches=[(2, 3)])
    simulate(c, int(s.end) + 4 * bit, lambda t, ch: (s.level(t) << 7 | 8, 0))
    e = [k for k in img.engines][0]
    assert [v for _, v in c.host_out[e]] == by + [0x11]
    return c


def man_stress(img, ph, r):
    # T6: frames far outside the header rates (sender bit 9-60 clk, jitter up to BIT/4, gaps 0-3 bits), cut and
    # code-violation frames, glitches, and a stretch with the host FIFO full (the data loop ends, push drops)
    c = boot(img, ph)
    e = [k for k in img.engines][0]
    fr = []
    for _ in range(12):
        o = r.choice(({}, {}, {"cut": r.randint(1, 20)}, {"cv": r.randint(0, 16)}))
        fr.append((r.choice((0, 0.5, 1, 1.5, 3)), [r.getrandbits(8) for _ in range(r.randint(1, 3))], o))
    bit = r.choice((9, 12, 20, 60))
    jm = r.choice((0.0, bit / 4))
    s = SwoManSender(bit * r.uniform(0.9, 1.1), fr, t0=c.cycle + 20 + r.random(),
                     jitter=lambda k: r.uniform(-jm, jm), glitches=[(r.uniform(0, 40 * bit), r.randint(1, 9))])
    half = int(s.end) // 2

    def inp(t, ch):
        ch.tx_block[e] = t < half
        return s.level(t) << 7 | 8, 0
    simulate(c, int(s.end) + 4 * bit, inp)
    return c
