# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# SPI options (docs/spec/programs/spi_options_design.md), RTL == ISS every clock, one case per matrix item: SF1 3-wire
# controller and target, SF2 Microwire controller <-> 93C46 emulation, National frame and device, SF3 TI SSI, SF4 multi-CS, SF5
# daisy-chain device, SF6 32-bit words, SF7 active-high CS, SF8 dual read / write, SF9 serial flash.

import os
import sys

import cocotb
from cocotb.clock import Clock

from test_uart import Bench, ROOT, PROG, MEM_WORDS                    # noqa: E402 (sets sys.path)
from edge_delay import SLACK                                          # noqa: E402
from jspe_asm import Assembler                                       # noqa: E402
from spi_models import (Board, SpiDev, ThreeWireDev, DualDev, NsDev, SsiMaster, Master, Masters, MasterDev,  # noqa
                        bits_of, words_of)
from models import pad_levels, level_at                              # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "host"))
import spi_layers as sl                                              # noqa: E402
import sigrok_hook as sg                                             # noqa: E402


class SpiFam(Bench):
    def __init__(self, dut, seed, board):
        super().__init__(dut, seed)
        self.board = board

    def pads(self, t):
        uio = self.board.inputs(t + 1 - 1e-6, self.chip)[1]
        return 0x80 | self.hl.level(self.chip) << 3, uio


def img(*parts):
    # parts: (program, .equ overrides)
    srcs, defs = [], {}
    for name, d in parts:
        srcs.append((name + ".s", open(os.path.join(PROG, name + ".s")).read()))
        defs.update({"%s.s:%s" % (name, k): str(v) for k, v in d.items()})
    return Assembler(srcs, defs).run()


async def start(dut, seed, image, devs=(), pull=0xFF):
    # random memory first, as on silicon
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    b = SpiFam(dut, seed, Board(list(devs), pull))
    await b.reset()
    await b.sync()
    await b.set_link(2)
    for a in range(0, MEM_WORDS, 256):
        await b.wrmem(a, [b.r.getrandbits(16) for _ in range(256)])
    await b.load(image)
    await b.run(40)
    b.t_sg = sg.now()
    return b


async def until(b, cond, what, limit=200000):
    t0 = b.now
    while not cond():
        assert b.now - t0 < limit, "timeout waiting for " + what
        await b.run(128)


def raw(b, e):
    return [x if isinstance(x, int) else 0x100 | x[1] for x in b.stream(e)]


def clean(b):
    assert b.notes() == [] and not any(g.ovr for g in b.chip.eng), (b.notes(), [g.ovr for g in b.chip.eng])
    assert not b.board.fights, b.board.fights[:3]


def line(b, bit, t0=0):
    out, last = [(t0, 1)], 1
    for t, uo, o, oe in b.chip.pad_trace:
        v = pad_levels(o, oe) >> bit & 1
        if v != last and t >= t0:
            out.append((t, v))
        last = v
    return out


async def replies(b, e, n, what):
    await until(b, lambda: len(b.stream(e)) >= n, what)
    await b.run(300)
    return raw(b, e)


@cocotb.test()
async def test_sf1_3wire_controller(dut):
    d = ThreeWireDev(0, {k: 0x30 + k for k in range(16)})
    b = await start(dut, 981, img(("spi_hd", {})), [d])
    b.send(0, sl.hd_transfer([0x82], 3) + sl.hd_transfer([0x05, 0xA7, 0x19], 0) + sl.hd_transfer([0x85], 2))
    got = await replies(b, 0, 5, "reads")
    assert got == [0x32, 0x33, 0x34, 0xA7, 0x19], got
    sg.spi([0x82, 0x32, 0x33, 0x34, 0x05, 0xA7, 0x19, 0x85, 0xA7, 0x19], None, b.t_sg, 0, label="3-wire controller")
    clean(b)


@cocotb.test()
async def test_sf1_3wire_target(dut):
    ms = Masters()
    d = MasterDev(ms, lambda t, f: f.read and len(f.samp) > 7 and t >= f.samp[7] + 1 or t < f.cs_lo - 20, mosi=1)
    idle = Master(40, 0, [], 10 ** 7)
    idle.read = False
    ms.add(idle)
    image = img(("spi_3wt", {}))
    b = await start(dut, 982, image, [d], 0xFE)
    ms.f.clear()
    t, fr = b.now + 100, []
    for bits, read in (([0x03, 0xC4, 0x5E], False), ([0x83, 0, 0], True)):
        f = ms.add(Master(40, 0, bits_of(bits, 8), t, cs_setup=40))
        f.read = read
        fr.append(f)
        t = f.cs_hi + 80
    await b.run(int(t - b.now) + 100)
    got = words_of(fr[1].sample(line(b, 1), 1)[8:], 8)
    assert got == [0xC4, 0x5E], got
    sg.spi([0x03, 0xC4, 0x5E, 0x83, 0xC4, 0x5E], None, b.t_sg, 0, label="3-wire target")
    clean(b)


@cocotb.test()
async def test_sf2_microwire_both_ends(dut):
    image = img(("spi_mw", dict(ENG=0, ORG=120)), ("spi_mwt", dict(ENG=1, TWR_US=100)))
    b = await start(dut, 983, image, pull=0xFE)
    base = sl.mw_base()
    await b.wrmem(base, [0x1100 + k for k in range(64)])
    b.send(0, sl.mw_read(2, 2) + sl.mw_control("ewen") + sl.mw_write(3, 0xBEEF) + sl.mw_read(3, 2))
    got = await replies(b, 0, 5 + 1 + 2 + 5, "replies")
    assert got[1:5] == [0x02, 0x11, 0x03, 0x11] and got[7] == sl.MW_EVT_READY and got[9:] == [0xEF, 0xBE, 0x04, 0x11], got
    sg.case("Microwire 93C46", "microwire:cs=@uio0:sk=@uio3:si=@uio1:so=@uio2,eeprom93xx:addresssize=6:wordsize=16",
            "eeprom93xx=si-data:so-data:warning",
            ["Read word", "Address: 0x0002", "Data: 0x1102", "Data: 0x1103", "Write enable", "Write word",
             "Address: 0x0003", "Data: 0xbeef", "Read word", "Address: 0x0003", "Data: 0xbeef", "Data: 0x1104"],
            b.t_sg, parse="text")
    clean(b)


@cocotb.test()
async def test_sf2_national_frame(dut):
    d = NsDev(lambda c: [c ^ 0x5A])
    b = await start(dut, 984, img(("spi_mw", dict(NSM=1, DW=8, BIT=20, HI=10))), [d])
    b.send(0, sl.mw_xfer(0x31, [], 1, 8) + sl.mw_xfer(0xC2, [], 1, 8))
    got = await replies(b, 0, 4, "replies")
    assert got[1] == 0x6B and got[3] == 0x98 and [f["ctl"] for f in d.frames] == [0x31, 0xC2], got
    clean(b)


@cocotb.test()
async def test_sf2_national_device(dut):
    image = img(("spi_mw", dict(ENG=0, NSM=1, DW=12, BIT=40, HI=20, ORG=200)), ("spi_3wt", dict(ENG=1, NSM=1, DW=12)))
    b = await start(dut, 995, image)
    await b.wrmem(image.label("table"), [0xA00 + 0x11 * k for k in range(16)])
    b.send(0, sl.mw_xfer(0x13, nr=2, dw=12) + sl.mw_xfer(0x2E, nr=1, dw=12))
    got = await replies(b, 0, 5 + 3, "replies")
    assert got[1:5] == [0x33, 0x0A, 0x44, 0x0A] and got[6:] == [0xEE, 0x0A], got
    clean(b)


@cocotb.test()
async def test_sf3_ssi_both_ends(dut):
    image = img(("spi_ssi", dict(ENG=0, WL=16, BIT=16, SMP=8)), ("spi_ssit", dict(ENG=1, WL=16, TX=0, ORG=100)))
    b = await start(dut, 985, image)
    w = [b.r.getrandbits(16) for _ in range(4)]
    b.send(0, [4] + sl.word_bytes(w, 16))
    got = await replies(b, 1, 8, "slave words")
    assert sl.join_words(got, 16) == w, got
    clean(b)


@cocotb.test()
async def test_sf3_ssi_slave_full_duplex(dut):
    m = SsiMaster(60, 8, [[0x81, 0x3C, 0x5E], [0xA6]], 10 ** 6, 400)
    b = await start(dut, 986, img(("spi_ssit", {})), [m])
    m.__init__(60, 8, [[0x81, 0x3C, 0x5E], [0xA6]], b.now + 600, 400)
    b.send(0, [0xD2, 0x0F, 0x99, 0x66])
    await b.run(int(m.end - b.now) + 200)
    assert raw(b, 0) == [0x81, 0x3C, 0x5E, 0xA6] and m.sample(line(b, 2)) == [0xD2, 0x0F, 0x99, 0x66], raw(b, 0)
    clean(b)


@cocotb.test()
async def test_sf4_multi_cs(dut):
    devs = [SpiDev(0, [0x40 + k, 0x50 + k], cs=p) for k, p in enumerate((0, 4, 5, 6))]
    b = await start(dut, 987, img(("spi_ctrl", dict(NCS=4))), devs)
    b.send(0, sl.transfer([0xA1, 0xA2], cs=2) + sl.transfer([0xB1], cs=0) + sl.transfer([0xC1], cs=3))
    got = await replies(b, 0, 4, "replies")
    assert got == [0x42, 0x52, 0x40, 0x43] and devs[2].words(0) == [0xA1, 0xA2] and devs[3].words(0) == [0xC1], got
    for cs, mo, mi in (("uio5", [0xA1, 0xA2], got[:2]), ("uio0", [0xB1], got[2:3]), ("uio6", [0xC1], got[3:])):
        sg.spi(mo, mi, b.t_sg, 0, cs=cs, label="CS " + cs)
    clean(b)


@cocotb.test()
async def test_sf7_active_high_cs_both_ends(dut):
    image = img(("spi_ctrl", dict(ENG=0, CSHI=1, BIT=16, SMP=8, CSDLY=40)), ("spi_tgt", dict(ENG=1, CSHI=1, ORG=64)))
    b = await start(dut, 988, image, pull=0xFE)
    await b.wrmem(image.label("table"), [0xA5, 0x5A, 1, 2, 3, 4, 5, 6])
    b.send(0, sl.transfer([1, 0, 0]) + sl.transfer([3, 0]))
    got = await replies(b, 0, 5, "replies")
    assert got[1:3] == [0x5A, 0x01] and got[4] == 0x02, got
    sg.spi([1, 0, 0, 3, 0], [0, 0x5A, 0x01, 0, 0x02], b.t_sg, 0, cs_high=True, label="CS active high")
    clean(b)


@cocotb.test()
async def test_sf5_daisy_chain_device(dut):
    image = img(("spi_ctrl", dict(ENG=0, BIT=16 + 4 * SLACK, SMP=8 + 2 * SLACK, CSDLY=60)), ("spi_chain", dict(ENG=1, ORG=100)))
    b = await start(dut, 989, image)
    b.send(1, [0x7E])
    await b.run(100)
    b.send(0, sl.transfer([0x12, 0x34, 0x56]) + sl.transfer([0x9A]))
    got = await replies(b, 0, 4, "replies")
    assert got == [0x7E, 0x12, 0x34, 0x7E] and raw(b, 1) == [0x56, 0x9A], (got, raw(b, 1))
    sg.spi([0x12, 0x34, 0x56, 0x9A], got, b.t_sg, 0, label="daisy chain device")
    clean(b)


@cocotb.test()
async def test_sf6_wide_words(dut):
    image = img(("spi_ctrl", dict(ENG=0, WL=16, BIT=16, SMP=8, CSDLY=70)), ("spi_wtgt", dict(ENG=1, ORG=100)))
    b = await start(dut, 990, image)
    b.send(1, sl.wtgt_response(0xCAFE1234))
    await b.run(100)
    b.send(0, sl.wide_stream([0x89ABCDEF], 32, 16) + sl.wide_stream([0x01234567], 32, 16))
    got = await replies(b, 0, 8, "replies")
    assert sl.wide_join(sl.join_words(got, 16), 32, 16) == [0xCAFE1234] * 2, got
    assert sl.wtgt_parse(raw(b, 1)) == [0x89ABCDEF, 0x01234567], raw(b, 1)
    sg.spi([0x89ABCDEF, 0x01234567], [0xCAFE1234] * 2, b.t_sg, 0, wl=32, label="32-bit words")
    clean(b)


@cocotb.test()
async def test_sf8_dual(dut):
    d = DualDev([(7 * k + 3) & 255 for k in range(256)])
    b = await start(dut, 991, img(("spi_hd", dict(DUAL=1, ENG=0)), ("spi_dsmp", dict(ENG=1, ORG=112))), [d])
    b.send(0, sl.dual_read(0x10, 4) + sl.dual_program(0x40, [0x5A, 0xC3]) + sl.dual_read(0x21, 2))
    await until(b, lambda: len(b.stream(0)) >= 3 and len(b.stream(1)) >= 3, "reads")
    await b.run(600)
    got = sl.dual_join(raw(b, 0), raw(b, 1))
    assert got == [d.mem[k] for k in (0x10, 0x11, 0x12, 0x13, 0x21, 0x22)], got
    assert [q.get("din") for q in d.log][1] == [0x5A, 0xC3], d.log
    clean(b)


@cocotb.test()
async def test_sf9_flash_with_controller(dut):
    image = img(("spi_flash", dict(TPP_US=100, TSE_US=200)),
                ("spi_ctrl", dict(ENG=2, ORG=200, BIT=24, SMP=12, CSDLY=120)))
    b = await start(dut, 992, image)
    base = sl.flash_base()
    await b.wrmem(base, sl.flash_words(list(range(128))))
    await b.run(600)

    async def go(stream, n):
        b.items = []
        b.send(2, stream)
        return await replies(b, 2, n, "flash reply")
    assert (await go(sl.flash_jedec(), 4))[1:] == [0x42, 0x20, 7]
    assert (await go(sl.flash_read(10, 3), 7))[4:] == [10, 11, 12]
    await go(sl.flash_program(0x1E, [0x0F, 0xF0, 0x33]), 8)
    assert (await go(sl.flash_status(), 2))[1] == 3
    await b.run(8000)
    assert (await go(sl.flash_status(), 2))[1] == 0
    assert (await go(sl.flash_read(0x1E, 2, fast=True), 7))[5:] == [0x0E, 0x10]
    await go(sl.flash_erase(0x00), 5)
    await b.run(14000)
    assert (await go(sl.flash_read(0x10, 2), 6))[4:] == [0xFF, 0xFF]
    sg.case("SPI flash", "spi:clk=@uio3:cs=@uio0:mosi=@uio1:miso=@uio2,spiflash:chip=macronix_mx25l1605d",
            "spi=warnings,spiflash=rdid:read:wren:pp:rdsr:fast/read:se:field:warning",
            ["Manufacturer ID: 0x42", "Memory type: 0x20", "Device ID: 0x07",
             "Read data (addr 0x00000a, 3 bytes): 0a 0b 0c", "Page program (addr 0x00001e, 3 bytes): 0f f0 33",
             "Fast read data (addr 0x00001e, 2 bytes): 0e 10", "Erase sector 0 (0x000000)",
             "Read data (addr 0x000010, 2 bytes): ff ff"], b.t_sg, parse="flash")
    clean(b)


@cocotb.test()
async def test_sf9_flash_dual_read(dut):
    ms = Masters()
    d = MasterDev(ms, lambda t, f: t < f.cs_lo - 20 or len(f.samp) > 39 and t >= f.samp[39] + 1)
    ms.add(Master(40, 0, [], 10 ** 7))
    b = await start(dut, 993, img(("spi_flash", dict(DUAL=1))), [d])
    base = sl.flash_base()
    await b.wrmem(base, sl.flash_words([(11 * k + 5) & 255 for k in range(128)]))
    ms.f.clear()
    f = ms.add(Master(40, 0, bits_of([0x3B, 0, 0, 0x21, 0], 8) + [0] * 12, b.now + 600, cs_setup=30))
    await b.run(int(f.cs_hi - b.now) + 200)
    hi, lo = f.sample(line(b, 2), 1)[40:], f.sample(line(b, 1), 1)[40:]
    got = words_of([x for p in zip(hi, lo) for x in p], 8)
    assert got == [(11 * k + 5) & 255 for k in (0x21, 0x22, 0x23)], got
    clean(b)
