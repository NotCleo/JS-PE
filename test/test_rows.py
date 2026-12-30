# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Rows of docs/spec/protocol_tests.yaml and cases of docs/spec/verif_plan.md 8 that had run on the ISS only (D636): autobaud,
# USB edges and crossover, JTAG-to-SWD, PS/2 command models and errors, plan cases H3 and MON1 (UART, I2C).
# Pads == ISS every clock (test_uart Bench). Partners: the independent models of sw/tests/models.py.

import os
import random
import sys

import cocotb
from cocotb.task import bridge, resume

from test_uart import Bench, Line, img_of, ROOT, ESC                 # noqa: E402 (sets sys.path)
from edge_delay import SLACK                                          # noqa: E402
from test_ws2812 import nbench                                       # noqa: E402
from jspe_asm import assemble_text                                   # noqa: E402
from models import (UartSender, I2cControllerModel, I2cTargetModel, SwdTarget, Ps2HostModel, Ps2DeviceModel,   # noqa: E402
                    UsbEdges, UsbHostLine, USB_J, USB_PID, usb_crc_preset, usb_data, usb_decode, usb_key, usb_token)

sys.path.insert(0, os.path.join(ROOT, "host"))
import debug                                                         # noqa: E402
import measure                                                       # noqa: E402
import monitor                                                       # noqa: E402
import ps2                                                           # noqa: E402


def quiet(b):
    assert b.notes() == [] and not any(g.ovr or g.trap for g in b.chip.eng), (b.notes(), [g.ovr for g in b.chip.eng])


# ---------------- row 1 Autobaud: 0x55, then characters, at rates and errors the program is not told
@cocotb.test()
async def test_row_autobaud(dut):
    b = await nbench(dut, 1601)
    img = img_of(["autobaud"])
    for baud, dev, data in ((1000000, -0.02, [0x00, 0xFF, 0xA3, 0x3C]), (921600, 0.02, [0x1B, 0x81]),
                            (115200, 0.02, [0xA3])):
        bit = 50e6 / baud * (1 + dev)
        await b.load(img)                                             # a new lock: STOP, RST, reload, RUN
        b.clear()
        b.line = Line()
        s = b.line.add(UartSender(bit, [0x55], t0=b.now + 200.3))
        s = b.line.add(UartSender(bit, data, t0=s.end + 400))
        await b.run(int(s.end + 2 * bit) + 400 - b.now)
        r = measure.autobaud(b.stream(1))
        assert r["chars"] == [(v, False) for v in data] and not r["refused"], (baud, dev, r)
        assert abs(r["bit"] - bit) <= 0.26, (baud, dev, bit, r)
        quiet(b)
    # 5 Mbaud: too fast, refused (evt 3); the next 0x55 locks
    await b.load(img)
    b.clear()
    b.line = Line()
    s = b.line.add(UartSender(10, [0x55], t0=b.now + 200.3))
    s = b.line.add(UartSender(100, [0x55], t0=s.end + 2000))
    s = b.line.add(UartSender(100, [0x42], t0=s.end + 400))
    await b.run(int(s.end) + 600 - b.now)
    r = measure.autobaud(b.stream(1))
    assert r["refused"] >= 1 and r["chars"] == [(0x42, False)] and abs(r["bit"] - 100) <= 0.26, r


# ---------------- row 4 Electrical: 75-300 ns edges with crossover SE0 / SE1, pull-up on D-
class EdgeBench(Bench):
    host = view = None

    def pads(self, t):
        c = self.chip
        oe, out = c.uio_oe, c.uio_out
        if oe & 0x30:
            st = (out >> 4 & 1 if oe & 0x10 else 0, out >> 5 & 1 if oe & 0x20 else 1)
            assert self.host is None or self.host.state(t) is None, "both ends drive at cycle %d" % t
        else:
            st = (self.host.state(t) if self.host else None) or USB_J
        if self.host:
            self.log.append(st)
        v = self.view(t, st) if self.view else st                     # what the input pads see of the slow edges
        return 0x80 | self.hl.level(c) << 3, ((~oe | out) & 0xCF) | v[0] << 4 | v[1] << 5

    async def packets(self, tok, data=None, gap=4, after=40):
        # one transaction from the host -> packets the chip answered
        h, n = self.host, self.now
        h.packet(tok, t=max(h.t, n) + 20 * 32)
        if data is not None:
            h.idle(gap)
            h.packet(data)
        h.idle(after)
        await self.run(int(h.t) - n)
        return [p[2] for p in usb_decode(self.log, 32, n) if p[3] and h.state(p[0]) is None]


async def usb_edges(dut, seed, builds):
    PAY, OUT, IN = [0x80, 0x06, 0x00, 0x01, 0x00, 0x00, 0x12, 0x00], [0xF9, 0x00, 0xFF, 0x7E], [0xFF] * 7
    b = await nbench(dut, seed, cls=EdgeBench)
    for k, (defs, rise, fall, x) in enumerate(builds):
        img = img_of(["usb_ls"], **defs)
        img.clk = None                                                # cycle-level: 48 MHz build on this bench
        b.host = b.view = None
        await b.load(img)
        keys, buf = img.label("keys"), img.label("inbuf")
        await b.wrmem(keys, [usb_key(5, 0), 0, usb_key(5, 1)])
        assert b.chip.uio_oe >> 6 & b.chip.uio_out >> 6 & 1, "pull-up on D- off"
        b.items = []
        b.host, b.log, b.view = UsbHostLine(32), [None] * b.now, UsbEdges(random.Random(seed + k), rise, fall)
        ack = [[USB_PID["ACK"]]]
        assert await b.packets(usb_token("SETUP", 5, 0), usb_data("DATA0", PAY)) == ack
        assert await b.packets(usb_token("OUT", 5, 0), usb_data("DATA1", OUT)) == ack
        d = IN + [0]
        await b.wrmem(buf, [32 + 8 * len(IN), usb_crc_preset(USB_PID["DATA1"]), 0x80 | USB_PID["DATA1"] << 8] +
                      [d[i] | d[i + 1] << 8 for i in range(0, 8, 2)])
        await b.wrmem(keys + 1, [usb_key(5, 0)])                      # armed last
        assert await b.packets(usb_token("IN", 5, 0), after=160) == [usb_data("DATA1", IN)]
        assert await b.packets(ack[0], after=20) == []
        b.host.keepalive(b.host.t + 20 * 32)
        assert await b.packets(usb_token("IN", 5, 0)) == [[USB_PID["NAK"]]]
        want = usb_data("DATA0", PAY) + [0x2D, ("ev", 1)] + usb_data("DATA1", OUT) + [0xE1, ("ev", 1), ("ev", 3)]
        await b.run(2000)
        assert b.stream(1) == want, b.stream(1)
        assert b.view.xmax >= x, (b.view.xmax, x)                     # the long crossovers did occur
        quiet(b)


@cocotb.test()
async def test_row_usb_edges_512_words(dut):
    # edges up to 14 clk (292 ns at 48 MHz): SE0 at the crossover up to 10 clk (208 ns), then SE1
    await usb_edges(dut, 1602, [({}, (5, 14), (4, 5), 9), ({}, (4, 5), (5, 14), 0)])


@cocotb.test()
async def test_row_usb_edges_128_words(dut):
    m = 12 - SLACK                                                    # skew limit of this build: 8 clk
    await usb_edges(dut, 1603, [(dict(MEMWORDS=128, OWNCHK=1), (5, m), (4, 5), m - 5),
                                (dict(MEMWORDS=128, OWNCHK=1), (4, 5), (5, m), 0)])


# ---------------- row 6 Variants: JTAG-to-SWD switch
class SwjBench(Bench):
    # a debug port that starts in JTAG mode: deaf on SWD until it has seen >= 50 ones, 0xE79E (LSB first), >= 50 ones
    tgt = None

    def wire(self, tgt):
        self.tgt, self.ck, self.bits, self.swd = tgt, 1, "", False

    def pads(self, t):
        c = self.chip
        host = c.uio_out >> 1 & 1 if c.uio_oe >> 1 & 1 else None
        lv = 1 if host is None else host
        if self.tgt:
            ck = c.uio_out >> 3 & 1
            if self.swd:
                self.tgt.edge(t, ck, host)
                g = self.tgt.level(t)
                assert host is None or g is None, "SWDIO driven by both at cycle %d" % t
                lv = g if host is None and g is not None else lv
            elif ck and not self.ck:
                self.bits += str(lv)
                self.swd = self.bits.endswith("1" * 50 + format(0xE79E, "016b")[::-1])
                if self.swd:
                    self.tgt.edge(t, ck, host)
            self.ck = ck
        return 0x80 | self.hl.level(c) << 3, ((~c.uio_oe | c.uio_out) & 0xFD) | lv << 1


@cocotb.test()
async def test_row_jtag_to_swd(dut):
    b = await nbench(dut, 1604, cls=SwjBench)
    await b.load(img_of(["swd_host"], BIT=12, SMP=6))
    b.clear()
    b.wire(SwdTarget(0x3BA11477, delay=7.5 - SLACK))

    async def xfer(data, n):
        k = len(b.stream(0))
        b.send(0, data)
        await b.run(10 ** 5, lambda: len(b.stream(0)) >= k + n, "SWD reply")
        return b.stream(0)[k:]
    await xfer(debug.swd_line_reset(), len(debug.swd_line_reset()) // 2)
    r = await xfer(debug.swd_read(0, 0), 1)
    assert r[0] == 7 and not b.swd, r                                 # still in JTAG mode: nobody answers
    seq = debug.swd_jtag_to_swd()
    await xfer(seq, len(seq) // 2)
    assert b.swd and b.tgt.resets == 1, (b.swd, b.tgt.resets)
    r = await xfer(debug.swd_read(0, 0), 6)
    assert r[0] == 1 and r[1] | r[2] << 8 | r[3] << 16 | r[4] << 24 == 0x3BA11477, r
    assert await xfer(debug.swd_write(0, 4, 0x50000000), 1) == [1]
    r = await xfer(debug.swd_read(0, 4), 6)
    assert r[0] == 1 and r[4] == 0x50 and b.tgt.errors == [], (r, b.tgt.errors)
    quiet(b)


# ---------------- row 8 Keyboard, mouse command models; row 8 Errors
class Ps2Wire(Bench):
    # CLK uio[6], DATA uio[5], open drain; dev = a ps2.py personality behind ps2_dev.s on engine 0
    model = link = None
    k = 0

    def lines(self, drv):
        c = self.chip
        clk = dat = 1
        for p, d in ((6, drv[0]), (5, drv[1])):
            low = c.uio_oe >> p & 1 and not c.uio_out >> p & 1
            if p == 6:
                clk = int(not (low or d))
            else:
                dat = int(not (low or d))
        return clk, dat

    drv = (False, False)

    def pads(self, t):
        c = self.chip
        assert not c.uio_oe & c.uio_out & 0x60, "PS/2 line driven high at cycle %d" % t
        if self.link and t % 32 == 0:
            new = self.stream(0)[self.k:]
            self.k += len(new)
            for it in new:
                self.link.item(it)
            out = self.link.out()
            if out:
                self.send(0, out)
        if self.model:
            self.drv = self.model.step(c.cycle, *self.lines(self.drv))
        clk, dat = self.lines(self.drv)
        return 0x80 | self.hl.level(c) << 3, ((~c.uio_oe | c.uio_out) & 0x9F) | clk << 6 | dat << 5


async def ps2_dev(dut, seed, dev, ops, half, until):
    b = await nbench(dut, seed, cls=Ps2Wire)
    await b.load(img_of(["ps2_dev"], HALF=half, IDLE=half))
    b.clear()
    b.link, b.model = ps2.DevLink(dev), Ps2HostModel(ops, half)
    await b.run(3000 * half, lambda: until(b), "the host's session")
    return b


@cocotb.test()
async def test_row_ps2_keyboard_model(dut):
    half, kb = 60, ps2.Keyboard()
    ops = []
    for v, w in ((0xFF, 90), (0xED, 60), (0x07, 60), (0xF2, 110), (0xEE, 60), (0xF0, 60), (0x00, 90)):
        ops += [("send", v), ("wait", w * half)]
    b = await ps2_dev(dut, 1605, kb, ops, half, lambda b: b.model.done)
    h = b.model
    assert h.results == [0] * 7 and h.viol == [], (h.results, h.viol[:3])
    assert [f[0] for f in h.frames] == [0xFA, 0xAA, 0xFA, 0xFA, 0xFA, 0xAB, 0x83, 0xEE, 0xFA, 0xFA, 0x02], h.frames
    assert kb.leds == 7 and b.link.cmds == [0xFF, 0xED, 0x07, 0xF2, 0xEE, 0xF0, 0x00]
    quiet(b)


@cocotb.test()
async def test_row_ps2_mouse_model(dut):
    # the IntelliMouse knock (rates 200, 100, 80) changes the ID to 3; then two four-byte movement packets
    half, m = 60, ps2.Mouse()
    ops = []
    for v in (0xFF, 0xF3, 200, 0xF3, 100, 0xF3, 80, 0xF2, 0xF4):
        ops += [("send", v), ("wait", 110 * half if v in (0xFF, 0xF2) else 60 * half)]
    b = await ps2_dev(dut, 1606, m, ops, half, lambda b: b.model.done)
    h = b.model
    got = [f[0] for f in h.frames]
    assert got == [0xFA, 0xAA, 0x00] + [0xFA] * 6 + [0xFA, 0x03, 0xFA] and m.id == 3, got
    b.link.queue(m.move(5, -3, 1, -1) + m.move(-300, 20, 4, 2))
    await b.run(400 * half, lambda: len(h.frames) == len(got) + 8, "two movement packets")
    pk = [f[0] for f in h.frames[len(got):]]
    assert ps2.mouse_decode(pk[:4], 3) == (5, -3, 1, -1, False) and ps2.mouse_decode(pk[4:], 3) == (-256, 20, 4, 2, True)
    assert h.viol == [], h.viol[:3]
    quiet(b)


@cocotb.test()
async def test_row_ps2_device_errors(dut):
    # to the device: wrong parity (FE asked), stop bit 0 (no ACK, FE), a host that gives up after 4 and 8 bits; from the
    # device: a frame the host cuts after the fifth fall is sent again
    half = 100
    ops = []
    for o in ({"bad_parity": True}, {"stop0": True}, {"cut": 4}, {"hd": 2}, {"cut": 8}):
        ops += [("send", 0xF4, o), ("wait", 60 * half)]
    ops += [("inhibit", 5, half // 2, 3 * half), ("wait", 60 * half)]
    b = await nbench(dut, 1607, cls=Ps2Wire)
    await b.load(img_of(["ps2_dev"], HALF=half, IDLE=half))
    b.clear()
    b.link, b.model = ps2.DevLink(ps2.Keyboard()), Ps2HostModel(ops, half)
    h = b.model
    await b.run(3000 * half, lambda: len(h.results) == 5, "the wrong commands")
    await b.run(70 * half)                                            # the model's cut is armed before the byte starts
    S, RA = ("ev", ps2.DEV_SENT), ("ev", ps2.DEV_RABORT)
    assert h.results == [0, None, None, 0, None], h.results
    assert b.stream(0) == [("ev", ps2.DEV_PERR), 0xF4, S, ("ev", ps2.DEV_FERR), S, RA, 0xF4, S, RA], b.stream(0)
    assert [f[0] for f in h.frames] == [0xFE, 0xFE, 0xFA] and b.link.errors == [ps2.DEV_FERR, ps2.DEV_RABORT, ps2.DEV_RABORT]
    b.link.queue([0xA5, 0x3C])
    await b.run(400 * half, lambda: len(h.frames) == 5 and h.done, "both bytes after the cut")
    assert [f[0] for f in h.frames[3:]] == [0xA5, 0x3C] and [len(a) for a in h.aborted][-1] == 5, (h.frames, h.aborted)
    assert ("ev", ps2.DEV_ABORT) in b.stream(0)
    quiet(b)


class Port:
    # host/ps2.py's port, called from the bridge thread
    def __init__(self, b, half):
        self.b, self.half, self.k = b, half, 0

    def results(self):
        return ps2.h_parse(self.b.stream(0))

    def send(self, data):
        self.b.send(0, data)

    def recv(self):
        resume(self.b.run)(2000 * self.half, lambda: len(self.results()) > self.k, "a PS/2 result")
        self.k += 1
        return self.results()[self.k - 1]


async def ps2_host(dut, seed, half, model):
    b = await nbench(dut, seed, cls=Ps2Wire)
    await b.load(img_of(["ps2_host"], TBIT=max(2, 4 * half // 16), TDSU=1, TFIRST=20 * half // 16))
    b.clear()
    b.model = model
    return b, Port(b, half)


@cocotb.test()
async def test_row_ps2_host_driver(dut):
    # host/ps2.py's driver with a mouse and with a keyboard behind the same model
    half, m, kb = 60, ps2.Mouse(), ps2.Keyboard()
    d = Ps2DeviceModel(half, on_rx=lambda v, pok, sok: [ps2.RESEND] if not pok else dev[0].command(v)[0])
    dev = [m]
    b, p = await ps2_host(dut, 1608, half, d)

    def session():
        assert ps2.transact(p, 0xFF, nresp=2) == [ps2.BAT_OK, 0x00]
        for rate in (200, 100, 80):
            ps2.transact(p, 0xF3, [rate])
        assert ps2.transact(p, 0xF2, nresp=1) == [3]
        ps2.transact(p, 0xF4)
        d.tx.extend((v, {}) for v in m.move(-7, 12, 2, 1))
        assert ps2.mouse_decode([p.recv()[1] for _ in range(4)], 3) == (-7, 12, 2, 1, False)
        dev[0] = kb
        assert ps2.transact(p, 0xFF, nresp=1) == [ps2.BAT_OK]
        assert ps2.transact(p, 0xED, [0x05]) == [] and kb.leds == 5
        assert ps2.transact(p, 0xF2, nresp=2) == [0xAB, 0x83] and ps2.transact(p, 0xEE) == [ps2.ECHO]
    await bridge(session)()
    assert d.viol == [] and all(x >= 16 * (4 * half // 16) for x in d.inh), (d.viol[:3], d.inh)
    quiet(b)


@cocotb.test()
async def test_row_ps2_host_errors(dut):
    # from the device: wrong parity, start bit 1, stop bit 0 (Resend by the program), a frame that stops after 4 bits; then
    # to the device: no clock (timeout), no ACK
    half = 80
    d = Ps2DeviceModel(half, [(0x11, {"bad_parity": True}), (0x22, {"start1": True}), (0x33, {"stop0": True}),
                              (0x44, {"cut": 4}), (0x55, {})], idle=8 * half)

    def on_rx(v, pok, sok):
        if v == ps2.RESEND:
            d.tx.insert(0, (d.sent[-1], {}))
        return []
    d.on_rx = on_rx
    b, p = await ps2_host(dut, 1609, half, d)

    def session():
        got = [p.recv() for _ in range(5)]
        assert got == [("byte", 0x11, False), ("byte", 0x22, True), ("byte", 0x33, True), ("tmo",), ("byte", 0x55, True)], got
        assert d.got == [(ps2.RESEND, True, True)] * 2
        d.rxo = {"noclock": True}
        p.send(ps2.h_send(0xF4))
        assert p.recv() == ("tmo",)
        d.rxo = {"nack": True}
        p.send(ps2.h_send(0xF4))
        assert p.recv() == ("nack",)
        d.rxo = {}
        p.send(ps2.h_send(0xF5))
        assert p.recv() == ("ack",)
    await bridge(session)()
    await b.run(10 * half)
    assert not b.chip.uio_oe & 0x60 and d.viol == [], d.viol[:3]
    quiet(b)


# ---------------- H3: a stopped engine's stream fills; STOP is still taken
ECHO = ".engine %d\n.entry %s\n.code\n.org %d\n%s: @hrx : pull R0\n   @htx : push R0\n   jmp %s\n"


async def h3(dut, seed, rate):
    b = await nbench(dut, seed)
    await b.load(assemble_text(ECHO % (0, "a", 0, "a", "a") + ECHO % (1, "b", 16, "b", "b")))
    if rate != 2:
        await b.set_link(rate)
    b.clear()
    c, hl, B = b.chip, b.hl, 16 >> rate
    await b.op([ESC, 0x21])                                           # STOP E0; E1 runs on
    data = [b.r.getrandbits(7) + 0x20 for _ in range(9)] + [ESC]
    b.send(0, data)
    await b.run(12 * 12 * B)
    n = len(c.rx[0].q)                                                # H_RDY rose with 2 entries free; at 4 clk per bit the
    assert c.uo >> 5 & 1 and n in (3, 3 + (B == 4 or SLACK)) and hl.q, (n, hl.q)      # host has begun one more byte by then
    q, hl.q = hl.q, []
    if n == 3:
        await b.op([q.pop(0)[0]])                                     # a host that stops one byte late: still no loss
    assert len(c.rx[0].q) == 4 and c.uo >> 5 & 1
    await b.op([ESC, 0x22])                                           # STOP E1 while not ready
    await b.run(8)
    assert not c.eng[1].run and c.uo >> 5 & 1 and b.stream(0) == []
    await b.sync()
    await b.op([ESC, 0x31])                                           # RUN E0: the stream drains
    hl.q = q
    await b.run(400 * B, lambda: len(b.stream(0)) >= len(data), "the echo")
    assert b.stream(0) == data, (b.stream(0), data)
    quiet(b)


@cocotb.test()
async def test_h3_stopped_engine_16_clk(dut):
    await h3(dut, 1610, 0)


@cocotb.test()
async def test_h3_stopped_engine_8_clk(dut):
    await h3(dut, 1613, 1)


@cocotb.test()
async def test_h3_stopped_engine_4_clk(dut):
    await h3(dut, 1614, 2)


# ---------------- MON1: a monitor between two models: nothing driven, everything decoded
class PassiveBench(Bench):
    bus = None

    def pads(self, t):
        c = self.chip
        assert c.uio_oe == 0 and c.uo & 0xCF == self.uo0, "monitor changed a pad at cycle %d" % t
        ui, uio = self.bus(t + 1 - 1e-6) if self.bus else (0xC0, 0xFF)
        return ui & 0xF7 | self.hl.level(c) << 3, uio

    uo0 = 0


@cocotb.test()
async def test_mon1_uart_both_lines(dut):
    b = await nbench(dut, 1611, cls=PassiveBench)
    await b.load(img_of(["uart_mon"], BAUD=500000))
    b.clear()
    x = [0x55, 0x00, 0xFF, 0x1B, 0x7E] + [b.r.getrandbits(8) for _ in range(12)]
    y = [0xA5, 0x5A, 0x0D, 0x0A] + [b.r.getrandbits(8) for _ in range(12)]
    p, q = UartSender(100, x, t0=b.now + 100.4), UartSender(101.5, y, t0=b.now + 333.7)      # line B 1.5 % slow
    b.bus = lambda t: (p.level(t) << 7 | q.level(t) << 6, 0xFF)
    await b.run(int(max(p.end, q.end)) + 1500 - b.now)
    for e, want in ((0, x), (1, y)):
        got = monitor.uart(b.stream(e))
        assert [v[1] for v in got] == want and not any(v[2] for v in got), (e, got)
    quiet(b)


@cocotb.test()
async def test_mon1_i2c_two_models(dut):
    b = await nbench(dut, 1612, cls=PassiveBench)
    await b.load(img_of(["i2c_mon"]))
    b.clear()
    ctl = I2cControllerModel([("S",), ("W", 0xA0), ("W", 0x11), ("W", 0x22), ("P",), ("S",), ("W", 0xA0), ("W", 0x07), ("S",),
                              ("W", 0xA1), ("R", 0), ("R", 1), ("P",), ("S",), ("W", 0xB4), ("P",)], 45, 80)
    tgt = I2cTargetModel(0x50, tx=[0x9C, 0x42])

    def bus(t):
        scl, sda = ctl.scl_rel & tgt.scl_rel, ctl.sda_rel & tgt.sda_rel
        ctl.step(t, scl, sda)
        tgt.step(t, scl, sda)
        scl, sda = ctl.scl_rel & tgt.scl_rel, ctl.sda_rel & tgt.sda_rel
        return 0xC0, 0x9F | scl << 6 | sda << 5
    b.bus = bus
    await b.run(60000, ctl.done, "the bus traffic")
    await b.run(2500)
    tok = monitor.i2c(b.stream(0))
    assert tok == [("S",), ("A", 0x50, 0, 1), ("D", 0x11, 1), ("D", 0x22, 1), ("P",),
                   ("S",), ("A", 0x50, 0, 1), ("D", 0x07, 1), ("Sr",), ("A", 0x50, 1, 1), ("D", 0x9C, 1),
                   ("D", 0x42, 0), ("P",), ("S",), ("A", 0x5A, 0, 0), ("P",)], tok
    assert tgt.rx == [0x11, 0x22, 0x07] and ctl.read == [0x9C, 0x42], (tgt.rx, ctl.read)
    quiet(b)
