# HX711 reader and emulator on the ISS against reference models (f11_design.md).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, assemble, PROG, ROOT
from f11_models import Hx711, HxMaster

sys.path.insert(0, os.path.join(ROOT, "host"))
import f11_layers as fl                                               # noqa: E402

CLK = {"CLK_HZ": 1000000, "PRE": 0, "TO_US": 20000}     # 1 clk = 1 us: HALF clk are us
VALS = [0, -1, 0x7FFFFF, -0x800000, 0x123456, -123456]


def clean(c):
    assert not any(e.ovr or e.trap for e in c.eng), [(e.ovr, e.trap) for e in c.eng]


def stream(c, e=0):
    return [("ev", b & 63) if b & 256 else b for _, b in c.host_out[e]]


def until_n(c, n, line, limit=200000, e=0):
    assert simulate(c, limit, line, until=lambda ch: len(ch.host_out[e]) >= n), stream(c, e)


def test_hx_words():
    assert len(prog("hx711").words) == 46 and len(prog("hx711_dev").words) == 38


@pytest.mark.parametrize("half,ph", [(10, 0), (13, 1), (50, 2), (200, 3)])
def test_hx_read_all_gains(half, ph):
    # 50 MHz timing: HALF clk, the part answers 0.1 us after the rise
    r = random.Random(half)
    vals = [r.randrange(-0x800000, 0x800000) for _ in range(4)]
    c = boot(prog("hx711", HALF=half), ph, trace=False)
    m = Hx711(vals, conv=60.0)
    cmds = [("A", 128), ("B", 32), ("A", 64), ("A", 128)]
    for k, (ch, g) in enumerate(cmds):
        c.host_in[0] += fl.hx_read(ch, g)
        until_n(c, 4 * (k + 1), m.inputs)
    simulate(c, 3000, m.inputs)
    s = stream(c)
    assert [fl.hx_value(s[4 * k:4 * k + 3]) for k in range(4)] == vals
    assert all(s[4 * k + 3] == ("ev", 1) for k in range(4))
    assert [n for _, n in m.reads] == [25, 26, 27, 25] and m.gain == ("A", 128)
    assert {round(x * 50) for x in m.highs} == {half} and min(m.lows) >= 0.2 - 1e-9 and half >= 10
    clean(c)


@pytest.mark.parametrize("v", VALS)
def test_hx_extreme_values(v):
    c = boot(prog("hx711", HALF=10), trace=False)
    m = Hx711([v], conv=5.0)
    c.host_in[0] += fl.hx_read()
    until_n(c, 4, m.inputs)
    assert fl.hx_value(stream(c)) == v


def test_hx_not_ready_timeout_and_recover():
    img = prog("hx711", **CLK)
    c = boot(img, trace=False)
    m = Hx711([5], us=1.0, t2=0.0, present=False)
    t0 = c.cycle
    c.host_in[0] += fl.hx_read()
    until_n(c, 1, m.inputs)
    assert stream(c) == [("ev", 2)] and 20000 <= c.cycle - t0 <= 20400
    m.present = True
    c.host_in[0] += fl.hx_read()
    until_n(c, 5, m.inputs)
    assert fl.hx_value(stream(c)[1:4]) == 5
    clean(c)


def test_hx_stuck_low_and_bad_command():
    c = boot(prog("hx711"), trace=False)
    m = Hx711([5], stuck=True)
    c.host_in[0] += fl.hx_read() + [4, 200]
    until_n(c, 3, m.inputs)
    assert stream(c) == [("ev", 4), ("ev", 5), ("ev", 5)]
    clean(c)


def test_hx_power_down_and_wake():
    c = boot(prog("hx711"), trace=False)
    m = Hx711([77, 88], conv=20.0, settle=200.0)
    c.host_in[0] += fl.hx_read("B", 32)
    until_n(c, 4, m.inputs)
    c.host_in[0] += fl.HX_DOWN
    until_n(c, 5, m.inputs)
    assert stream(c)[4] == ("ev", 3) and m.down and m.downs == 1 and c.uo >> 6 & 1
    simulate(c, 20000, m.inputs)                         # stays powered down
    assert m.down
    c.host_in[0] += fl.hx_read()
    until_n(c, 9, m.inputs)
    simulate(c, 2000, m.inputs)
    assert not m.down and fl.hx_value(stream(c)[5:8]) == 88 and m.reads == [(77, 26), (88, 25)]
    clean(c)


# ---------------- emulator against the reference master
def dev_run(ops, values, ph=0, n=60000, **kw):
    img = prog("hx711_dev")
    c = boot(img, ph, trace=False)
    m = HxMaster(ops, t0=c.cycle + 400, **kw)
    feed, sent = list(values), 0

    def line(t, ch):
        nonlocal sent
        if feed and sent <= len(ch.host_out[1]) and not ch.host_in[1]:
            ch.host_in[1] += fl.hx_emu_bytes(feed.pop(0))
            sent += 1
        return m.inputs(t, ch)
    simulate(c, n, line)
    return c, m


@pytest.mark.parametrize("hi,lo,ph", [(1.0, 1.0, 0), (0.16, 0.16, 1), (0.2, 0.2, 2), (5.0, 3.0, 3)])
def test_hx_dev_frames(hi, lo, ph):
    vals = [0x5AA5C3 - 0x1000000, 0x123456, -2]
    c, m = dev_run([25, 26, 27], vals, ph, hi=hi, lo=lo)
    assert m.results == [v & 0xFFFFFF for v in vals]
    assert stream(c, 1) == [25, 26, 27]
    clean(c)


def test_hx_dev_power_down_and_cut():
    # a conversion pending at the power-down is dropped (2), as is a frame cut after 10 clocks (4)
    c, m = dev_run([25, "down", 25, 10, 25], [1, 2, 0x300001, 0xA5C000, 5])
    s = stream(c, 1)
    assert s == [25, ("ev", 1), 25, ("ev", 2), 25], s
    assert m.results == [1, "down", 0x300001, 0xA5C000 >> 14, 5]
    clean(c)


def test_hx_pair_on_one_chip():
    img = assemble([os.path.join(PROG, "hx711.s"), os.path.join(PROG, "hx711_dev.s")], {})
    c = boot(img, trace=False)

    def wire(t, ch):
        return 0x08 | (ch.uo >> 6 & 1) << 5 | (ch.uo >> 7 & 1) << 6, 0xFF
    c.host_in[1] += fl.hx_emu_bytes(-4242)
    c.host_in[0] += fl.hx_read("A", 64)
    until_n(c, 4, wire)
    simulate(c, 4000, wire)
    assert fl.hx_value(stream(c)) == -4242 and stream(c, 1) == [27]
    clean(c)


def test_hx_dev_power_down_while_idle():
    c = boot(prog("hx711_dev"), trace=False)
    high = lambda t, ch: (0x28, 0xFF)
    simulate(c, 5000, high)
    c.host_in[1] += fl.hx_emu_bytes(1)
    until_n(c, 1, high, e=1)
    assert stream(c, 1) == [("ev", 1)] and c.uo >> 7 & 1
    clean(c)
