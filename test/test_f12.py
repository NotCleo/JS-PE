# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Family 12 (docs/spec/programs/f12_design.md), RTL == ISS every clock. Z1 IRIG-B transmitter -> receiver (element
# times scaled to 40 us), Z2 PSI5 sensor -> ECU receiver at 189 kbit/s with CRC, Z3 S.BUS transmitter -> receiver,
# Z4 SpaceWire burst from the feeder -> bit receiver at 10 Mbit/s, Z5 quad SPI flash read against a flash model,
# Z6 gratuitous ARP and a UDP datagram on mii_tx.s: not run with GATES=yes (program-only). Biphase items, also with
# GATES=yes: Z7 differential Manchester transmitter -> receiver at 1 Mbit/s, Z8 receiver against the line model
# (ONE = 1, inverted line, jitter, a missing middle edge), Z9 LTC transmitter -> receiver (25 fps, 100 clk per bit),
# Z10 LTC receiver against the model (30 fps, 1.15 x speed, inverted, a dropout), Z11 S/PDIF receiver at 48 kHz
# (inverted line; sigrok `spdif` on the input pad), Z12 at 44.1 kHz from the middle of a subframe with a dropout.

import random

import cocotb

from test_extras import img, start, expect, clean, GL                 # noqa: E402 (sets sys.path)
from test_uart import img_of, ESC                                     # noqa: E402
from test_ws2812 import nbench                                        # noqa: E402
from test_eth import MiiBench, mii_frames                             # noqa: E402
import f12_layers as fl                                               # noqa: E402
import sigrok_hook as sg                                             # noqa: E402
import eth                                                            # noqa: E402
from f12_models import QspiFlash, parse_frame, DmanLine, dman_decode, BmcLine, bmc_decode, ltc_bits_ref, SpdifLine, spdif_slots  # noqa: E402,E501
import extras_models as xm                                            # noqa: E402


def wire66(t, c):
    return 0x80 | (c.uo & 0x40), 0xFF                                 # uo_out[6] -> ui_in[6]


@cocotb.test(skip=GL)
async def test_z1_irig(dut):
    d = {"ELEM_US": 40}
    b = await start(dut, 1201, img(("irig_tx", d), ("irig_rx", d)), wire66, idle=0x80)
    b.send(0, [2, 8, 8, 5, 2, 8, 2])
    got = await expect(b, 1, 7)
    assert got[:7] == [0, 2, ("ev", fl.IRIG_REF), 2, 1, 0, 2], got
    clean(b)


@cocotb.test(skip=GL)
async def test_z2_psi5(dut):
    d = {"BAUD": 189000, "NBITS": 13}
    b = await start(dut, 1202, img(("psi5_tx", d), ("psi5_rx", d)), wire66, idle=0x80)
    await b.run(800)
    data = [0x2A5, 0x000, 0x3FF]
    for v in data:
        b.send(0, fl.psi5_frame(v, 10, True))
    got = await expect(b, 1, 9)
    assert fl.psi5_parse(got, 10, True) == data, got
    clean(b)


@cocotb.test(skip=GL)
async def test_z3_sbus(dut):
    image = img(("uart_tx", fl.SBUS_TX), ("uart_gap", dict(fl.SBUS_RX, ENG=1)))
    b = await start(dut, 1203, image, lambda t, c: ((c.uo & 1) << 7, 0xFF), idle=0)
    await b.run(2000)
    r = random.Random(1203)
    ch = [r.randrange(2048) for _ in range(16)]
    t0 = sg.now()
    b.send(0, fl.sbus_frame(ch, fl.SBUS_LOST))
    got = await expect(b, 1, 26, limit=400000)
    assert fl.sbus_parse(got) == [(ch, fl.SBUS_LOST)], got
    sg.uart("uo0", fl.sbus_frame(ch, fl.SBUS_LOST), t0, 100000, parity="even", opts=":invert_rx=yes",
            family="S.BUS (UART)", label="25-byte frame")
    clean(b)


@cocotb.test(skip=GL)
async def test_z4_spacewire(dut):
    def wire(t, c):
        return 0x80 | (c.uo >> 6 & 1) << 6 | (c.uo >> 7 & 1) << 5, 0xFF    # D -> ui_in[6], S -> ui_in[5]
    image = img(("spw_tx", {}), ("spw_rx", {}))
    b = await start(dut, 1204, image, wire, idle=0x80)
    chars = [0xFE, 0x00, 0xFF, 0x5C, 0xA3, "FCT", ("TIME", 0x2A), "EOP"]
    data = fl.spw_burst(chars)
    fb = 400
    await b.wrmem(fb, [data[k] | (data[k + 1] << 8 if k + 1 < len(data) else 0) for k in range(0, len(data), 2)])
    b.send(1, [])                                                     # SEL away from the target stream (HOSTIF 5)
    for reg, v in ((0x0D, fb), (0x0E, len(data)), (0x0C, 1 | 1 << 3 | 7 << 4)):
        await b.op([ESC, 0x72, reg, v & 0xFF, v >> 8])
    got = await expect(b, 1, len(data))
    assert fl.spw_parse(got) == chars, got
    assert await expect(b, 0, 1) == [("ev", fl.SPW_SENT)]
    clean(b)


@cocotb.test(skip=GL)
async def test_z5_qspi_flash(dut):
    r = random.Random(1205)
    mem = [r.randrange(256) for _ in range(1024)]
    m = QspiFlash(mem, 0.3)
    b = await start(dut, 1205, img(("spi_hd", fl.QSPI_HD), ("qspi_smp", {})), m.inputs)
    t0 = sg.now()
    for cmd in fl.QSPI_QE_ON:
        b.send(0, cmd)
        await b.run(1500)
    t1 = sg.now()
    b.send(0, fl.qspi_cmd(0x000123, 16))
    for e in range(4):
        await expect(b, e, 4)
    await b.run(500)
    got = fl.qspi_join(b.stream(1), b.stream(0), b.stream(2), b.stream(3))
    assert got == mem[0x123:0x133] and m.sr2 == 2 and m.cmds == [0x50, 0x31, 0x6B], (got, m.cmds)
    # `spi` reads one line at a time: the commands on IO0, then each line's bits of the 16 data bytes
    sg.spi([0x50, 0x31, 0x02, 0x6B, 0x00, 0x01, 0x23], None, t0, 0, si="uio1", family="Quad SPI flash read",
           label="commands, IO0", contains=True)
    nib = [v >> s & 15 for v in mem[0x123:0x133] for s in (4, 0)]
    for k, pad in enumerate(("uio1", "uio2", "uio4", "uio5")):
        line = [sum((nib[j + i] >> k & 1) << (7 - i) for i in range(8)) for j in range(0, 32, 8)]
        sg.spi(line, None, t1, 0, si=pad, family="Quad SPI flash read", label="data, IO%d" % k, contains=True)
    clean(b)


@cocotb.test(skip=GL)
async def test_z6_arp_udp_mii(dut):
    b = await nbench(dut, 1206, cls=MiiBench)
    image = img_of(["mii_tx"])
    await b.load(image)
    b.clear()
    b.samples = []
    mac, peer = bytes((2, 0, 0x5E, 0x10, 0x20, 0x30)), bytes((2, 0xAA, 0xBB, 0xCC, 0xDD, 0xEE))
    frames = [eth.mii_frame(fl.arp_announce(mac, "192.168.1.50")),
              eth.mii_frame(fl.udp_frame(mac, peer, "10.0.0.2", "10.0.0.1", 4000, 5005, b"cleo udp test 18 b"))]
    for k, fr in enumerate(frames):
        wa, wb, st = eth.mii_words(fr, eth.mii_nw(image))
        await b.wrmem(image.label("bufa"), wa)
        await b.wrmem(image.label("bufb"), wb)
        for e in (1, 0):
            b.send(e, st)
        await b.run(60000, lambda: len([x for x in b.stream(0) if x == ("ev", eth.MII_SENT)]) > k, "SENT")
        await b.run(200)
    got = mii_frames(b.samples)
    assert got == frames
    arp, udp = (parse_frame(f[8:]) for f in got)
    assert arp["oper"] == 1 and arp["spa"] == arp["tpa"] and udp["data"] == b"cleo udp test 18 b"
    assert b.notes() == [] and all(e.ovr == 0 for e in b.chip.eng[:2])


@cocotb.test()
async def test_z7_dman(dut):
    b = await start(dut, 1207, img(("dman_tx", {}), ("dman_rx", {})), wire66, idle=0x80)
    await b.run(300)
    t0 = b.now
    frames = [[0x00, 0xFF], [0x3C, 0xA5, 0x01, 0x80, 0x5A], [0x96]]
    for f in frames:
        b.send(0, f)
        await b.run((8 * len(f) + 6) * 50)
    got = await expect(b, 1, sum(len(f) + 1 for f in frames))
    assert fl.dman_parse(got) == [bytes(f) for f in frames], got
    assert [g[1] for g in dman_decode(xm.uo_changes(b.chip, 6, t0=t0), 50.0)] == frames
    assert await expect(b, 0, 3) == [("ev", fl.DMAN_END)] * 3
    clean(b)


@cocotb.test()
async def test_z8_dman_rx(dut):
    r = random.Random(1208)
    b = await start(dut, 1208, img(("dman_rx", {"ONE": 1, "BAUD": 500000})), idle=0xC0)       # line high
    frames = [[0x11, 0x22, 0x33], [0xC0, 0x03], [0xFE]]
    line = DmanLine(frames, 100.0, t0=b.now + 400, one=1, level=1, jitter=lambda k: r.uniform(-10, 10),
                    drop=(1, 11))
    b.wire = line.inputs
    await b.run(int(line.end - b.now) + 600)
    got = fl.dman_parse(b.stream(1))
    assert got == [bytes(frames[0]), ("error", "code"), bytes(frames[2])], got
    clean(b)


def ltc_times(r, n, fps):
    h, m, sec, f = r.randrange(24), r.randrange(60), r.randrange(60), r.randrange(fps - n)
    return [dict(hour=h, minute=m, sec=sec, frame=f + k, user=r.getrandbits(32), bgf=r.randrange(8), drop=0,
                 color=k & 1) for k in range(n)]


def ltc_bytes(t, fps):
    return fl.ltc_frame(t["hour"], t["minute"], t["sec"], t["frame"], fps, t["drop"], t["color"], t["user"], t["bgf"])


@cocotb.test()
async def test_z9_ltc(dut):
    r = random.Random(1209)
    d = {"CLK_HZ": 100 * 80 * 25, "FPS": 25}                         # 100 clk per bit
    b = await start(dut, 1209, img(("ltc_tx", d), ("ltc_rx", d)), wire66, idle=0x80)
    await b.run(300)
    t0 = b.now
    ts = ltc_times(r, 4, 25)
    b.send(0, [x for t in ts for x in ltc_bytes(t, 25)])
    got = await expect(b, 1, 3 * 9 + 1, limit=4 * 8000 + 4000)
    assert fl.ltc_parse(got, 25) == [dict(t, parity_ok=True) for t in ts[1:]] + [("error", "lost")], got
    bits = bmc_decode(xm.uo_changes(b.chip, 6, t0=t0), 100.0)
    assert [x >> i & 1 for x in sum((ltc_bytes(t, 25) for t in ts), []) for i in range(8)] == bits[:320]
    assert await expect(b, 0, 1) == [("ev", fl.LTC_FRAME)]
    clean(b)


@cocotb.test()
async def test_z10_ltc_rx(dut):
    r = random.Random(1210)
    b = await start(dut, 1210, img(("ltc_rx", {"CLK_HZ": 100 * 80 * 30})), idle=0xC0)       # line high
    ts = ltc_times(r, 6, 30)
    bits = [x for t in ts for x in ltc_bits_ref(t["hour"], t["minute"], t["sec"], t["frame"], 30, 0, t["color"],
                                                 t["user"], tuple(t["bgf"] >> k & 1 for k in range(3)))]
    line = BmcLine(bits[23:], 100 / 1.15, t0=b.now + 300, level=1, jitter=lambda k: r.uniform(-6, 6),
                   gaps={2 * 80 + 10 - 23: 300})
    b.wire = line.inputs
    await b.run(int(line.end - b.now) + 400)
    got = fl.ltc_parse(b.stream(1))
    good = [dict(t, parity_ok=True) for t in ts]
    # the dropout is inside frame 2, its sync word after it: frame 3 is found again
    assert got == [good[1], ("error", "lost"), good[3], good[4], good[5], ("error", "lost")], got
    clean(b)


def spdif_subs(r, n, first=0):
    return [("W" if k % 2 else ("B" if (first + k // 2) % 192 == 0 else "M"),
             spdif_slots(r.getrandbits(24), 0, r.randrange(2), r.randrange(2))) for k in range(n)]


def spdif_want(subs):
    return [(k, sum(x << i for i, x in enumerate(v[:24])), v[24], v[25], v[26], True) for k, v in subs]


@cocotb.test()
async def test_z11_spdif_rx(dut):
    r = random.Random(1211)
    b = await start(dut, 1211, img(("spdif_rx", {})), idle=0xC0)                         # line high
    subs = spdif_subs(r, 24, first=191)
    line = SpdifLine(subs, 50e6 / 6144000, t0=b.now + 300, level=1)
    # the decoder drops the first edge but times the next pulse from the window start: start just before the third
    # edge of the first preamble (UI 6, a 1-UI pulse follows), so its first pulse is a real one
    t_sg = sg.at(b, line.tr[2][0]) - 5
    b.wire = line.inputs
    await b.run(int(line.end - b.now) + 300)
    got = fl.spdif_parse(b.stream(1))
    assert got == spdif_want(subs)[:-1] + [("error", "lost")], got
    # `spdif` learns the pulse widths up to the second preamble; the last subframe is not confirmed: 21 of 24
    sg.case("S/PDIF receive", "spdif:data=@ui6", "spdif=samples", ["Audio 0x%x" % g[1] for g in got[2:23]], t_sg,
            parse="text", label="21 of 24 subframes, input pad")
    clean(b)


@cocotb.test()
async def test_z12_spdif_rx_relock(dut):
    r = random.Random(1212)
    b = await start(dut, 1212, img(("spdif_rx", {"FS": 44100})), idle=0x80)
    subs = spdif_subs(r, 16)
    ui = 50e6 / (44100 * 128)
    line = SpdifLine(subs, ui, t0=b.now + 300, cut=(7, 40), gap=70 * ui)
    tr = [(t, v) for t, v in line.tr if t >= line.tr[0][0] + 21 * ui]           # from UI 21 of subframe 0
    st = {"i": 0, "v": 1 - tr[0][1]}

    def wire(t, c):
        while st["i"] < len(tr) and t >= tr[st["i"]][0]:
            st["v"] = tr[st["i"]][1]
            st["i"] += 1
        return 0x08 | st["v"] << 6, 0xFF
    b.wire = wire
    await b.run(int(line.end - b.now) + 300)
    got = fl.spdif_parse(b.stream(1))
    w = spdif_want(subs)
    lost = got.index(("error", "lost"))
    assert got[:lost] == w[1:7] and got[-5:] == w[-5:-1] + [("error", "lost")], got
    clean(b)
