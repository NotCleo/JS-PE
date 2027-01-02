# tdm (pool row 15: TDM audio): docs/spec/programs/tdm.s against a partner model written from the wire format, not
# from the program (criteria 1 and 2 of docs/06_flexibility_trial.md).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT
from trial_tdm_model import Sink, Master

sys.path.insert(0, os.path.join(ROOT, "host"))
import trial_layers as tl                                             # noqa: E402

R = random.Random(15)
FR = [[0x8001, 0x7FFE, 0x0000, 0xFFFF, 0x1B1B, 0xAAAA, 0x5555, 0x0001]] + [[R.getrandbits(16) for _ in range(8)] for _ in range(3)]
ZERO = [0] * 8


def items(c, e):
    return [("ev", v & 63) if v & 0x100 else v for _, v in c.host_out[e]]


def clean(c):
    assert not any(g.ovr or g.trap or g.halted for g in c.eng)


def pads(s, ch):
    u = ch.uo
    s.step(ch.cycle, u >> 6 & 1, u >> 7 & 1, u >> 3 & 1)


def transmit(data, n, phase=0, feed=None, **defs):
    c = boot(prog("tdm", **defs), phase)
    s = Sink()
    c.host_in[0] += list(data)

    def inputs(t, ch):
        pads(s, ch)
        if feed:
            feed(ch, s)
        return 0x08, 0xFF
    simulate(c, n, inputs)
    return c, s


def receive(m, half, phase=0):
    c = boot(prog("tdm"), phase)
    t0 = c.cycle

    def inputs(t, ch):
        b, f, d = m.level(t - t0)
        return 0x08 | b << 4 | f << 5 | d << 6, 0xFF
    simulate(c, int(m.end) + 200, inputs)
    return c


# ---------------- transmitter
@pytest.mark.parametrize("phase", range(4))
def test_tx_frames_then_silence(phase):
    c, s = transmit(tl.tdm_bytes(FR), 6250 * 5 + 400, phase)
    assert s.frames() == FR + [ZERO]
    assert not s.viol and s.setup() >= 18
    h = s.halves()
    assert set(h) == {24, 25} and abs(sum(h) / len(h) - 24.414) < 0.01           # 1.024 MHz, no stretched period
    clean(c)


def test_tx_underrun_is_one_silent_frame_and_the_grid_stays():
    sent = []

    def feed(ch, s):
        if len(s.rises) >= 330 and not sent:                          # the second frame is silent
            sent.append(1)
            ch.host_in[0] += tl.tdm_bytes(FR[1:2])
    c, s = transmit(tl.tdm_bytes(FR[:1]), 6250 * 5, feed=feed)
    assert s.frames()[:4] == [FR[0], ZERO, ZERO, FR[1]]
    assert set(s.halves()) == {24, 25}
    clean(c)


def test_tx_late_byte_inside_a_frame_stretches_the_clock_only():
    data, sent = tl.tdm_bytes(FR[:1]), []

    def feed(ch, s):
        if ch.cycle > 8000 and not sent:
            sent.append(1)
            ch.host_in[0] += data[5:]
    c, s = transmit(data[:5], 16000, feed=feed)
    assert s.frames()[0] == FR[0] and max(s.halves()) > 4000 and not s.viol
    clean(c)


@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("half,frac,lo,hi", [(100, 0, 100, 100), (20, 0, 20, 20), (15, 0, 15, 15), (12, 53, 4, 20), (11, 0, 4, 16)])
def test_tx_other_rates(half, frac, lo, hi, phase):
    # 12 + 53 / 256 clk = 2.048 MHz (16 kHz frames): decodes, with uneven half periods but the right average
    c, s = transmit(tl.tdm_bytes(FR), int(256 * (half + frac / 256) * 5.2), phase, HALF=half, FRAC=frac)
    h = s.halves()
    assert s.frames()[:4] == FR and not s.viol
    assert lo <= min(h) and max(h) <= hi and abs(sum(h) / len(h) - half - frac / 256) < 0.03, (min(h), max(h))
    clean(c)


# ---------------- receiver
@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("half,fslen", [(24.414, 1), (24.414, 64), (12.207, 1), (12.207, 16), (31.7, 1), (10.0, 1)])
def test_rx_frames(half, fslen, phase):
    c = receive(Master(FR, half, 300.3, fslen), half, phase)
    assert tl.tdm_frames(items(c, 1)) == (FR, 0)
    clean(c)


@pytest.mark.parametrize("drop", [1, 8, 16, 120])
def test_rx_short_frame_is_reported_and_the_next_one_is_right(drop):
    c = receive(Master(FR, 24.414, 300, drop={1: drop}), 24.414)
    got, bad = tl.tdm_frames(items(c, 1))
    assert got == [FR[0]] + FR[2:] and bad == 1
    clean(c)


def test_rx_started_inside_a_frame():
    m = Master(FR, 24.414, -3000)                                     # the first FS is missed
    c = receive(m, 24.414)
    assert tl.tdm_frames(items(c, 1)) == (FR[1:], 0)
    clean(c)


def test_both_ends_together():
    c = boot(prog("tdm"))
    c.host_in[0] += tl.tdm_bytes(FR)

    def inputs(t, ch):
        return 0x08 | (ch.uo >> 6 & 1) << 4 | (ch.uo >> 7 & 1) << 5 | (ch.uo >> 3 & 1) << 6, 0xFF
    simulate(c, 6250 * 5 + 400, inputs)
    assert tl.tdm_frames(items(c, 1)) == (FR + [ZERO], 0)
    clean(c)
