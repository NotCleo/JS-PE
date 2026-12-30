# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Extras family (docs/spec/programs/extras_design.md), RTL == ISS every clock, at least one case per matrix item 9.1-9.14:
# X1 1-Wire master <-> scripted device, X2 DHT22 reader <-> sensor, X3 DShot, X4 SK6812, X5 APA102, X6 IR TX -> IR RX,
# X7 PWM -> meter + PPM, X8 quadrature, X9 HC-SR04, X10 DALI, X11 HDMI-CEC, X12 SENT TX, X13 SENT RX, X14 Wiegand,
# X15 I2S duplex, X16 1-Wire no presence + overdrive ROM search, X17 / X18 DShot300 / 150, X19 IR RX decode of NEC,
# RC5 and RC6, X20 PPM decode + tachometer, X21 servo, X22 HDMI-CEC arbitration loss.
# Times are scaled through CLK_HZ where the protocol is slow. Not run with GATES=yes (program-only).

import os
import sys

import cocotb
from cocotb.clock import Clock
from cocotb.task import bridge, resume

from test_uart import Bench, GL, ROOT, PROG, MEM_WORDS                # noqa: E402 (sets sys.path)
from edge_delay import SLACK                                          # noqa: E402
from jspe_asm import Assembler                                       # noqa: E402
import extras_models as xm                                           # noqa: E402
from models import ws2812_decode                                     # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "host"))
import extras_layers as xl                                           # noqa: E402
import measure                                                       # noqa: E402
import sigrok_hook as sg                                             # noqa: E402

OW = "onewire_link:owr=@%s%s"


def msbits(data):
    return [v >> (7 - i) & 1 for v in data for i in range(8)]


class Ex(Bench):
    wire = None

    def pads(self, t):
        ui, uio = self.wire(t + 1, self.chip)
        return ui & ~0x08 | self.hl.level(self.chip) << 3, uio


def img(*parts):
    # parts: (program, .equ overrides)
    srcs, defs = [], {}
    for name, d in parts:
        srcs.append((name + ".s", open(os.path.join(PROG, name + ".s")).read()))
        defs.update({"%s.s:%s" % (name, k): str(v) for k, v in d.items()})
    i = Assembler(srcs, defs).run()
    i.clk = None                                                      # scaled CLK_HZ builds run on the 50 MHz bench
    return i


async def start(dut, seed, image, wire=None, idle=0xE0):
    # random memory first, as on silicon; the partner wiring starts after the load
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    b = Ex(dut, seed)
    b.wire = lambda t, c: (idle, 0xFF)
    await b.reset()
    await b.sync()
    await b.set_link(2)
    for a in range(0, MEM_WORDS, 256):
        await b.wrmem(a, [b.r.getrandbits(16) for _ in range(256)])
    await b.load(image)
    await b.run(60)
    if wire is not None:
        b.wire = wire
    b.t_sg = sg.now()
    return b


async def expect(b, e, n, limit=200000):
    t0 = b.now
    while len(b.stream(e)) < n:
        assert b.now - t0 < limit, "stream %d: %s, waiting for %d entries" % (e, b.stream(e), n)
        await b.run(200)
    return b.stream(e)


def clean(b):
    assert b.notes() == [] and not any(g.ovr for g in b.chip.eng), (b.notes(), [g.ovr for g in b.chip.eng])


def one_wire(t, c):
    v = 0 if c.uio_oe & 0x90 else 1                                   # uio[4] and uio[7] open drain on one wire
    return 0xE0, 0xFF & ~0x90 | v << 4 | v << 7


def wire56(t, c):
    return 0x80 | (c.uo >> 6 & 3) << 5, 0xFF                          # uo_out[7:6] -> ui_in[6:5]


@cocotb.test(skip=GL)
async def test_x1_onewire(dut):
    b = await start(dut, 901, img(("onewire", {}), ("onewire_dev", {"ENG": 1, "OD": 1})), one_wire)
    b.send(0, xl.ow_timing(True) + xl.ow_reset(True))
    assert await expect(b, 0, 1) == [("ev", xl.OW_PRESENCE)]
    await expect(b, 1, 1)
    reply = [0x28, 0xA1]
    b.send(1, [0xFF] + reply)
    await b.run(400)
    b.send(0, xl.ow_write([0x33]) + xl.ow_read(2) + xl.ow_crc())
    got = await expect(b, 0, 5)
    assert got[1:] == [0x33] + reply + [xl.crc8_maxim([0x33] + reply)], got
    assert (await expect(b, 1, 4)) == [("ev", 1), 0x33] + reply
    sg.case("1-Wire", OW % ("uio4", ":overdrive=yes"), "onewire_link=reset:presence:bit",
            ["reset", "presence true", 0x33] + reply, b.t_sg, parse="ow", label="overdrive, master and device")
    clean(b)


@cocotb.test(skip=GL)
async def test_x2_dht22(dut):
    d = {"CLK_HZ": 1000000}
    b = await start(dut, 902, img(("dht", d), ("dht_dev", dict(d, ENG=1))), one_wire)
    b.send(1, xl.dht_frame(41.7, -12.3))
    await b.run(400)
    b.send(0, [0])
    assert xl.dht_parse(await expect(b, 0, 6)) == (41.7, -12.3)
    await b.run(500)
    sg.case("DHT22", "am230x:sda=@uio4", "am230x=humidity:temperature:checksum",
            ["Humidity: 41.7 %", "Temperature: -12.3 °C", "Checksum: OK"], b.t_sg, parse="text", scale=50,
            tail=10_000)
    clean(b)


@cocotb.test(skip=GL)
async def test_x3_dshot(dut):
    b = await start(dut, 903, img(("dshot", {})))
    t0 = b.now
    b.send(0, xl.dshot_word(1046))
    await b.run(3000)
    fr = xm.dshot_decode(xm.uo_changes(b.chip, 6, t0=t0), 600)
    assert len(fr) == 1 and fr[0][:3] == (1046, 0, True), fr
    clean(b)


@cocotb.test(skip=GL)
async def test_x4_sk6812(dut):
    b = await start(dut, 904, img(("ws2812", {"QUAD": 1})))
    b.ws_ch = []
    data = [0x00, 0xFF, 0x1B, 0x5A, 0x81, 0x7E, 0x01, 0x80]          # two GRBW LEDs
    b.send(0, data)
    await b.run(30000, lambda: len(b.ws_ch) >= 16 * len(data), "SK6812 bytes")
    await b.run(100)
    got, pulses = ws2812_decode(b.ws_ch, 22.5)
    assert got == data and all(p[1] in (15, 30) for p in pulses), (got, sorted({p[1] for p in pulses}))
    # 32-bit GRBW: compared bit by bit (the decoder's colour grouping is 24-bit)
    sg.case("SK6812", "rgb_led_ws281x:din=@uo2", "rgb_led_ws281x=bit", msbits(data), b.t_sg, parse="bits",
            tail=400_000)
    clean(b)


@cocotb.test(skip=GL)
async def test_x5_apa102(dut):
    b = await start(dut, 905, img(("apa102", {})))
    t0 = b.now
    leds = [(1, 2, 3), (200, 100, 50, 7), (255, 0, 128)]
    b.send(0, xl.apa102_frame(leds))
    await b.run(4000)
    got, _ = xm.apa102_frames(xm.apa102_decode(b.chip, t0=t0)[0], 3)
    assert got == [(31, 3, 2, 1), (7, 50, 100, 200), (31, 128, 0, 255)], got
    sg.case("APA102", "spi:clk=@uo6:mosi=@uo7", "spi=mosi-data:warnings",
            [0, 0, 0, 0] + [v for br, bl, gr, rd in got for v in (0xE0 | br, bl, gr, rd)], b.t_sg, contains=True)
    clean(b)


@cocotb.test(skip=GL)
async def test_x6_ir_tx_rx(dut):
    hz = 1000000
    demod = xm.IrDemod(6, 38000, hz / 1e6)
    image = img(("ir_tx", {"CLK_HZ": hz}), ("ir_rx", {"ENG": 1, "ORG": 40, "CLK_HZ": hz, "PRE": 0}))
    b = await start(dut, 906, image, lambda t, c: (0xA0 | demod.feed(t, c) << 6, 0xFF))
    b.send(0, xl.ir_stream(xl.ir_sony(1, 0x15), 38000, 3000))
    t0 = b.now
    while not any(isinstance(x, tuple) for x in b.stream(1)):
        assert b.now - t0 < 80000, b.stream(1)
        await b.run(500)
    fr = xl.ir_frames(b.stream(1), hz=hz, pre=0)
    got = xl.ir_decode(fr[0][0], 15)
    assert got["proto"] == "sony" and (got["address"], got["command"]) == (1, 0x15), got
    clean(b)


@cocotb.test(skip=GL)
async def test_x7_pwm_meter_ppm(dut):
    image = img(("pwm", {}), ("meter", {"ENG": 1, "ORG": 48, "MPIN": 5}),
                ("ppm", {"ENG": 2, "ORG": 80, "OPIN": 7, "CLK_HZ": 1000000}))
    b = await start(dut, 907, image, lambda t, c: (0x80 | (c.uo >> 6 & 1) << 5, 0xFF), idle=0x80)
    t0 = b.now
    b.send(0, xl.pwm_duty(370))
    b.send(2, xl.ppm_frame([1000, 1500], 5000, hz=1000000)[:4])
    await b.run(3000)
    t_sg = sg.now()
    await b.run(9000)
    sg.case("PWM", "pwm:data=@uo6", "pwm=duty-cycle", [37.0], t_sg, parse="levels", label="37 %")
    m = measure.meter(b.stream(1))[2:]
    assert m and all(abs(clk - (370 if lv else 630)) <= 1 for lv, clk, f in m), m[:4]
    p = xm.high_pulses(xm.uo_changes(b.chip, 7, t0=t0))
    assert len(p) == 2 and abs(p[0][2] - 1000) <= 20 and all(abs(x[1] - 300) <= 20 for x in p), p
    clean(b)


@cocotb.test(skip=GL)
async def test_x8_quadrature(dut):
    image = img(("quad_gen", {}), ("quad", {"ENG": 1, "ORG": 80}))
    b = await start(dut, 908, image, wire56, idle=0x80)
    b.send(0, xl.quad_cmd(20) + xl.quad_cmd(-6))
    await b.run(100 * 4 * 26 + 1500)
    b.send(1, [1])
    assert xl.quad_pos(await expect(b, 1, 2)) == 4 * 14
    # graycode prints a count only when the next edge arrives, so the final 56 is not printed: 0..80 up, then 79..57
    sg.case("Quadrature", "graycode:d0=@uo6:d1=@uo7", "graycode=count",
            [str(k) for k in list(range(4 * 20 + 1)) + list(range(4 * 20 - 1, 4 * 14, -1))], b.t_sg, parse="text",
            label="+20, -6 detents, every count")
    clean(b)


@cocotb.test(skip=GL)
async def test_x9_hcsr04(dut):
    d = {"CLK_HZ": 1000000, "PRE": 0}
    b = await start(dut, 909, img(("hcsr04", d), ("hcsr04_dev", dict(d, ENG=1))),
                    lambda t, c: (0x80 | (c.uo >> 6 & 1) << 5 | (c.uo >> 7 & 1) << 6, 0xFF), idle=0x80)
    b.send(1, xl.sr04_echo(1000.0, hz=1000000, pre=0))
    b.send(0, [1])
    us = xl.sr04_us(await expect(b, 0, 2), hz=1000000, pre=0)
    assert abs(us - 1000) <= 3 + SLACK, us                            # 1 us per clk here
    clean(b)


@cocotb.test(skip=GL)
async def test_x10_dali(dut):
    d = {"CLK_HZ": 500000, "PRE": 0}

    def bus(t, c):
        v = c.uo >> 6 & c.uo >> 7 & 1
        return 0x80 | v << 5 | v << 6, 0xFF
    b = await start(dut, 910, img(("dali", d), ("dali_gear", dict(d, ENG=1))), bus)
    b.send(0, xl.dali_forward(xl.dali_short(5), 0x90))
    assert xl.dali_commands(await expect(b, 1, 2)) == [(0x0B, 0x90)]
    b.send(1, [0xE7])
    assert xl.dali_answer(await expect(b, 0, 2)) == ("reply", 0xE7)
    await b.run(2000)
    sg.case("DALI", "dali:dali=@ui5", "dali=raw",
            ["Startbit: 1", "Raw data: %02X" % xl.dali_short(5), "Raw data: 90", "Startbit: 1", "Reply: E7"], b.t_sg,
            parse="text", scale=100, tail=20_000)
    clean(b)


@cocotb.test(skip=GL)
async def test_x11_cec(dut):
    d = {"CLK_HZ": 500000, "PRE": 0}
    b = await start(dut, 911, img(("cec_init", d), ("cec_fol", dict(d, ENG=1))), one_wire)
    b.send(0, xl.cec_message([0x04, 0x36]))
    assert xl.cec_status(await expect(b, 0, 2)) == ["ok", "ok"]
    assert xl.cec_receive(b.stream(1)) == [([0x04, 0x36], "ok")], b.stream(1)
    await b.run(2000)
    sg.case("HDMI-CEC", "cec:cec=@uio4", "cec=frames:warnings", ["04:36"], b.t_sg, parse="text", scale=100,
            tail=100_000)
    clean(b)


@cocotb.test(skip=GL)
async def test_x12_sent_tx(dut):
    b = await start(dut, 912, img(("sent_tx", {"TICK_NS": 2000})))
    t0 = b.now
    data = [1, 2, 3, 14, 15, 0]
    b.send(0, xl.sent_bytes(9, data))
    await b.run(30000)
    p = xm.sent_pulses(xm.uo_changes(b.chip, 6, t0=t0, init=1))
    ticks = [round(per / 100) for per, _ in p]
    assert ticks == [56] + [12 + v for v in [9] + data + [xm.sent_ref_crc(data)]], ticks
    clean(b)


@cocotb.test(skip=GL)
async def test_x13_sent_rx(dut):
    hz = 50000000                                                     # a 12-tick pulse needs >= 540 clk of work
    b = await start(dut, 913, img(("sent_rx", {})), idle=0xE0)
    frames = [(3, [8, 7, 6, 5, 4, 3], 0), (5, [15, 0, 15, 0, 1, 2], 6)]
    wave = [([s] + d + [xm.sent_ref_crc(d) ^ x], 20, f) for (s, d, x), f in zip(frames, (1.0, 1.15))]
    edges, end = xm.sent_edges(wave, b.now + 100.5, 3.0, us=hz / 1e6)
    w = xm.Wave(edges, 1)
    b.wire = lambda t, c: (0xA0 | w(t) << 6, 0xFF)
    await b.run(int(end - b.now) + 2000)
    got = xl.sent_frames(b.stream(0))
    assert got == [(3, frames[0][1], "ok"), (5, frames[1][1], "crc")], got
    clean(b)


@cocotb.test(skip=GL)
async def test_x14_wiegand(dut):
    d = {"CLK_HZ": 1000000, "PRE": 0}
    image = img(("wiegand_tx", dict(d, INTERVAL_US=100, PULSE_US=20)), ("wiegand_rx", dict(d, ENG=1, ORG=64, END_US=400)))
    b = await start(dut, 914, image, wire56)
    bits = xl.wiegand_26(0x5A, 1234)
    b.send(0, xl.wiegand_stream(bits))
    got = xl.wiegand_receive(await expect(b, 1, 6))
    assert got == [(bits, "ok")], got
    sg.case("Wiegand", "wiegand:d0=@uo6:d1=@uo7:bitwidth_ms=1", "wiegand=state",
            ["26 bits " + "".join(map(str, bits))], b.t_sg, parse="text", scale=50, tail=100_000)
    assert xl.wiegand_parse(got[0][0]) == {"bits": 26, "facility": 0x5A, "card": 1234, "parity_ok": True}
    clean(b)


@cocotb.test(skip=GL)
async def test_x15_i2s_duplex(dut):
    samples = [0x8001, 0x7FFE, 0x1234, 0xABCD, 0x0F0F, 0xF0F0, 0x5555, 0xAAAA]
    adc = [0xC3C3, 0x0001, 0xFFFF, 0x9876, 0x1357, 0x2468, 0x8000, 0x7FFF]
    codec = xm.I2sWire(adc)
    im = img(("i2s", {"DUPLEX": 1}))
    if SLACK:                                                         # the default slot map leaves no clock for SDIN (D645)
        im = Assembler([("i2s.s", open(os.path.join(PROG, "i2s.s")).read() + "\n.slots 0, 1, 0, 1\n")], {"DUPLEX": "1"}).run()
    b = await start(dut, 915, im, lambda t, c: (0xA0 | codec.feed(t, c) << 6, 0xFF))
    b.send(0, xl.i2s_pack(samples))
    rx = xl.i2s_unpack(await expect(b, 0, 16))
    words = [w for _, w in codec.words()]
    assert words[:7] == samples[:7], [hex(x) for x in words[:8]]
    assert rx[:6] == adc[:6] or rx[1:7] == adc[:6], [hex(x) for x in rx[:8]]
    for pad, exp, what in (("uo3", samples[:7], "to the codec"), ("ui6", adc[:6], "from the codec")):
        sg.case("I2S", "i2s:sck=@uo6:ws=@uo7:sd=@" + pad, "i2s=left:right", exp, b.t_sg, contains=True, label=what)
    assert b.notes() == []


@cocotb.test(skip=GL)
async def test_x16_onewire_no_presence_and_search(dut):
    hz = 50000000 if SLACK else 10000000                              # the host sends the timing: 5x fewer cycles
    bus = xm.OwBus([], 4, us=hz / 1e6)
    b = await start(dut, 916, img(("onewire", {})), bus.inputs, idle=0x08)

    async def exchange(cmds, n):
        k = len(b.stream(0))
        b.send(0, cmds)
        await (expect(b, 0, k + n) if n else b.run(600))
        await b.run(64)
        return list(b.stream(0)[k:k + n])
    await exchange(xl.ow_timing(False, hz), 0)
    assert await exchange(xl.ow_reset(False, hz), 1) == [("ev", xl.OW_NONE)]
    assert await exchange(xl.ow_read(1), 1) == [0xFF]
    roms = [xm.rom_code(0x28, 0x0000041A2B3C), xm.rom_code(0x10, 0x800000000001)]
    bus.devs = [xm.OwDevice(r, us=hz / 1e6) for r in roms]
    assert await exchange(xl.ow_reset(False, hz), 1) == [("ev", xl.OW_PRESENCE)]
    await exchange(xl.ow_write([0x3C]), 1)                            # overdrive skip ROM, then overdrive timing
    await exchange(xl.ow_timing(True, hz), 0)
    got = await bridge(xl.ow_search)(resume(exchange), True, hz=hz)
    assert sorted(got) == sorted(roms) and not bus.viol, (got, bus.viol[:4])
    seen = ["Reset/presence: false", "ROM command: 0xff 'unrecognized'", "Reset/presence: true",
            "ROM command: 0x3c 'Overdrive skip ROM'"]
    for r in got:
        seen += ["Reset/presence: true", "ROM command: 0xf0 'Search ROM'",
                 "ROM: 0x%016x" % int.from_bytes(bytes(r), "little")]
    sg.case("1-Wire", OW % ("uio4", "") + ",onewire_network", "onewire_network=text", seen, b.t_sg, parse="text",
            scale=5, label="ROM search, 2 devices")
    clean(b)


async def dshot_case(dut, seed, rate):
    b = await start(dut, seed, img(("dshot", {"RATE": rate})))
    t0 = b.now
    b.send(0, xl.dshot_word(1046) + xl.dshot_word(48, 1))
    await b.run(2 * 20 * 50000 // rate + 1000)
    fr = xm.dshot_decode(xm.uo_changes(b.chip, 6, t0=t0), rate)
    assert [f[:3] for f in fr] == [(1046, 0, True), (48, 1, True)], fr
    clean(b)


@cocotb.test(skip=GL)
async def test_x17_dshot300(dut):
    await dshot_case(dut, 917, 300)


@cocotb.test(skip=GL)
async def test_x18_dshot150(dut):
    await dshot_case(dut, 918, 150)


@cocotb.test(skip=GL)
async def test_x19_ir_rx_nec_rc5_rc6(dut):
    hz = 1000000
    demod = xm.IrDemod(6, 38000, hz / 1e6)
    image = img(("ir_tx", {"CLK_HZ": hz}), ("ir_rx", {"ENG": 1, "ORG": 40, "CLK_HZ": hz, "PRE": 0}))
    b = await start(dut, 919, image, lambda t, c: (0xA0 | demod.feed(t, c) << 6, 0xFF))
    for env in (xl.ir_nec(0x59, 0x16), xl.ir_rc5(17, 0x0C, 1), xl.ir_rc6(0x27, 0x5C, 1)):
        b.send(0, xl.ir_stream(env, 38000, 12000))
    t_sg = sg.now()
    t0 = b.now
    while sum(isinstance(x, tuple) for x in b.stream(1)) < 3:
        assert b.now - t0 < 250000, b.stream(1)
        await b.run(1000)
    got = [xl.ir_decode(f[0], 15) for f in xl.ir_frames(b.stream(1), hz=hz, pre=0)]
    assert [(g["proto"], g["address"], g["command"]) for g in got] == [
        ("nec", 0x59, 0x16), ("rc5", 17, 0x0C), ("rc6", 0x27, 0x5C)], got
    # one window per frame: bursts of the carrier on uo6 separated by > 5000 clk (each decoder knows one protocol)
    edges = [t for t, _ in xm.uo_changes(b.chip, 6, t0=0)]
    starts = [t for p, t in zip([0] + edges, edges) if t - p > 5000 and t > t0 - 30000]
    ends = [t for t, n in zip(edges, edges[1:] + [edges[-1] + 10 ** 6]) if n - t > 5000 and t > starts[0]]
    assert len(starts) == 3 == len(ends), (starts, ends)
    win = [dict(t0=sg.at(b, s - 400), t1=sg.at(b, e + 2000), tail=100_000, parse="text", scale=50)
           for s, e in zip(starts, ends)]
    sg.case("IR NEC", "ir_nec:ir=@uo6:polarity=active-high:cd_freq=38000", "ir_nec=addr:cmd:warnings",
            ["Address: 0x59", "Command: 0x16"], **win[0])
    sg.case("IR RC5", "ir_rc5:ir=@ui6", "ir_rc5=address:command",
            ["Address: 17 (Radio tuner)", "Command: 12 (Standby)"], **win[1])
    sg.case("IR RC6", "ir_rc6:ir=@ui6", "ir_rc6=address:command", ["Address: 27", "Data: 5C"], **win[2])
    clean(b)


@cocotb.test(skip=GL)
async def test_x20_ppm_decode_and_tachometer(dut):
    hz = 2000000
    image = img(("ppm", {"CLK_HZ": hz}), ("meter", {"ENG": 1, "ORG": 48, "MPIN": 5, "PRE": 1}),
                ("freq", {"ENG": 2, "ORG": 80, "GATE": 4000}))
    b = await start(dut, 920, image, lambda t, c: (0x80 | (c.uo >> 6 & 1) << 5 | (t % 100 < 50), 0xFF), idle=0x80)
    frames = [[1000, 1500, 1200], [1100, 1900, 1300], [1000, 1500, 1200]]
    for f in frames:
        b.send(0, xl.ppm_frame(f, 7500, hz=hz))
    await b.run(48000)
    got = xl.ppm_decode(measure.meter(b.stream(1), pre=1), hz=hz)
    assert got and all(any(all(abs(a - x) <= 20 for a, x in zip(g, f)) and len(g) == 3 for f in frames) for g in got), got
    win = measure.freq(b.stream(2))
    assert len(win) >= 8 and all(abs(n - 40) <= 1 for n, lost in win), win
    assert abs(xl.rpm_from_freq(win[1][0], 4000 / 50e6, 20) - 1500000) <= 40000
    clean(b)


@cocotb.test(skip=GL)
async def test_x21_servo(dut):
    hz = 1000000
    b = await start(dut, 921, img(("pwm", {"PERIOD": 1250, "PRE": 1})))
    t0 = b.now
    b.send(0, xl.servo_us(1500, hz=hz))
    await b.run(85000)
    p = xm.high_pulses(xm.uo_changes(b.chip, 6, t0=t0))
    assert len(p) >= 2 and all(abs(h - 1500) <= 16 and (per is None or per == 20000) for _, h, per in p), p
    sg.case("Servo PWM", "pwm:data=@uo6", "pwm=duty-cycle", [7.5], b.t_sg, parse="levels", scale=50,
            label="1500 us in 20 ms")
    clean(b)


@cocotb.test(skip=GL)
async def test_x22_cec_arbitration_lost(dut):
    ms = 500.0
    m = xm.CecWatch(ms, addr=0)
    pull = [False]

    def line(t, c):
        # a second initiator with a lower address wins in the third bit of the first message
        other = len(m.msgs) == 1 and len(m.bits) == 2 and m.fall is not None and t - m.fall < 1.5 * ms
        low = xm.drives_low(c, 4) or pull[0] or other
        pull[0] = m.step(t, int(not low))
        return 0xE0, 0xEF if low or pull[0] else 0xFF
    b = await start(dut, 922, img(("cec_init", {"CLK_HZ": 500000, "PRE": 0})), line)
    b.send(0, xl.cec_message([0x40, 0x04, 0x01]) + xl.cec_message([0x40]))
    assert xl.cec_status(await expect(b, 0, 2, 150000)) == ["lost", "ok"], b.stream(0)
    clean(b)
