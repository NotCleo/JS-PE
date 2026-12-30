# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Family 11 (docs/spec/programs/f11_design.md), RTL == ISS every clock. Y4 HX711 reader <-> emulator,
# Y10 MAX7219 chain on spi_ctrl.s (WL 16), Y11 TM1637 <-> model,
# Y12 step / direction with ESTOP,
# Y8 S/PDIF 48 kHz streamed over the host link at B = 4, Y3 SSI / BiSS-C master <-> encoder emulator,
# Y13 Profibus-DP responder at 1.5 Mbaud, host link B = 16, Y14 UPDI programmer <-> target emulator at 225 kbaud,
# Y15 SWIM low speed (entry, SRST, WOTF, ROTF, NACK, parity) <-> target model, Y16 SWIM high speed,
# Y17 SD card SPI mode: init at 400 kHz, 512-byte read and write at 6.25 MHz, host link B = 16.
# Y18 J1850 VPW (CLK_HZ 3125000: the timer counts of the 50 MHz build), Y19 J1850 PWM: both engines against a
# partner node: transmit + echo, arbitration lost, in-frame response sent, break.
# Not run with GATES=yes (program-only).

import importlib.util
import os

import cocotb

from test_extras import img, start, expect, clean, GL, PROG           # noqa: E402 (sets sys.path)
from edge_delay import SLACK                                          # noqa: E402
from jspe_asm import Assembler                                       # noqa: E402
import f11_layers as fl                                              # noqa: E402
import extras_models as xm                                           # noqa: E402
import sigrok_hook as sg                                             # noqa: E402
from f11_models import Tm1637, Max7219, MAX7219_MIN, stepdir_pulses, spdif_decode, spdif_check, pb_line  # noqa: E402
from f11_models import SwimDevice, SdCard                          # noqa: E402
from f11_models import VpwNode, PwmNode, vpw_decode, pwm_decode, j1850_crc     # noqa: E402


def sw_uart_family():
    # sw/tests/test_uart_family.py: test/ has a module of the same name
    path = os.path.join(os.path.dirname(__file__), "..", "sw", "tests", "test_uart_family.py")
    spec = importlib.util.spec_from_file_location("sw_uart_family", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.Seg, m.line_items


def wire_cross(t, c):
    return 0x80 | (c.uo >> 6 & 1) << 5 | (c.uo >> 7 & 1) << 6, 0xFF   # uo_out[6] -> ui_in[5], uo_out[7] -> ui_in[6]


@cocotb.test(skip=GL)
async def test_y4_hx711(dut):
    b = await start(dut, 1104, img(("hx711", {}), ("hx711_dev", {})), wire_cross)
    b.send(1, fl.hx_emu_bytes(-123456))
    b.send(0, fl.hx_read("B", 32))
    got = await expect(b, 0, 4)
    assert fl.hx_value(got) == -123456 and got[3] == ("ev", 1), got
    assert await expect(b, 1, 1) == [26]
    b.send(0, fl.HX_DOWN)
    assert (await expect(b, 0, 5))[4] == ("ev", 3)
    b.send(1, fl.hx_emu_bytes(99))                                    # discarded: the part is powered down
    assert (await expect(b, 1, 2))[1] == ("ev", 1)
    b.send(1, fl.hx_emu_bytes(0x654321))
    b.send(0, fl.hx_read())
    got = (await expect(b, 0, 9))[5:]
    assert fl.hx_value(got) == 0x654321, got
    clean(b)


@cocotb.test(skip=GL)
async def test_y10_max7219(dut):
    b = await start(dut, 1110, img(("spi_ctrl", {"WL": 16, "SMP": 4})))
    t0 = b.now
    t_sg = sg.now()
    n = 0
    sent = []
    for f in fl.max_init(2, intensity=3) + [fl.max_frame(1, [0xA5, 0x3C])]:
        sent += [f[1 + 2 * i] | f[2 + 2 * i] << 8 for i in range(f[0])]
        b.send(0, f)
        n += 2 * f[0]
        await expect(b, 0, n)
    await b.run(300)
    m = Max7219(2)
    m.feed(b.chip, t0)
    assert m.regs[0] == {15: 0, 11: 7, 9: 0, 10: 3, 12: 1, 1: 0xA5} and m.regs[1][1] == 0x3C, m.regs
    assert all(m.min[k] >= v for k, v in MAX7219_MIN.items()), m.min
    # `max7219` reads the first 16 bits of each frame (the far device) and warns on the rest; `spi` checks every word
    seen = []
    for t in ("Display test: off", "Scan limit: 8", "Decode: 0b00000000", "Intensity: 3", "Shutdown: off",
              "Digit 1: 3C"):
        seen += [t, "Overlong write"]
    sg.case("MAX7219", "spi:clk=@uio3:mosi=@uio1:cs=@uio0,max7219", "spi=warnings,max7219=register:digit:warnings", seen, t_sg,
            parse="text", label="init and one digit, far device of a chain of 2")
    sg.spi(sent, None, t_sg, 0, wl=16, family="MAX7219", label="every 16-bit word of the chain")
    clean(b)


@cocotb.test(skip=GL)
async def test_y11_tm1637(dut):
    m = Tm1637(key=0xF7)
    b = await start(dut, 1111, img(("tm1637", {"Q": 25})), m.inputs)
    b.send(0, fl.tm_display([0x3F, 0x06, 0x5B, 0x4F]) + fl.tm_keys())
    got = await expect(b, 0, 5)
    assert got == [("ev", 1)] * 3 + [0xF7, ("ev", 1)], got
    assert m.ram[:4] == [0x3F, 0x06, 0x5B, 0x4F] and m.display == (1, 7)
    m.nack_at = 2
    b.send(0, fl.tm_write(0xC0, 1, 2))
    assert (await expect(b, 0, 6))[5] == ("ev", 2)
    clean(b)


@cocotb.test(skip=GL)
async def test_y12_stepdir(dut):
    st = {"n": 0, "prev": 0, "stop": 0}

    def wire(t, c):
        v = c.uo >> 6 & 1
        st["n"] += v and not st["prev"]
        st["prev"] = v
        return 0x80 | int(st["n"] >= st["stop"] > 0) << 6, 0xFF
    b = await start(dut, 1112, img(("stepdir", {"PRE": 0, "PULSE_NS": 1000})), wire)
    t0 = b.now
    t_sg = sg.now()
    b.send(0, fl.step_move(1, 5, 781250, pre=0, pulse_ns=1000))      # the shortest period: 64 clk
    assert await expect(b, 0, 1) == [("ev", 1)]
    b.send(0, fl.step_move(0, 3, 100000, pre=0, pulse_ns=1000))
    await expect(b, 0, 2)
    st["stop"] = st["n"] + 2
    b.send(0, fl.step_move(1, 9, 100000, pre=0, pulse_ns=1000))
    got = await expect(b, 0, 5)
    assert fl.step_left(got[2:4]) == 7 and got[4] == ("ev", 2), got
    st["stop"] = 0                                                     # released: still latched
    b.send(0, fl.step_move(1, 4, 100000, pre=0, pulse_ns=1000))
    got = (await expect(b, 0, 8))[5:]
    assert fl.step_left(got[:2]) == 4 and got[2] == ("ev", 2), got
    b.send(0, fl.step_move(1, 2, 100000, pre=0, pulse_ns=1000, rearm=True))
    assert (await expect(b, 0, 9))[8] == ("ev", 1)
    p, _ = stepdir_pulses(b.chip, t0=t0)
    assert [x[2] for x in p] == [1] * 5 + [0] * 3 + [1] * 4 and {x[1] - x[0] for x in p} == {50}, p
    assert [y[0] - x[0] for x, y in zip(p[:5], p[1:5])] == [64] * 4
    # the position is printed when the next step arrives, so the 12th pulse is not printed
    sg.case("Step / direction", "stepper_motor:step=@uo6:dir=@uo7", "stepper_motor=position",
            ["%d steps" % k for k in (1, 2, 3, 4, 5, 4, 3, 2, 3, 4, 5)], t_sg, parse="text")
    clean(b)


@cocotb.test(skip=GL)
async def test_y8_spdif(dut):
    b = await start(dut, 1108, img(("spdif_tx", {})))
    t0 = b.now
    smp = [(0x123456 * k & 0xFFFFFF, 0xFEDC00 ^ k << 8) for k in range(24)]
    t_sg = sg.now()
    b.send(0, list(fl.spdif_stream(smp)))
    assert await expect(b, 0, 1) == [("ev", 1)]
    await b.run(400)
    frames, jitter, ui = spdif_decode([t for t, _ in xm.uo_changes(b.chip, 6, t0=t0)], 50e6 / 6144000)
    assert spdif_check(frames)[0] == smp and 0.8 < jitter * ui < 1.01, (jitter, ui)
    # window from the first edge of the stream: `spdif` learns the three pulse widths from the first edges
    first = xm.uo_changes(b.chip, 6, t0=t0)[0][0]
    # the first subframe goes into learning the widths and the last needs a following edge: 46 of 48 are printed
    flat = [v for pair in smp for v in pair]
    sg.case("S/PDIF", "spdif:data=@uo6", "spdif=samples", ["Audio 0x%x" % v for v in flat[1:47]], sg.at(b, first) - 5,
            parse="text", label="46 of 48 subframes")
    b.send(0, list(fl.spdif_stream(smp))[:2 + 4 * 3])                 # the host is late at a subframe end
    assert await expect(b, 0, 2) == [("ev", 1), ("ev", 2)]
    clean(b)


@cocotb.test(skip=GL)
async def test_y3_ssi_biss(dut):
    b = await start(dut, 1103, img(("ssi", {}), ("ssi_enc", {})), wire_cross)
    n = 0
    for k, (frame, cmd) in enumerate(((fl.ssi_emu(0x2ABCDE5, 26, gray=True), fl.ssi_read(26)),
                                      (fl.biss_emu(0x155AA33, 26, warning=True), fl.biss_read(26)))):
        b.send(1, frame[:2])                                          # H_RDY: the command must not wait behind data
        b.send(0, cmd)
        b.send(1, frame[2:])
        got = (await expect(b, 0, n + 7))[n:]
        n += 7
        assert got[-1] == ("ev", 1), got
        if k == 0:
            assert fl.ssi_value(got, 26, gray=True) == 0x2ABCDE5, got
        else:
            assert fl.biss_parse(got, 26) == (0x155AA33, False, True, 0, True), got
        assert (await expect(b, 1, k + 1))[k] == ("ev", 1)
    b.send(0, fl.ssi_read(12))                                        # no frame queued: SLO stays high
    assert (await expect(b, 0, n + 1))[n] == ("ev", 5)
    clean(b)


@cocotb.test(skip=GL)
async def test_y13_profibus(dut):
    # request on RXD, the response goes out as soon as the host has the telegram: T_SDR, no gap over 60 characters
    Seg, line_items = sw_uart_family()
    bit = 50e6 / 1500000
    st = {"seg": None}

    def wire(t, c):
        return 0x60 | (st["seg"].level(t) if st["seg"] else 1) << 7, 0xFF
    rx_d, tx_d = fl.pb_rx_defs(1500000), fl.pb_tx_defs(1500000, master=False)
    b = await start(dut, 1107, img(("uart_frm", tx_d), ("uart_gap", rx_d)), wire)
    await b.set_link(0)
    t0 = b.now
    req = fl.pb_sd2(8, 2, 0x7D, [1, 2, 3, 4])
    rsp = fl.pb_sd2(2, 8, 0x08, [(7 * k + 0x1B) & 255 for k in range(51)])
    t_sg = sg.now()
    s = st["seg"] = Seg(bit, b.now + 200, parity=1)
    for v in req:
        s.char(v)
    got = await expect(b, 1, len(req))
    known = b.now
    assert fl.PbRx().feed(got) == [(True, ("SD2", 8, 2, 0x7D, [1, 2, 3, 4]))], got
    b.send(0, fl.pb_send(rsp))
    assert await expect(b, 0, 1) == [("ev", 1)]
    await b.run(300)
    line = [x for x in xm.uo_changes(b.chip, 0, 1, t0=t0)]
    out = pb_line(line_items(line, bit, 8, 1), bit)
    assert [o[2] for o in out] == [rsp]
    tsdr, host = (out[0][1] - s.ends[-1]) / bit, (known - s.ends[-1]) / bit
    cocotb.log.info("T_SDR %.1f bit, telegram complete on the host %.1f bit after the request", tsdr, host)
    assert 11 <= tsdr <= 150
    sg.uart("ui7", req, t_sg, 1500000, parity="even", family="Profibus-DP (UART)", label="SD2 request")
    sg.uart("uo0", rsp, t_sg, 1500000, parity="even", family="Profibus-DP (UART)", label="SD2 response")
    s = st["seg"] = Seg(bit, b.now + 40 * bit, parity=1)             # SYN, then a gap inside the next telegram
    for k, v in enumerate(fl.pb_sd1(8, 2, 0x49)):
        s.char(v, gap=6 if k == 3 else 0)
    n = len(b.stream(1))
    await b.run(int(s.t - b.now + 45 * bit))
    got = b.stream(1)[n - 1:] if b.stream(1)[n - 1] in (("ev", 4), ("ev", 5)) else b.stream(1)[n:]
    assert ("ev", 6) in got and ("error", "gap") in [g[1] for g in fl.PbRx().feed(got)], got
    clean(b)


@cocotb.test(skip=GL)
async def test_y14_updi(dut):
    # engine 0 programmer on uio[4], engine 1 uart_hd + UpdiTarget on uio[7], one open-drain wire
    src = open(os.path.join(PROG, "uart_hd.s")).read()
    defs = {"uart_hd.s:%s" % k: str(v) for k, v in fl.updi_defs(225000).items()}
    defs.update({"uart_hd2.s:%s" % k: str(v) for k, v in fl.updi_defs(225000, pin2=True).items()})
    defs.update({"uart_hd2.s:ENG": "1", "uart_hd2.s:ORG": "96"})
    image = Assembler([("uart_hd.s", src), ("uart_hd2.s", src)], defs).run()
    image.clk = None

    def wire(t, c):
        low = any(c.uio_oe >> p & 1 and not c.uio_out >> p & 1 for p in (4, 7))
        return 0xE0, 0x6F if low else 0xFF
    b = await start(dut, 1101, image, wire)
    tgt = fl.UpdiTarget()
    seen = [0]

    wire_bytes = []

    async def go(rec, want):
        n = len(b.stream(0))
        wire_bytes.extend(rec[2:])
        b.send(0, rec)
        t0 = b.now
        while len(b.stream(0)) < n + want:
            assert b.now - t0 < 200000, b.stream(0)[n:]
            await b.run(200)
            new = b.stream(1)[seen[0]:]
            seen[0] += len(new)
            for reply in tgt.feed([x for x in new if x != ("ev", 6)]):
                wire_bytes.extend(reply[2:])
                b.send(1, reply)
        await b.run(900)
        return b.stream(0)[n:]
    assert await go(fl.updi_break(225000), 1) == [("ev", 6)]
    del wire_bytes[:]
    t_sg = sg.now()
    assert await go(fl.updi_ldcs(0), 2) == [("ev", 6), 0x30]
    assert await go(fl.updi_sts(0x3F00), 2) == [("ev", 6), fl.UPDI_ACK]
    assert await go(fl.updi_frame([0x1B]), 2) == [("ev", 6), fl.UPDI_ACK]
    assert await go(fl.updi_lds(0x3F00), 2) == [("ev", 6), 0x1B]
    assert await go(fl.updi_key("nvmprog"), 1) == [("ev", 6)]
    await b.run(3000)
    for reply in tgt.feed([x for x in b.stream(1)[seen[0]:] if x != ("ev", 6)]):
        b.send(1, reply)
    assert tgt.mem == {0x3F00: 0x1B} and tgt.keys == [b"NVMProg "] and not tgt.errors
    sg.uart("uio4", wire_bytes, t_sg, 225000, parity="even", family="UPDI (UART)", label="both directions, one wire",
            opts=":stop_bits=2.0")
    clean(b)


@cocotb.test(skip=GL)
async def test_y15_swim(dut):
    # entry with the pulse times scaled to 20 us (the 500 us ones run in the ISS)
    d = SwimDevice(h1=20.0, ack_delay=1.0, gap=2.0)
    b = await start(dut, 1102, img(("swim", {"H1US": 20})), d.inputs)
    b.send(0, fl.SWIM_ENTRY)
    got = await expect(b, 0, 3)
    assert d.entered and got[2] == ("ev", 1) and abs(fl.swim_sync_clocks(got) - 800) <= 8, got
    n = 3

    async def go(rec, want):
        nonlocal n
        b.send(0, rec)
        got = (await expect(b, 0, n + len(want)))[n:]
        n += len(want)
        assert got == want, (got, want, d.violations)
        await b.run(600)
    await go(fl.swim_srst(), [("ev", 1)])
    d.nack = 1
    await go(fl.swim_wotf(0x7F80, [0x1B, 0xA5, 0x00]), [("ev", 1)])
    d.badpar = 1
    await go(fl.swim_rotf(0x7F80, 3), [("ev", 4), 0x1B, 0xA5, 0x00, ("ev", 1)])
    d.mute = True
    await go(fl.swim_srst(), [("ev", 3)])
    assert d.resets == 2 and not d.violations, d.violations          # the muted target still took the SRST
    d.mute, d.badpar = False, 5                                      # reply NACK limit, then a communication reset
    await go(fl.swim_rotf(0x7F80, 1), [("ev", 4)] * 5 + [("ev", 2)])
    b.send(0, fl.SWIM_RESET)
    got = (await expect(b, 0, n + 3))[n:]
    n += 3
    assert got[2] == ("ev", 1) and d.comm_resets == 1 and abs(fl.swim_sync_clocks(got) - 800) <= 8, got
    assert all(v[0] == "both drive" for v in d.violations), d.violations
    del d.violations[:]
    await go(fl.swim_srst(), [("ev", 1)])
    assert d.resets == 3 and not d.violations, d.violations
    clean(b)


@cocotb.test(skip=GL)
async def test_y16_swim_hs(dut):
    d = SwimDevice(hs=True, entered=True, ack_delay=0.5, gap=1.0, rate=1.03)
    b = await start(dut, 1122, img(("swim", {"HS": 1})), d.inputs)
    b.send(0, fl.swim_wotf(0x5000, [0xFF, 0x00, 0x5A, 0xC3]))
    assert await expect(b, 0, 1) == [("ev", 1)]
    b.send(0, fl.swim_rotf(0x5000, 4))
    assert (await expect(b, 0, 6))[1:] == [0xFF, 0x00, 0x5A, 0xC3, ("ev", 1)], d.violations
    await b.run(300)
    assert not d.violations, d.violations
    clean(b)


@cocotb.test(skip=GL)
async def test_y17_sd(dut):
    block = bytes((7 * k + (k >> 8) + 0x1B) & 255 for k in range(512))
    card = SdCard(blocks={5: block}, td=2.0 - SLACK, acmd=1, busy=40)
    b = await start(dut, 1109, img(("sd_spi", {})), card.inputs)
    n = 0

    async def go(rec, want=None, count=None):
        nonlocal n
        b.send(0, rec)
        count = len(want) if want is not None else count
        got = (await expect(b, 0, n + count, limit=600000))[n:]
        n += count
        assert want is None or got == want, (got, want, card.errors)
        return got
    t_sg = sg.now()
    ok = ("ev", 1)
    await go(fl.sd_clocks(10), [ok])
    await go(fl.sd_cmd(0), [1, ok])
    await go(fl.sd_cmd(8, 0x1AA, 4), [1, 0, 0, 1, 0xAA, ok])
    for r1 in (1, 0):
        await go(fl.sd_cmd(55), [1, ok])
        await go(fl.sd_cmd(41, 0x40000000), [r1, ok])
    await go(fl.sd_cmd(58, 0, 4), [0, 0xC0, 0xFF, 0x80, 0, ok])
    assert card.min_init_period >= 124.9
    sg.case("SD card (SPI)", "spi:clk=@uio3:miso=@uio2:mosi=@uio1:cs=@uio0,sdcard_spi",
            "spi=warnings,sdcard_spi=" + ":".join("%s" % c for c in ("cmd0", "cmd8", "cmd55", "acmd41", "cmd58", "acmd1")),   # acmd1: where R1 lands
            [t for cmd, r1 in (("CMD0 (GO_IDLE_STATE): Reset the SD card", 1), ("CMD8: 48 00 00 01 aa 87", 1),
                               ("CMD55 (APP_CMD): Next command is an application-specific command", 1),
                               ("ACMD41 (SD_SEND_OP_COND): Send HCS info and activate the card init process", 1),
                               ("CMD55 (APP_CMD): Next command is an application-specific command", 1),
                               ("ACMD41 (SD_SEND_OP_COND): Send HCS info and activate the card init process", 0),
                               ("CMD58: 7a 00 00 00 00 fd", 0)) for t in (cmd, "R1: 0x%02x" % r1)],
            t_sg, parse="text", label="init at 400 kHz")
    b.send(0, fl.sd_speed(8))
    await b.run(2000)
    await b.set_link(0)
    n = len(b.stream(0))
    await go(fl.sd_cmd(17, 5, keep=True), [0, ok])
    t0 = b.now
    got = await go(fl.sd_read(), count=513)
    t_read = b.now - t0
    assert got == list(block) + [ok]
    data = bytes((11 * k ^ 0x5A) & 255 for k in range(512))
    await go(fl.sd_cmd(24, 9, keep=True), [0, ok])
    t0 = b.now
    await go(fl.sd_write(data), [ok])
    t_write = b.now - t0
    assert card.blocks[9] == data
    cocotb.log.info("512-byte block at link B = 16: read %d clk (%.0f kB/s), write %d clk (%.0f kB/s)",
                    t_read, 512 * 50000 / t_read, t_write, 512 * 50000 / t_write)
    card.bad_crc = True
    await go(fl.sd_cmd(17, 9, keep=True), [0, ok])
    assert (await go(fl.sd_read(), count=513))[-1] == ("ev", 4)
    assert not card.errors, card.errors
    clean(b)


async def j1850_session(dut, seed, name, defs, node, k, decode, us, long_nb):
    # k: us of bus time per VPW-sized step (PWM symbols are about a quarter as long)
    log = []

    def wire(t, c):
        act = node.drive(t) == 0 or c.uo >> 6 & 1
        node.observe(t, 0 if act else 1)
        log.append((t, 0 if act else 1))
        return 0xA0 | int(act) << 6, 0xFF
    b = await start(dut, seed, img((name, defs)), wire, idle=0xA0)

    async def run(d):
        await b.run(int(d * k * us))

    def frame(d):
        return list(d) + [j1850_crc(d)]

    def rx():
        return fl.j1850_rx([0x100 | x[1] if isinstance(x, tuple) else x for x in b.stream(1)])
    await run(600)
    b.send(0, fl.j1850_frame([0x68, 0x6A]))
    await run(3500)
    node.send(frame([0x48, 0x6B]), b.now)                             # a foreign frame, answered by the chip
    await run(1200)
    b.send(0, fl.j1850_response([0x10], long_nb=long_nb))
    await run(3800)
    node.join = 0.0                                                   # the node wins the arbitration
    node.send(frame([0x08]))
    b.send(0, fl.j1850_frame([0x68]))
    await run(3500)
    node.join = None
    b.send(0, fl.J_BREAK)
    await run(1500)
    await expect(b, 0, 4)
    assert b.stream(0) == [("ev", 1), ("ev", 1), ("ev", 2), ("ev", 1)], b.stream(0)
    got = rx()
    resp = {"response": [0x10], "long_nb": long_nb}
    assert got[:3] == [{"data": [0x68, 0x6A], "crc_ok": True}, dict({"data": [0x48, 0x6B], "crc_ok": True}, **resp),
                       {"data": [0x08], "crc_ok": True}] and got[3] == {"error": "break"}, got
    wires = decode(log, us)
    assert [w[0] for w in wires] == ["frame", "frame", "frame", "brk"], wires
    node.send(frame([0x48, 0x6B]), b.now)                             # cut frame: the queued response is dropped
    await run(1200)
    b.send(0, fl.j1850_response([0x10]))
    await run(100)
    node.sym = node.bits = None
    node.out = 0
    await run(1500)
    await expect(b, 0, 5)
    n = len(b.stream(1))
    node.send(frame([0x68]), b.now)                                   # another node answers: a late command is dropped
    node.respond(frame([0x33]))
    await expect(b, 1, n + 3)
    await run(60)
    b.send(0, fl.j1850_response([0x10]))
    await run(3500)
    assert b.stream(0)[4:] == [("ev", 5), ("ev", 5)], b.stream(0)
    assert rx()[-1] == {"data": [0x68], "crc_ok": True, "response": frame([0x33]), "long_nb": False}, rx()
    clean(b)


@cocotb.test(skip=GL)
async def test_y18_j1850_vpw(dut):
    await j1850_session(dut, 1118, "j1850_vpw", {"CLK_HZ": 3125000, "PRE": 0}, VpwNode(3.125), 1.0, vpw_decode,
                        3.125, True)


@cocotb.test(skip=GL)
async def test_y19_j1850_pwm(dut):
    await j1850_session(dut, 1119, "j1850_pwm", {}, PwmNode(50.0), 0.25, pwm_decode, 50.0, False)
