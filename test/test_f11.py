# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Family 11 (docs/spec/programs/f11_design.md), RTL == ISS every clock. Y4 HX711 reader <-> emulator,
# Y10 MAX7219 chain on spi_ctrl.s (WL 16), Y11 TM1637 <-> model,
# Y12 step / direction with ESTOP,
# Y8 S/PDIF 48 kHz streamed over the host link at B = 4, Y3 SSI / BiSS-C master <-> encoder emulator,
# Y13 Profibus-DP responder at 1.5 Mbaud, host link B = 16, Y14 UPDI programmer <-> target emulator at 225 kbaud.
# Not run with GATES=yes (program-only).

import importlib.util
import os

import cocotb

from test_extras import img, start, expect, clean, GL, PROG           # noqa: E402 (sets sys.path)
from jspe_asm import Assembler                                       # noqa: E402
import f11_layers as fl                                              # noqa: E402
import extras_models as xm                                           # noqa: E402
from f11_models import Tm1637, Max7219, MAX7219_MIN, stepdir_pulses, spdif_decode, spdif_check, pb_line  # noqa: E402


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
    n = 0
    for f in fl.max_init(2, intensity=3) + [fl.max_frame(1, [0xA5, 0x3C])]:
        b.send(0, f)
        n += 2 * f[0]
        await expect(b, 0, n)
    await b.run(300)
    m = Max7219(2)
    m.feed(b.chip, t0)
    assert m.regs[0] == {15: 0, 11: 7, 9: 0, 10: 3, 12: 1, 1: 0xA5} and m.regs[1][1] == 0x3C, m.regs
    assert all(m.min[k] >= v for k, v in MAX7219_MIN.items()), m.min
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
    b.send(0, fl.step_move(1, 5, 781250, pre=0, pulse_ns=1000))      # the shortest period: 64 clk
    assert await expect(b, 0, 1) == [("ev", 1)]
    b.send(0, fl.step_move(0, 3, 100000, pre=0, pulse_ns=1000))
    await expect(b, 0, 2)
    st["stop"] = st["n"] + 2
    b.send(0, fl.step_move(1, 9, 100000, pre=0, pulse_ns=1000))
    got = await expect(b, 0, 5)
    assert fl.step_left(got[2:4]) == 7 and got[4] == ("ev", 2), got
    p, _ = stepdir_pulses(b.chip, t0=t0)
    assert [x[2] for x in p] == [1] * 5 + [0] * 3 + [1] * 2 and {x[1] - x[0] for x in p} == {50}, p
    assert [y[0] - x[0] for x, y in zip(p[:5], p[1:5])] == [64] * 4
    clean(b)


@cocotb.test(skip=GL)
async def test_y8_spdif(dut):
    b = await start(dut, 1108, img(("spdif_tx", {})))
    t0 = b.now
    smp = [(0x123456 * k & 0xFFFFFF, 0xFEDC00 ^ k << 8) for k in range(24)]
    b.send(0, list(fl.spdif_stream(smp)))
    assert await expect(b, 0, 1) == [("ev", 1)]
    await b.run(400)
    frames, jitter, ui = spdif_decode([t for t, _ in xm.uo_changes(b.chip, 6, t0=t0)], 50e6 / 6144000)
    assert spdif_check(frames)[0] == smp and 0.8 < jitter * ui < 1.01, (jitter, ui)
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

    async def go(rec, want):
        n = len(b.stream(0))
        b.send(0, rec)
        t0 = b.now
        while len(b.stream(0)) < n + want:
            assert b.now - t0 < 200000, b.stream(0)[n:]
            await b.run(200)
            new = b.stream(1)[seen[0]:]
            seen[0] += len(new)
            for reply in tgt.feed([x for x in new if x != ("ev", 6)]):
                b.send(1, reply)
        await b.run(900)
        return b.stream(0)[n:]
    assert await go(fl.updi_break(225000), 1) == [("ev", 6)]
    assert await go(fl.updi_ldcs(0), 2) == [("ev", 6), 0x30]
    assert await go(fl.updi_sts(0x3F00), 2) == [("ev", 6), fl.UPDI_ACK]
    assert await go(fl.updi_frame([0x1B]), 2) == [("ev", 6), fl.UPDI_ACK]
    assert await go(fl.updi_lds(0x3F00), 2) == [("ev", 6), 0x1B]
    assert await go(fl.updi_key("nvmprog"), 1) == [("ev", 6)]
    await b.run(3000)
    for reply in tgt.feed([x for x in b.stream(1)[seen[0]:] if x != ("ev", 6)]):
        b.send(1, reply)
    assert tgt.mem == {0x3F00: 0x1B} and tgt.keys == [b"NVMProg "] and not tgt.errors
    clean(b)
