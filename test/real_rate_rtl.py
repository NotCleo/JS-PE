# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# em4100 and qi on the RTL at their real bit rates (the default builds: 25600 and 25000 clk per bit at 50 MHz), pads == ISS
# every clock. The other RTL tests of both scale the bit time to 400 clk. Millions of clocks, so not in the default list:
# make real-rate. In CI: full.yaml.
import cocotb

from test_extras import img, start, clean                            # noqa: E402 (sets sys.path)
import trial_layers as tl                                            # noqa: E402
from trial_em4100_model import decode, parse                         # noqa: E402
from trial_qi_model import decode as qi_decode                       # noqa: E402


def loop(ed):
    # the sender pad uo_out[6] drives the receiver input ui_in[5]; ed = its edges
    lv = [0]

    def wire(t, c):
        v = c.uo >> 6 & 1
        if v != lv[0]:
            lv[0] = v
            ed.append((t, v))
        return 0xC0 | v << 5, 0xFF
    return wire


@cocotb.test()
async def test_em4100_real_rate(dut):
    # RF/64 at 125 kHz, 512 us per bit: two whole frames; the reader starts to count behind the first 0 and gives the ID once
    BIT, ident, ed = 25600, 0x8A1B2C3D4E, []
    b = await start(dut, 1305, img(("em4100", {})), loop(ed), idle=0xC0)
    b.send(0, tl.em_frame(ident))
    await b.run(2 * BIT + 5000, lambda: len(ed) > 0, "first edge")
    await b.run(129 * BIT)
    assert parse([v for _, v in decode(ed, BIT)])[:2] == [ident] * 2
    assert {y[0] - x[0] for x, y in zip(ed, ed[1:])} == {BIT // 2, BIT}
    assert tl.em_ids(b.stream(1)) == ([ident], 0), b.stream(1)
    clean(b)
    cocotb.log.info("em4100 at 512 us per bit: %d clk in lockstep", b.now)


@cocotb.test()
async def test_qi_real_rate(dut):
    # 2 kbit/s: one Signal Strength packet
    BIT, ed = 25000, []
    ss = tl.qi_signal_strength(0xB4)
    b = await start(dut, 1304, img(("qi", {})), loop(ed), idle=0xC0)
    b.send(0, ss)
    await b.run(52 * BIT)
    assert tl.qi_packets(b.stream(1)) == ([ss[1:-1]], 0), b.stream(1)
    assert qi_decode([t for t, _ in ed], BIT, tol=0.001) == [ss[1:-1]]
    clean(b)
    cocotb.log.info("qi at 2 kbit/s: %d clk in lockstep", b.now)
