# TM1637 (tm1637.s) and MAX7219 (spi_ctrl.s unchanged) on the ISS against reference models (f11_design.md).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT
from f11_models import Tm1637, Max7219, MAX7219_MIN
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f11_layers as fl                                               # noqa: E402


def tm_run(host, m, q=25, ph=0, n=None, block=()):
    c = boot(prog("tm1637", Q=q), ph, trace=False)
    c.host_in[0] += host
    n = n or 60 * q * (len(host) + 2)
    t0 = c.cycle
    for k in range(n):
        c.tx_block[0] = any(a <= k < b for a, b in block)
        c.step(*m.inputs(c.cycle + 1 - 1e-6, c))
    assert c.cycle - t0 == n
    return c


def test_tm_words():
    assert len(prog("tm1637").words) == 62


@pytest.mark.parametrize("q,ph,rise", [(25, 0, 0.0), (25, 1, 0.3), (50, 2, 0.5), (125, 3, 1.5), (12, 0, 0.0)])
def test_tm_display(q, ph, rise):
    r = random.Random(q + ph)
    segs = [r.randrange(256) for _ in range(6)]
    m = Tm1637(rise=rise, resp=0.2 if q >= 25 else 0.05)
    c = tm_run(fl.tm_display(segs, brightness=3), m, q, ph)
    assert m.frames == [[0x40], [0xC0] + segs, [0x8B]]
    assert m.ram == segs and m.display == (1, 3)
    assert stream(c) == [("ev", 1)] * 3
    if q >= 25:                                                      # the part's limits: pulses >= 400 ns
        assert min(m.highs) >= 0.4 and min(m.lows) >= 0.4 and min(m.setups) >= 0.1 and min(m.holds) >= 0.1
        assert abs(min(m.lows) - 2 * q / 50) < 0.05 + rise
    clean(c)


@pytest.mark.parametrize("key,ph", [(0xFF, 0), (0xF7, 1), (0x00, 2), (0x5A, 3)])
def test_tm_keys(key, ph):
    m = Tm1637(key=key)
    c = tm_run(fl.tm_keys() + fl.tm_keys(), m, 25, ph)
    assert stream(c) == [key, ("ev", 1), key, ("ev", 1)] and m.frames == [[0x42], [0x42]]
    assert fl.tm_key(key) == (None if key == 0xFF else key)
    clean(c)


@pytest.mark.parametrize("nack_at", [1, 3, 5])
def test_tm_no_ack_drops_frame_and_recovers(nack_at):
    m = Tm1637(nack_at=nack_at)
    c = tm_run(fl.tm_write(0xC0, 1, 2, 3, 4), m)
    assert stream(c) == [("ev", 2)] and len(m.frames[0]) == nack_at
    m.nack_at = None
    c.host_in[0] += fl.tm_write(0x8F)
    simulate(c, 3000, m.inputs)
    assert stream(c)[1] == ("ev", 1) and m.display == (1, 7)
    clean(c)


def test_tm_absent_and_stuck():
    m = Tm1637(present=False)
    c = tm_run(fl.tm_keys(), m)
    assert stream(c) == [("ev", 2)]
    m = Tm1637(stuck=True)
    c = tm_run(fl.tm_write(1, 2, 3) + fl.tm_write(4), m)
    assert stream(c) == [("ev", 3), ("ev", 3)] and m.frames == [] and c.uio_oe & 0x10 == 0
    clean(c)


def test_tm_late_host_stretches():
    m = Tm1637()
    c = tm_run([3, 0xC0], m, n=4000)
    c.host_in[0] += [0x11, 0x22]
    simulate(c, 4000, m.inputs)
    assert m.frames == [[0xC0, 0x11, 0x22]] and stream(c) == [("ev", 1)]
    clean(c)


# ---------------- MAX7219 on spi_ctrl.s
def max_run(n, frames, bit=8, smp=4, ph=0):
    c = boot(prog("spi_ctrl", WL=16, BIT=bit, SMP=smp), ph, trace=False)
    got = 0
    for f in frames:
        got += 2 * f[0]
        c.host_in[0] += f
        assert simulate(c, 500 + 20 * bit * n, lambda t, ch: (0x08, 0), until=lambda ch: len(ch.host_out[0]) >= got)
    simulate(c, 100, lambda t, ch: (0x08, 0))
    m = Max7219(n)
    m.feed(c, c.t_run if hasattr(c, "t_run") else 0.0)
    return c, m


@pytest.mark.parametrize("n,bit,smp,ph", [(1, 8, 4, 0), (4, 8, 4, 1), (8, 7, 4, 2), (2, 50, 25, 3)])
def test_max7219_chain(n, bit, smp, ph):
    r = random.Random(n + bit)
    rows = [[r.randrange(256) for _ in range(n)] for _ in range(8)]
    frames = fl.max_init(n, intensity=5) + [fl.max_frame(1 + d, rows[d]) for d in range(8)]
    c, m = max_run(n, frames, bit, smp, ph)
    assert m.latches[-len(frames):] == [16 * n] * len(frames)
    for k in range(n):
        assert m.regs[k] == dict({15: 0, 11: 7, 9: 0, 10: 5, 12: 1}, **{}) | {1 + d: rows[d][k] for d in range(8)}
    for name, lim in MAX7219_MIN.items():
        assert m.min[name] >= lim, (name, m.min[name])
    clean(c)


def test_max7219_model_catches_a_too_fast_clock():
    c, m = max_run(1, fl.max_init(1), bit=6, smp=4)
    assert m.min["ch"] < MAX7219_MIN["ch"]


def test_tm_write_rejects_an_empty_frame():
    for n in (0, 128):
        with pytest.raises(ValueError):
            fl.tm_write(*range(n))
    assert fl.tm_write(*range(127))[0] == 127
