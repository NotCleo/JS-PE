# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Activity windows for the power analysis (docs/spec/signoff_extras_design.md, D453): idle, UART + SPI busy, Ethernet
# RX; pads == ISS every clock. With -DJSPE_POWER tb.v dumps the netlist's nets while vcd_on is 1. `make power-vcd`.

import cocotb
from cocotb.utils import get_sim_time

from test_uart import ESC, bench, check_tx, img_of                  # noqa: E402 (sets sys.path)
from test_spi import SpiBench, TgtPartner, cmode, ccfg               # noqa: E402
from test_ws2812 import nbench                                       # noqa: E402
from test_eth_rx import rxbench, until_time, compare, K              # noqa: E402
from models import SpiTargetOnline, UartSender, spi_ctrl_check       # noqa: E402

UTX, URX, SPI = 0, 1, 2
NOM = 50
WIN = 10000                                                          # clk


def mark(dut, on, what):
    if hasattr(dut, "vcd_on"):
        dut.vcd_on.value = on
    cocotb.log.info("power window %s %s at %.1f ns", what, "start" if on else "end", get_sim_time(unit="ns"))


class PBench(SpiBench):
    # UART partner on ui_in[7], SPI target model on uio; the host feeds both input streams over the one link
    def __init__(self, dut, seed):
        super().__init__(dut, seed)
        self.pend, self.sel = {}, None

    def feed(self):
        hl, c = self.hl, self.chip
        if c is None or not hl.idle() or not any(self.pend.values()):
            return
        e = self.sel
        if e is not None and self.pend.get(e) and not c.link.h_rdy:
            b = self.pend[e].pop(0)
            hl.send(bytes([ESC, ESC]) if b == ESC else bytes([b]), is_data=True)
            return
        nxt = [k for k in sorted(self.pend) if self.pend[k] and k != e]
        if nxt:
            self.sel = nxt[0]
            hl.send(bytes([ESC, self.sel, ESC, self.sel]))

    def pads(self, t):
        self.feed()
        ui, uio = super().pads(t)
        return (ui & 0x7F) | self.line.level(t + 1 - 1e-6) << 7, uio


@cocotb.test()
async def power_idle(dut):
    b = await bench(dut, 901)
    await b.run(200)
    mark(dut, 1, "idle")
    await b.run(WIN)
    mark(dut, 0, "idle")
    await b.run(2)


@cocotb.test()
async def power_uart_spi(dut):
    b = await nbench(dut, 902, cls=PBench)
    cfg = ccfg()
    await b.load(img_of(["uart_tx", "uart_rx", "spi_ctrl"], **{"spi_ctrl.s:ENG": SPI}))
    await b.run(200)
    b.mark_tx()
    b.clear()
    n_u, n_s, xlen = 2 * WIN // (10 * NOM), 2 * WIN // 90, 64
    utx = [b.r.getrandbits(8) for _ in range(n_u)]
    urx = [b.r.getrandbits(8) for _ in range(n_u)]
    xf = [[b.r.getrandbits(8) for _ in range(xlen)] for _ in range(n_s // xlen + 1)]
    back = [b.r.getrandbits(8) for x in xf for _ in x]
    tgt = SpiTargetOnline(cmode(cfg), back)
    tgt.skip(b.chip.pad_trace)
    b.partner = TgtPartner(tgt)
    t0 = b.now
    b.pend = {UTX: list(utx), SPI: [v for x in xf for v in [len(x)] + x]}
    b.line.add(UartSender(NOM, urx, t0=b.now + 30))
    await b.run(2000)                                                # all three streams moving
    mark(dut, 1, "uart_spi")
    k0 = len(b.rx_data(SPI)), len(b.rx_data(URX))
    await b.run(WIN)
    k1 = len(b.rx_data(SPI)), len(b.rx_data(URX))
    mark(dut, 0, "uart_spi")
    cocotb.log.info("uart_spi window: %d SPI words, %d UART characters each way", k1[0] - k0[0], k1[1] - k0[1])
    assert k1[0] - k0[0] > WIN // 200 and k1[1] - k0[1] >= WIN // (10 * NOM) - 2, (k0, k1)
    await b.run(10 ** 6, lambda: len(b.rx_data(SPI)) >= len(back) and len(b.rx_data(URX)) >= n_u
                and b.tx_done(n_u, NOM) and b.chip.uio_out & 1, "traffic")
    await b.run(5)
    tr = spi_ctrl_check(b.lv(3, t0), b.lv(0, t0), b.lv(1, t0), cmode(cfg), 8, cfg["BIT"], cfg["SMP"], t0, False)
    assert [w["mosi"] for w in tr] == xf
    assert b.rx_data(SPI) == back and b.rx_data(URX) == urx and b.notes() == []
    check_tx(b.tx_ch, NOM, utx, b2b=False)


@cocotb.test()
async def power_eth_rx(dut):
    b = await rxbench(dut, 903)
    rxb, sw, ns = 294, 64, 2
    await b.arm(rxb, sw, ns, rxg=6)
    line = K.Line(max_len=2 * (sw - 1), seed=1)
    line.frame(K.sized_frame(126, 3))
    line.frame(K.sized_frame(126, 4))
    t_end = b.play(line)
    mark(dut, 1, "eth_rx")
    await until_time(b, t_end)
    mark(dut, 0, "eth_rx")
    got = await b.frames(rxb, sw, ns)
    assert compare(got, line.expected) == [], compare(got, line.expected)
    assert b.notes() == []
