# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# UART options and layers (docs/spec/programs/uart_options_design.md), RTL == ISS every clock. UF1 DMX512 (uart_frm ->
# uart_brk), UF2 Modbus RTU (uart_frm CRC, uart_gap), UF3 half duplex + multidrop, UF4 IrDA loop, UF5 ISO 7816 + LIN
# responder, UF6 CTS / RTS, UF7 idle timeout + 3-sample majority, UF8 mark / space parity, UF9 SDI-12 build at a
# raised rate, UF10 MIDI, UF11 LIN controller and listener. The partner models are those of the ISS tests.

import importlib.util
import os
import sys

import cocotb

from test_uart import Bench, img_of, ROOT                            # noqa: E402 (sets sys.path)
from test_ws2812 import nbench                                       # noqa: E402
from models import UartSender, level_at                              # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "host"))
import uart_layers as ul                                             # noqa: E402
import sigrok_hook as sg                                             # noqa: E402

_spec = importlib.util.spec_from_file_location("uart_family_ref", os.path.join(ROOT, "sw", "tests", "test_uart_family.py"))
ref = importlib.util.module_from_spec(_spec)                         # same file name as this module
_path = list(sys.path)
_spec.loader.exec_module(ref)
sys.path[:] = _path                                                  # else later modules resolve to sw/tests


class FamBench(Bench):
    # partner(t, chip) -> (ui_in without H_RX, uio_in); rec: changes of uo_out[0], uo_out[1], uio[4] (open drain:
    # io) and uio[4] as an inverted push-pull wire in logical levels (inv)
    def __init__(self, dut, seed=1):
        super().__init__(dut, seed)
        self.partner, self.rec, self.last = None, None, None

    def mark(self):
        self.last = self.lines()
        self.rec = {k: [] for k in self.last}

    def lines(self):
        c = self.chip
        return {"tx": c.uo & 1, "p1": c.uo >> 1 & 1, "io": 0 if c.uio_oe >> 4 & 1 and not c.uio_out >> 4 & 1 else 1,
                "inv": 0 if c.uio_oe >> 4 & 1 and c.uio_out >> 4 & 1 else 1}

    def pads(self, t):
        c = self.chip
        if self.rec is not None:
            for k, v in self.lines().items():
                if v != self.last[k]:
                    self.rec[k].append((t, v))
                    self.last[k] = v
        ui, uio = self.partner(t, c) if self.partner else (0x80, (~c.uio_oe | c.uio_out) & 0xFF)
        return ui | self.hl.level(c) << 3, uio


def released(c):
    return (~c.uio_oe | c.uio_out) & 0xFF


def rxd(fn):
    return lambda t, c: (fn(t, c) << 7, released(c))


async def start(dut, seed, names, link=2, **defs):
    b = await nbench(dut, seed, link, cls=FamBench)
    await b.load(img_of(names, **defs))
    await b.run(60)
    b.clear()
    b.mark()
    return b


async def until(b, cond, what, limit=200000):
    t0 = b.now
    while not cond():
        assert b.now - t0 < limit, "timeout waiting for " + what
        await b.run(64)


def clean(b):
    assert b.notes() == [] and b.chip.eng[0].ovr == 0 and b.chip.eng[1].ovr == 0


@cocotb.test()
async def test_uart_uf1_dmx(dut):
    b = await start(dut, 931, ["uart_frm", "uart_brk"], **{
        "uart_frm.s:BAUD": 1000000, "uart_frm.s:STOP2": 1, "uart_frm.s:MAB": 3, "uart_frm.s:TAIL": 1, "uart_frm.s:GAP": 2,
        "uart_brk.s:BAUD": 1000000, "uart_brk.s:BRKB": 22})
    b.partner = rxd(lambda t, c: c.uo & 1)
    packets = [[b.r.getrandbits(8) for _ in range(6)] for _ in range(2)]
    marks = []
    for k, p in enumerate(packets):
        marks.append(sg.now())
        b.send(0, ul.dmx_packet(p))
        await until(b, lambda: b.stream(0).count(("ev", 1)) == k + 1, "packet sent")
        await b.run(100)
        # sigrok's DMX rate is fixed at 250 kbaud: this 1 Mbaud line decoded with time x4
        sg.case("DMX512", "dmx512:dmx=@uo0", "dmx512=break:data:error", ["Break", 0] + p, marks[-1], parse="dmx",
                scale=4, tail=2000, label="packet %d" % k)
        slot0 = [t for t, v in b.rec["tx"] if sg.at(b, t) > marks[-1] and not v][1]      # first fall after the break
        sg.uart("uo0", [0] + p, sg.at(b, slot0 - 25), 1_000_000, family="DMX512", label="slot bytes %d" % k)
    await b.run(200)
    assert ul.dmx_parse(b.stream(1)) == [(0, p) for p in packets], b.stream(1)
    ref.frm_check([(25, [0] + p) for p in packets], b.rec["tx"], b.rec["p1"], 50, 8, 0, 2, 3, 1, 1, False, False)
    clean(b)


@cocotb.test()
async def test_uart_uf2_modbus(dut):
    b = await start(dut, 932, ["uart_frm", "uart_gap"], **{
        "uart_frm.s:BAUD": 1000000, "uart_frm.s:CRC": 1, "uart_frm.s:PARITY": 1,
        "uart_gap.s:BAUD": 1000000, "uart_gap.s:PARITY": 1, "uart_gap.s:MODBUS": 1,
        "uart_gap.s:C15": 875, "uart_gap.s:C35": 1900})
    req = [1, 3, 0, 0, 0, 10]
    t_sg = sg.now()
    b.send(0, ul.modbus_send(req[0], req[1:]))
    await until(b, lambda: ("ev", 1) in b.stream(0), "request sent")
    await b.run(100)
    sg.uart("uo0", ref.mb_adu(req), t_sg, 1_000_000, parity="even", family="Modbus RTU", label="request bytes")
    sg.case("Modbus RTU", "uart:tx=@uo0:baudrate=1000000:parity=even,modbus",
            "modbus=cs-server-id:cs-function:cs-crc:cs-error", ["id 1", "fn 3", "crc ok"], t_sg, parse="modbus",
            tail=100_000, label="request frame")
    t_sg = sg.now()
    it = ref.line_items(b.rec["tx"], 50, 8, 1)
    assert [x[2] for x in it] == ref.mb_adu(req) and all(x[4] for x in it), it
    good = ref.mb_adu([1, 3, 2, b.r.getrandbits(8), 0x1B])
    bad = list(good)
    bad[3] ^= 0x10
    s = ref.mb_wire(50, b.now + 100, 1, [{"data": good}, {"data": bad}, {"data": good, "gaps": {3: 25.0}}])
    b.partner = rxd(lambda t, c: s.level(t))
    await b.run(int(s.t - b.now) + 2600)
    got = ul.modbus_parse(b.stream(1))
    assert got[0] == (True, good[:-2]) and [g for g, _ in got] == [True, False, False], got
    sg.case("Modbus RTU", "uart:rx=@ui7:baudrate=1000000:parity=even,modbus",
            "modbus=sc-server-id:sc-function:sc-crc:sc-error",
            [x for ok in ("ok", "bad", "bad") for x in ("id 1", "fn 3", "crc " + ok)], t_sg, parse="modbus",
            tail=100_000, label="responses: good, bad CRC, gap > t1.5")
    clean(b)


@cocotb.test()
async def test_uart_uf3_half_duplex_multidrop(dut):
    b = await start(dut, 933, ["uart_hd", "uart_md"], **{"uart_hd.s:BAUD": 1000000, "uart_hd.s:PARITY": 1,
                                                          "uart_md.s:BAUD": 1000000})
    w = ref.Wire1()
    md = UartSender(50.0 * 1.01, [0x141, 0x11, 0x142, 0x22, 0x33, 0x100, 0x44, 0x1FF, 0x55], dbits=9, t0=b.now + 300)

    def partner(t, c):
        lv = w.level(t, c)
        return md.level(t) << 7, released(c) & 0xEF | lv << 4
    b.partner = partner
    t_sg = sg.now()
    tx = [0x55, 0xA7, 0x00]
    b.send(0, ul.frm_hd(tx, 12))
    await until(b, lambda: ("ev", 6) in b.stream(0), "frame sent")
    n = len(b.rec["io"])
    it = ref.line_items(b.rec["io"], 50, 8, 1)
    assert it[0][0] == "brk" and [x[2] for x in it[1:]] == tx, it
    sg.uart("uio4", tx, sg.at(b, it[1][1] - 25), 1_000_000, parity="even", label="half duplex TX after break")
    t_rx = sg.now()
    s = UartSender(50 * 0.99, [0x12, 0xFE], parity=1, t0=b.now + 150)
    w.ed = s.edges
    await b.run(int(s.end - b.now) + 150)
    assert b.stream(0) == [("ev", 6), 0x12, 0xFE] and len(b.rec["io"]) == n, b.stream(0)
    sg.uart("uio4", [0x12, 0xFE], t_rx, 1_000_000, parity="even", label="half duplex reply")

    w.ed = []
    b.send(0, ul.frm_hd([0x7F] * 3, 0))                              # another driver takes a bit: collision
    await b.run(3000, lambda: len(b.rec["io"]) > n)
    t0 = b.rec["io"][n][0]
    w.force = [(t0 + 11 * 50 + 4.1 * 50, t0 + 11 * 50 + 4.9 * 50, 0)]       # data bit 3 of the second character
    await b.run(2000)
    assert b.stream(0)[-1] == ("ev", 5) and not b.chip.uio_oe >> 4 & 1, b.stream(0)
    assert b.stream(1) == [("ev", 4), 0x42, 0x22, 0x33, ("ev", 4), 0x00, 0x44], b.stream(1)
    assert b.now > md.end
    sg.uart("ui7", [0x141, 0x11, 0x142, 0x22, 0x33, 0x100, 0x44, 0x1FF, 0x55], t_sg, 50e6 / 50.5, 9,
            label="9-bit multidrop")
    clean(b)


@cocotb.test()
async def test_uart_uf4_irda_loop(dut):
    b = await start(dut, 934, ["irda_tx", "irda_rx"], **{"irda_tx.s:BAUD": 1000000, "irda_rx.s:BAUD": 1000000,
                                                          "irda_rx.s:INV": 1})
    b.partner = rxd(lambda t, c: c.uo & 1)
    vals = [0x00, 0xFF, 0x55] + [b.r.getrandbits(8) for _ in range(7)]
    b.send(0, vals)
    await until(b, lambda: len(b.stream(1)) >= len(vals), "characters")
    await b.run(600)
    assert b.stream(1) == vals, b.stream(1)
    dec = ref.sir_decode(b.rec["tx"], 50, (50 * 3 + 8) // 16)
    assert [d[1] for d in dec] == vals, dec
    clean(b)
    # a bouncing pulse (two edges 6 clk apart) in a data window: that bit reads 0, the receiver stays alive
    ed, end = ref.sir_edges([0xFF], 50, b.now + 100, 9.4)
    s = b.now + 100 + 3 * 50
    e2, end2 = ref.sir_edges([0x55], 50, end + 250, 9.4)
    ed = sorted(ed + [(s, 1), (s + 3, 0), (s + 6, 1), (s + 9, 0)]) + e2
    b.partner = rxd(lambda t, c: level_at(ed, t, 0))
    await b.run(int(end2 - b.now) + 400)
    assert b.stream(1) == vals + [0xFB, 0x55], b.stream(1)


@cocotb.test()
async def test_uart_uf5_iso7816_lin(dut):
    b = await start(dut, 935, ["iso7816", "lin_resp"], **{"iso7816.s:BAUD": 500000, "lin_resp.s:BAUD": 125000})
    pub = [(0x10, [0x4A, 0x55, 0x93]), (0x22, [0x99], True)]
    await b.wrmem(372, ul.lin_records(pub))
    card = ref.Card(100.0, 0, [(0x3B, 0), (0xA5, 2)], t0=b.now + 300)
    bit = 400
    bus = ref.LinBus(bit, b.now + 200)
    bus.low(13).byte(0x55).byte(ul.lin_pid(0x10)).wait(45)
    bus.low(13).byte(0x55).byte(ul.lin_pid(0x05)).byte(0x21, 0.5).byte(0x43)

    def partner(t, c):
        low = bool(c.uio_oe >> 4 & 1 and not c.uio_out >> 4 & 1)
        v = card.step(t, low)
        return (level_at(bus.ed, t, 1) & c.uo & 1) << 7, released(c) & 0xEF | (0 if low else v) << 4
    b.partner = partner
    t_sg = sg.now()
    await b.run(int(100 * 14 * 5))
    assert b.stream(0) == [0x3B, 0xA5], b.stream(0)
    assert [v for _, v in card.attempts] == [0x3B, 0xA5, 0xA5, 0xA5]
    sg.uart("uio4", [0x3B, 0xA5, 0xA5, 0xA5], t_sg, 500_000, parity="even", family="ISO 7816",
            label="card to chip with 2 error signals")
    for k in (0, 3):                                                 # the characters without an error signal
        t = card.attempts[k][0]
        sg.uart("uio4", [card.attempts[k][1]], sg.at(b, t - 50), 500_000, parity="even", family="ISO 7816",
                label="card to chip, clean character %d" % k, t1=sg.at(b, t + 1150))
    assert card.seen_err == [False, True, True, False], card.seen_err
    card.nak = {1: 1}
    b.send(0, ul.t0_block([0x00, 0xA4, 0x04]))
    await until(b, lambda: ("ev", 6) in b.stream(0), "block sent")
    assert [x for _, x in card.rx] == [ref.iso_bits(v, 0) for v in (0x00, 0xA4, 0xA4, 0x04)], card.rx
    await b.run(max(int(bus.t - b.now), 0) + 1500)
    got = ul.lin_parse(b.stream(1))
    assert got == [("sent",), ("frame", ul.lin_pid(0x05), [0x21, 0x43])], got
    it = ref.line_items(b.rec["tx"], bit)
    assert [x[2] for x in it] == ul.lin_response(0x10, pub[0][1]), it
    clean(b)
    # a header cut after its break, then a new break during the response: bit error, release, new header answered
    bus2 = ref.LinBus(bit, b.now + 200)
    bus2.low(13).wait(20)
    bus2.low(13).byte(0x55).byte(ul.lin_pid(0x10)).wait(15)
    bus2.low(13).byte(0x55).byte(ul.lin_pid(0x22)).wait(45)
    n = len(b.stream(1))
    b.mark()
    b.partner = lambda t, c: ((level_at(bus2.ed, t, 1) & c.uo & 1) << 7, released(c))
    await b.run(int(bus2.t - b.now) + 2000)
    assert ul.lin_parse(b.stream(1)[n:]) == [("sync_error",), ("bit_error",), ("sent",)], b.stream(1)[n:]
    it = ref.line_items(b.rec["tx"], bit)
    assert [x[2] for x in it][-2:] == ul.lin_response(0x22, [0x99], True), it
    clean(b)


@cocotb.test()
async def test_uart_uf6_cts_rts(dut):
    b = await start(dut, 936, ["uart_tx", "uart_rx"], link=0, **{"uart_tx.s:CTS": 1, "uart_tx.s:BIT": 50,
                                                          "uart_tx.s:FRAC": 0, "uart_rx.s:RTS": 1,
                                                          "uart_rx.s:BIT": 23, "uart_rx.s:FRAC": 0})
    # host link at 16 clk per bit: a received 0x1B takes 320 clk per 230 clk character, the reply FIFO fills
    vals = [b.r.getrandbits(8) for _ in range(3)] + [0x1B] * 30 + [b.r.getrandbits(8) for _ in range(3)]
    s = ref.FlowSender(23, vals, b.now + 100)
    out = [b.r.getrandbits(8) for _ in range(6)]
    t_on = b.now + 1500
    off = (t_on + 750, t_on + 3250)                                  # CTS withdrawn inside the second character

    def partner(t, c):
        cts_off = t < t_on or off[0] <= t < off[1]
        return s.level(t, c.uo >> 1 & 1) << 7 | cts_off << 2, released(c)
    b.partner = partner
    t_sg = sg.now()
    b.send(0, out[:3])
    await b.run(int(t_on - b.now) - 4)
    assert b.rec["tx"] == []                                         # CTS high: nothing sent
    await b.run(600)
    b.send(0, out[3:])
    await until(b, lambda: len(b.stream(1)) >= len(vals) and b.now > off[1] + 3000, "characters")
    await b.run(800)
    assert b.stream(1) == vals, b.stream(1)
    sg.uart("uo0", out, t_sg, 1_000_000, label="TX with CTS")
    sg.uart("ui7", vals, t_sg, 50e6 / 23, label="RX with RTS")
    assert any(v == 1 for _, v in b.rec["p1"]), "RTS never went off"
    it = ref.line_items(b.rec["tx"], 50)
    assert [x[2] for x in it] == out and all(x[4] for x in it) and it[0][1] > t_on, it
    assert not [x for x in it if off[0] + 10 < x[1] < off[1]] and any(x[1] >= off[1] for x in it), it
    clean(b)


@cocotb.test()
async def test_uart_uf7_gap_idle_majority(dut):
    b = await start(dut, 937, ["uart_gap", "uart_maj"], **{
        "uart_gap.s:ENG": 0, "uart_gap.s:ORG": 0, "uart_gap.s:RXPIN": 6, "uart_gap.s:BAUD": 1000000,
        "uart_gap.s:IDLEB": 15, "uart_gap.s:PARITY": 3, "uart_maj.s:BAUD": 500000})
    g = ref.Seg(50, b.now + 80, 3)
    g.char(0x41).char(0x42, gap=3).char(0x43, bad_par=True).char(0x44, gap=22)
    vals = [0x5A, 0x00, 0xFF, 0xC3]
    m = UartSender(100.0, vals, t0=b.now + 90, gap=150)
    spike = m.starts[2] + 4.5 * 100 + 3                              # the middle sample of one data bit

    def partner(t, c):
        v = m.level(t) ^ (spike - 4 <= t < spike + 4)
        return v << 7 | g.level(t) << 6, released(c)
    b.partner = partner
    t_sg = sg.now()
    await b.run(int(max(g.t + 900, m.end + 300) - b.now))
    assert b.stream(0) == [0x41, 0x42, 0x43, ("ev", 2), ("ev", 3), 0x44, ("ev", 3)], b.stream(0)
    assert b.stream(1) == [0x5A, 0x00, 0xFF, ("ev", 5), 0xC3], b.stream(1)
    sg.uart("ui7", vals, t_sg, 500_000, label="spike on a mid-bit sample")
    t0, n = b.now + 100, len(b.stream(0))                            # the line held low for 40 bits
    b.partner = lambda t, c: (m.level(t) << 7 | (not t0 <= t < t0 + 2000) << 6, released(c))
    await b.run(3300)
    assert b.stream(0)[n:] == [0x00, ("ev", 2), ("ev", 1), ("ev", 3)], b.stream(0)[n:]
    clean(b)


@cocotb.test()
async def test_uart_uf8_mark_space(dut):
    b = await start(dut, 938, ["uart_tx", "uart_rx"], **{"uart_tx.s:PARITY": 4, "uart_tx.s:BAUD": 1000000,
                                                          "uart_rx.s:PARITY": 3, "uart_rx.s:BAUD": 1000000})
    vals = [0x00, 0xFF, 0x5A, 0x81]
    s = UartSender(50 * 1.015, [v | (k != 2) << 8 for k, v in enumerate(vals)], dbits=9, t0=b.now + 100, gap=50)
    b.partner = rxd(lambda t, c: s.level(t))
    t_sg = sg.now()
    b.send(0, vals)
    await b.run(int(s.end - b.now) + 400)
    assert b.stream(1) == [0x00, 0xFF, 0x5A, ("ev", 2), 0x81], b.stream(1)
    it = ref.line_items(b.rec["tx"], 50, 8, 1)
    assert [(x[2], x[3], x[4]) for x in it] == [(v, 0, True) for v in vals], it
    sg.uart("uo0", vals, t_sg, 1_000_000, parity="zero", label="space parity TX")
    sg.uart("ui7", [v | (k != 2) << 8 for k, v in enumerate(vals)], t_sg, 50e6 / 50.75, 9, label="parity bit as bit 8")
    clean(b)


@cocotb.test()
async def test_uart_uf9_sdi12_build(dut):
    # the SDI-12 build (inverted push-pull 7E1, released after the command) with the rate raised for simulation
    b = await start(dut, 939, ["uart_hd"], **{"uart_hd.s:BAUD": 1000000, "uart_hd.s:DBITS": 7, "uart_hd.s:PARITY": 1,
                                               "uart_hd.s:INV": 1, "uart_hd.s:OD": 0, "uart_hd.s:MARKB": 10})
    w = ref.Wire1(od=False, inv=True)
    b.partner = lambda t, c: (0x80, released(c) & 0xEF | (w.level(t, c) ^ 1) << 4)
    b.send(0, ul.sdi_command("0M!"))
    await until(b, lambda: ("ev", 6) in b.stream(0), "command sent")
    it = ref.line_items(b.rec["inv"], 50, 7, 1)
    assert it[0][0] == "brk" and "".join(chr(x[2]) for x in it[1:]) == "0M!" and not b.chip.uio_oe >> 4 & 1, it
    sg.uart("uio4", list(b"0M!"), sg.at(b, it[1][1] - 25), 1_000_000, 7, "even", family="SDI-12", label="command",
            opts=":invert_rx=yes")
    t_sg = sg.now()
    s = UartSender(50 * 0.99, [ord(x) for x in "003\r\n"], dbits=7, parity=1, t0=b.now + 400)
    w.ed = s.edges
    await b.run(int(s.end - b.now) + 200)
    assert ul.sdi_text(b.stream(0)) == "003\r\n", b.stream(0)
    sg.uart("uio4", list(b"003\r\n"), t_sg, 1_000_000, 7, "even", family="SDI-12", label="reply", opts=":invert_rx=yes")
    clean(b)


@cocotb.test()
async def test_uart_uf10_midi(dut):
    b = await start(dut, 940, ["uart_tx", "uart_rx"], **{"uart_tx.s:BAUD": 31250, "uart_rx.s:BAUD": 31250})
    b.partner = rxd(lambda t, c: c.uo & 1)
    enc = ul.MidiEncoder()
    msgs = [(0x90, 60, 100), (0x90, 64, 0)]
    wire = list(b"".join(enc.encode(m) for m in msgs))
    t_sg = sg.now()
    b.send(0, wire)
    await until(b, lambda: len(b.stream(1)) >= len(wire), "characters", 200000)
    assert ul.MidiParser().run(b.stream(1)) == msgs, b.stream(1)
    await b.run(2000)
    # note on with velocity 0 is a note off (MIDI 1.0), which is how the decoder names it
    sg.case("MIDI", "uart:rx=@uo0:baudrate=31250,midi", "midi=text-verbose:text-error",
            ["ch1 note %s %d %d" % ("on" if v else "off", n, v) for _, n, v in msgs], t_sg, parse="midi",
            tail=1_000_000, div=4)
    clean(b)


@cocotb.test()
async def test_uart_uf11_lin_roles(dut):
    # controller (uart_frm, LIN preset: break 13, delimiter 1) and listener (uart_brk BRKB 11) on one bus; the
    # second frame is a header only, answered by the partner
    b = await start(dut, 941, ["uart_frm", "uart_brk"], **{"uart_frm.s:BAUD": 1000000, "uart_brk.s:BAUD": 1000000,
                                                            "uart_brk.s:BRKB": 11})
    resp = [None]
    b.partner = rxd(lambda t, c: c.uo & 1 & (resp[0].level(t) if resp[0] else 1))
    d1 = [b.r.getrandbits(8) for _ in range(4)]
    t_sg = sg.now()
    b.send(0, ul.lin_frame(0x10, d1))
    await until(b, lambda: b.stream(0).count(("ev", 1)) == 1, "frame")
    await b.run(300)
    b.send(0, ul.lin_header(0x22))
    await until(b, lambda: b.stream(0).count(("ev", 1)) == 2, "header")
    d2 = ul.lin_response(0x22, [b.r.getrandbits(8), 0x00])
    s = ref.Seg(50, b.now + 100)
    for v in d2:
        s.char(v)
    resp[0] = s
    await b.run(int(s.t - b.now) + 600)
    want = [("ev", 3), 0x55, ul.lin_pid(0x10)] + ul.lin_response(0x10, d1) + [("ev", 3), 0x55, ul.lin_pid(0x22)] + d2
    assert b.stream(1) == want, (b.stream(1), want)
    lin = []
    for pid, rsp in ((ul.lin_pid(0x10), ul.lin_response(0x10, d1)), (ul.lin_pid(0x22), d2)):
        lin += ["id %02X ok" % (pid & 63)] + rsp[:-1] + ["sum %02X" % rsp[-1]]
    sg.case("LIN", "uart:rx=@ui7:baudrate=1000000,lin", "lin=data:error:inline_error", lin, t_sg, parse="lin",
            tail=100_000, label="controller frame + partner response")
    ref.frm_check([(13, [0x55, ul.lin_pid(0x10)] + ul.lin_response(0x10, d1)), (13, [0x55, ul.lin_pid(0x22)])],
                  b.rec["tx"], b.rec["p1"], 50, tight=False)
    clean(b)
