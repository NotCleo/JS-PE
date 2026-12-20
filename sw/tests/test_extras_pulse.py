# DShot, SK6812, APA102, IR transmit and receive on the ISS against reference models (extras_design.md).
import bisect
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT, PROG, assemble
from extras_models import uo_changes, high_pulses, dshot_decode, Wave, US
from test_extras_wire import Io, entries, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import extras_layers as xl                                            # noqa: E402


def idle_in(t, c):
    return 0x08, 0xFF


def run_tx(img, data, n, ph=0, e=0, line=idle_in):
    c = boot(img, ph, trace=False)
    c.host_in[e] += data
    for _ in range(n):
        c.step(*line(c.cycle + 1 - 1e-6, c))
    return c


# ---------------- dshot.s
def test_dshot_size():
    for r in (150, 300, 600):
        assert len(prog("dshot", RATE=r).words) == 22


@pytest.mark.parametrize("rate", [150, 300, 600])
@pytest.mark.parametrize("ph", [0, 3])
def test_dshot_frames(rate, ph):
    r = random.Random(rate + ph)
    vals = [(0, 0), (2047, 1), (1046, 0), (0x555, 1)] + [(r.randrange(2048), r.randrange(2)) for _ in range(6)]
    data = [b for v, t in vals for b in xl.dshot_word(v, t)]
    c = run_tx(prog("dshot", RATE=rate), data, 400 + 20 * len(vals) * int(50000 / rate), ph)
    fr = dshot_decode(uo_changes(c, 6), rate)
    assert [(f[0], f[1]) for f in fr] == vals and all(f[2] for f in fr)
    bit = 50000 / rate
    for f in fr:
        for h in f[3]:
            assert min(abs(h * bit - bit * 3 / 8), abs(h * bit - bit * 3 / 4)) <= 1.5
        assert all(abs(p * bit - bit) <= 1.5 for p in f[4])
        assert f[5] is None or f[5] >= 3.0                          # >= 2 bit times of low between frames
    clean(c)


def test_dshot_known_frame():
    # throttle 1046, no telemetry: the commonly quoted frame 0x82C6
    c = run_tx(prog("dshot"), xl.dshot_word(1046), 2000)
    fr = dshot_decode(uo_changes(c, 6), 600)[0]
    assert fr[:3] == (1046, 0, True)
    bits = [h > 9 / 16 for h in fr[3]]
    assert sum(b << (15 - i) for i, b in enumerate(bits)) == 0x82C6


def test_dshot_half_frame_waits():
    c = run_tx(prog("dshot"), [0x40], 3000)
    assert uo_changes(c, 6) == []
    c.host_in[0] += [0x01]
    simulate(c, 2000, idle_in)
    assert len(dshot_decode(uo_changes(c, 6), 600)) == 1
    clean(c)


# ---------------- ws2812.s QUAD = 1 (SK6812)
SK_NOM = {"T0H": 300, "T1H": 600, "T0L": 900, "T1L": 600}      # ns, each +-150


def sk_check(c, data):
    p = high_pulses(uo_changes(c, 2))
    assert len(p) == 8 * len(data)
    bits = [int(h * 20 > 450) for _, h, _ in p]
    assert [sum(b << (7 - i) for i, b in enumerate(bits[k:k + 8])) for k in range(0, len(bits), 8)] == data
    gaps = []
    for k, (b, (t, h, per)) in enumerate(zip(bits, p)):
        assert abs(h * 20 - SK_NOM["T1H" if b else "T0H"]) <= 150, (k, h)
        if per is None:
            continue
        low = (per - h) * 20
        if abs(low - SK_NOM["T1L" if b else "T0L"]) > 150:
            gaps.append((k, low))
    return gaps, [h for _, h, _ in p]


@pytest.mark.parametrize("ph", [0, 1, 2, 3])
def test_sk6812_rgbw_stream(ph):
    r = random.Random(ph)
    data = [0x00, 0xFF, 0xAA, 0x55] + [r.randrange(256) for _ in range(28)]
    img = prog("ws2812", QUAD=1)
    assert len(img.words) == 10
    c = run_tx(img, data, 60 * 8 * len(data) + 400, ph)
    gaps, highs = sk_check(c, data)
    assert gaps == [] and set(highs) <= {15, 30}
    clean(c)


def test_sk6812_pause_and_reset_low():
    c = run_tx(prog("ws2812", QUAD=1), [1, 2, 3, 4], 2500)
    c.host_in[0] += [5, 6, 7, 8]
    simulate(c, 7000, idle_in)                      # >= 80 us = 4000 clk of low between the two frames latches
    c.host_in[0] += [9]
    simulate(c, 900, idle_in)
    gaps, _ = sk_check(c, [1, 2, 3, 4, 5, 6, 7, 8, 9])
    assert [k for k, _ in gaps] == [31, 63] and gaps[1][1] >= 80000
    clean(c)


def test_ws2812_default_build_unchanged():
    assert [w for _, w in sorted(prog("ws2812").words.items())] == \
        [0x0003, 0xD800, 0xD530, 0x0801, 0x1401, 0x0401, 0xC67C, 0xC77A, 0xC077]


def test_ws2812_default_is_not_sk6812():
    c = run_tx(prog("ws2812"), [0xFF], 800)
    with pytest.raises(AssertionError):
        sk_check(c, [0xFF])                         # T1H 840 ns


# ---------------- apa102.s
from extras_models import apa102_decode, apa102_frames               # noqa: E402


def apa_run(leds, ph=0, half=6, chunk=0, gap=0):
    img = prog("apa102", HALF=half)
    c = boot(img, ph, trace=False)
    data = xl.apa102_frame(leds)
    n = 3000 + len(leds) * (64 * half + 120) + (len(leds) // 32 + 3) * (32 * half + 40)
    if chunk:
        while data:
            c.host_in[0] += data[:chunk]
            data = data[chunk:]
            simulate(c, gap, idle_in)
    else:
        c.host_in[0] += data
    simulate(c, n, idle_in)
    return c


def test_apa102_size():
    assert len(prog("apa102").words) == 34


@pytest.mark.parametrize("n,half,ph", [(0, 6, 0), (1, 5, 1), (7, 6, 2), (33, 12, 3), (70, 5, 0)])
def test_apa102_update(n, half, ph):
    r = random.Random(n + half)
    leds = [(r.randrange(256), r.randrange(256), r.randrange(256), r.randrange(32)) for _ in range(n)]
    c = apa_run(leds, ph, half)
    bits, tm = apa102_decode(c)
    got, end = apa102_frames(bits, n)
    assert got == [(b, bl, g, rd) for rd, g, bl, b in leds] and end == 16 * (n // 32 + 3)
    assert min(t[1] for t in tm) >= half - 2 and min(t[2] for t in tm if t[2]) >= 1
    steps = [b[0] - a[0] for a, b in zip(tm, tm[1:])]
    assert steps.count(2 * half) >= 0.9 * len(steps) and min(steps) >= 2 * half
    assert c.uo >> 6 & 1 == 0
    clean(c)


def test_apa102_two_updates_and_late_host():
    leds = [(1, 2, 3), (250, 128, 64), (0, 0, 0)]
    c = apa_run(leds, 2, chunk=3, gap=700)              # the stream dribbles in: the clock waits
    bits, tm = apa102_decode(c)
    assert apa102_frames(bits, 3)[0] == [(31, 3, 2, 1), (31, 64, 128, 250), (31, 0, 0, 0)]
    t1 = c.cycle
    c.host_in[0] += xl.apa102_frame([(9, 9, 9)])
    simulate(c, 4000, idle_in)
    assert apa102_frames(apa102_decode(c, t0=t1)[0], 1)[0] == [(31, 9, 9, 9)]
    clean(c)


@pytest.mark.slow
def test_apa102_long_chain():
    leds = [(i & 255, (i * 7) & 255, (i >> 3) & 255) for i in range(300)]
    c = apa_run(leds, 1)
    got, end = apa102_frames(apa102_decode(c)[0], 300)
    assert got == [(31, b, g, r) for r, g, b in leds] and end == 16 * 12
    clean(c)


# ---------------- ir_tx.s / ir_rx.s
from extras_models import ir_ref, ir_receiver_edges, IrDemod          # noqa: E402


IHZ = 5000000                # carrier tests at a 5 MHz clock (10x fewer ISS cycles)


def ir_send(frames_env, carrier=38000, ph=0, hz=IHZ):
    img = prog("ir_tx", CARRIER=carrier, CLK_HZ=hz)
    c = boot(img, ph, trace=False)
    for env in frames_env:
        c.host_in[0] += xl.ir_stream(env, carrier, 3000)
    total = sum(sum(e) + 4000 for e in frames_env) * hz / 1e6
    d = IrDemod(6, carrier, hz / 1e6)
    simulate(c, int(total), lambda t, ch: (d.feed(t, ch) << 6 | 8, 0))
    return c, d


def test_ir_sizes():
    assert len(prog("ir_tx").words) == 15 and len(prog("ir_rx").words) == 15


@pytest.mark.parametrize("carrier,proto,env,ph", [
    pytest.param(38000, "nec", ("nec", 0x04, 0x08), 0, marks=pytest.mark.slow), (36000, "rc5", ("rc5", 5, 0x35, 1), 1),
    (40000, "sony", ("sony", 1, 0x15), 2),
    (36000, "rc6", ("rc6", 0x27, 0x5C, 1), 3)])
def test_ir_tx_carrier_and_envelope(carrier, proto, env, ph):
    ref = ir_ref(*env)
    host = {"nec": xl.ir_nec, "rc5": xl.ir_rc5, "rc6": xl.ir_rc6, "sony": xl.ir_sony}[proto](*env[1:])
    assert [round(x) for x in host] == [round(d) for _, d in ref]
    check_carrier(host, ref, carrier, ph, IHZ)


@pytest.mark.slow
def test_ir_tx_carrier_50mhz():
    check_carrier(xl.ir_sony(1, 0x15), ir_ref("sony", 1, 0x15), 38000, 1, xl.HZ)


def check_carrier(host, ref, carrier, ph, hz):
    us = hz / 1e6
    c, d = ir_send([host], carrier, ph, hz)
    per = hz / carrier
    marks = [m for m in d.marks]
    assert len(marks) == (len(ref) + 1) // 2
    for m, (_, dur) in zip(marks, ref[0::2]):
        assert abs(m[2] - dur * carrier / 1e6) <= 0.5                 # pulse count
        assert all(abs(p - per) <= 1.01 for p in m[4][1:]) and per - 7 <= m[4][0] <= per + 1.01
        assert all(abs(h - per / 3) <= 2 for h in m[3][1:]) and per / 3 - 7 <= m[3][0] <= per / 3 + 2
    for a, b, (_, mk), (_, sp) in zip(marks, marks[1:], ref[0::2], ref[1::2]):
        assert abs((b[0] - a[0]) / us - mk - sp) <= 1.5e6 / carrier + 30 / us
    clean(c)


RHZ = 200000                 # receive tests at a 200 kHz clock, prescale 1: the same 5 us steps


def rx_run(edges, end, ph=0, e=0, hz=RHZ, pre=0, block=None, **defs):
    c = boot(prog("ir_rx", CLK_HZ=hz, PRE=pre, **defs), ph, trace=False)
    w = Wave([(c.cycle + 20 + t, v) for t, v in edges], 1)
    n = int(end) + int(0.002 * hz)
    for k in range(n):
        c.tx_block[e] = bool(block and block[0] <= k < block[1])
        c.step(w(c.cycle + 1 - 1e-6) << 6 | 8, 0)
    return c


IRCASES = [("nec", 0x59, 0x16, 0, 12), ("rc5", 17, 0x0C, 1, 12), ("rc5", 31, 0x7F, 0, 12), ("rc6", 0x04, 0x0C, 0, 12),
           ("rc6", 0xFF, 0x00, 1, 12), ("sony", 1, 0x15, 0, 12), ("sony", 0x1A, 0x7F, 0, 15),
           ("sony", 0x05, 0x00, 0, 12)]


def check_decode(got, case):
    proto, a, cmd, tg, bits = case
    assert got is not None and got["proto"] == proto and got["address"] == a and got["command"] == cmd, (got, case)
    if proto in ("rc5", "rc6"):
        assert got["toggle"] == tg
    if proto == "sony":
        assert got["bits"] == bits


@pytest.mark.parametrize("jit,scale,stretch,seed", [(0.0, 1.0, 0.0, 0), (0.08, 1.04, 100.0, 1),
                                                   (0.08, 0.96, -60.0, 2), (0.12, 1.0, 0.0, 3)])
def test_ir_rx_all_protocols_with_tolerance(jit, scale, stretch, seed):
    r = random.Random(seed)
    refs = [ir_ref(p, a, c, t, b) for p, a, c, t, b in IRCASES]
    edges, end = ir_receiver_edges(refs, 100, r, jit, scale, stretch, 16000.0, us=0.2)
    c = rx_run(edges, end, seed)
    fr = xl.ir_frames(entries(c, 0), hz=RHZ, pre=0)
    assert len(fr) == len(refs) and all(f[1] == "ok" for f in fr)
    for (segs, _), ref, case in zip(fr, refs, IRCASES):
        assert len(segs) == len(ref)
        check_decode(xl.ir_decode(segs, stretch), case)
    clean(c)


@pytest.mark.slow
def test_ir_rx_50mhz_prescale_256():
    refs = [ir_ref("rc6", 9, 0x42), ir_ref("sony", 1, 0x15)]
    edges, end = ir_receiver_edges(refs, 100, gap=16000.0)
    c = rx_run(edges, end, 1, hz=xl.HZ, pre=2)
    fr = xl.ir_frames(entries(c, 0))
    assert [xl.ir_decode(f[0])["command"] for f in fr] == [0x42, 0x15]
    for (segs, _), ref in zip(fr, refs):
        assert max(abs(s - d) for s, (_, d) in zip(segs, ref)) <= 5.2
    clean(c)


@pytest.mark.parametrize("proto,keep", [("rc5", 5), ("rc5", 12), ("rc6", 9), ("rc6", 20), ("sony", 14), ("nec", 40)])
def test_ir_rx_cut_frame_rejected_then_recovers(proto, keep):
    case = next(x for x in IRCASES if x[0] == proto)
    ref = ir_ref(*case[:4], case[4])
    good = ir_ref("rc5", 3, 4, 1)
    edges, end = ir_receiver_edges([ref[:keep | 1], good], 100, gap=16000.0, us=0.2)
    c = rx_run(edges, end, 2)
    fr = xl.ir_frames(entries(c, 0), hz=RHZ, pre=0)
    assert len(fr) == 2 and xl.ir_decode(fr[1][0]) == {"proto": "rc5", "toggle": 1, "address": 3, "command": 4}
    d = xl.ir_decode(fr[0][0])
    assert d is None or d["proto"] != proto or (d["address"], d["command"]) != case[1:3], d
    clean(c)


def test_ir_rx_stuck_input_and_late_host():
    good = ir_ref("rc5", 3, 4, 1)
    edges, end = ir_receiver_edges([[(1, 20000)], good], 100, gap=16000.0, us=0.2)
    c = rx_run(edges, end, 3)
    fr = xl.ir_frames(entries(c, 0), hz=RHZ, pre=0)
    assert [f[1] for f in fr] == ["stuck", "ok"] and xl.ir_decode(fr[1][0])["address"] == 3
    edges, end = ir_receiver_edges([good, good, good], 100, gap=30000.0, us=0.2)
    c = rx_run(edges, end, 0, block=(0, 20000))            # host away during the first two frames
    assert c.eng[0].ovr == 1                                # segments lost, reported
    fr = xl.ir_frames(entries(c, 0), hz=RHZ, pre=0)
    assert xl.ir_decode(fr[-1][0])["command"] == 4


def test_ir_tx_into_ir_rx():
    img = assemble([os.path.join(PROG, n + ".s") for n in ("ir_tx", "ir_rx")],
                   {"ir_tx.s:ENG": "0", "ir_rx.s:ENG": "1", "ir_rx.s:ORG": "40", "ir_tx.s:CLK_HZ": str(IHZ),
                    "ir_rx.s:CLK_HZ": str(IHZ), "ir_rx.s:PRE": "1"})
    c = boot(img, 1, trace=False)
    c.host_in[0] += xl.ir_stream(xl.ir_sony(1, 0x15), 38000, 8000)
    d = IrDemod(6, 38000, IHZ / 1e6)
    simulate(c, int(36000 * IHZ / 1e6), lambda t, ch: (d.feed(t, ch) << 6 | 8, 0))
    fr = xl.ir_frames(entries(c, 1), hz=IHZ, pre=1)
    check_decode(xl.ir_decode(fr[0][0], 15), ("sony", 1, 0x15, 0, 12))
    clean(c)
    clean(c, e=1)


def test_ir_tx_nec_into_nec_rx():
    import measure
    hz = 4000000
    img = assemble([os.path.join(PROG, n + ".s") for n in ("ir_tx", "nec")],
                   {"ir_tx.s:ENG": "0", "nec.s:ENG": "1", "nec.s:ORG": "40", "nec.s:NPIN": "6",
                    "ir_tx.s:CLK_HZ": str(hz), "nec.s:CLK_HZ": str(hz), "nec.s:PRE": "1"})
    c = boot(img, 2, trace=False)
    c.host_in[0] += xl.ir_stream(xl.ir_nec(0x59, 0x16), 38000, 12000) + xl.ir_stream(xl.ir_nec_repeat(), 38000, 12000)
    d = IrDemod(6, 38000, hz / 1e6)
    simulate(c, int(110000 * hz / 1e6), lambda t, ch: (d.feed(t, ch) << 6 | 8, 0))
    got = measure.nec(measure.iss_entries(c, 1))
    assert got == [{"addr": 0x59, "cmd": 0x16, "ext": False, "ok": True}, {"repeat": True}], got
    clean(c)


def test_ir_stream_never_sends_a_zero_mark():
    assert xl.ir_stream([0, 100], 38000)[:2] == [1, 0]
    with pytest.raises(ValueError):
        xl.ir_stream([65536 * 1000000 / 38000, 100], 38000)
