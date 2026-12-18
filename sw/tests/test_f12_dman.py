# Differential Manchester transmitter and receiver (12.8) on the ISS against the line model (f12_design.md).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, assemble, ROOT, PROG, changes
from f12_models import DmanLine, dman_decode
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f12_layers as fl                                               # noqa: E402

WIRE = (lambda t, ch: (0x08 | (ch.uo >> 6 & 1) << 6, 0xFF))


def test_dman_words():
    assert len(prog("dman_tx").words) == 15 and len(prog("dman_rx").words) == 28


def tx(frames, baud=1000000, ph=0, one=0, gap=0):
    c = boot(prog("dman_tx", BAUD=baud, ONE=one), ph, trace=False)
    bit = 50e6 / baud
    for f in frames:
        c.host_in[0] += f
        simulate(c, int((8 * len(f) + 5 + gap) * bit) + 40)
    return c, bit


@pytest.mark.parametrize("baud,ph,one", [(1000000, 0, 0), (250000, 1, 0), (1000000, 2, 1), (2000000, 3, 0),
                                         (115200, 0, 1), (3125000, 1, 0)])
def test_dman_tx(baud, ph, one):
    r = random.Random(baud + ph)
    frames = [[0x00], [0xFF, 0x55], [r.randrange(256) for _ in range(9)], [0xA5] * 3]
    c, bit = tx(frames, baud, ph, one)
    tr = changes(c, lambda uo, a, b: uo >> 6 & 1)
    got = dman_decode(tr, bit, one)
    assert [g[1] for g in got] == frames
    half = [b[0] - a[0] for a, b in zip(tr, tr[1:]) if b[0] - a[0] < 1.2 * bit]
    assert all(min(abs(h - bit), abs(h - bit / 2)) <= 1.0 for h in half), half
    assert stream(c) == [("ev", fl.DMAN_END)] * len(frames)
    clean(c)


def test_dman_tx_late_byte():
    # a byte that comes after the end of the previous one starts a new frame
    c = boot(prog("dman_tx"), 0, trace=False)
    c.host_in[0] += [0x12, 0x34]
    simulate(c, 30 * 50)
    c.host_in[0] += [0x56]
    simulate(c, 20 * 50)
    got = dman_decode(changes(c, lambda uo, a, b: uo >> 6 & 1), 50.0)
    assert [g[1] for g in got] == [[0x12, 0x34], [0x56]] and stream(c) == [("ev", 1)] * 2
    clean(c)


def rx(frames, bit, ph=0, baud=1000000, one=0, tail=4, **kw):
    c = boot(prog("dman_rx", BAUD=baud, ONE=one), ph, trace=False)
    line = DmanLine(frames, bit, t0=c.cycle + 2 * bit + 60, one=one, **kw)
    simulate(c, int(line.end + tail * bit - c.cycle), line.inputs)
    return c


@pytest.mark.parametrize("baud,ph,one,scale,level", [(1000000, 0, 0, 1.0, 0), (1000000, 1, 0, 1.05, 1),
                                                     (250000, 2, 1, 0.95, 0), (1850000, 3, 0, 1.0, 1),
                                                     (115200, 1, 1, 1.02, 1), (500000, 2, 0, 0.98, 0)])
def test_dman_rx(baud, ph, one, scale, level):
    r = random.Random(baud + ph)
    frames = [[0x00], [0xFF], [r.randrange(256) for _ in range(12)], [0x55, 0xAA], []]
    bit = 50e6 / baud * scale
    c = rx(frames, bit, ph, baud, one, level=level, gap=2.9)
    assert fl.dman_parse(stream(c, 1)) == [bytes(f) for f in frames]
    clean(c)


def test_dman_rx_jitter():
    r = random.Random(12)
    frames = [[r.randrange(256) for _ in range(6)] for _ in range(4)]
    c = rx(frames, 400.0, 2, 125000, jitter=lambda k: r.uniform(-45, 45))
    assert fl.dman_parse(stream(c, 1)) == [bytes(f) for f in frames]
    clean(c)


@pytest.mark.parametrize("bit", [3, 7, 14, 23, 9])
def test_dman_rx_missing_edge(bit):
    # a middle edge left out inside a byte is an error, at a byte's first bit an early end; the next frame is clean
    c = rx([[0x3C, 0xC3, 0x5A], [0x81]], 50.0, 1, drop=(0, bit))
    got = fl.dman_parse(stream(c, 1))
    first = got[0] == bytes([0x3C]) if bit == 9 else got[0] == ("error", "code")
    assert first and got[-1] == bytes([0x81]), got
    clean(c)


def test_dman_rx_close_frames():
    # 2.9 bit between frames (dman_tx.s leaves 3): no frame lost
    frames = [[i, 255 - i] for i in range(6)]
    c = rx(frames, 50.0, 3, gap=2.9)
    assert fl.dman_parse(stream(c, 1)) == [bytes(f) for f in frames]
    clean(c)


@pytest.mark.parametrize("ph,one", [(0, 0), (3, 1)])
def test_dman_loopback(ph, one):
    img = assemble([os.path.join(PROG, n + ".s") for n in ("dman_tx", "dman_rx")], {"ONE": str(one)})
    c = boot(img, ph, trace=False)
    simulate(c, 200, WIRE)
    frames = [[0x01, 0x80], list(range(10)), [0xFF]]
    for f in frames:
        c.host_in[0] += f
        simulate(c, (8 * len(f) + 8) * 50, WIRE)
    assert fl.dman_parse(stream(c, 1)) == [bytes(f) for f in frames]
    assert stream(c, 0) == [("ev", 1)] * 3


def test_dman_fastest():
    # the header maxima: 3.5 Mbit/s transmit (HALF 7), 1.85 Mbit/s receive (BIT 27)
    frames = [[0x96, 0x00, 0xFF, 0x3C, 0x5A]]
    c, bit = tx(frames, 3571428, 2)
    assert [g[1] for g in dman_decode(changes(c, lambda uo, a, b: uo >> 6 & 1), bit)] == frames
    clean(c)
    c = rx(frames * 2, 50e6 / 1850000, 1, 1850000, gap=3.0)
    assert fl.dman_parse(stream(c, 1)) == [bytes(f) for f in frames * 2]
    clean(c)
