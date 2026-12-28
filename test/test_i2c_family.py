# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# I2C options (docs/spec/programs/i2c_options_design.md), RTL == ISS every clock, one case per matrix item: IF1 10-bit,
# general call, START byte (i2c_ctrl <-> i2c_tgt); IF2 two controllers arbitrating (i2c_mc x 2, i2c_busw); IF3 stuck
# bus, clock-low timeout; IF4 bus recovery; IF5 / IF6 SMBus PEC controller / target; IF7 EEPROM; IF8 register map;
# IF9 late host (H_TX held by RDMEM): no event lost; IF10 PEC target after an abandoned message; IF11 SMBT steps on a
# stuck bus; IF12 two 10-bit targets on one bus.

import os
import sys

import cocotb

from test_i2c import (I2cBus, ibench, iload, move_pads, ctrl_timing, FM400, R_FM, E1_PADS,   # noqa: E402
                      SCL, SDA, ESC)
from test_uart import ROOT, PROG                                     # noqa: E402 (sets sys.path)
from models import (I2cTargetModel, I2cTarget10Model, I2cMultiController, SmbusTargetModel, I2cControllerModel,  # noqa
                    Eeprom24Ref, RegMapRef, smbus_crc8, i2c_timing, i2c_violations, i2c_transfers)
from jspe_asm import Assembler                                       # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "host"))
import i2c_layers as il                                              # noqa: E402
import sigrok_hook as sg                                             # noqa: E402

TWO = ((SCL, SDA), E1_PADS)
FAST = {"TLOW": 72, "THIGH": 32}


def img(*parts):
    # parts: (program, .equ overrides, pads or None)
    srcs, defs = [], {}
    for k, (name, d, pads) in enumerate(parts):
        txt = open(os.path.join(PROG, name + ".s")).read()
        label = "%s_%d.s" % (name, k)
        srcs.append((label, move_pads(txt, *pads) if pads else txt))
        defs.update({"%s:%s" % (label, key): str(v) for key, v in d.items()})
    return Assembler(srcs, defs).run()


async def start(dut, seed, image, models=(), pairs=((SCL, SDA),), rise=R_FM):
    b = await ibench(dut, seed)
    await iload(b, image)
    b.bus = I2cBus(rise, pairs)
    b.bus.models = list(models)
    b.clear()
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


class Pull:
    scl_rel = sda_rel = 1

    def step(self, t, scl, sda):
        pass


@cocotb.test()
async def test_i2c_if1_ten_bit_general_call_start_byte(dut):
    a, f = 0x2A5, il.ten_first(0x2A5)
    b = await start(dut, 951, img(("i2c_ctrl", FAST, None), ("i2c_tgt", dict(ENG=1, TEN=1, GC=1, ADDR=a), E1_PADS)),
                    pairs=TWO)
    d = [b.r.getrandbits(8) for _ in range(3)]
    b.send(1, [0x9C, 0x42])
    steps = il.start_byte() + il.write(a, d[:2], ten=True) + il.read(a, 2, ten=True) + il.general_call([il.GC_RESET])
    b.send(0, il.flat(steps))
    n = sum(1 for fl, _ in steps if fl & il.BYTE)
    await until(b, lambda: len(b.stream(0)) >= 2 * n, "controller replies")
    await b.run(400)
    want = [(1, 1), (f, 0), (0xA5, 0), (d[0], 0), (d[1], 0), (f, 0), (0xA5, 0), (f | 1, 0), (0x9C, 0), (0x42, 1),
            (0, 0), (6, 0)]
    assert il.parse(raw(b, 0)) == (want, []), il.parse(raw(b, 0))
    assert b.stream(1) == [f, 0xA5, d[0], d[1], f, 0xA5, f | 1, 0, 6], b.stream(1)
    sg.i2c(want, b.t_sg, parse="i2cb", label="10-bit, general call, START byte")
    ctrl_timing(b.bus, "Fm")
    clean(b)


@cocotb.test()
async def test_i2c_if2_two_controllers(dut):
    # both engines wait on a held bus, start together at its STOP: arbitration, retry, both messages intact
    hold = Pull()
    ta, tb = I2cTargetModel(0x50), I2cTargetModel(0x68)
    image = img(("i2c_mc", {}, None), ("i2c_mc", dict(ENG=1, ORG=224), E1_PADS), ("i2c_busw", {}, None))
    b = await start(dut, 952, image, [hold, ta, tb], TWO)
    await b.run(3000)
    hold.sda_rel = 0
    d = [b.r.getrandbits(8) for _ in range(2)]
    hs = [il.McHost([il.write(0x68, [d[0]])]), il.McHost([il.write(0x50, [d[1], 0x5A])])]
    pos = [0, 0]
    for e in (0, 1):
        b.send(e, hs[e].feed([]))
    await b.run(3000)
    assert not any(raw(b, e) for e in (0, 1))
    hold.sda_rel = 1

    async def pump():
        for e in (0, 1):
            new = raw(b, e)[pos[e]:]
            pos[e] += len(new)
            out = hs[e].feed(new)
            if out:
                b.send(e, out)
    t0 = b.now
    while not all(h.done() for h in hs):
        assert b.now - t0 < 100000, [h.results for h in hs]
        await b.run(128)
        await pump()
    await b.run(600)
    assert (hs[0].lost, hs[1].lost) == (1, 0) and not hs[0].errors and not hs[1].errors, [h.lost for h in hs]
    w0, w1 = [(0xD0, 0), (d[0], 0)], [(0xA0, 0), (d[1], 0), (0x5A, 0)]
    assert [h.results for h in hs] == [[w0], [w1]] and i2c_transfers(b.bus.mon)[-2:] == [w1, w0]
    assert ta.rx == [d[1], 0x5A] and tb.rx == [d[0]]
    sg.i2c(w1 + w0, b.t_sg, parse="i2cb", label="arbitration, two controllers")
    clean(b)


@cocotb.test()
async def test_i2c_if3_stuck_bus_and_timeout(dut):
    t = I2cTargetModel(0x50, stretch={("wr", 2): 20000})
    hold = Pull()
    b = await start(dut, 953, img(("i2c_mc", dict(SMB=1), None), ("i2c_busw", dict(TTO_US=200), None)), [t, hold])
    await b.run(3000)
    h = il.McHost([il.write(0x50, [0x3C])])
    b.send(0, h.feed([]))
    await until(b, lambda: ("ev", 3) in b.stream(3), "SCL released after the timeout", 40000)
    assert b.stream(3) == [("ev", 1), ("ev", 3)] and ("ev", il.EV_TIMEOUT) in b.stream(0), (b.stream(3), b.stream(0))
    t.state = "idle"
    await b.run(15000)
    b.clear()
    hold.sda_rel = 0                                            # SDA stuck low on the idle bus
    await b.run(500)
    b.send(0, il.flat(il.mc(il.write(0x50, [1]))))
    await until(b, lambda: ("ev", 2) in b.stream(3) and ("ev", il.EV_TIMEOUT) in b.stream(0), "stuck SDA", 30000)
    assert b.chip.sig >> 4 & 3 == 3
    hold.sda_rel = 1
    await b.run(500)
    assert b.chip.sig >> 4 & 3 == 0
    # the host stops between the two bytes of a step: one event, the next transaction is aligned
    t2 = I2cTargetModel(0x50)
    b.bus.models = [t2]
    b.clear()
    steps = il.mc(il.write(0x50, [0x61, 0x62]))
    b.send(0, il.flat(steps[:1]) + bytes([steps[1][0]]))
    await b.run(20000)
    b.send(0, bytes([steps[1][1]]) + il.flat(steps[2:]))
    await b.run(3000)
    assert b.stream(0)[2:] == [("ev", il.EV_TIMEOUT)], b.stream(0)
    b.clear()
    t_sg = sg.now()
    b.send(0, il.flat(il.mc(il.write(0x50, [0x77]))))
    await until(b, lambda: ("ev", il.EV_DONE) in b.stream(0), "next transaction", 40000)
    assert il.parse(raw(b, 0)) == ([(0xA0, 0), (0x77, 0)], [il.EV_DONE]) and t2.rx[-1] == 0x77, b.stream(0)
    sg.i2c([(0xA0, 0), (0x77, 0)], t_sg, parse="i2cb", label="after timeout")
    clean(b)


@cocotb.test()
async def test_i2c_if4_bus_recovery(dut):
    t = I2cTargetModel(0x50)                                    # left in a read, 0 on SDA, 3 bits done
    t.state, t.phase, t.cur, t.n, t.sda_rel = "rd", "data", 0x05, 4, 0
    b = await start(dut, 954, img(("i2c_ctrl", dict(FAST, RECOV=1), None)), [t])
    b.send(0, il.flat(il.recover() + il.write(0x50, [0x77])))
    await until(b, lambda: len(b.stream(0)) >= 5, "recovery then a write", 40000)
    got = il.parse(raw(b, 0))
    assert got == ([(0xA0, 0), (0x77, 0)], [il.EV_RECOVERED]) and t.rx == [0x77], got
    # from 200 ns: the bus already stuck (the model pulling SDA at the first clock would read as a START)
    sg.i2c([(0xA0, 0), (0x77, 0)], b.t_sg + 200, parse="i2cb", label="after bus recovery")
    hold = Pull()
    hold.sda_rel = 0
    b.bus.models = [hold]
    b.clear()
    b.send(0, il.flat(il.recover()))
    await until(b, lambda: b.stream(0), "still stuck", 20000)
    await b.run(300)
    assert b.stream(0) == [("ev", il.EV_STUCK)], b.stream(0)
    clean(b)


@cocotb.test()
async def test_i2c_if5_pec_controller(dut):
    t = SmbusTargetModel(0x5A, regs={7: [0x34, 0x3A]})
    b = await start(dut, 955, img(("i2c_pec", FAST, None)), [t])
    steps = il.smbus_write(0x5A, [7, 0xBE, 0xEF]) + il.smbus_read(0x5A, 7, 2)
    b.send(0, il.flat(steps))
    await until(b, lambda: b.stream(0).count(("ev", il.EV_PEC_GOOD)) == 1, "good PEC", 60000)
    words, ev = il.parse_pec(raw(b, 0))
    w, r = [0xB4, 7, 0xBE, 0xEF], [0xB4, 7, 0xB5, 0x34, 0x3A]
    assert [x for x, _ in words] == w + [smbus_crc8(w)] + r + [smbus_crc8(r)] and t.pec == [True], (words, t.pec)
    sg.i2c(w + [smbus_crc8(w)] + r + [smbus_crc8(r)], b.t_sg, parse="i2cd", family="SMBus", label="PEC controller")
    t.corrupt = True
    b.clear()
    b.send(0, il.flat(il.smbus_read(0x5A, 7, 2)))
    await until(b, lambda: ("ev", il.EV_PEC_BAD) in b.stream(0), "bad PEC", 60000)
    ctrl_timing(b.bus, "Fm", thd=15)
    clean(b)


@cocotb.test()
async def test_i2c_if6_pec_target(dut):
    msg = [0x84, 1, 0x85, 0xCA]
    good = [0x84, 2, 0x44, smbus_crc8([0x84, 2, 0x44])]
    xfers = [[("W", v) for v in good], [("W", v) for v in good[:3]] + [("W", good[3] ^ 1)],
             [("W", 0x84), ("W", 1), ("S",), ("W", 0x85), ("R", 0), ("R", 1)]]
    m = I2cMultiController(xfers, FM400["thigh"], FM400["tlow"], start=10 ** 9)
    b = await start(dut, 956, img(("i2c_tgt", dict(PEC=1), None)), [m])
    b.send(0, il.target_read([0xCA]))
    await b.run(600)
    m.start = b.now
    await until(b, m.done, "controller model", 80000)
    await b.run(400)
    assert m.results[2] == [(x, 0) for x in msg[:3]] + [(0xCA, 0), (smbus_crc8(msg), 1)], m.results
    bad = good[:3] + [good[3] ^ 1]
    assert b.stream(0) == good + [("ev", 1)] + bad + [("ev", 2)] + [0x84, 1, 0x85], b.stream(0)
    sg.i2c(good + bad + msg + [smbus_crc8(msg)], b.t_sg, parse="i2cd", family="SMBus", label="PEC target")
    clean(b)


@cocotb.test()
async def test_i2c_if7_eeprom(dut):
    xfers = [[("W", 0xA0), ("W", 0x1E), ("W", 0x11), ("W", 0x22), ("W", 0x33)]] + [[("W", 0xA0)]] * 6 + \
            [[("W", 0xA0), ("W", 0x1E), ("S",), ("W", 0xA1), ("R", 0), ("R", 0), ("R", 1)],
             [("W", 0xA1), ("R", 1)]]
    m = I2cMultiController(xfers, FM400["thigh"], FM400["tlow"], start=10 ** 9)
    b = await start(dut, 957, img(("i2c_eeprom", dict(TWR_US=100), None)), [m])
    base = il.eeprom_base()
    ref = Eeprom24Ref([b.r.getrandbits(8) for _ in range(48)] + [0xFF] * 208)
    await b.wrmem(base, il.eeprom_words(ref.mem))
    m.start = b.now
    await until(b, m.done, "controller model", 80000)
    await b.run(400)
    ref.write(0x1E, [0x11, 0x22, 0x33])                        # 0x1E, 0x1F, then wraps to 0x18
    ref.ptr = 0x1E
    rd = ref.read(3)
    busy = [r[0][1] for r in m.results[1:7]]
    assert busy[0] == 1 and busy[-1] == 0 and busy == sorted(busy, reverse=True), busy
    assert [x for x, _ in m.results[7][3:]] == rd and m.results[8][1][0] == ref.read(1)[0], m.results[7:]
    t_end = sg.now()
    assert await b.rdmem(base + 0x18, 8) == ref.mem[0x18:0x20]
    assert b.stream(0) == [("ev", il.EV_EE_WRITTEN)], b.stream(0)
    hx = lambda v: " ".join("%02X" % x for x in v)
    sg.case("I2C EEPROM 24xx", "i2c:scl=@uio6:sda=@uio5,eeprom24xx",
            "i2c=warnings,eeprom24xx=byte-write:page-write:cur-addr-read:random-read:seq-random-read:seq-cur-addr-read",
            ["Page write 1E: " + hx([0x11, 0x22, 0x33]), "Sequential random read 1E: " + hx(rd),
             "Current address read: " + hx([m.results[8][1][0]])], b.t_sg, parse="eeprom", t1=t_end)
    q = i2c_timing(b.bus.hist, FM400["tlow"] + R_FM + 2, R_FM)
    assert not i2c_violations(q, "Fm"), i2c_violations(q, "Fm")
    clean(b)


@cocotb.test()
async def test_i2c_if8_register_map(dut):
    read = [("W", 0x90), ("W", 4), ("S",), ("W", 0x91), ("R", 0), ("R", 1)]
    other = [[("W", 0x92), ("W", 0)]] * 3                       # time for the host's WRMEM between the reads
    xfers = [[("W", 0x90), ("W", 31), ("W", 0xAA), ("W", 0xBB)], read] + other + [read]
    m = I2cMultiController(xfers, FM400["thigh"], FM400["tlow"], start=10 ** 9)
    b = await start(dut, 958, img(("i2c_regs", {}, None)), [m])
    base = il.regs_base()
    ref = RegMapRef([b.r.getrandbits(8) for _ in range(64)], 32)
    await b.wrmem(base, il.regs_words(ref.mem))
    m.start = b.now
    await until(b, lambda: len(m.results) >= 2, "first read", 60000)
    await b.wrmem(base + 4, il.be16(0xBEEF))                    # the host updates a reading while the bus runs
    await until(b, m.done, "second read", 60000)
    await b.run(400)
    notes = ref.write(31, [0xAA, 0xBB])                         # 31 is read-only, 32 is written
    assert notes == [(32, 0xBB)] and il.parse_notify(b.stream(0)) == notes, b.stream(0)
    assert [x for x, _ in m.results[1][3:]] == ref.mem[4:6], m.results[1]
    assert [x for x, _ in m.results[5][3:]] == [0xBE, 0xEF], m.results[5]
    sg.i2c([v for x in m.results for v in x], b.t_sg, parse="i2cb", family="I2C", label="register map")
    assert await b.rdmem(base + 31, 2) == [ref.mem[31], 0xBB]
    clean(b)


async def hold_htx(b):
    # a 256-word RDMEM reply at B = 16 holds H_TX for 82 000 clk: the engine FIFO fills
    await b.set_link(0)
    b.rd_len = 512
    b.hl.send(bytes([ESC, 0x71, 0, 0, 255]))
    await b.run(600)


async def release_htx(b):
    await until(b, lambda: (b.stream(0), b.replies)[1], "RDMEM reply", 120000)
    x, p = b.replies.pop(0)
    assert x == 0xC1 and len(p) == 512
    await b.set_link(2)


@cocotb.test()
async def test_i2c_if9_late_host_keeps_events(dut):
    t = SmbusTargetModel(0x5A, regs={7: [0x34, 0x3A]})
    b = await start(dut, 959, img(("i2c_pec", FAST, None)), [t])
    steps = il.smbus_read(0x5A, 7, 2)
    b.send(0, il.flat(steps + steps))
    await b.run(400)
    await hold_htx(b)
    await until(b, lambda: b.stream(0).count(("ev", il.EV_PEC_GOOD)) == 2, "both verdicts", 200000)
    words, ev = il.parse_pec(raw(b, 0))
    assert ev == [il.EV_PEC_GOOD] * 2 and len(words) == 12, (words, ev)
    sg.i2c([x for x, _ in words], b.t_sg, parse="i2cd", family="SMBus", label="late host")
    await release_htx(b)
    clean(b)


@cocotb.test()
async def test_i2c_if10_pec_target_abandoned_and_late(dut):
    msg = [0x84, 1, 2]
    good = msg + [smbus_crc8(msg)]
    first = I2cControllerModel([("S",), ("W", 0x84), ("W", 9)], FM400["thigh"], FM400["tlow"])
    b = await start(dut, 960, img(("i2c_tgt", dict(PEC=1), None)), [first])
    await until(b, lambda: first.done() and len(b.stream(0)) == 2, "abandoned message", 20000)
    r = [0x84, 3, 0x85, 0x42]
    m = I2cMultiController([[("W", v) for v in good], [("W", 0x84), ("W", 3), ("S",), ("W", 0x85), ("R", 0), ("R", 1)]],
                           FM400["thigh"], FM400["tlow"], start=10 ** 9, tbuf=30000)
    b.bus.models = [m]
    b.clear()
    b.send(0, il.target_read([0x42]))
    await b.run(600)
    await hold_htx(b)                                           # the verdict of the first message waits
    t_sg = sg.now()
    m.start = b.now
    await until(b, m.done, "controller model", 300000)
    await b.run(2000)
    assert m.results[0] == [(x, 0) for x in good], m.results
    assert [x for x, _ in m.results[1]] == r + [smbus_crc8(r)], m.results[1]
    sg.i2c(good + r + [smbus_crc8(r)], t_sg, parse="i2cd", family="SMBus", label="PEC target, late host")
    assert b.stream(0) == good + [("ev", 1), 0x84, 3, 0x85], b.stream(0)
    await release_htx(b)
    clean(b)


@cocotb.test()
async def test_i2c_if11_smbt_stuck_bus(dut):
    hold = Pull()
    b = await start(dut, 961, img(("i2c_pec", dict(FAST, SMBT=1), None), ("i2c_busw", dict(TTO_US=200), None)), [hold])
    await b.run(3000)
    hold.scl_rel = 0
    await b.run(100)
    steps = il.smbus_write(0x5A, [1])
    for k in (1, 2):
        b.send(0, il.flat(steps))
        await until(b, lambda: b.stream(0) == [("ev", il.EV_TIMEOUT)] * 3 * k, "three events", 40000)
    await b.run(600)
    assert not b.chip.uio_oe >> SCL & 1 and not b.chip.uio_oe >> SDA & 1
    t = SmbusTargetModel(0x5A, regs={1: [2]})
    b.bus.models = [t]
    await b.run(2000)
    b.clear()
    t_sg = sg.now()
    b.send(0, il.flat(il.stop() + il.smbus_read(0x5A, 1, 1)))
    await until(b, lambda: ("ev", il.EV_PEC_GOOD) in b.stream(0), "good PEC afterwards", 60000)
    await b.run(300)
    sg.i2c([0xB4, 1, 0xB5, 2, smbus_crc8([0xB4, 1, 0xB5, 2])], t_sg, parse="i2cd", family="SMBus", label="after stuck bus")
    clean(b)


@cocotb.test()
async def test_i2c_if12_two_ten_bit_targets(dut):
    f = il.ten_first(0x2A5)
    xfers = [[("W", f), ("W", 0xA5), ("S",), ("W", f | 1), ("R", 1)]]
    m = I2cMultiController(xfers, FM400["thigh"], FM400["tlow"], start=10 ** 9)
    b = await start(dut, 962, img(("i2c_tgt", dict(TEN=1, ADDR=0x2A5), None),
                                  ("i2c_tgt", dict(TEN=1, ADDR=0x2A6, ENG=1, ORG=224), E1_PADS)), [m], TWO)
    b.send(0, [0xFF])
    b.send(1, [0x00])
    await b.run(600)
    m.start = b.now
    await until(b, m.done, "controller model", 40000)
    await b.run(600)
    assert m.results == [[(f, 0), (0xA5, 0), (f | 1, 0), (0xFF, 1)]], m.results
    assert b.stream(0) == [f, 0xA5, f | 1] and b.stream(1) == [], (b.stream(0), b.stream(1))
    sg.i2c([v for x in m.results for v in x], b.t_sg, parse="i2cb", label="two 10-bit targets")
    clean(b)
