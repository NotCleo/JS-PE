# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# tdm (pool row 15: TDM audio) on the RTL: the same kinds of traffic as sw/tests/test_trial_tdm.py, fewer cases; the Bench compares every pad
# with the ISS on every clock, so a passing test is lockstep. GATES=yes runs the same traffic.
import cocotb

from test_extras import img, start, expect, clean                    # noqa: E402 (sets sys.path)
from trial_tdm_model import Sink, Master                             # noqa: E402
import trial_layers as tl                                            # noqa: E402
import sigrok_hook as sg                                             # noqa: E402

FR = [[0x8001, 0x7FFE, 0x0000, 0xFFFF, 0x1B1B, 0xAAAA, 0x5555, 0x0001],
      [0x1234, 0xFEDC, 0x1B00, 0x001B, 0x8000, 0x7FFF, 0xC3A5, 0x3C5A]]
ZERO = [0] * 8
PD = "tdm_audio:clock=@%s:frame=@%s:data=@%s:bps=16:channels=8:edge=rising"
ANN = "tdm_audio=" + ":".join("ch%d" % k for k in range(8))          # the decoder has no warning or error class


def sigrok_case(frames, pads, t0, label):
    exp = ["Channel %d: %04x" % (k + 1, v) for f in frames for k, v in enumerate(f)]
    sg.case("TDM audio", PD % pads, ANN, exp, t0, parse="text", label=label)


@cocotb.test()
async def test_tdm_transmitter_to_receiver(dut):
    # engine 0 sends two frames, then a silent one (no host data); its pads feed the receiver on engine 1
    s = Sink()

    def wire(t, c):
        b, f, d = c.uo >> 6 & 1, c.uo >> 7 & 1, c.uo >> 3 & 1
        s.step(t, b, f, d)
        return 0x80 | b << 4 | f << 5 | d << 6, 0xFF
    b = await start(dut, 1015, img(("tdm", {})), wire, idle=0x90)
    b.send(0, tl.tdm_bytes(FR))
    want = FR + [ZERO]
    await b.run(40000, lambda: len(s.rises) >= 1 + 128 * 3, "three frames on the pads")
    await b.run(8)
    assert s.frames() == want and not s.viol, s.frames()
    assert set(s.halves()) == {24, 25}, sorted(set(s.halves()))
    sigrok_case(want, ("uo6", "uo7", "uo3"), b.t_sg, "transmitter, 1.024 MHz, 2 frames and a silent one")
    await b.run(3000)
    assert tl.tdm_frames(await expect(b, 1, 3 * 17)) == (want, 0)
    clean(b)


@cocotb.test()
async def test_tdm_receiver(dut):
    # a bus master with its own clock (2.048 MHz, 16 kHz frames): three frames, the second one 8 bits short
    b = await start(dut, 1016, img(("tdm", {})), idle=0x90)
    m = Master([FR[0], FR[1], FR[0][::-1]], 12.207, b.now + 100.3, drop={1: 8})

    def wire(t, c):
        k, f, d = m.level(t - 1e-6)
        return 0x80 | k << 4 | f << 5 | d << 6, 0xFF
    b.wire = wire
    await b.run(int(m.end - b.now) + 3000)
    got = await expect(b, 1, 17 + 16 + 17)
    assert tl.tdm_frames(got) == ([FR[0], FR[0][::-1]], 1), got
    exp = ["Channel %d: %04x" % (k + 1, v) for f in (FR[0], FR[1][:7], FR[0][::-1]) for k, v in enumerate(f)]
    sg.case("TDM audio", PD % ("ui4", "ui5", "ui6"), ANN, exp, b.t_sg, parse="text",
            label="receiver input, 2.048 MHz, second frame cut short")
    clean(b)


@cocotb.test()
async def test_tdm_late_byte(dut):
    # the host stops inside a frame: BCLK waits, the frame stays whole
    s = Sink()

    def wire(t, c):
        s.step(t, c.uo >> 6 & 1, c.uo >> 7 & 1, c.uo >> 3 & 1)
        return 0x90, 0xFF
    b = await start(dut, 1115, img(("tdm", {})), wire, idle=0x90)
    data = tl.tdm_bytes(FR[:1])
    b.send(0, data[:5])
    await b.run(6000)
    b.send(0, data[5:])
    await b.run(20000, lambda: len(s.rises) >= 1 + 128, "a frame on the pads")
    await b.run(8)
    assert s.frames() == FR[:1] and max(s.halves()) > 3000 and not s.viol
    clean(b)
