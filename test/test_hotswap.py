# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Hot-swap demo on the RTL (docs/08_demo_hotswap.md): host/jspe.py loads, starts, stops and replaces programs over the host link
# while other engines run; pads == simulator in every clock (Bench). Then the same programs alone on a freshly reset chip:
# the pads of each must be the same in every clock from its start. The sequence and the partners: sw/tests/hotswap.py.
import tempfile

import cocotb
from cocotb.clock import Clock
from cocotb.task import bridge, resume

import edge_delay
from test_uart import Bench, GL                                      # noqa: E402 (sets sys.path)
import hotswap as H                                                  # noqa: E402

SKIP = GL or bool(edge_delay.SEED)          # input edges moved at random differ between two runs


class SwapBench(Bench):
    rig = None

    async def fresh(self):
        # reset, link at 4 clk per bit, the same random words below 256 in every run: the SPI target loads the word behind
        # its table when the last register was read, and its first bit reaches the pad. Any other unwritten word would be X
        self.rig = None
        await self.reset()
        self.hl = H.LoggedLink(16)
        await self.sync()
        await self.set_link(2)
        await self.wrmem(0, H.FILL[:256])
        self.rig = H.Rig(self.chip, self.hl)
        return self.rig

    def pads(self, t):
        return self.rig.inputs(t) if self.rig else super().pads(t)

    async def play(self, script, *a, **kw):
        rig = await self.fresh()
        return await bridge(lambda: script(rig, resume(self.run), *a, **kw))()


async def compare(dut, names, plant=None):
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    b, files = SwapBench(dut, 213), H.write_images(tempfile.mkdtemp())
    seen = await b.play(H.hot, files, plant=plant)
    for ln in H.table(seen):
        cocotb.log.info(ln)
    out = {}
    for n in names:
        one = await b.play(H.alone, files, n, seen)
        out[n] = H.differ(n, seen, one)
        cocotb.log.info("HOTSWAP %s: %d clocks, %s", n, one.length[n],
                        "pads as alone" if out[n] is None else "first other pads at clock %d" % out[n])
        assert one.on[n].tally()[1] == 0 and one.on[n].tally()[0] > 5, one.on[n].tally()
        if plant is None:
            H.same_bytes(n, seen, one)
    return seen, out


@cocotb.test(skip=SKIP)
async def test_uart_and_spi_as_alone(dut):
    seen, d = await compare(dut, ("uart", "spi"))
    H.good(seen)
    assert d == {"uart": None, "spi": None}, d


@cocotb.test(skip=SKIP)
async def test_i2c_and_joybus_as_alone(dut):
    seen, d = await compare(dut, ("i2c", "joybus"))
    H.good(seen)
    assert d == {"i2c": None, "joybus": None}, d


@cocotb.test(skip=SKIP)
async def test_planted_write_is_found(dut):
    # one word of the running I2C program overwritten: its pads change after that moment, those of its neighbour do not
    seen, d = await compare(dut, ("i2c", "joybus"), plant=H.FAULTS["memory"])
    assert d["i2c"] is not None and d["i2c"] > seen.planted - seen.t0["i2c"] and d["joybus"] is None, d
    assert seen.on["i2c"].tally()[1] > 0
