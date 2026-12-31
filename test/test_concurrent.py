# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# CAN + UART at the same time from one 512-word image (D131): can.s E_TX E0 / E_RX E1 on uio[4], uart_tx.s E2 on
# uo_out[0], uart_rx.s E3 on ui_in[7]; CanNode on the bus, UART sender on RXD; pads == ISS every clock (Bench).
# The host feeds two input streams over one link, switching streams when H_RDY says the selected one is full.

import cocotb

from test_uart import ESC, GL, img_of, check_tx                      # noqa: E402 (sets sys.path)
from test_ws2812 import nbench                                       # noqa: E402
from test_can import CBench, rx_expect, rx_stream, until_events, BIT  # noqa: E402
from test_i2c import ADDR, Ctl, FM400, I2cBus, P, R, R_FM, S, W        # noqa: E402
from test_spi import Bus, TAB                                        # noqa: E402
from jspe_iss import Chip                                            # noqa: E402
from models import SpiController, UartSender, can_host_tx            # noqa: E402

ETX, ERX, UTX, URX = 0, 1, 2, 3
NOM = 50
F_CHIP = (0x123, [0x00, 0xFF, 0xA5, 0x5A, 0x01, 0x80, 0x7E, 0x3C])
F_NODE = (0x0F8, [0xFF] * 8)


class CUBench(CBench):
    def __init__(self, dut, seed):
        super().__init__(dut, seed)
        self.pend, self.sel = {}, None

    def feed(self):
        hl, c = self.hl, self.chip
        if c is None or not hl.idle() or not any(self.pend.values()):
            return
        e = self.sel
        if e is not None and self.pend.get(e) and not c.link.h_rdy:      # h_rdy set = selected stream full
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
async def test_cu1_can_uart_together(dut):
    b = await nbench(dut, 211, cls=CUBench)
    n = 56                                       # UART TX must outlast both CAN frames (~45 bytes); same at GL
    await b.load(img_of(["can", "uart_tx", "uart_rx"], **{"uart_tx.s:ENG": 2, "uart_rx.s:ENG": 3}))
    await b.run(12 * BIT)                        # CAN bus integration
    b.mark_tx()
    b.clear()
    b.bus_log = []
    utx = [b.r.choice((ESC, b.r.getrandbits(8))) for _ in range(n)]
    urx = [b.r.choice((ESC, b.r.getrandbits(8))) for _ in range(n)]
    b.pend = {ETX: list(can_host_tx(*F_CHIP)), UTX: list(utx)}
    b.line.add(UartSender(NOM * 1.02, urx, t0=b.now + 30))
    await until_events(b, ETX, 1, 300 * BIT, "CU1 CAN SENT")
    t_sent = b.now
    await b.run(12 * BIT)
    b.node.send(b.now + 37, *F_NODE)
    await until_events(b, ERX, 2, 300 * BIT, "CU1 CAN RX")
    t_rx = b.now
    await b.run(10 ** 6, lambda: len(b.rx_data(URX)) >= n and b.tx_done(n, NOM), "CU1 UART traffic")
    await b.run(4 * BIT)
    assert b.node.frames == [(F_CHIP[0], F_CHIP[1], 0), (F_NODE[0], F_NODE[1], 0)] and not b.node.errors
    assert b.node.acked is True
    assert b.stream(ETX) == [("ev", 1)]
    assert rx_stream(b) == rx_expect(*F_CHIP) + rx_expect(*F_NODE), rx_stream(b)
    m = check_tx(b.tx_ch, NOM, utx)
    assert b.stream(URX) == urx
    assert b.notes() == [] and all(e.ovr == 0 for e in b.chip.eng)
    last_tx = b.tx_ch[-1][0]
    assert t_rx < last_tx, (t_rx, last_tx)       # both CAN frames finished while UART TX was still sending
    cocotb.log.info("CU1: CAN chip frame SENT at %d, node frame received at %d, last UART TX byte at %d; "
                    "UART %d bytes each way, TX %s", t_sent, t_rx, last_tx, n, m)


# C1 (VERIF_PLAN 8): I2C target E0, UART TX E1, UART RX E2 and SPI target E3 from one image, every partner active for
# 200 000 clk (GATES=yes: 20 000). Each partner checks its own traffic. Then every engine runs alone in the ISS with the
# pad inputs and host bytes recorded here: its pads must be the same in every clock, and its bytes to the host the same.
FOUR = ("i2c_tgt", "uart_tx", "uart_rx", "spi_tgt")
PADS = {"i2c_tgt": (0, 0x60), "uart_tx": (1, 0), "uart_rx": (0, 0), "spi_tgt": (0, 0x04)}     # uo and uio masks


class FourBench(CUBench):
    bus = spi = rec = None

    def pads(self, t):
        self.feed()
        c = self.chip
        uio = (~c.uio_oe | c.uio_out) & 0xFF
        if self.bus is not None:
            uio = self.bus.step(t, c, uio)
        if self.spi is not None:
            m, v = self.spi.drive(t + 1 - 1e-6, c)
            assert not m & c.uio_oe, "uio contention"
            uio = uio & ~m & 0xFF | v & m
        ui = 0x80 & self.line.level(t + 1 - 1e-6) << 7 | self.hl.level(c) << 3
        return ui, uio

    def saw(self, ui, uio):
        if self.rec is not None:
            c = self.chip
            self.rec.append((ui, uio, c.uo, c.uio_out, c.uio_oe))


def alone(name, e, defs, rec, t0, slot0, writes):
    # the program of engine e as the only one of a chip, same slot phase, same inputs -> (first clock with other pads, bytes to host)
    c = Chip()
    c.boot(img_of([name], **{"ENG": e, **defs}))
    while c.slot != slot0 or c.cycle < 400:
        c.step(rec[0][0], rec[0][1])
    uo, uio = PADS[name]
    q = list(writes)
    for k, (ui, uin, o, uout, uoe) in enumerate(rec):
        if (c.uo & uo, c.uio_oe & uio, c.uio_out & c.uio_oe & uio) != (o & uo, uoe & uio, uout & uoe & uio):
            return k, None
        while q and q[0][0] == t0 + k:
            c.host_in[e].append(q.pop(0)[1])
        c.step(ui, uin)
    assert not q and not c.eng[e].ovr
    return None, [v if v < 256 else ("ev", v & 63) for _, v in c.host_out[e]]


@cocotb.test()
async def test_c1_four_engines(dut):
    N = 20_000 if GL else 200_000
    b = await nbench(dut, 212, cls=FourBench)
    await b.load(img_of(FOUR, **{"uart_tx.s:ENG": 1, "uart_rx.s:ENG": 2, "spi_tgt.s:ENG": 3}))
    await b.run(200)
    b.mark_tx()
    b.clear()
    r, t0, slot0 = b.r, b.now, b.chip.slot
    # partners: UART both ways at 1 Mbaud, SPI at 2 MHz, I2C at 400 kHz
    utx = [r.getrandbits(8) for _ in range(N // 500 + 4)]
    urx = [r.getrandbits(8) for _ in range(N // 510 + 2)]
    b.line.add(UartSender(NOM * 1.02, urx, t0=t0 + 60))
    b.spi, spi, t = Bus(0), [], t0 + 45
    while t < t0 + N:
        a = r.randrange(8)
        x = b.spi.add(SpiController(25, 0, [a] + [0] * r.randint(1, 8 - a), phase=r.random(), t0=t))
        spi.append((x, [0] + TAB[a:a + len(x.tx) - 1]))
        t = x.cs_hi + r.randint(25, 200)
    script, seen, reads, clk = [], [], [], 0
    while clk < N:
        d, rd = [r.getrandbits(8) for _ in range(r.randint(1, 6))], r.getrandbits(1)
        script += [S, W(ADDR << 1 | rd)] + ([R(0)] * (len(d) - 1) + [R(1)] if rd else [W(x) for x in d]) + [P]
        seen += [ADDR << 1 | rd] + ([] if rd else d)
        reads += d if rd else []
        clk += 125 * (9 * (len(d) + 1) + 2)
    b.bus, m = I2cBus(R_FM), Ctl(script, **FM400)
    b.bus.models = [m]
    b.pend = {0: list(reads), 1: list(utx)}
    b.chip.fifo_log, b.rec = [], []
    await b.run(3 * N, lambda: b.now >= t0 + N and b.now % 8 == 0 and m.done() and b.now > b.spi.end + 40
                and b.tx_done(len(utx), NOM) and len(b.rx_data(2)) >= len(urx), "all four partners")
    rec, b.rec = b.rec, None
    await b.run(100)
    # each partner's own check
    check_tx(b.tx_ch, NOM, utx)
    assert b.stream(2) == urx and b.stream(1) == [] and b.stream(3) == []
    assert b.stream(0) == seen and m.read == reads and not any(m.acks), (m.read, reads)
    miso = [(0, 1)]
    for t, uo, o, oe in b.chip.pad_trace:
        v = (o | ~oe) >> 2 & 1
        if v != miso[-1][1]:
            miso.append((t, v))
    assert all(x.sample(miso) == w for x, w in spi)
    assert b.notes() == [] and not any(e.ovr for e in b.chip.eng)
    # each engine alone
    sent = {0: reads, 1: utx, 2: [], 3: []}
    for e, name in enumerate(FOUR):
        w = [c for c, k, kind in b.chip.fifo_log if k == e and kind == "hwr"]
        assert len(w) == len(sent[e]), (name, len(w), len(sent[e]))
        d, out = alone(name, e, {}, rec, t0, slot0, list(zip(w, sent[e])))
        assert d is None, "%s: other pads than alone, first at clock %d" % (name, d)
        assert out == b.stream(e), (name, out, b.stream(e))
    cocotb.log.info("C1: %d clk, UART %d out %d in, SPI %d transfers, I2C %d bytes in %d out; every engine as alone",
                    len(rec), len(utx), len(urx), len(spi), len(seen), len(reads))
