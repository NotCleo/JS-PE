# PSI5 sensor transmitter and ECU receiver on the ISS against the frame model (f12_design.md).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, assemble, ROOT, PROG, changes
from f12_models import psi5_wire, Psi5Line, psi5_decode
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f12_layers as fl                                               # noqa: E402


def test_psi5_words():
    assert len(prog("psi5_tx").words) == 25 and len(prog("psi5_tx", SYNC=1).words) == 28
    assert len(prog("psi5_rx").words) == 37 and len(prog("psi5_rx", NBITS=16).words) == 31


@pytest.mark.parametrize("n,crc", [(10, False), (10, True), (16, False), (28, True), (8, False)])
def test_psi5_host_matches_model(n, crc):
    r = random.Random(n)
    for d in [0, (1 << n) - 1] + [r.getrandbits(n) for _ in range(40)]:
        w = psi5_wire(d, n, crc)[2:]
        v, k = fl.psi5_bits(d, n, crc)
        assert [v >> i & 1 for i in range(k)] == w


@pytest.mark.parametrize("baud,n,crc,ph", [(125000, 10, False, 0), (189000, 10, True, 1), (189000, 28, True, 2),
                                           (125000, 16, False, 3), (125000, 15, False, 1), (189000, 21, True, 0)])
def test_psi5_tx(baud, n, crc, ph):
    r = random.Random(baud + n)
    data = [r.getrandbits(n) for _ in range(4)]
    nbits = n + (3 if crc else 1)
    c = boot(prog("psi5_tx", BAUD=baud, NBITS=nbits), ph, trace=False)
    for d in data:
        c.host_in[0] += fl.psi5_frame(d, n, crc)
        simulate(c, 20)
    bit = 50e6 / baud
    simulate(c, int(5 * (nbits + 5) * bit))
    tr = changes(c, lambda uo, a, b: uo >> 6 & 1)
    got = psi5_decode(tr, bit, nbits)
    assert [g[1] for g in got] == [psi5_wire(d, n, crc) for d in data]
    assert all(g[2] >= 1.0 for g in got[1:]), [g[2] for g in got]
    mids = [b[0] - a[0] for a, b in zip(tr, tr[1:]) if b[0] - a[0] < 1.2 * bit]
    assert all(min(abs(m - bit), abs(m - bit / 2)) <= 1.0 for m in mids), mids
    assert stream(c) == [("ev", 1)] * 4
    clean(c)


@pytest.mark.parametrize("slot,ph", [(44, 0), (150, 2)])
def test_psi5_sync_slot(slot, ph):
    c = boot(prog("psi5_tx", SYNC=1, SLOT_US=slot), ph, trace=False)
    syncs = [2000, 22000, 42000, 62000]
    frames = {0: 0x2A5, 2: 0x1C3, 3: 0x001}                              # slot 1: nothing queued
    queued = set()

    def f(t, ch):
        for k, s in enumerate(syncs):
            if k in frames and k not in queued and t > s - 1000:
                ch.host_in[0] += fl.psi5_frame(frames[k], 10)
                queued.add(k)
        return 0x08 | int(any(s <= t < s + 500 for s in syncs)) << 6, 0xFF
    simulate(c, 90000, f)
    got = psi5_decode(changes(c, lambda uo, a, b: uo >> 6 & 1), 400.0, 11)
    assert [g[1] for g in got] == [psi5_wire(frames[k], 10) for k in (0, 2, 3)]
    delay = [g[0] - syncs[k] for g, k in zip(got, (0, 2, 3))]
    assert all(slot * 50 <= d <= slot * 50 + 8 for d in delay), delay
    clean(c)


def rx(frames, bit, ph=0, baud=125000, nbits=11, tail=4, **kw):
    c = boot(prog("psi5_rx", BAUD=baud, NBITS=nbits), ph, trace=False)
    line = Psi5Line(frames, bit, t0=c.cycle + 2 * bit, **kw)
    simulate(c, int(line.end + tail * bit), line.inputs)
    return c


@pytest.mark.parametrize("baud,n,crc,ph,scale", [(125000, 10, False, 0, 1.0), (125000, 10, False, 1, 1.05),
                                                 (189000, 10, True, 2, 0.95), (189000, 28, True, 3, 1.0),
                                                 (125000, 16, False, 1, 0.97), (125000, 15, False, 2, 1.02)])
def test_psi5_rx(baud, n, crc, ph, scale):
    r = random.Random(n * 7 + ph)
    data = [0, (1 << n) - 1] + [r.getrandbits(n) for _ in range(4)]
    nbits = n + (3 if crc else 1)
    bit = 50e6 / baud * scale
    c = rx([psi5_wire(d, n, crc) for d in data], bit, ph, baud, nbits, gap=1.05)
    assert fl.psi5_parse(stream(c, 1), n, crc) == data
    clean(c)


def test_psi5_rx_jitter():
    r = random.Random(5)
    data = [r.getrandbits(10) for _ in range(8)]
    c = rx([psi5_wire(d, 10) for d in data], 400.0, jitter=lambda k: r.uniform(-45, 45))
    assert fl.psi5_parse(stream(c, 1), 10) == data
    clean(c)


@pytest.mark.parametrize("kind", ["check", "cut", "short", "long", "start", "glitch"])
def test_psi5_rx_errors(kind):
    good = psi5_wire(0x155, 10)
    bad = list(psi5_wire(0x2F0, 10))
    kw, gap = {}, 3.0
    if kind == "check":
        bad[-1] ^= 1
    elif kind == "short":
        bad = bad[:-2]
    elif kind == "long":
        bad = bad + [0]
    elif kind == "start":
        bad[1] = 1
    elif kind == "cut":
        kw = {"cut": (0, 13)}
    elif kind == "glitch":
        bad = [0]
    c = boot(prog("psi5_rx"), 1, trace=False)
    line = Psi5Line([bad], 400.0, t0=c.cycle + 800, **kw)
    simulate(c, int(line.end + 1200), line.inputs)
    line = Psi5Line([good], 400.0, t0=c.cycle + 800, gap=gap)
    simulate(c, int(line.end - c.cycle + 1600), line.inputs)
    got = fl.psi5_parse(stream(c, 1), 10)
    assert got[0] == ("error", "check" if kind == "check" else "code") and got[-1] == 0x155, (kind, got)
    clean(c)


@pytest.mark.parametrize("gap,ok", [(0.4, True), (0.1, False)])
def test_psi5_rx_gap(gap, ok):
    # PSI5 asks for more than one bit; frames 0.4 bit apart still decode, 0.1 bit is an error and the next is clean
    c = boot(prog("psi5_rx"), 0, trace=False)
    first, second = psi5_wire(0x2FF, 10), psi5_wire(0x001, 10)
    line = Psi5Line([first, second], 400.0, t0=c.cycle + 800, gap=gap)
    simulate(c, int(line.end + 2000), line.inputs)
    line = Psi5Line([psi5_wire(0x2AA, 10)], 400.0, t0=c.cycle + 800)
    simulate(c, int(line.end - c.cycle + 1600), line.inputs)
    got = fl.psi5_parse(stream(c, 1), 10)
    assert got == [0x2FF, 0x001, 0x2AA] if ok else ("error", "code") in got and got[-1] == 0x2AA, got


@pytest.mark.parametrize("ph", [0, 3])
def test_psi5_loopback(ph):
    img = assemble([os.path.join(PROG, n + ".s") for n in ("psi5_tx", "psi5_rx")], {"BAUD": "189000"})
    c = boot(img, ph, trace=False)
    simulate(c, 800)                                                  # the receiver wants an idle line first
    for d in (0x2A5, 0x15A, 0x3FF):
        c.host_in[0] += fl.psi5_frame(d, 10)
        simulate(c, 6000, lambda t, ch: (0x08 | (ch.uo >> 6 & 1) << 6, 0xFF))
    simulate(c, 6000, lambda t, ch: (0x08 | (ch.uo >> 6 & 1) << 6, 0xFF))
    got = [("ev", v & 63) if v >> 8 else v for _, v in c.host_out[1]]
    assert fl.psi5_parse(got, 10) == [0x2A5, 0x15A, 0x3FF], got


def test_psi5_fastest():
    # the header maxima: 1.67 Mbit/s transmit, 1.85 Mbit/s receive
    data = [0x2A5, 0x15A, 0x3FF, 0]
    c = boot(prog("psi5_tx", BAUD=1666666), 1, trace=False)
    todo = [b for d in data for b in fl.psi5_frame(d, 10)]

    def f(t, ch):
        while todo and len(ch.host_in[0]) < 4:
            ch.host_in[0].append(todo.pop(0))
        return 0x08, 0xFF
    simulate(c, 4 * 20 * 30, f)
    got = psi5_decode(changes(c, lambda uo, a, b: uo >> 6 & 1), 30.0, 11)
    assert [g[1] for g in got] == [psi5_wire(d, 10) for d in data]
    clean(c)
    c = rx([psi5_wire(d, 10) for d in data], 50e6 / 1850000, 2, 1850000, tail=8, gap=1.05)
    assert fl.psi5_parse(stream(c, 1), 10) == data
    clean(c)
