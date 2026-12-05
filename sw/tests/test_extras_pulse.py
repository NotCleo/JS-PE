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
