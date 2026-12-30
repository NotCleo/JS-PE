# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# CAN completion (D268, no RTL change): can2b.s builds, pads == ISS every clock (test_uart Bench), host streams over
# the link, partners models.Can2Node on the wired-AND bus on uio[4]. F1 node, F2 node SJW + TRIPLE, F3 node SJW,
# F4 listen-only FD + SJW (checked by host/canfd.py), F5 node in the default slot map next to UART TX + RX (500
# kbit/s), F6 listen-only in the default slot map next to UART TX + RX, F7 node and F8 listen-only at 1 Mbit/s,
# F9 node TRIPLE, F10 node with an 18-clk loop delay, a second receiver whose ACK is early, a late host byte.
# F11 node with transceiver pins (XCVR=1). 512-word builds only.

import os
import sys

import cocotb

import sigrok_hook as sg
from test_uart import ESC, GL, GL_SKIP, MEM_WORDS, PROG, check_tx             # noqa: E402 (sets sys.path)
from edge_delay import SLACK                                          # noqa: E402
from test_ws2812 import nbench                                       # noqa: E402
from test_concurrent import CUBench                                  # noqa: E402
from jspe_asm import assemble                                        # noqa: E402
from models import Can2Node, can_bits, can_stuff, can_host_tx2, canfd_frame, UartSender  # noqa: E402

sys.path.insert(0, os.path.join(PROG, "..", "..", "..", "host"))
import canfd                                                         # noqa: E402

sys.path.append(os.path.join(PROG, "..", "..", "..", "sw", "tests"))   # append: names clash with test/
from f11_models import CanXcvrBus                                    # noqa: E402

ETX, ERX, UTX, URX = 0, 1, 2, 3
NOSRAM = MEM_WORDS < 512
# GL (D274): F7 only; the other option builds are program coverage on the same RTL, run at RTL


class FBench(CUBench):
    def __init__(self, dut, seed):
        super().__init__(dut, seed)
        self.nodes, self.flip, self.bus_log, self.drove = [], None, [], False
        self.extra, self.delay, self.wire = None, 0, {}              # extra(t): another driver; delay: loop delay

    def pads(self, t):
        self.feed()
        c = self.chip
        own = bool(c.uio_oe >> 4 & 1) and not (c.uio_out >> 4 & 1)
        self.drove |= bool(c.uio_oe >> 4 & 1)
        bus = 0 if own or any(n.drive(t) == 0 for n in self.nodes) or (self.extra and self.extra(t) == 0) else 1
        for n in self.nodes:
            n.observe(t, bus)
        self.bus_log.append((t, bus, own))
        if self.delay:
            self.wire[t] = bus
            bus = self.wire.pop(t - self.delay, 1)
        v = bus ^ 1 if self.flip and self.flip(t) else bus
        uio = ((~c.uio_oe | c.uio_out) & 0xEF) | v << 4
        return self.line.level(t + 1 - 1e-6) << 7 | self.hl.level(c) << 3, uio


def img_of(defs, uart=False):
    files = ["can2b"] + (["uart_tx", "uart_rx"] if uart else [])
    d = {"can2b.s:%s" % k: str(v) for k, v in defs.items()}
    if uart:                                                         # UART above the CAN code
        d.update({"uart_tx.s:ENG": "2", "uart_rx.s:ENG": "3", "uart_tx.s:ORG": "384", "uart_rx.s:ORG": "400"})
    return assemble([PROG + "/%s.s" % f for f in files], d)


async def can_load(b, defs, bit=100, uart=False, nodes=None):
    b.line.ed, b.line.end = [], 0.0
    await b.load(img_of(dict(defs, BIT=bit), uart))
    await b.run(100)
    b.nodes = nodes if nodes is not None else [Can2Node(bit, sjw=bit // 8)]
    await b.run(13 * bit)                                            # bus integration
    if uart:
        b.mark_tx()
    b.clear()
    b.bus_log = []


def rx_stream(b):
    out, first = [], True
    for x in b.stream(ERX):
        out.append(x & 7 if first and not isinstance(x, tuple) else x)
        first = isinstance(x, tuple)
    return out


def rx_expect(ident, data, rtr=0, ext=False, ev=1):
    n = len(data)
    if ext:
        base, low = ident >> 18, ident & 0x3FFFF
        h = [base >> 8 & 7, base & 0xFF, (base & 1) << 7 | 0x60 | low >> 13, low >> 5 & 0xFF,
             (low & 31) << 3 | rtr << 2, (low & 1) << 7 | rtr << 6 | n]
    else:
        h = [ident >> 8 & 7, ident & 0xFF, (ident & 1) << 7 | rtr << 6 | n]
    return h + ([] if rtr else list(data)) + ([] if ev is None else [("ev", ev)])


def events(b, e):
    return [x[1] for x in b.stream(e) if isinstance(x, tuple)]


async def until(b, e, n, clk, what):
    await b.run(clk, lambda: len(events(b, e)) >= n, what)


def flags(b, t_from, bit=100):
    out, start = [], None
    for t, _, d in b.bus_log:
        if t < t_from:
            continue
        if d and start is None:
            start = t
        elif not d and start is not None:
            if t - start > 5 * bit - 25:
                out.append((start, t - start))
            start = None
    return out


async def node_sends(b, ident, data, ext=False, bit=100, force=None, **kw):
    # node frame; force: bit positions after the stuffed body held dominant; -> time of the first forced bit
    a = b.nodes[0]
    a.send(b.now + 23, ident, data, ext=ext, **kw)
    t0, n = a.tx["t0"], a.tx["n"]
    t = None
    if force is not None:
        t = t0 + (n + force) * bit
        a.force = [(t + 3, t + bit - 3)]
    await b.run((len(a.tx["bits"]) + 16) * bit)
    a.force = []
    return t


async def two_way(b, bit=100):
    # 29-bit and 11-bit frames both ways -> expected receive stream
    c = b.nodes[0]
    await b.run(3 * bit)
    t_sg = sg.now()
    b.send(ETX, can_host_tx2(0x1ABCDE5, [0x00, 0xFF, 0xA5], ext=True))
    await until(b, ETX, 1, 220 * bit, "chip 29-bit frame")
    await b.run(14 * bit)
    await node_sends(b, 0x0F8, [0xFF] * 4, bit=bit)
    await node_sends(b, 0x07C1F07C, [0x07, 0xC1], ext=True, bit=bit)
    assert events(b, ETX) == [1] and c.frames == [(0x1ABCDE5, [0x00, 0xFF, 0xA5], 0, 1)] and c.acked, \
        (events(b, ETX), c.frames, c.errors)
    sg.can([(0x1ABCDE5, True, [0x00, 0xFF, 0xA5]), (0x0F8, False, [0xFF] * 4), (0x07C1F07C, True, [0x07, 0xC1])],
           t_sg, bit, pad="ui6" if isinstance(b, XBench) else "uio4")
    return rx_expect(0x1ABCDE5, [0x00, 0xFF, 0xA5], ext=True) + rx_expect(0x0F8, [0xFF] * 4) + \
        rx_expect(0x07C1F07C, [0x07, 0xC1], ext=True)


@cocotb.test(skip=NOSRAM or GL_SKIP)
async def test_f1_node(dut):
    b = await nbench(dut, 801, cls=FBench)
    await can_load(b, {})
    exp = await two_way(b)
    a = b.nodes[0]
    # arbitration: chip 29-bit against node 11-bit with the same base (SRR), then the retry
    a.send_on_sof(3, 0x123, [0x22])
    b.send(ETX, can_host_tx2(0x123 << 18 | 5, [0x33], ext=True))
    await until(b, ETX, 2, 220 * 100, "lost")
    await b.run(90 * 100)
    b.send(ETX, can_host_tx2(0x123 << 18 | 5, [0x33], ext=True))
    await until(b, ETX, 3, 220 * 100, "retry")
    await b.run(14 * 100)
    assert events(b, ETX) == [1, 2, 1] and a.frames[-1] == (0x123 << 18 | 5, [0x33], 0, 1)
    exp += rx_expect(0x123, [0x22]) + rx_expect(0x123 << 18 | 5, [0x33], ext=True)
    assert rx_stream(b) == exp and a.errors == [], (rx_stream(b), a.errors)
    # EOF bit 3 dominant: form error and one flag; intermission bit 1 dominant: frame good, overload frame
    a.flags = False
    t = await node_sends(b, 0x2A5, [1], force=5)
    f = flags(b, t)
    assert len(f) == 1 and 100 <= f[0][0] - t <= 130, (f, t)
    exp += rx_expect(0x2A5, [1], ev=4)
    a = b.nodes[0] = Can2Node(100)
    await b.run(14 * 100)
    a.flags = False
    t = await node_sends(b, 0x2A6, [2], force=10)
    assert len(flags(b, t)) == 1
    exp += rx_expect(0x2A6, [2]) + [("ev", 5)]
    # chip frame with EOF bit 7 dominant: not "sent", error flag; the retry is sent
    a = b.nodes[0] = Can2Node(100, flags=False)
    await b.run(14 * 100)
    data = [0x0F, 0xF0]
    n = len(can_stuff(can_bits(0x2C3, data)))
    b.bus_log = []
    b.send(ETX, can_host_tx2(0x2C3, data))
    await b.run(4000, lambda: any(d for _, _, d in b.bus_log), "chip SOF")
    t = next(t for t, _, d in b.bus_log if d) + (n + 9) * 100
    a.force = [(t + 6, t + 96)]
    await until(b, ETX, 4, 200 * 100, "bit error at EOF 7")
    await b.run(30 * 100)
    assert events(b, ETX)[-1] == 3 and len(flags(b, t)) == 1, (events(b, ETX), flags(b, t))
    exp += rx_expect(0x2C3, data)
    a = b.nodes[0] = Can2Node(100)
    await b.run(14 * 100)
    b.send(ETX, can_host_tx2(0x2C3, data))
    await until(b, ETX, 5, 200 * 100, "sent")
    await b.run(14 * 100)
    exp += rx_expect(0x2C3, data)
    assert events(b, ETX) == [1, 2, 1, 3, 1] and rx_stream(b) == exp and b.notes() == [], \
        (events(b, ETX), rx_stream(b))
    assert all(e.ovr == 0 for e in b.chip.eng)
    cocotb.log.info("F1: 29-bit, arbitration, EOF form error, overload, EOF 7 on an own frame, %d clk", b.now)


async def resync_session(dut, seed, defs, pulses):
    b = await nbench(dut, seed, cls=FBench)
    await can_load(b, defs, nodes=[Can2Node(100.4, sjw=12)])         # sender clock 0.4 % slow
    exp = await two_way(b)
    a = b.nodes[0]
    # pulses at the chip input only, inside a frame: the bit is not lost
    for off, width in pulses:
        a.send(b.now + 23, 0x7F0, [0x55])
        t = a.tx["t0"] + 3 * 100 + off
        b.flip = lambda x, t=t, w=width: t <= x < t + w
        await b.run(100 * 100)
        b.flip = None
        exp += rx_expect(0x7F0, [0x55])
        assert a.acked and rx_stream(b) == exp, (off, width, rx_stream(b))
    # next start of frame in intermission bit 3
    a.send(b.now + 23, 0x111, [0x11])
    t0, n = a.tx["t0"], a.tx["n"]
    await b.run(int((n + 12) * a.bit) - 25)
    a.send(t0 + (n + 12) * a.bit, 0x112, [0x22])
    await b.run(100 * 100)
    exp += rx_expect(0x111, [0x11]) + rx_expect(0x112, [0x22])
    # a sender clock 0.4 % fast, then a chip frame nobody ACKs and its retry
    a = b.nodes[0] = Can2Node(99.6, sjw=12)
    await b.run(14 * 100)
    await node_sends(b, 0x155, [0xAA] * 8)
    exp += rx_expect(0x155, [0xAA] * 8)
    a = b.nodes[0] = Can2Node(99.6, sjw=12, ack=False, flags=False)
    await b.run(14 * 100)
    b.send(ETX, can_host_tx2(0x456, [1, 2]))
    await until(b, ETX, 2, 200 * 100, "ACK error")
    await b.run(30 * 100)
    a = b.nodes[0] = Can2Node(100.4, sjw=12)
    await b.run(14 * 100)
    b.send(ETX, can_host_tx2(0x456, [1, 2]))
    await until(b, ETX, 3, 200 * 100, "sent")
    await b.run(14 * 100)
    assert events(b, ETX) == [1, 4, 1] and a.frames == [(0x456, [1, 2], 0, 0)] and not a.errors, \
        (events(b, ETX), a.frames, a.errors)
    got = rx_stream(b)
    assert got[:len(exp)] == exp and got[-len(rx_expect(0x456, [1, 2])):] == rx_expect(0x456, [1, 2]), got
    assert b.notes() == [] and all(e.ovr == 0 for e in b.chip.eng)
    cocotb.log.info("%s: +-0.4 %% senders, %d pulses, SOF in intermission bit 3, ACK error, %d clk", defs,
                    len(pulses), b.now)


@cocotb.test(skip=NOSRAM or GL_SKIP)
async def test_f2_node_sjw_triple(dut):
    await resync_session(dut, 802, dict(SJW=12, TRIPLE=1), [(20, 8), (58, 4), (63, 4), (68, 4), (40, 8)])


@cocotb.test(skip=NOSRAM or GL_SKIP)
async def test_f3_node_sjw(dut):
    await resync_session(dut, 803, dict(SJW=12), [(20, 8), (36, 8), (50, 8), (62, 8), (82, 8)])


async def fd_send(b, bits):
    b.nodes[0].send_raw(b.now + 23, bits)
    await b.run(23 + len(bits) * 100 + 1800)


def chunks(b):
    out, cur = [], []
    for v in rx_stream(b):
        if isinstance(v, tuple):
            out.append((cur, v[1]))
            cur = []
        else:
            cur.append(v)
    return out


@cocotb.test(skip=NOSRAM or GL_SKIP)
async def test_f4_listen_fd(dut):
    b = await nbench(dut, 804, cls=FBench)
    quiet = Can2Node(100, ack=False, flags=False)
    await can_load(b, dict(LISTEN=1, FD=1, SJW=12), nodes=[quiet])
    want = []
    t_sg = sg.now()
    for ext, ident, n, kw in ((False, 0x123, 0, {}), (False, 0x555, 20, dict(esi=1, ack_bits=2)),
                              (True, 0x1ABCDE5, 64, {}), (True, 0x00000007, 8, dict(ack_bits=0))):
        data = [(7 * i + n) & 0xFF if i % 4 else 0 for i in range(n)]
        await fd_send(b, canfd_frame(ident, data, ext, **kw)[0])
        want.append((ident, ext, data))
    sg.can([(i, e, d) for i, e, d in want], t_sg, label="CAN FD 0..64 bytes, listen only")
    got = chunks(b)
    assert [e for _, e in got] == [6] * 4, got
    for (chunk, _), (ident, ext, data) in zip(got, want):
        f = canfd.decode(chunk)
        assert f["ok"] and (f["ident"], f["ext"], f["data"]) == (ident, ext, data), f
    await fd_send(b, can_stuff(can_bits(0x321, [0x5A])) + [1, 0] + [1] * 8)      # classic, CRC on chip
    bad = list(canfd_frame(0x123, [0] * 8)[0])
    bad[len(bad) - 11] ^= 1                                          # wrong CRC: only the host can tell
    await fd_send(b, bad)
    bad = list(canfd_frame(0x123, [0] * 8)[0])
    bad[len(bad) - 12] ^= 1                                          # the last fixed stuff bit
    await fd_send(b, bad)
    await fd_send(b, canfd_frame(0x123, [1, 2], brs=1)[0])
    await b.run(14 * 100)
    await fd_send(b, canfd_frame(0x7FF, [9] * 12)[0])
    got = chunks(b)[4:]
    assert [e for _, e in got] == [1, 6, 4, 7, 6], got
    assert got[0][0] == rx_expect(0x321, [0x5A], ev=None)
    assert not canfd.decode(got[1][0])["ok"] and canfd.decode(got[4][0])["ok"]
    assert not b.drove and b.chip.uio_oe == 0 and b.notes() == [] and b.chip.eng[ERX].ovr == 0
    cocotb.log.info("F4: FD 0..64 bytes, classic, bad CRC, fixed stuff error, BRS; never drove; %d clk", b.now)


async def with_uart(b, n):
    utx = [b.r.choice((ESC, b.r.getrandbits(8))) for _ in range(n)]
    urx = [b.r.choice((ESC, b.r.getrandbits(8))) for _ in range(n)]
    b.line.add(UartSender(50 * 1.02, urx, t0=b.now + 30))
    return utx, urx


@cocotb.test(skip=NOSRAM or GL_SKIP)
async def test_f5_node_default_map_with_uart(dut):
    b = await nbench(dut, 805, cls=FBench)
    await can_load(b, dict(SLOTS=0), uart=True)
    a = b.nodes[0]
    t_sg = sg.now()
    utx, urx = await with_uart(b, 24)
    b.pend = {ETX: list(can_host_tx2(0x1ABCDE5, [0x00, 0xFF], ext=True)), UTX: list(utx)}
    await until(b, ETX, 1, 200 * 100, "chip frame")
    await b.run(14 * 100)
    await node_sends(b, 0x0F8, [0xFF] * 2)
    await b.run(10 ** 6, lambda: len(b.rx_data(URX)) >= len(urx) and b.tx_done(len(utx), 50), "UART")
    assert events(b, ETX) == [1] and a.frames == [(0x1ABCDE5, [0x00, 0xFF], 0, 1)] and a.acked and not a.errors
    assert rx_stream(b) == rx_expect(0x1ABCDE5, [0x00, 0xFF], ext=True) + rx_expect(0x0F8, [0xFF] * 2)
    check_tx(b.tx_ch, 50, utx)
    assert b.stream(URX) == urx and b.notes() == [] and all(e.ovr == 0 for e in b.chip.eng)
    sg.can([(0x1ABCDE5, True, [0x00, 0xFF]), (0x0F8, False, [0xFF] * 2)], t_sg, label="beside UART")
    sg.uart("uo0", utx, t_sg, 1_000_000, family="CAN + UART", label="UART TX beside CAN")
    sg.uart("ui7", urx, t_sg, 50e6 / 51, family="CAN + UART", label="UART RX beside CAN")
    cocotb.log.info("F5: 500 kbit/s node in the default map, 24 UART bytes each way, %d clk", b.now)


@cocotb.test(skip=NOSRAM or GL_SKIP)
async def test_f6_listen_default_map_with_uart(dut):
    b = await nbench(dut, 806, cls=FBench)
    await can_load(b, dict(LISTEN=1, SLOTS=0), uart=True, nodes=[Can2Node(100), Can2Node(100)])
    a = b.nodes[0]
    t_sg = sg.now()
    utx, urx = await with_uart(b, 24)
    b.pend = {UTX: list(utx)}
    await node_sends(b, 0x1ABCDE5, [0x55] * 8, ext=True)
    await node_sends(b, 0x0F8, [0xFF] * 4)
    await b.run(10 ** 6, lambda: len(b.rx_data(URX)) >= len(urx) and b.tx_done(len(utx), 50), "UART")
    assert not a.errors and not b.drove
    assert rx_stream(b) == rx_expect(0x1ABCDE5, [0x55] * 8, ext=True) + rx_expect(0x0F8, [0xFF] * 4)
    check_tx(b.tx_ch, 50, utx)
    assert b.stream(URX) == urx and b.notes() == [] and all(e.ovr == 0 for e in b.chip.eng)
    sg.can([(0x1ABCDE5, True, [0x55] * 8), (0x0F8, False, [0xFF] * 4)], t_sg, label="listen only beside UART")
    cocotb.log.info("F6: listen-only beside UART, %d clk", b.now)


@cocotb.test(skip=NOSRAM)
async def test_f7_node_1mbit(dut):
    b = await nbench(dut, 807, cls=FBench)
    await can_load(b, {}, bit=50)
    exp = await two_way(b, 50)
    assert rx_stream(b) == exp and b.notes() == [] and all(e.ovr == 0 for e in b.chip.eng), rx_stream(b)
    cocotb.log.info("F7: node at 1 Mbit/s, 29- and 11-bit frames both ways, %d clk", b.now)


@cocotb.test(skip=NOSRAM or GL_SKIP)
async def test_f8_listen_1mbit(dut):
    b = await nbench(dut, 808, cls=FBench)
    await can_load(b, dict(LISTEN=1), bit=50, nodes=[Can2Node(50, sjw=6), Can2Node(50, sjw=6)])
    t_sg = sg.now()
    await node_sends(b, 0x1ABCDE5, [0x55] * 8, ext=True, bit=50)
    await node_sends(b, 0x0F8, [0xFF] * 8, bit=50)
    assert rx_stream(b) == rx_expect(0x1ABCDE5, [0x55] * 8, ext=True) + rx_expect(0x0F8, [0xFF] * 8)
    assert not b.drove and not b.nodes[0].errors and b.notes() == [] and b.chip.eng[ERX].ovr == 0
    sg.can([(0x1ABCDE5, True, [0x55] * 8), (0x0F8, False, [0xFF] * 8)], t_sg, 50, label="1 Mbit/s listen only")
    cocotb.log.info("F8: listen-only at 1 Mbit/s, %d clk", b.now)


@cocotb.test(skip=NOSRAM or GL_SKIP)
async def test_f9_node_triple(dut):
    b = await nbench(dut, 809, cls=FBench)
    await can_load(b, dict(TRIPLE=1))
    exp = await two_way(b)
    assert rx_stream(b) == exp and b.notes() == [] and all(e.ovr == 0 for e in b.chip.eng), rx_stream(b)
    cocotb.log.info("F9: node with triple sampling and hard resync, %d clk", b.now)


@cocotb.test(skip=NOSRAM or GL_SKIP)
async def test_f10_node_delay_second_ack_late_byte(dut):
    b = await nbench(dut, 810, cls=FBench)
    await can_load(b, {})
    b.delay = 18                                                     # TXD -> bus -> RXD
    exp = await two_way(b)
    a = b.nodes[0]
    # a second receiver acknowledges 12 clk before the sender's slot boundary: no re-time, one ACK, good frame
    a.send(b.now + 23, 0x123, [0x55])
    ack = int(a.tx["t0"] + (a.tx["n"] + 1) * 100)
    b.extra = lambda t: 0 if ack - 12 <= t < ack + 88 else 1
    b.bus_log = []
    await b.run((len(a.tx["bits"]) + 16) * 100)
    b.extra = None
    exp += rx_expect(0x123, [0x55])
    assert rx_stream(b) == exp and a.errors == [], (rx_stream(b), a.errors)
    # a transmit byte that is not there when its first bit is due: the frame is given up, the next one is intact
    b.delay = 0
    full = can_host_tx2(0x2C3, [0x0F, 0xF0])
    b.send(ETX, full[:3])
    await until(b, ETX, 2, 300 * 100, "late byte")
    b.send(ETX, full[3:] + can_host_tx2(0x111, [7]))
    await until(b, ETX, 3, 300 * 100, "next frame")
    await b.run(14 * 100)
    assert events(b, ETX) == [1, 3, 1] and a.frames[-1] == (0x111, [7], 0, 0), (events(b, ETX), a.frames)
    assert b.notes() == [] and all(e.ovr == 0 for e in b.chip.eng)
    cocotb.log.info("F10: 18-clk loop delay, early second ACK, late host byte, %d clk", b.now)


class XBench(FBench):
    # XCVR=1: TXD push-pull on uio[4] (pull-up while not driven), RXD on ui_in[6], delays in clk
    def __init__(self, dut, seed):
        super().__init__(dut, seed)
        self.xbus, self.txd_low = None, 0

    def delays(self, txd, rxd, nodes):
        self.xbus = CanXcvrBus()
        self.xbus.port(txd, rxd)
        for _ in range(nodes):
            self.xbus.port()

    def pads(self, t):
        self.feed()
        c = self.chip
        txd = c.uio_out >> 4 & 1 if c.uio_oe >> 4 & 1 else 1
        self.txd_low += not txd
        rx = 1
        if self.xbus:
            rx = self.xbus.step(t, [txd] + [n.drive(t) for n in self.nodes])[0]
            wire = self.xbus.wire[t]
            for n in self.nodes:
                n.observe(t, wire)
            self.bus_log.append((t, wire, not txd))
        ui = self.line.level(t + 1 - 1e-6) << 7 | self.hl.level(c) << 3 | rx << 6
        return ui, (~c.uio_oe | c.uio_out) & 0xFF


@cocotb.test(skip=NOSRAM or GL_SKIP)
async def test_f11_node_transceiver_pins(dut):
    b = await nbench(dut, 811, cls=XBench)
    b.line.ed, b.line.end = [], 0.0
    await b.load(img_of(dict(XCVR=1, BIT=100)))
    await b.run(100)
    assert b.txd_low == 0 and b.chip.uio_oe == 0x10 and b.chip.uio_out >> 4 & 1, "TXD not recessive after load"
    b.nodes = [Can2Node(100, sjw=12)]
    b.delays(9, 9 - SLACK, 1)
    await b.run(13 * 100)
    b.clear()
    b.bus_log = []
    assert b.txd_low == 0
    exp = await two_way(b)
    a = b.nodes[0]
    # arbitration lost against the node, then the retry
    a.send_on_sof(5, 0x100, [0x22])
    b.send(ETX, can_host_tx2(0x101, [0x11]))
    await until(b, ETX, 2, 200 * 100, "lost")
    await b.run(90 * 100)
    b.send(ETX, can_host_tx2(0x101, [0x11]))
    await until(b, ETX, 3, 200 * 100, "retry")
    await b.run(14 * 100)
    exp += rx_expect(0x100, [0x22]) + rx_expect(0x101, [0x11])
    assert events(b, ETX) == [1, 2, 1] and rx_stream(b) == exp and a.errors == [], (events(b, ETX), a.errors)
    # a CRC error: one error flag on TXD
    a.flags = False
    bits = can_bits(0x2A5, [1])
    bits[-3] ^= 1
    a.send(b.now + 23, 0x2A5, [1], bits=can_stuff(bits))
    t = b.now
    await b.run(100 * 100)
    f = flags(b, t)
    assert len(f) == 1 and events(b, ERX)[-1] == 2, (f, events(b, ERX))
    assert b.notes() == [] and all(e.ovr == 0 for e in b.chip.eng)
    cocotb.log.info("CAN-F11: XCVR pins, 18-clk loop, both ways, arbitration, error flag, %d clk", b.now)
