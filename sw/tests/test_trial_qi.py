# qi (pool row 4: Qi receiver backchannel): docs/spec/programs/qi.s against partner models written from the
# packet format (qi_design.md), not from the program (criteria 1 and 2 of docs/06_flexibility_trial.md). BIT = 400: the scaled build.
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT
from trial_qi_model import packet_bits, Signal, decode

sys.path.insert(0, os.path.join(ROOT, "host"))
import trial_layers as tl                                             # noqa: E402

BIT = 400
SS = [0x01, 0xB4]
IDENT = [0x71, 0x12, 0x00, 0x42, 0x1B, 0x2C, 0xFF, 0x3D]
CONF = [0x51, 0x0A, 0x00, 0x01, 0x42, 0x00]
PK = [SS, IDENT, CONF]
LONG = [0xE2] + [0xFF, 0x00, 0x1B, 0xF0, 0x0F] * 4


def items(c, e):
    return [("ev", v & 63) if v & 0x100 else v for _, v in c.host_out[e]]


def clean(c):
    assert not any(g.ovr or g.trap or g.halted for g in c.eng)


def receive(sig, phase=0, bit=BIT):
    c = boot(prog("qi", BIT=bit), phase)
    t0 = c.cycle
    simulate(c, int(sig.end + 4 * bit), lambda t, ch: (0x08 | sig.level(t - t0) << 5, 0xFF))
    return c


def test_host_packets():
    assert tl.qi_signal_strength(0xB4) == [3] + SS + [0xB5]
    assert tl.qi_identification(0x0042, 0x1B2CFF3D)[1:-1] == IDENT
    assert tl.qi_configuration(0, 10, count=1)[1:-1] == CONF
    assert [tl.qi_size(h) for h in (0x01, 0x51, 0x71, 0x81, 0xE2)] == [1, 5, 7, 8, 20]


# ---------------- sender
@pytest.mark.parametrize("pre", [11, 14, 25])
def test_sender(pre):
    c, ed = boot(prog("qi", BIT=BIT, PRE=pre)), []
    c.host_in[0] += [v for p in PK + [LONG] for v in tl.qi_packet(p[0], p[1:])]
    lv = [0]

    def inputs(t, ch):
        if (ch.uo >> 6 & 1) != lv[0]:
            lv[0] ^= 1
            ed.append(ch.cycle)
        return 0x08, 0xFF
    n = sum(len(packet_bits(p, pre)) + 18 for p in PK + [LONG])
    simulate(c, n * BIT, inputs)
    assert decode(ed, BIT, tol=0.001) == PK + [LONG]
    gaps = [b - a for a, b in zip(ed, ed[1:]) if b - a > 2 * BIT]
    assert len(gaps) == 3 and min(gaps) >= 14 * BIT and lv[0] == 0    # line low between packets
    clean(c)


# ---------------- receiver
@pytest.mark.parametrize("idle", [0, 1])
@pytest.mark.parametrize("phase", range(4))
def test_receiver(idle, phase):
    s, t = Signal(idle), 500.3
    for k, p in enumerate(PK + [LONG]):
        s.add(packet_bits(p, 11 + k), BIT, t)
        t = s.end + 14 * BIT
    c = receive(s, phase)
    assert tl.qi_packets(items(c, 1)) == (PK + [LONG], 0)
    clean(c)


@pytest.mark.parametrize("seed", range(12))
def test_receiver_rate_jitter_and_random_packets(seed):
    # 2 kHz +-4 %; the bit phase at the first accepted edge is arbitrary: noise edges just before the packet
    r = random.Random(seed)
    s, t, want = Signal(r.randrange(2)), 900.0, []
    for k in range(3):
        bit = BIT * r.uniform(0.96, 1.04)
        h = r.choice([0x01, 0x03, 0x18, 0x51, 0x71, 0x81])
        p = [h] + [r.getrandbits(8) for _ in range(tl.qi_size(h))]
        if k:
            s.edge(t - r.uniform(0.05, 0.95) * BIT)                   # a glitch edge: wrong phase at the start
        s.add(packet_bits(p, r.randrange(11, 26)), bit, t, r, jitter=0.04 * BIT, close=bool(r.randrange(2)))
        want.append(p)
        t = s.end + r.uniform(7, 20) * BIT
    c = receive(s, seed % 4)
    assert tl.qi_packets(items(c, 1)) == (want, 0)
    clean(c)


@pytest.mark.parametrize("pos,ev", [(1 + 3, 1), (9, 1), (10, 2), (11, 2), (1, 1)])
def test_receiver_bit_errors(pos, ev):
    # a wrong data bit, parity, stop and start bit inside the first packet; the second one is read
    b = packet_bits(IDENT)
    b[11 + 11 * 2 + pos] ^= 1
    s = Signal().add(b, BIT, 600)
    s.add(packet_bits(SS), BIT, s.end + 14 * BIT)
    c = receive(s)
    got = items(c, 1)
    assert tl.qi_packets(got) == ([SS], 1) and [x[1] for x in got if isinstance(x, tuple)] == [ev, 0], got
    clean(c)


def test_receiver_checksum_and_truncation():
    bad = packet_bits(CONF)
    good = packet_bits([0x51, 0x0B, 0x00, 0x01, 0x42, 0x00])
    mixed = bad[:11 + 11 * 1] + good[11 + 11 * 1:11 + 11 * 2] + bad[11 + 11 * 2:]           # another byte, valid parity
    s = Signal().add(mixed, BIT, 600)
    s.add(packet_bits(IDENT)[:11 + 11 * 3 + 5], BIT, s.end + 14 * BIT)                      # signal lost inside a byte
    s.add(packet_bits(IDENT)[:11 + 11 * 4], BIT, s.end + 14 * BIT)                          # lost between bytes
    s.add(packet_bits(SS), BIT, s.end + 14 * BIT)
    c = receive(s)
    got = items(c, 1)
    assert tl.qi_packets(got) == ([SS], 3) and [x[1] for x in got if isinstance(x, tuple)] == [3, 2, 3, 0], got
    clean(c)


@pytest.mark.parametrize("close", [True, False])
@pytest.mark.parametrize("cut,gap", [(n, g) for n in range(1, 13) for g in (7, 14, 40)])
def test_receiver_preamble_cut_off(cut, gap, close):
    # the signal stops inside the preamble, with or without a last edge; the next packet is read
    s = Signal().add([1] * cut, BIT, 600.2, close=close)
    s.add(packet_bits(SS), BIT, s.end + gap * BIT)
    c = receive(s, cut % 4)
    assert items(c, 1) == SS + [SS[0] ^ SS[1], ("ev", 0)]
    clean(c)


@pytest.mark.parametrize("cut", range(11, 11 + 33))
def test_receiver_packet_cut_off_anywhere(cut):
    # no last edge: whatever is reported about the cut packet, it is not taken as good, and the next one is read
    s = Signal().add(packet_bits(SS)[:cut], BIT, 600.2, close=False)
    s.add(packet_bits(CONF), BIT, s.end + 14 * BIT)
    c = receive(s, cut % 4)
    got, bad = tl.qi_packets(items(c, 1))
    assert got == [CONF] and bad <= 1, (got, bad)
    clean(c)


@pytest.mark.slow
def test_real_rate_both_ends():
    # 2 kbit/s at 50 MHz, the default build: one Signal Strength packet, sender pad wired to the receiver
    c = boot(prog("qi"), trace=False)
    c.host_in[0] += tl.qi_signal_strength(0xB4)
    simulate(c, 25000 * 52, lambda t, ch: (0x08 | (ch.uo >> 6 & 1) << 5, 0xFF))
    assert tl.qi_packets(items(c, 1)) == ([SS], 0)
    clean(c)
