# Step / direction generator on the ISS (f11_design.md): widths, periods, DIR setup / hold, abort, rate limit.
import os
import sys
import pytest
from harness import prog, boot, simulate, ROOT
from f11_models import stepdir_pulses
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f11_layers as fl                                               # noqa: E402


def line(estop=lambda t: 0):
    return lambda t, c: (0x08 | estop(t) << 6, 0xFF)


def run(moves, ph=0, estop=lambda t: 0, limit=3000000, **cfg):
    c = boot(prog("stepdir", PRE=cfg.get("pre", 1), PULSE_NS=cfg.get("pulse_ns", 2000)), ph, trace=False)
    seen = 0
    for m in moves:
        c.host_in[0] += m
        assert simulate(c, limit, line(estop), until=lambda ch: sum(v >> 8 & 1 for _, v in ch.host_out[0]) > seen), seen
        seen += 1
    simulate(c, 200, line(estop))
    return c


def test_step_words():
    assert len(prog("stepdir").words) == 27


@pytest.mark.parametrize("pre,pulse,ph", [(0, 1000, 0), (0, 2000, 1), (1, 2000, 2), (1, 5000, 3), (2, 20000, 0)])
def test_step_moves(pre, pulse, ph):
    kw = dict(pre=pre, pulse_ns=pulse)
    step, high, vmin = fl.step_cfg(**kw)
    top = 1e9 / ((vmin + 1) * step)
    plan = [(1, 5, top), (0, 3, top / 3), (1, 0, 1000), (1, 4, top / 1.5), (0, 1, top / 2)]
    c = run([fl.step_move(d, n, hz, **kw) for d, n, hz in plan], ph, **kw)
    assert stream(c) == [("ev", 1)] * len(plan)
    pulses, dirs = stepdir_pulses(c)
    clkn = step / 20.0
    width = high if pre == 0 else (high + 1) * clkn - 1
    assert width * 20 >= pulse
    assert len(pulses) == sum(n for _, n, _ in plan)
    k = 0
    for d, n, hz in plan:
        seg = pulses[k:k + n]
        k += n
        per = (fl.step_move(d, n, hz, **kw)[3] | fl.step_move(d, n, hz, **kw)[4] << 8) + 1
        assert all(p[2] == d and p[1] - p[0] == width for p in seg), (seg, width)
        assert all(b[0] - a[0] == per * clkn for a, b in zip(seg, seg[1:])), per * clkn
    for t, d in dirs:                                                # DIR setup and hold >= 5 us = 250 clk
        before = [p for p in pulses if p[0] < t]
        after = [p for p in pulses if p[0] > t]
        assert not before or t - before[-1][1] >= 250
        assert not after or after[0][0] - t >= 250
    clean(c)


def test_step_ramp():
    moves = fl.step_ramp(1, 5000, 40000, 40, 8)
    c = run(moves)
    pulses, _ = stepdir_pulses(c)
    assert len(pulses) == 40
    per = [b[0] - a[0] for a, b in zip(pulses, pulses[1:])]
    assert per[0] > per[-1] and abs(per[-1] * 20e-9 - 1 / 40000) < 4e-7


@pytest.mark.parametrize("stop_after,ph", [(1, 0), (3, 1), (7, 2)])
def test_step_estop(stop_after, ph):
    st = {"on": False}
    c = boot(prog("stepdir"), ph, trace=False)
    c.host_in[0] += fl.step_move(1, 20, 40000)
    state = {"prev": 0, "n": 0}

    def f(t, ch):
        s = ch.uo >> 6 & 1
        if s and not state["prev"]:
            state["n"] += 1
        state["prev"] = s
        if state["n"] >= stop_after:                                  # raised during the pulse: it is not cut
            st["on"] = True
        return 0x08 | st["on"] << 6, 0xFF
    simulate(c, 32000, f)
    pulses, _ = stepdir_pulses(c)
    s = stream(c)
    assert len(pulses) == stop_after and s[2] == ("ev", 2) and fl.step_left(s) == 20 - stop_after
    assert all(p[1] - p[0] == 7 * 16 - 1 for p in pulses)
    # still high: the next move sends nothing; released: it runs
    c.host_in[0] += fl.step_move(0, 6, 40000)
    simulate(c, 4000, f)
    assert fl.step_left(stream(c)[3:]) == 6 and len(stepdir_pulses(c)[0]) == stop_after
    c.host_in[0] += fl.step_move(0, 6, 40000)
    simulate(c, 12000, line())
    assert stream(c)[-1] == ("ev", 1) and len(stepdir_pulses(c)[0]) == stop_after + 6
    clean(c)


@pytest.mark.parametrize("high", [10, 50, 100])
def test_step_rate_limit(high):
    # the header's limit: period HIGH + 14 clk is exact in every phase, one clk less is not
    for per, ok in ((high + 14, True), (high + 13, False)):
        res = []
        for ph in range(4):
            c = boot(prog("stepdir", PRE=0, PULSE_NS=20 * high), ph, trace=False)
            c.host_in[0] += [1, 20, 0, per - 1, 0]
            simulate(c, 20 * per + 2000, line())
            p, _ = stepdir_pulses(c)
            res.append(len(p) == 20 and {b[0] - a[0] for a, b in zip(p, p[1:])} == {per}
                       and {b - a for a, b, _ in p} == {high})
        assert all(res) == ok, (per, res)


def test_step_host_limits():
    with pytest.raises(ValueError):
        fl.step_move(0, 1, 40)                                       # below 47.7 Hz at PRE 1
    with pytest.raises(ValueError):
        fl.step_move(0, 1, 800000, pre=0)
    assert fl.step_move(1, 3, 1000) == [1, 3, 0, 0x34, 0x0C]       # 3125 steps of 320 ns
