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
