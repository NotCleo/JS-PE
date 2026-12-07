# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Ethernet family (docs/spec/programs/eth_design.md), RTL == ISS every clock. ETH-R1: mdio_ctrl.s (E0, MDC uio[4],
# MDIO uio[5]) talks to mdio_phy.s (E1, C45 = 1, PINS2: MDC uio_in[6], MDIO uio[7]); uio[5] and uio[7] are one wire
# (pull-up when nobody drives), uio[4] is wired to uio[6]; MDC 2.5 MHz (BIT 20). The PHY's register box is served by
# host/eth.py PhyRegs over WRMEM; frames from host/eth.py encoders.

import os
import sys

import cocotb

from test_uart import Bench, img_of, ROOT, ESC                       # noqa: E402 (sets sys.path)
from test_ws2812 import nbench                                       # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "host"))
import sigrok_hook as sg                                             # noqa: E402
import eth                                                           # noqa: E402
from jspe_asm import assemble_text                                   # noqa: E402
from eth_probe_src import SRC_FIFO_DLY, SRC_MEM, FIFO_CFG, MEM_CFG, line, runs, decode, to_bits  # noqa: E402


class MdioBench(Bench):
    def pads(self, t):
        c = self.chip
        assert not (c.uio_oe >> 5 & c.uio_oe >> 7 & 1), "MDIO driven by both at cycle %d" % t
        d = [c.uio_out >> k & 1 for k in (5, 7) if c.uio_oe >> k & 1]
        lv = d[0] if d else 1
        mdc = c.uio_out >> 4 & 1 if c.uio_oe >> 4 & 1 else 1
        uio = ((~c.uio_oe | c.uio_out) & 0x1F) | lv << 5 | mdc << 6 | lv << 7
        return 0x80 | self.hl.level(c) << 3, uio


async def pump(b, n=64):
    # run n clk, then serve the PHY's pushes: complete items -> PhyRegs -> box words by WRMEM
    await b.run(n)
    new = b.stream(1)[b.k1:]
    b.k1 += len(new)
    for x in new:
        b.buf.append(x)
        if len(b.buf) == eth.PhyRegs.item_len(b.buf[0]):
            for a, w in b.regs.item_bytes(b.buf):
                await b.wrmem(eth.MDIO_BOX + a, [w])
            b.buf = []


async def xfer(b, cmd):
    k = len(b.stream(0))
    b.send(0, cmd)
    if not eth.is_read(cmd):
        for _ in range(1600 // 64 + 4):
            await pump(b)
        return None
    t0 = b.now
    while len([x for x in b.stream(0)[k:] if x != ("ev", eth.MDIO_NOPHY)]) < 2:
        assert b.now - t0 < 20000, "no MDIO reply"
        await pump(b)
    return eth.mdio_parse(b.stream(0)[k:])[0]


@cocotb.test()
async def test_eth_r1_mdio_ctrl_to_phy(dut):
    b = await nbench(dut, 903, cls=MdioBench)
    await b.load(img_of(["mdio_ctrl", "mdio_phy"], **{"mdio_ctrl.s:BIT": 20, "mdio_ctrl.s:SMP": 10,
                                                       "mdio_phy.s:ENG": 1, "mdio_phy.s:PINS2": 1,
                                                       "mdio_phy.s:C45": 1}))
    b.clear()
    b.regs, b.k1, b.buf = eth.PhyRegs(), 0, []
    await b.wrmem(eth.MDIO_BOX, b.regs.image())
    r = b.regs
    t_sg = sg.now()
    assert await xfer(b, eth.c22_read(1, 2)) == (r.r[2], True)
    await xfer(b, eth.c22_write(1, 4, 0x0061))
    await xfer(b, eth.c22_write(1, 0, 0x9200))                    # reset: self-clearing on the host
    assert await xfer(b, eth.c22_read(1, 4)) == (0x0061, True)
    assert await xfer(b, eth.c22_read(1, 0)) == (0x1000, True)
    assert await xfer(b, eth.c22_read(2, 0)) == (0xFFFF, False)   # nobody at address 2: NOPHY
    await xfer(b, eth.c45_addr(1, 7, 0x0010))
    await xfer(b, eth.c45_write(1, 7, 0xC0DE))
    assert await xfer(b, eth.c45_read(1, 7, inc=True)) == (0xC0DE, True)
    assert await xfer(b, eth.c45_read(1, 7)) == (0, True)         # address 0x11 after the increment
    assert r.mmd == {(7, 0x10): 0xC0DE} and r.addr == {7: 0x11}
    await b.run(200)
    c22 = "%-6s %04X PHYAD: %02d REGAD: %02d"
    c45 = "ADDR: %04X %-6s %04X PRTAD: 01 DEVAD: 07"
    sg.case("MDIO", "mdio:mdc=@uio4:mdio=@uio5", "mdio=decode:frame-error",
            [c22 % ("READ:", r.r[2], 1, 2), c22 % ("WRITE:", 0x0061, 1, 4), c22 % ("WRITE:", 0x9200, 1, 0),
             c22 % ("READ:", 0x0061, 1, 4), c22 % ("READ:", 0x1000, 1, 0),
             "TA invalid (bit2)", c22 % ("READ:", 0xFFFF, 2, 0) + " ERROR",      # nobody at address 2
             c45 % (0x10, "WRITE:", 0xC0DE), c45 % (0x10, "READ:", 0xC0DE), c45 % (0x11, "READ:", 0)],
            t_sg, parse="text", label="clause 22 and 45")
    assert b.notes() == [] and b.chip.eng[0].ovr == 0 and b.chip.eng[1].ovr == 0


# ETH-R2: lp_tx.s (E0, TXP uio[0]) loops back into lp_rx.s (E1, RXD uio_in[2]); crc32.s on E2 meanwhile. Link
# pulse constants scaled (CLK_HZ 1.6 MHz: position 100 clk, period 25600 clk). FLP bursts with a code word, then
# NLPs to link up; CRC-32 of three messages against zlib. Constants given directly (the image keeps CLK_HZ 50 MHz).
class LoopBench(Bench):
    def pads(self, t):
        c = self.chip
        txp = c.uio_out & c.uio_oe & 1
        uio = ((~c.uio_oe | c.uio_out) & 0xFB) | txp << 2
        return 0x80 | self.hl.level(c) << 3, uio


@cocotb.test()
async def test_eth_r2_link_pulses_crc32(dut):
    import zlib
    b = await nbench(dut, 904, cls=LoopBench)
    d = {"lp_tx.s:TP": 100, "lp_tx.s:PW": 3, "lp_rx.s:PRE": 0, "lp_rx.s:LOSS": 65000, "lp_rx.s:TMIN": 6400,
         "lp_rx.s:TH": 150, "lp_rx.s:TEND": 328, "crc32.s:ENG": 2}          # CLK_HZ 1.6 MHz values at 50 MHz
    await b.load(img_of(["lp_tx", "lp_rx", "crc32"], **d))
    b.clear()
    msgs = [b"123456789", bytes(range(64)), b"\xff" * 20]
    for m in msgs:
        b.send(2, eth.crc_cmd(m))
    b.send(0, eth.lp_cmd(eth.LP_FLP, 0x0061))
    await b.run(3 * 25600, lambda: ("flp", 0x0061) in eth.rx_parse(b.stream(1)), "FLP decoded")
    b.send(0, eth.lp_cmd(eth.LP_NLP))
    await b.run(6 * 25600, lambda: ("up",) in eth.rx_parse(b.stream(1)), "link up")
    ev = eth.rx_parse(b.stream(1))
    assert [e for e in ev if e[0] != "flp"] == [("up",)] and all(e == ("flp", 0x0061) for e in ev[:-1]), ev
    s = b.stream(2)
    assert [eth.crc_value(s[4 * k:4 * k + 4]) for k in range(3)] == [zlib.crc32(m) for m in msgs]
    assert b.chip.uio_out >> 3 & b.chip.uio_oe >> 3 & 1 and b.notes() == []
    assert all(e.ovr == 0 for e in b.chip.eng[:3])


# ETH-R3: mii_tx.s (E0 TX_EN uio[6] + TXD0/1 uio[0..1], E1 TXD2/3 uio[2..3], slots 0,1,0,1) on a TX_CLK of 20.13 clk
# (2.5 MHz +0.65 %) at uio_in[7]; a PHY samples TX_EN / TXD at every rise. Two frames (72 bytes = NW 18, and 69
# bytes: 2 nibbles in the last word, 70 bytes: 4) one after the other; the third with ENGA's start bytes first.
class MiiBench(Bench):
    T, T0 = 20.13, 400.3

    def __init__(self, dut, seed=1):
        self.samples, self.prev = [], 0
        super().__init__(dut, seed)

    def clk(self, t):
        return 1 if t >= self.T0 and (t - self.T0) % self.T < self.T / 2 else 0

    def pads(self, t):
        c = self.chip
        lv = self.clk(t + 1 - 1e-6)
        if lv and not self.prev:
            self.samples.append((c.uio_out, c.uio_oe))
        self.prev = lv
        return 0x80 | self.hl.level(c) << 3, lv << 7


def mii_frames(samples):
    frames, cur = [], None
    for s, oe in samples:
        assert oe & 0x4F == 0x4F, "TX_EN / TXD not driven"
        if s >> 6 & 1:
            cur = (cur or []) + [s & 15]
        else:
            assert s & 15 == 0, "TXD not 0 while TX_EN is low"
            if cur is not None:
                frames.append(bytes(cur[2 * i] | cur[2 * i + 1] << 4 for i in range(len(cur) // 2)))
                cur = None
    return frames


@cocotb.test()
async def test_eth_r3_mii_tx(dut):
    b = await nbench(dut, 905, cls=MiiBench)
    img = img_of(["mii_tx"])
    await b.load(img)
    b.clear()
    b.samples = []
    frames = [eth.mii_frame(bytes(range(46))), eth.mii_frame(bytes(range(100, 157)), pad=False),
              eth.mii_frame(bytes(range(200, 255)) + b"\x01\x02\x03", pad=False)]
    for k, fr in enumerate(frames):
        wa, wb, st = eth.mii_words(fr, eth.mii_nw(img))
        await b.wrmem(img.label("bufa"), wa)
        await b.wrmem(img.label("bufb"), wb)
        for e in ((1, 0) if k < 2 else (0, 1)):
            b.send(e, st)
        await b.run(60000, lambda: len([x for x in b.stream(0) if x == ("ev", eth.MII_SENT)]) > k, "SENT")
        await b.run(200)
    assert mii_frames(b.samples) == frames
    assert b.notes() == [] and all(e.ovr == 0 for e in b.chip.eng[:2])


def probe_report(c, n):
    # (first half-bit clk, other half-bit runs, bits decoded right, clk to the first release)
    lv = line(c)
    first = next(t for t, x in enumerate(lv) if x)
    rs = runs(lv)
    bits, _ = decode(lv, first + rs[0][2] - 1, n)
    rel = next(t for t in range(first, len(lv) - 1) if lv[t] and not lv[t + 1])
    return rs[0][2], sorted(set(r[2] for r in rs[1:])), bits, rel - first


@cocotb.test()
async def test_eth_p1_manchester_fifo(dut):
    # eth_rtl_design.md 1 (A) on the RTL, lockstep every clock: head/tail pair, auto-pull at wend, 1 clk per
    # half-bit while the RX FIFO has a byte; the link (B = 4, 1 byte / 40 clk) runs dry after the buffered bytes
    b = await nbench(dut, 907)
    await b.load(assemble_text(SRC_FIFO_DLY % dict(shcfg=FIFO_CFG, base=400)))
    b.clear()
    data = bytes([0x55, 0x55, 0x55, 0xD5, 0x12, 0x34, 0xBE, 0xEF, 0x0F, 0xA5, 0xC3, 0x99])
    b.send(0, data)
    await b.run(1500)
    st, body, bits, rel = probe_report(b.chip, 8 * len(data))
    cocotb.log.info("probe A: first half-bit %d clk, runs %s, %d bits right, released after %d clk",
                    st, body, len(bits), rel)
    assert set(body) <= {1, 2} and bits[1:] == to_bits(data, 8)[1:len(bits)] and len(bits) >= 8 * 5
    assert rel < 16 * len(data)                        # the link cannot keep up: released mid-frame


@cocotb.test()
async def test_eth_p1_manchester_mem(dut):
    # eth_rtl_design.md 1 (B) on the RTL: 16-bit words from memory, the line holds a half-bit at every ld reload
    b = await nbench(dut, 908)
    words = [0x5555, 0xD555, 0x1234, 0xBEEF, 0x0F0F, 0xA5C3]
    await b.load(assemble_text(SRC_MEM % dict(shcfg=MEM_CFG, base=199, words=", ".join("0x%04X" % w for w in words))))
    b.clear()
    await b.run(400)
    lv = line(b.chip)
    holds = sorted(set(r[2] for r in runs(lv) if r[2] > 2))
    cocotb.log.info("probe B: reload holds %s clk", holds)
    assert holds and min(holds) > 2


# ETH-F1: eth_tx.s (E0, clk 20 MHz image) with frames streamed by the feeder (ARCH 2.8, D249), RTL == ISS every
# clock. The FCS of each frame comes from crc32.s run on the RTL first (E1, then stopped); host = WRMEM + WRREG
# FADDR/FLEN/FEED. Line decoded by sw/tests/eth_line.py: 64-byte frame and the largest the image's buffer holds.
@cocotb.test()
async def test_eth_f1_feeder_tx(dut):
    import random
    import zlib
    from eth_line import decode as line_decode, fcs_ok, stream_words
    b = await nbench(dut, 909)
    r = random.Random(909)
    img = img_of(["eth_tx"])
    fb, nbuf = min(img.reserved), len(img.reserved)
    hdr = bytes([0xFF] * 6 + [0x02, 0, 0, 0, 0, 0x01, 0x88, 0xB5])
    frames = [hdr + bytes(r.randrange(256) for _ in range(n - len(hdr))) for n in (60, 2 * nbuf - 12)]
    await b.load(img_of(["crc32"], ENG=1))
    b.clear()
    fcs = []
    for f in frames:
        k = len(b.stream(1))
        b.send(1, eth.crc_cmd(f))
        await b.run(10 ** 6, lambda: len(b.stream(1)) >= k + 4, "crc32.s reply")
        fcs.append(eth.crc_value(b.stream(1)[k:k + 4]))
    assert fcs == [zlib.crc32(f) for f in frames]
    await b.op([ESC, 0x22])                                # stop E1 before its code is overwritten
    img.clk = None                                         # the bench counts clocks; the image is for 20 MHz
    await b.load(img)
    b.clear()
    for f, c in zip(frames, fcs):
        data = f + c.to_bytes(4, "little")
        words, n = stream_words(data)
        for a in range(0, len(words), 256):
            await b.wrmem(fb + a, words[a:a + 256])
        t0 = b.now
        for reg, v in ((0x0D, fb), (0x0E, n), (0x0C, 1 | 1 << 3 | 7 << 4)):
            await b.op([ESC, 0x72, reg, v & 0xFF, v >> 8])
        await b.run(10 ** 6, lambda: b.chip.sig >> 7 & 1 and b.chip.rx[0].empty() and b.chip.uio_oe & 3 == 0
                    and b.now > t0 + 1300, "frame sent")
        await b.run(200)
        await b.op([ESC, 0x72, 0x03, 0, 0])                # SIG = 0 (the done flag)
        fr = [x for x in line_decode(line(b.chip)) if x["kind"] == "frame" and x["t"] > t0]
        assert len(fr) == 1 and fr[0]["err"] is None, fr
        assert fr[0]["data"] == data and fcs_ok(fr[0]["data"]) and fr[0]["idl"] in (8, 9) and fr[0]["idl_ok"]
        cocotb.log.info("ETH-F1: %d-byte frame (incl. FCS) decoded, CRC ok, TP_IDL %d clk", len(data), fr[0]["idl"])
    assert b.notes() == [] and not any(e.ovr for e in b.chip.eng)
