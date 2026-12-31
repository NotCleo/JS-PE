# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Cycle counts of five scenarios on the RTL and on the ISS, same stimulus, and of the reset (docs/06_timing.md): the image
# goes over the host link. Writes docs/scenarios/rtl_cycles.csv. `make cycles-rtl`.
import csv, os, sys

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge

from test_uart import ESC, ID, Bench, HostLink                      # noqa: E402 (sets sys.path)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("scripts", "host", "sw/tests")]
import cyc_measures, scn_load                                        # noqa: E402
from scn_wave import Rec                                             # noqa: E402
import i2c_layers as il                                              # noqa: E402

OUT = []
ROWS = {r["id"]: r for r in scn_load.rows()}


class Wire(Bench):
    # partner = wires only: wire(uo, driven uio levels with pull-ups) -> (ui, uio); every clock of the RTL pads is kept
    wire = staticmethod(lambda uo, uio: (0, uio))

    def pads(self, t):
        d, c = self.dut, self.chip
        uo, out, oe = int(d.uo_out.value), int(d.uio_out.value), int(d.uio_oe.value)
        if not self.rec or self.rec[-1][1:] != self.last + (uo, out, oe):
            self.rec.append((t - 1,) + self.last + (uo, out, oe))
        if not self.iss or self.iss[-1][1:] != self.last + (c.uo, c.uio_out, c.uio_oe):
            self.iss.append((t - 1,) + self.last + (c.uo, c.uio_out, c.uio_oe))
        ui, uio = self.wire(uo, (~oe | out) & 0xFF)
        ui |= self.hl.level(c) << 3
        self.last = (ui, uio)
        return ui, uio


async def spot(dut, sid, feed, n, wire=None):
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    b = Wire(dut, 1)
    b.rec, b.iss, b.last = [], [], (8, 0xFF)
    if wire:
        b.wire = wire
    await b.reset()
    await b.sync()
    await b.set_link(2)
    await b.load(scn_load.image(ROWS[sid]))
    await b.run(300)
    t0 = b.now
    for e, data in feed:
        b.send(e, data)
    await b.run(n)
    got = []
    for pads in (b.rec, b.iss):
        R = Rec(dict(pads=pads, host=[], t_run=t0, end=b.now))
        R.sid = sid
        got.append([(l, v) for l, v in cyc_measures.find(sid)(R, {}, 50e6) if v])
    assert got[0] == got[1], (sid, got)
    assert len(got[0]) >= 2, "nothing compared"
    for (l, x), (_, y) in zip(*got):
        OUT.append((sid, l) + x + y[:2])


@cocotb.test()
async def cyc_uart_tx(dut):
    await spot(dut, "uart-tx-8n1-1m", [(0, [0x55, 0xA3, 0x00, 0xFF])], 2600)


@cocotb.test()
async def cyc_spi_ctrl(dut):
    await spot(dut, "spi-ctrl-mode0", [(0, [2, 0xA5, 0x3C, 2, 0x0F, 0x81])], 1200, lambda uo, uio: (0, uio & 0xFB | (uio & 2) << 1))


@cocotb.test()
async def cyc_ws2812(dut):
    await spot(dut, "ws2812", [(0, [0x12, 0x00, 0xFF, 0xA5, 0x5A, 0x81])], 3600)


@cocotb.test()
async def cyc_manchester(dut):
    await spot(dut, "manch-802.3", [(0, [0x55, 0x55, 0xD5, 0xC3, 0x3C])], 3600, lambda uo, uio: ((uo >> 3 & 1) << 4, uio))


@cocotb.test()
async def cyc_i2c_pair(dut):
    def wire(uo, uio):
        a, d = uio >> 6 & uio >> 2 & 1, uio >> 5 & uio >> 1 & 1
        return 0, uio & 0x99 | a << 6 | a << 2 | d << 5 | d << 1
    steps = il.write(0x42, [0x11, 0x22]) + il.read(0x42, 2)
    await spot(dut, "multi-i2c-pair", [(1, [0xC3, 0x3C]), (0, [x for s in steps for x in s])], 14000, wire)


@cocotb.test()
async def cyc_reset(dut):
    # rst_n release (between two rising edges) to the idle link, and to the first start bit the chip accepts
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    first = None
    for wait in range(8):
        dut.ena.value, dut.ui_in.value, dut.uio_in.value, dut.rst_n.value = 1, 8, 0xFF, 0
        await ClockCycles(dut.clk, 10)
        await FallingEdge(dut.clk)
        dut.rst_n.value = 1
        idle, hl = None, HostLink(16)
        for k in range(1200):
            uo = int(dut.uo_out.value)
            if uo == 0x10 and idle is None:
                idle = k
            if k == wait:
                hl.send(bytes([ESC, 0x74]))
            dut.ui_in.value = hl.level(None) << 3
            await FallingEdge(dut.clk)
            hl.sample(type("C", (), {"uo": int(dut.uo_out.value)}))
        ok = hl.got == [ESC, 0xC4, ID & 255, ID >> 8]
        assert idle is not None
        if ok and first is None:
            first = wait
    assert first is not None
    OUT.append(("chip-reset", "rst_n release to idle link (H_TX high, H_RDY low)", idle, idle, 8, "", ""))
    OUT.append(("chip-reset", "rst_n release to the first start bit the chip accepts", first, first, 1, "", ""))
    with open(os.path.join(ROOT, "docs", "scenarios", "rtl_cycles.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "measure", "rtl_least", "rtl_most", "samples", "iss_least", "iss_most"])
        w.writerows(OUT)
