# IRIG-B transmitter and receiver on the ISS against the RCC 200-16 model (f12_design.md). Element times are scaled
# down through ELEM_US (the programs are the same); the 10 ms default is checked for one stretch.
import os
import sys
import pytest
from harness import prog, boot, simulate, ROOT, changes
from f12_models import irig_ms, IrigLine
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f12_layers as fl                                               # noqa: E402

T1 = dict(sec=59, min=34, hour=23, day=365, year=26, sbs=23 * 3600 + 34 * 60 + 59)
T2 = dict(sec=0, min=0, hour=0, day=1, year=99, sbs=0)


def frame(t):
    return fl.irig_frame(t["sec"], t["min"], t["hour"], t["day"], t["year"])


def test_irig_words():
    assert len(prog("irig_tx").words) == 28 and len(prog("irig_tx", PPS=1).words) == 31
    assert len(prog("irig_rx").words) == 74


@pytest.mark.parametrize("t", [T1, T2, dict(sec=45, min=7, hour=12, day=200, year=0, sbs=43665)])
def test_irig_host_matches_model(t):
    assert [w * 10 for w in frame(t)] == [v * 10 for v in irig_ms(**t)]


def tx(widths, elem_us, ph=0, pps=None, tail=3):
    c = boot(prog("irig_tx", ELEM_US=elem_us, PPS=int(pps is not None)), ph, trace=False)
    todo = list(widths)

    def f(tm, ch):
        while todo and len(ch.host_in[0]) < 4:
            ch.host_in[0].append(todo.pop(0))
        return 0x08 | (int(pps is not None and pps <= tm < pps + 500) << 7), 0xFF
    simulate(c, (len(widths) + tail) * elem_us * 50, f)
    return c


def pulses(c, bit=6):
    e = changes(c, lambda uo, a, b: uo >> bit & 1)
    return [(e[i][0], e[i + 1][0]) for i in range(0, len(e) - 1, 2)]


@pytest.mark.parametrize("elem_us,t,ph", [(40, T1, 0), (60, T2, 3), (40, T2, 2)])
def test_irig_tx_frame(elem_us, t, ph):
    c = tx(frame(t) + frame(T1)[:30], elem_us, ph)
    p = pulses(c)
    e = elem_us * 50
    assert len(p) == 130
    assert [b - a for a, b in p] == [w / 10 * e for w in irig_ms(**t) + irig_ms(**T1)[:30]]
    assert {b[0] - a[0] for a, b in zip(p, p[1:])} == {e}
    assert stream(c) == [("ev", 1)]
    clean(c)


@pytest.mark.slow
def test_irig_tx_default_rate():
    c = tx([8, 2], 10000, tail=0)
    p = pulses(c)
    assert [b - a for a, b in p] == [400000, 100000] and p[1][0] - p[0][0] == 500000, p


def test_irig_tx_pps_start():
    c = tx([8, 2], 40, pps=3000)
    p = pulses(c)
    assert 3016 <= p[0][0] <= 3028 and p[1][0] - p[0][0] == 2000, p
    clean(c)


def test_irig_tx_pps_edge_before_the_byte_does_not_count():
    for ph in range(4):
        c = boot(prog("irig_tx", ELEM_US=40, PPS=1), ph, trace=False)
        t0 = c.cycle
        c.host_in[0] += [8]

        def f(t, ch):                                                  # one rise 5 clk after the byte, one later
            return 0x08 | int(t0 + 5 <= t < t0 + 60 or 5000 <= t < 5500) << 7, 0xFF
        simulate(c, 9000, f)
        p = pulses(c)
        assert len(p) == 1 and 5016 <= p[0][0] <= 5028, (ph, t0, p)
        clean(c)


@pytest.mark.parametrize("us,widths", [(36, [9, 9, 9, 1, 9, 1, 1, 9, 9, 5, 9, 8, 9]), (18, [8, 8, 8, 2, 8, 5, 8, 8, 2])])
def test_irig_tx_shortest_element(us, widths):
    for ph in range(4):
        c = tx(widths, us, ph)
        p = pulses(c)
        assert [b - a for a, b in p] == [w * us * 5 for w in widths], (ph, p)
        assert {b[0] - a[0] for a, b in zip(p, p[1:])} == {us * 50}
        clean(c)


def test_irig_tx_prescaled_pps():
    c = tx([2, 5], 1600, pps=3000, tail=1)                             # 80 000 clk per element: PRE = 1
    p = pulses(c)
    assert [b - a for a, b in p] == [16000, 40000] and p[1][0] - p[0][0] == 80000 and 3000 < p[0][0] < 3100, p
    clean(c)


@pytest.mark.parametrize("us", [8, 700])
def test_irig_rx_shortest_and_prescaled(us):
    e = us * 50
    sent = [8, 8, 2, 5, 8, 5, 2]
    c, _ = rx([w * e // 10 for w in sent], e, elem_us=us)
    assert stream(c, 1) == [2, ("ev", 1), 2, 0, 1, 2, 1, 0, ("ev", 3)], stream(c, 1)
    clean(c)


def test_irig_tx_underrun_restarts_grid():
    c = boot(prog("irig_tx", ELEM_US=40), 1, trace=False)
    c.host_in[0] += [5, 2]
    simulate(c, 12000)
    c.host_in[0] += [8]
    simulate(c, 4000)
    p = pulses(c)
    assert [b - a for a, b in p] == [1000, 400, 1600] and stream(c) == [("ev", 1)] * 2 and p[2][0] > 12000, p
    clean(c)


# ---------------- receiver
def rx(widths, elem, ph=0, tail=3.0, elem_us=None):
    c = boot(prog("irig_rx", ELEM_US=elem_us or elem // 50), ph, trace=False)
    line = IrigLine(widths, elem)
    simulate(c, int(line.end + tail * elem), line.inputs)
    return c, line


def clks(t, elem):
    return [w / 10 * elem for w in irig_ms(**t)]


@pytest.mark.parametrize("elem_us,ph,scale", [(40, 0, 1.0), (40, 1, 0.97), (40, 2, 1.03), (60, 3, 1.0)])
def test_irig_rx_frames(elem_us, ph, scale):
    e = elem_us * 50
    nom = [0.8 * e] + clks(T1, e) + clks(T2, e) + clks(T1, e)[:5]      # starts on P0: lock at the first Pr
    c, line = rx([w * scale for w in nom], e * scale, ph, elem_us=elem_us)
    got = fl.irig_parse(stream(c, 1))
    want = [dict(t, control=0) for t in (T1, T2)]
    assert got == want + [("error", 3)], got
    one = changes(c, lambda uo, a, b: uo >> 7 & 1)
    rises = [t for t, v in one if v]
    refs = [line.spans[1 + 100 * k][0] for k in range(1, 3)]             # the first Pr locks, later ones are marked
    assert len(rises) == 2 and all(2 <= r - ref <= 8 for r, ref in zip(rises, refs)), (rises, refs)
    clean(c)


@pytest.mark.parametrize("w,ok", [(0.09, None), (0.11, 0), (0.34, 0), (0.36, 1), (0.64, 1), (0.66, 2), (0.94, 2),
                                  (0.96, None)])
def test_irig_rx_width_limits(w, ok):
    e = 2000
    c, _ = rx([0.2 * e, w * e, 0.2 * e], e, tail=1.5)
    s = stream(c, 1)
    assert s[:2] == ([0, ok] if ok is not None else [0, ("ev", 2)]), s


@pytest.mark.parametrize("per,ok", [(0.88, False), (0.92, True), (1.08, True), (1.12, False)])
def test_irig_rx_period_limits(per, ok):
    e = 2000
    c, _ = rx([(0.2 * e, per * e), 0.2 * e, 0.2 * e], e, tail=1.0)
    assert (("ev", 2) in stream(c, 1)) != ok, stream(c, 1)


def test_irig_rx_errors():
    e = 2000
    w = [0.8 * e] + clks(T1, e) + clks(T1, e)
    w[1 + 100 + 29] = 0.2 * e                                          # identifier P3 of frame 2 missing
    c, _ = rx(w, e)
    got = fl.irig_parse(stream(c, 1))
    assert got[0] == dict(T1, control=0) and got[1] == ("error", "format"), got
    w = [0.8 * e] + clks(T1, e)[:50] + [0.2 * e] * 60 + clks(T2, e)    # no P0 / Pr where expected
    c, _ = rx(w, e)
    s = stream(c, 1)
    assert s.count(("ev", 1)) == 1 and ("ev", 2) in s, s
    clean(c)


def test_irig_rx_stuck_and_lost():
    e = 2000
    c = boot(prog("irig_rx", ELEM_US=40), 2, trace=False)
    simulate(c, 4 * e, lambda t, ch: (0x08 | int(t > 100) << 6, 0xFF))   # stuck high
    assert stream(c, 1) == [("ev", 3)], stream(c, 1)
    line = IrigLine([0.5 * e], e, t0=c.cycle + 3000)
    simulate(c, 4 * e + 3000, line.inputs)
    assert stream(c, 1) == [("ev", 3), 1, ("ev", 3)], stream(c, 1)
    clean(c)


@pytest.mark.parametrize("ph", [0, 1])
def test_irig_loopback(ph):
    img = __import__("harness").assemble([os.path.join(ROOT, "docs/spec/programs", n + ".s") for n in
                                          ("irig_tx", "irig_rx")], {"ELEM_US": "40"})
    c = boot(img, ph, trace=False)
    todo = [8] + frame(T1) + frame(T2) + [8, 2]

    def f(t, ch):
        while todo and len(ch.host_in[0]) < 4:
            ch.host_in[0].append(todo.pop(0))
        return 0x08 | (ch.uo >> 6 & 1) << 6, 0xFF
    simulate(c, 210 * 2000, f)
    got = [("ev", v & 0xFF) if v >> 8 else v & 0xFF for _, v in c.host_out[1]]
    assert fl.irig_parse(got)[:2] == [dict(T1, control=0), dict(T2, control=0)]
