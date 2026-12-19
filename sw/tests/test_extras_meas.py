# PWM / servo / PPM, quadrature, tachometer and HC-SR04 programs on the ISS (extras_design.md); meter.s and freq.s
# reused unchanged on the measuring side.
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT, PROG, assemble
from extras_models import uo_changes, high_pulses, Wave
from test_extras_wire import Io, entries, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import extras_layers as xl                                            # noqa: E402
import measure                                                        # noqa: E402


def idle(t, c):
    return 0x08, 0xFF


def run(c, n, line=idle):
    for _ in range(n):
        c.step(*line(c.cycle + 1 - 1e-6, c))


def test_meas_sizes():
    n = {"pwm": 19, "ppm": 8, "quad": 39, "quad_gen": 21}
    assert {k: len(prog(k).words) for k in n} == n


# ---------------- pwm.s
@pytest.mark.parametrize("ph", [0, 1, 2, 3])
def test_pwm_duties_and_glitch_free_updates(ph):
    r = random.Random(ph)
    c = boot(prog("pwm"), ph, trace=False)
    run(c, 3000)
    assert uo_changes(c, 6) == []                                     # low until the first update
    duties = [500, 8, 950, 33, 250] if ph == 0 else [r.randrange(8, 950) for _ in range(6)]
    marks = []
    for d in duties:
        c.host_in[0] += xl.pwm_duty(d)
        marks.append((c.cycle, d))
        run(c, 5000 + r.randrange(1000))
    p = high_pulses(uo_changes(c, 6))
    for t, h, per in p:
        assert h in duties, h                                         # never a cut or merged pulse
        assert per is None or per % 1000 == 0 and per <= 2000
    for k, (t0, d) in enumerate(marks):
        t1 = marks[k + 1][0] if k + 1 < len(marks) else c.cycle
        tail = [x for x in p if t0 + 2100 <= x[0] < t1 - 1100 and x[2] is not None]
        assert tail and all(h == d and per == 1000 for _, h, per in tail), (d, tail[:3])
    clean(c)


def test_pwm_zero_and_full():
    c = boot(prog("pwm"), 1, trace=False)
    c.host_in[0] += xl.pwm_duty(300)
    run(c, 5000)
    c.host_in[0] += xl.pwm_duty(0)
    run(c, 2000)
    t = c.cycle
    run(c, 4000)
    assert [x for x in uo_changes(c, 6) if x[0] > t] == [] and not c.uo >> 6 & 1
    c.host_in[0] += xl.pwm_duty(1000)
    run(c, 2000)
    t = c.cycle
    run(c, 4000)
    assert [x for x in uo_changes(c, 6) if x[0] > t] == [] and c.uo >> 6 & 1
    c.host_in[0] += xl.pwm_duty(65535)
    run(c, 3000)
    assert c.uo >> 6 & 1
    c.host_in[0] += xl.pwm_duty(100)[:1]                              # half an update at 100 % duty: stays high
    t = c.cycle
    run(c, 3500)
    assert [x for x in uo_changes(c, 6) if x[0] > t] == [] and c.uo >> 6 & 1
    c.host_in[0] += xl.pwm_duty(100)[1:]
    t = c.cycle
    run(c, 6000)
    p = [x for x in high_pulses(uo_changes(c, 6, t0=t + 2500))]
    assert p and all(h == 100 for _, h, _ in p)
    clean(c)


def test_pwm_high_duty_limit():
    c = boot(prog("pwm"), 0, trace=False)
    c.host_in[0] += xl.pwm_duty(992)
    run(c, 8000)
    p = high_pulses(uo_changes(c, 6))
    assert p and all(h == 992 and per in (1000, None) for _, h, per in p[1:])
    c.host_in[0] += xl.pwm_duty(500)
    t = c.cycle
    run(c, 6000)
    p = [x for x in high_pulses(uo_changes(c, 6)) if x[0] > t]
    assert all(h in (992, 500) or 452 <= h < 500 for _, h, _ in p) and p[-2][1] == 500
    assert all(per is None or 952 <= per <= 1048 for _, _, per in p)
    clean(c)


def test_pwm_read_back_with_meter():
    # pwm.s on E0 measured by meter.s (unchanged) on E1 through a wire from uo_out[6] to ui_in[5]
    img = assemble([os.path.join(PROG, n + ".s") for n in ("pwm", "meter")],
                   {"meter.s:ENG": "1", "meter.s:ORG": "48", "meter.s:MPIN": "5"})
    c = boot(img, 2, trace=False)
    c.host_in[0] += xl.pwm_duty(370)
    run(c, 12000, lambda t, ch: (0x08 | (ch.uo >> 6 & 1) << 5, 0xFF))
    m = measure.meter(measure.iss_entries(c, 1))[2:]
    assert m and all(abs(clk - (370 if lv else 630)) <= 1 for lv, clk, f in m), m[:4]
    clean(c)


@pytest.mark.parametrize("us", [1000.0, pytest.param(2000.0, marks=pytest.mark.slow)])
def test_servo_frame(us):
    # servo build at a 5 MHz clock: 20 ms = 100 000 clk, 3.2 us steps
    img = prog("pwm", PERIOD=6250, PRE=1)
    c = boot(img, 0, trace=False)
    c.host_in[0] += xl.servo_us(us, hz=5000000)
    run(c, 320000)
    p = high_pulses(uo_changes(c, 6))
    assert len(p) >= 2 and all(abs(h / 5.0 - us) <= 3.3 and (per is None or abs(per - 100000) <= 16)
                               for _, h, per in p[:-1]), p
    clean(c)


# ---------------- ppm.s, decoded with meter.s
def ppm_meter(ch_us, frames=3, ph=0, hz=5000000):
    img = assemble([os.path.join(PROG, n + ".s") for n in ("ppm", "meter")],
                   {"ppm.s:CLK_HZ": str(hz), "meter.s:ENG": "1", "meter.s:ORG": "48", "meter.s:MPIN": "5",
                    "meter.s:PRE": "1"})
    c = boot(img, ph, trace=False)
    for f in ch_us[:frames]:
        c.host_in[0] += xl.ppm_frame(f, hz=hz)
    c.host_in[0] += xl.ppm_frame(ch_us[0], hz=hz)
    n = int((len(ch_us[:frames]) + 1) * 22500 * hz / 1e6) + 2000
    run(c, n, lambda t, ch: (0x08 | (ch.uo >> 6 & 1) << 5, 0xFF))
    return c


@pytest.mark.parametrize("ph", [0, 3])
def test_ppm_generate_and_decode(ph):
    frames = [[1000, 1500, 2000, 1234, 1500, 1876, 1000, 2000], [1100, 1900, 1500, 1500, 1001, 1999, 1700, 1300]]
    c = ppm_meter(frames, 2, ph)
    us = 5.0
    p = high_pulses(uo_changes(c, 6))
    assert all(abs(h / us - 300) <= 3.3 for _, h, _ in p)
    got = [(p[k + 1][0] - p[k][0]) / us for k in range(len(p) - 1)]
    for fi, f in enumerate(frames):
        seg = got[9 * fi:9 * fi + 8]
        assert all(abs(a - b) <= 8 for a, b in zip(seg, f)), (seg, f)
        assert abs(sum(got[9 * fi:9 * fi + 9]) - 22500) <= 40
    dec = xl.ppm_decode(measure.meter(measure.iss_entries(c, 1), pre=1), hz=5000000)
    assert len(dec) >= 1 and all(any(all(abs(a - b) <= 10 for a, b in zip(d, f)) for f in frames) for d in dec), dec
    clean(c)
    clean(c, e=1)


def test_ppm_late_host_only_lengthens_the_gap():
    c = boot(prog("ppm", CLK_HZ=5000000), 1, trace=False)
    c.host_in[0] += xl.ppm_frame([1500, 1500], hz=5000000)[:2]
    run(c, 30000)
    assert not c.uo >> 6 & 1 and len(high_pulses(uo_changes(c, 6))) == 1
    c.host_in[0] += xl.ppm_frame([1500, 1500], hz=5000000)[2:4]
    run(c, 12000)
    p = high_pulses(uo_changes(c, 6))
    assert len(p) == 2 and all(abs(h - 1500) <= 16 for _, h, _ in p) and p[0][2] > 29000
    clean(c)


def test_ppm_frame_rejects_gaps_that_do_not_fit_16_bits():
    for ch, frame in (([22000], 50000), ([1000], 22500), ([1500] * 3, 30000)):
        with pytest.raises(ValueError):
            xl.ppm_frame(ch, frame)
    assert len(xl.ppm_frame([1500] * 8)) == 18


# ---------------- quadrature
GRAY = [(0, 0), (1, 0), (1, 1), (0, 1)]                              # index +1 = A leads B


def quad_wave(steps, t0, gap):
    t, k, ed = t0, 0, []
    for d, g in zip(steps, gap):
        t += g
        k += d
        ed.append((t, GRAY[k % 4]))
    return ed, t


def quad_run(steps, gaps, reads, ph=0, start=0):
    c = boot(prog("quad"), ph, trace=False)
    base = GRAY[start % 4]
    ed, end = quad_wave(steps, c.cycle + 60, gaps)
    ed = [(t, GRAY[(GRAY.index(v) + start) % 4]) for t, v in ed]
    wa = Wave([(t, v[0]) for t, v in ed], base[0])
    wb = Wave([(t, v[1]) for t, v in ed], base[1])
    pos, asked, got, k = [], list(reads), [], 0
    while c.cycle < end + 400 or asked or len(c.host_out[0]) < 2 * len(reads):
        t = c.cycle + 1 - 1e-6
        if asked and c.cycle >= asked[0]:
            asked.pop(0)
            c.host_in[0] += [0x55]
        c.step(0x08 | wa(t) << 5 | wb(t) << 6, 0xFF)
    out = entries(c, 0)
    return c, [xl.quad_pos(out[i:i + 2]) for i in range(0, len(out), 2)], ed


@pytest.mark.parametrize("ph,start", [(0, 0), (1, 1), (2, 2), (3, 3)])
def test_quad_counts_every_edge_both_ways(ph, start):
    r = random.Random(ph)
    steps = [1] * 40 + [-1] * 100 + [r.choice((1, -1)) for _ in range(150)]
    gaps = [r.randint(56, 90) for _ in steps]
    reads = [1500, 5000, 9000]
    c, got, ed = quad_run(steps, gaps, reads, ph, start)
    assert len(got) == 3
    for t, v in zip(reads, got):
        seen = sum(s for s, (te, _) in zip(steps, ed) if te < t)
        assert abs(v - seen) <= 3, (t, v, seen)                       # edges arriving while the read is served
    c.host_in[0] += [1]
    run(c, 300, lambda t, ch: (0x08 | ed[-1][1][0] << 5 | ed[-1][1][1] << 6, 0xFF))
    assert xl.quad_pos(entries(c, 0)[6:8]) == sum(steps)
    clean(c)


@pytest.mark.parametrize("gap,ok", [(24, True), (10, False)])
def test_quad_step_rate_limit(gap, ok):
    res = []
    for ph in range(4):
        c, got, ed = quad_run([1] * 200, [gap] * 200, [gap * 200 + 600], ph)
        res.append(got[-1])
    assert (res == [200] * 4) == ok, res


@pytest.mark.parametrize("how", ["together", "during", "stalled"])
def test_quad_second_read_byte_does_not_kill_the_read_watcher(how):
    # two reads queued at once, or the second while the first reply waits for the host: both answered, and later ones
    c = boot(prog("quad"), 1, trace=False)
    line = lambda t, ch: (0x08, 0xFF)
    run(c, 100, line)
    c.tx_block[0] = how == "stalled"
    if how == "stalled":
        for _ in range(3):                                            # three replies of 2 bytes fill the FIFO
            c.host_in[0] += [1]
            run(c, 200, line)
    c.host_in[0] += [1, 1] if how == "together" else [1]
    run(c, 200 if how == "stalled" else 6, line)
    if how != "together":
        c.host_in[0] += [1]
    run(c, 300, line)
    c.tx_block[0] = False
    run(c, 600, line)
    n = 5 if how == "stalled" else 2
    assert len(entries(c, 0)) == 2 * n, entries(c, 0)
    for k in range(3):
        c.host_in[0] += [1]
        run(c, 300, line)
    assert len(entries(c, 0)) == 2 * (n + 3), entries(c, 0)
    clean(c)


def test_quad_double_step_resynchronizes():
    steps = [1] * 10 + [2] + [1] * 30
    c, got, ed = quad_run(steps, [60] * len(steps), [4000])
    assert abs(got[0] - sum(steps)) <= 4 and got[0] != sum(steps)
    clean(c)


@pytest.mark.parametrize("cycles,back", [(1, False), (25, False), (127, True)])
def test_quad_gen(cycles, back):
    c = boot(prog("quad_gen", STEP=100), 2, trace=False)
    c.host_in[0] += [0, xl.quad_cmd(-cycles if back else cycles)[0]]
    run(c, 100 * 4 * cycles + 1000)
    a, b = uo_changes(c, 6), uo_changes(c, 7)
    ev = sorted([(t, 0, v) for t, v in a] + [(t, 1, v) for t, v in b])
    st, n = [0, 0], 0
    for t, i, v in ev:
        k = GRAY.index(tuple(st))
        st[i] = v
        n += {1: 1, 3: -1}[(GRAY.index(tuple(st)) - k) % 4]
    assert n == (-4 if back else 4) * cycles and st == [0, 0] and len(ev) == 4 * cycles
    assert all(y[0] - x[0] == 100 for x, y in zip(ev, ev[1:]))
    clean(c)


def test_quad_gen_into_quad():
    img = assemble([os.path.join(PROG, n + ".s") for n in ("quad_gen", "quad")],
                   {"quad.s:ENG": "1", "quad.s:ORG": "80", "quad.s:APIN": "5", "quad.s:BPIN": "6"})
    c = boot(img, 1, trace=False)

    def wire(t, ch):
        return 0x08 | (ch.uo >> 6 & 3) << 5, 0xFF
    c.host_in[0] += xl.quad_cmd(30) + xl.quad_cmd(-9)
    run(c, 100 * 4 * 39 + 1500, wire)
    c.host_in[1] += [1]
    run(c, 300, wire)
    assert xl.quad_pos(entries(c, 1)) == 4 * 21
    clean(c)
    clean(c, e=1)


# ---------------- tachometer: freq.s and meter.s unchanged
@pytest.mark.parametrize("rpm,ppr", [(30000, 20), (120000, 2)])
def test_tachometer_with_meter(rpm, ppr):
    per = 50e6 * 60 / (rpm * ppr)                                     # clk per pulse
    c = boot(prog("meter"), 1, trace=False)
    t0 = c.cycle + 20.3
    run(c, int(6 * per) + 200, lambda t, ch: (0x08 | (1 if t > t0 and (t - t0) % per < per / 2 else 0), 0xFF))
    m = measure.meter(measure.iss_entries(c, 0))[2:]
    assert m
    got = xl.rpm_from_meter(m, ppr)
    assert abs(got - rpm) <= rpm * 0.001
    clean(c)


def test_tachometer_with_freq():
    c = boot(prog("freq", GATE=20000), 2, trace=False)
    per = 400.0                                                       # 125 kHz pulses
    run(c, 90000, lambda t, ch: (0x08 | (1 if t % per < per / 2 else 0), 0xFF))
    win = measure.freq(measure.iss_entries(c, 0))
    assert win and all(abs(xl.rpm_from_freq(n, 20000 / 50e6, 60) - 125000) <= 2500 for n, lost in win[1:])


# ---------------- hcsr04.s / hcsr04_dev.s
from extras_models import Sr04Sensor                                  # noqa: E402

SHZ = 3125000                                                         # prescale 16: the same 5.12 us steps
SD = {"CLK_HZ": SHZ, "PRE": 1}


def sr04(widths, ph=0, hz=SHZ, defs=SD, echo_stuck=False):
    c = boot(prog("hcsr04", **defs), ph, trace=False)
    s = Sr04Sensor(widths, 6, us=hz / 1e6)
    out = []
    for w in widths:
        n = len(c.host_out[0])
        c.host_in[0] += [1]
        for _ in range(int(((w or 5000.0) + 2000) * hz / 1e6)):
            e = 1 if echo_stuck else s.feed(c.cycle + 1, c)
            c.step(0x08 | e << 6, 0xFF)
        out.append(entries(c, 0)[n:])
    return c, s, out


def test_sr04_sizes():
    assert len(prog("hcsr04").words) == 22 and len(prog("hcsr04_dev").words) == 14


@pytest.mark.parametrize("ph,widths", [(0, [580.0, None, 3000.0]), (2, [150.0, 7000.0]),
                                      pytest.param(1, [23200.0, 50000.0, 250.0], marks=pytest.mark.slow)])
def test_sr04_measure_none_long_and_recover(ph, widths):
    c, s, out = sr04(widths, ph)
    assert all(10.0 <= w <= 17.0 for w in s.trigs), s.trigs
    for w, o in zip(widths, out):
        if w is None:
            assert o == [("ev", 1)], o
        elif w > 45000:
            assert o == [("ev", 2)], o
        else:
            assert abs(xl.sr04_us(o, hz=SHZ, pre=1) - w) <= 5.2, (w, o)
    if ph == 0:
        assert abs(xl.sr04_mm(out[0], hz=SHZ, pre=1) - 100) <= 2
    clean(c)


def test_sr04_echo_stuck_high():
    c, s, out = sr04([580.0], 1, echo_stuck=True)
    assert out == [[("ev", 3)]] and s.trigs == []
    clean(c)


@pytest.mark.slow
def test_sr04_50mhz():
    c, s, out = sr04([580.0, 11600.0], 3, hz=xl.HZ, defs={})
    assert 10.0 <= s.trigs[0] <= 10.4
    assert [abs(xl.sr04_us(o) - w) <= 5.2 for o, w in zip(out, (580.0, 11600.0))] == [True, True], out
    clean(c)


def sr04_trigger(c, hz, trig_us, listen_us, ph_line):
    us = hz / 1e6
    t0 = c.cycle + 10
    start = len(uo_changes(c, 7))
    run(c, int(listen_us * us), lambda t, ch: (0x08 | (1 if t0 <= t < t0 + trig_us * us else 0) << 5, 0xFF))
    ch = uo_changes(c, 7)[start:]
    return t0, [((a - t0) / us, (b - a) / us) for (a, v), (b, _) in zip(ch, ch[1:]) if v]


@pytest.mark.parametrize("ph", [0, pytest.param(3, marks=pytest.mark.slow)])
def test_sr04_dev_widths_and_short_trigger(ph):
    c = boot(prog("hcsr04_dev", **SD), ph, trace=False)
    e = 1                                                             # host byte port of engine 1
    _, p = sr04_trigger(c, SHZ, 10.0, 2000.0, ph)
    assert p == []                                                    # nothing set yet
    c.host_in[e] += xl.sr04_echo(1160.0, hz=SHZ, pre=1)
    for trig, want in ((10.0, 1160.0), (2.0, None), (50.0, 1160.0)):
        _, p = sr04_trigger(c, SHZ, trig, 4000.0, ph)
        if want is None:
            assert p == []
        else:
            assert len(p) == 1 and abs(p[0][1] - want) <= 5.2 and 450 <= p[0][0] <= 478, p
    long = 38000.0 if ph == 3 else 7000.0
    c.host_in[e] += xl.sr04_echo(long, hz=SHZ, pre=1)
    _, p = sr04_trigger(c, SHZ, 10.0, long + 2000, ph)
    assert len(p) == 1 and abs(p[0][1] - long) <= 5.2, p
    c.host_in[e] += xl.sr04_echo(None)
    _, p = sr04_trigger(c, SHZ, 10.0, 3000.0, ph)
    assert p == []
    clean(c, e=e)


def test_sr04_default_builds_50mhz():
    # both programs as shipped (hcsr04_dev: prescale 256, so a one-step trigger check), wired on one chip
    img = assemble([os.path.join(PROG, n + ".s") for n in ("hcsr04", "hcsr04_dev")])
    c = boot(img, 2, trace=False)
    wire = lambda t, ch: (0x08 | (ch.uo >> 6 & 1) << 5 | (ch.uo >> 7 & 1) << 6, 0xFF)
    c.host_in[1] += xl.sr04_echo(580.0)
    run(c, 200, wire)
    c.host_in[0] += [1]
    run(c, int(0.0013 * xl.HZ), wire)
    assert abs(xl.sr04_us(entries(c, 0)) - 580.0) <= 11, entries(c, 0)
    for trig, want in ((2.0, 0), (10.0, 1)):
        _, p = sr04_trigger(c, xl.HZ, trig, 1300.0, 0)
        assert len(p) == want, (trig, p)
    assert abs(p[0][1] - 580.0) <= 5.2 and 450 <= p[0][0] <= 478, p
    clean(c)
    clean(c, e=1)


def test_sr04_against_sensor_emulator():
    img = assemble([os.path.join(PROG, n + ".s") for n in ("hcsr04", "hcsr04_dev")],
                   {"hcsr04.s:CLK_HZ": str(SHZ), "hcsr04.s:PRE": "1", "hcsr04_dev.s:CLK_HZ": str(SHZ),
                    "hcsr04_dev.s:PRE": "1"})
    c = boot(img, 1, trace=False)
    wire = lambda t, ch: (0x08 | (ch.uo >> 6 & 1) << 5 | (ch.uo >> 7 & 1) << 6, 0xFF)
    c.host_in[1] += xl.sr04_echo(2900.0, hz=SHZ, pre=1)
    run(c, 200, wire)
    c.host_in[0] += [1]
    run(c, int(0.006 * SHZ), wire)
    assert abs(xl.sr04_us(entries(c, 0), hz=SHZ, pre=1) - 2900) <= 11
    clean(c)
    clean(c, e=1)
