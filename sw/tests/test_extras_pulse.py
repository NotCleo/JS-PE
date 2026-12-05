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
