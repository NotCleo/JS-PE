# mdio_ctrl.s against an independent MDIO PHY model (models.MdioPhy); host side = host/eth.py frame encoders.
import os
import sys
import pytest
from harness import prog, boot, simulate, ROOT, PROG
from models import MdioPhy, mdio_frame_bits, level_at

sys.path.insert(0, os.path.join(ROOT, "host"))
import eth                                                            # noqa: E402

MDC, MDIO = 4, 5


class Line:
    # MDC/MDIO from the chip's pads to the PHY models; the bus level back on uio_in[5] (pull-up when nobody drives)
    def __init__(self, phys):
        self.phys, self.seen, self.clash, self.rises, self.ck = phys, 0, 0, [], 1

    def update(self, c):
        tr = c.pad_trace
        while self.seen < len(tr):
            t, uo, out, oe = tr[self.seen]
            self.seen += 1
            sta = (out >> MDIO & 1) if oe >> MDIO & 1 else None
            ck = out >> MDC & 1
            if ck and not self.ck:
                self.rises.append((t, sta))
            self.ck = ck
            for p in self.phys:
                p.edge(t, ck, sta)

    def level(self, t, c):
        h = (c.uio_out >> MDIO & 1) if c.uio_oe >> MDIO & 1 else None
        g = [v for v in (p.level(t) for p in self.phys) if v is not None]
        if len(g) + (h is not None) > 1:
            self.clash += 1
        return h if h is not None else (g[0] if g else 1)


class Port:
    # eth.py-style port on the ISS: xfer(cmd) runs one frame (MDC rises counted) and returns the read result
    def __init__(self, phys, slot=0, img=None, e=0, **d):
        self.c = boot(img or prog("mdio_ctrl", ENG=e, **d), slot)
        self.line, self.e = Line(phys), e

    def inputs(self, t, c):
        self.line.update(c)
        return 8, self.line.level(t, c) << MDIO

    def items(self):
        return [("ev", v & 63) if v & 0x100 else v for _, v in self.c.host_out[self.e]]

    def xfer(self, cmd):
        # one frame -> (value, phy answered) for reads, None for writes
        k, r0 = len(self.items()), len(self.line.rises)
        n = (0 if cmd[1] & 0x40 else 32) + 32
        self.c.host_in[self.e] += cmd
        ok = simulate(self.c, 400000, self.inputs, until=lambda ch: len(self.line.rises) >= r0 + n and
                      (not eth.is_read(cmd) or len([x for x in self.items()[k:] if x != ("ev", 1)]) >= 2))
        assert ok, "frame did not finish"
        simulate(self.c, 30, self.inputs)
        return eth.mdio_parse(self.items()[k:])[0] if eth.is_read(cmd) else None


def session(p, phy, a):
    # C22 ID read, write + read back, C45 address / write / read / read-increment, preamble kept
    assert p.xfer(eth.c22_read(a, 2)) == (phy.r[2], True)
    assert p.xfer(eth.c22_write(a, 4, 0x01E1)) is None
    assert p.xfer(eth.c22_read(a, 4)) == (0x01E1, True)
    assert p.xfer(eth.c22_write(a, 31, 0xFFFF)) is None
    assert p.xfer(eth.c22_read(a, 31)) == (0xFFFF, True)
    assert p.xfer(eth.c45_addr(a, 1, 0x0007)) is None
    assert p.xfer(eth.c45_write(a, 1, 0xA55A)) is None
    p.xfer(eth.c45_addr(a, 1, 0x0008))
    p.xfer(eth.c45_write(a, 1, 0x0001))
    p.xfer(eth.c45_addr(a, 1, 0x0007))
    assert p.xfer(eth.c45_read(a, 1, inc=True)) == (0xA55A, True)
    assert p.xfer(eth.c45_read(a, 1)) == (0x0001, True)
    assert phy.mmd == {(1, 7): 0xA55A, (1, 8): 0x0001} and phy.a45[1] == 8 and phy.r[4] == 0x01E1


@pytest.mark.parametrize("bit,smp,slot,e", [(20, 10, 0, 0), (6, 3, 1, 0), (8, 4, 2, 3), (50, 25, 3, 1)])
def test_ctrl_session(bit, smp, slot, e):
    phy = MdioPhy(addr=5, delay=bit - 4.5)
    p = Port([phy], slot, e=e, BIT=bit, SMP=smp)
    session(p, phy, 5)
    assert phy.errors == [] and p.line.clash == 0 and p.c.eng[e].ovr == 0


def test_ctrl_frame_bits_on_the_wire():
    # every MDC rise: the station's MDIO matches the 802.3 frame bit for bit (released = None during TA + read data)
    phy = MdioPhy(addr=9)
    p = Port([phy])
    p.xfer(eth.c22_write(9, 0x1B, 0x8421))
    p.xfer(eth.c45_read(9, 3, pre=False))
    got = [b for _, b in p.line.rises]
    want = mdio_frame_bits(1, 1, 9, 0x1B, 0x8421) + mdio_frame_bits(0, 3, 9, 3, pre=0) + [None] * 18
    assert got == want


def test_ctrl_wrong_phy_address_nophy():
    # negative: nobody at address 6 -> evt NOPHY, data = the pull-up (0xFFFF); the PHY at 5 stays silent
    phy = MdioPhy(addr=5)
    p = Port([phy], 1)
    assert p.xfer(eth.c22_read(6, 1)) == (0xFFFF, False)
    assert p.items()[0] == ("ev", eth.MDIO_NOPHY)
    assert p.xfer(eth.c45_read(6, 1)) == (0xFFFF, False)
    assert p.xfer(eth.c22_read(5, 1)) == (phy.r[1], True)
    assert phy.log == [("r22", 1, phy.r[1])] and p.line.clash == 0


def test_ctrl_preamble_suppression():
    # [14] = 1: no preamble; a PHY that needs it ignores the frame (NOPHY), one with suppression answers
    strict, lax = MdioPhy(addr=1), MdioPhy(addr=2, need_pre=False)
    p = Port([strict, lax], 2)
    assert p.xfer(eth.c22_read(1, 3, pre=False)) == (0xFFFF, False)
    assert p.xfer(eth.c22_read(2, 3, pre=False)) == (lax.r[3], True)
    assert p.xfer(eth.c22_write(2, 7, 0x1234, pre=False)) is None
    assert p.xfer(eth.c22_read(1, 3)) == (strict.r[3], True)
    assert lax.r[7] == 0x1234 and p.line.clash == 0


def test_ctrl_two_phys_shared_bus():
    a, b = MdioPhy(addr=1), MdioPhy(addr=30, regs=[0xF000 | i for i in range(32)])
    p = Port([a, b], 3)
    for k in range(4):
        assert p.xfer(eth.c22_read(1, k)) == (a.r[k], True)
        assert p.xfer(eth.c22_read(30, k)) == (0xF000 | k, True)
    p.xfer(eth.c22_write(30, 0, 0x8000))
    assert b.r[0] == 0x8000 and a.r[0] != 0x8000 and p.line.clash == 0


@pytest.mark.parametrize("bit", [6, 10, 20])
def test_ctrl_phy_answer_window(bit):
    # header: a PHY driving BIT - 4.5 clk after the rising edge at its pin is read; BIT - 1.8 clk is too late
    for d, good in ((bit - 4.5, True), (bit - 1.8, False)):
        phy = MdioPhy(addr=1, delay=d, regs=[0x5555] * 32)
        p = Port([phy], 0, BIT=bit, SMP=bit // 2)
        assert (p.xfer(eth.c22_read(1, 0)) == (0x5555, True)) == good, (bit, d)


def test_ctrl_timing():
    # MDC low SMP / high BIT - SMP inside a word, idles high; MDIO driven by the chip changes only while MDC is low
    p = Port([MdioPhy(addr=1)], 0, BIT=20, SMP=10)
    p.xfer(eth.c22_write(1, 0, 0x0A0A))
    p.xfer(eth.c22_read(1, 0))
    prev, pout, fall, last = None, 0, None, None
    lows, highs = set(), set()
    for tt, uo, out, oe in p.c.pad_trace:
        ck = out >> MDC & 1
        if prev is not None and ck != prev:
            if ck == 0:
                fall = tt
                if last is not None:
                    highs.add(tt - last)
            else:
                lows.add(tt - fall)
                last = tt
        if prev == 1 and ck == 1 and oe >> MDIO & 1 and (out ^ pout) >> MDIO & 1:
            assert False, "MDIO moved while MDC high at %d" % tt
        prev, pout = ck, out
    assert lows == {10} and min(highs) == 10 and p.line.clash == 0


def ctrl_scenario(img, ph, pp, full=False):
    # T5/T6: C22 + C45 session, a wrong PHY address (NOPHY), a frame without preamble; PHY delay varied
    phy = MdioPhy(addr=5, delay=(2.0, 6.0, 10.0, 15.5)[pp % 4], need_pre=False)
    p = Port([phy], ph, img=img)
    p.xfer(eth.c22_read(6, 1))
    p.xfer(eth.c22_write(5, 4, 0x01E1, pre=False))
    if full:
        session(p, phy, 5)
    p.xfer(eth.c22_read(5, 4, pre=False))
    return p.c


# ---------------- mdio_phy.s (PHY emulator) driven by models.MdioStation, box served by host/eth.py PhyRegs -----------
from models import MdioStation                                        # noqa: E402

BOX = eth.MDIO_BOX


class PhyBench:
    # station model on MDC (uio_in[mdc]) / MDIO (uio[dio]); chip pushes served by PhyRegs after `lat` clk (WRMEM)
    def __init__(self, img, ops, T, slot=0, lat=300, regs=None, e=0, mdc=4, dio=5, t0=60.0, gap=0):
        self.c = boot(img, slot)
        self.regs = regs or eth.PhyRegs()
        for i, w in enumerate(self.regs.image()):
            self.c.mem[BOX + i] = w
        self.st = MdioStation(T, ops, t0=self.c.cycle + t0, gap=gap)
        self.e, self.mdc, self.dio, self.lat = e, mdc, dio, lat
        self.seen, self.buf, self.due, self.ch, self.clash, self.drove = 0, [], [], [], 0, []

    def line(self, t):
        return level_at(self.ch, t, 1)

    def inputs(self, t, c):
        out = c.host_out[self.e]
        while self.seen < len(out):
            self.buf.append(out[self.seen][1])
            self.seen += 1
            if len(self.buf) == eth.PhyRegs.item_len(self.buf[0]):
                self.due.append((c.cycle + self.lat, self.buf))
                self.buf = []
        while self.due and self.due[0][0] <= c.cycle:
            for a, w in self.regs.item_bytes(self.due.pop(0)[1]):
                c.mem[BOX + a] = w
        ck, d = self.st.at(t, self.line)
        cd = (c.uio_out >> self.dio & 1) if c.uio_oe >> self.dio & 1 else None
        if cd is not None:
            self.drove.append(self.st.k)
            if d is not None:
                self.clash += 1
        lv = d if d is not None else (cd if cd is not None else 1)
        if not self.ch or self.ch[-1][1] != lv:
            self.ch.append((t, lv))
        return 8, ck << self.mdc | lv << self.dio

    def run(self, limit=400000):
        ok = simulate(self.c, limit, self.inputs, until=lambda ch: self.st.done_at is not None
                      and ch.cycle > self.st.done_at + 20 and not self.due)
        assert ok, "station did not finish"
        return self.st.results


def phy_img(**d):
    return prog("mdio_phy", **d)


def c22_ops(a):
    return [("r22", a, 2), ("r22", a, 3), ("w22", a, 4, 0x01E1), ("r22", a, 4), ("w22", a, 1, 0x0000), ("r22", a, 1),
            ("w22", a, 0, 0x9000), ("idle", 40), ("r22", a, 0), ("w22", a, 31, 0xBEEF), ("r22", a, 31)]


def check_c22(res, regs):
    oui = regs.r[2], regs.r[3]
    assert res[:2] == [(True, oui[0]), (True, oui[1])]
    assert res[2] == (True, 0x01E1)
    assert res[3] == (True, 0x7809 | 0x0020)             # BMSR read-only: the host rewrote the box
    assert res[4] == (True, 0x1000)                      # reset bit self-cleared by the host
    assert res[5] == (True, 0xBEEF)


@pytest.mark.parametrize("T,slot", [(64, 0), (48, 1), (40, 2), (200, 3)])
def test_phy_c22_session(T, slot):
    b = PhyBench(phy_img(ADDR=1), c22_ops(1), T, slot)
    res = b.run()
    check_c22(res, b.regs)
    assert ("w22", 0, 0x9000) in b.regs.log and b.clash == 0 and b.c.eng[0].ovr == 0


C45_OPS = [("a45", 1, 3, 0x0007), ("w45", 1, 3, 0x1234), ("a45", 1, 3, 0x0008), ("w45", 1, 3, 0x5678),
           ("a45", 1, 3, 0x0007), ("r45", 1, 3), ("ri45", 1, 3), ("r45", 1, 3), ("a45", 1, 7, 0x0000), ("r45", 1, 7)]


@pytest.mark.parametrize("T,slot,a", [(40, 0, 1), (24, 1, 0), (100, 2, 31), (20, 3, 1)])
def test_phy_c45_session(T, slot, a):
    ops = [(o[0], a) + o[2:] for o in C45_OPS] + c22_ops(a)
    b = PhyBench(phy_img(ADDR=a, C45=1), ops, T, slot)
    res = b.run()
    assert res[:4] == [(True, 0x1234), (True, 0x1234), (True, 0x5678), (True, 0)], res[:4]
    check_c22(res[4:], b.regs)
    assert b.regs.mmd == {(3, 7): 0x1234, (3, 8): 0x5678} and b.regs.addr == {3: 8, 7: 0}
    assert b.clash == 0 and b.c.eng[0].ovr == 0


def test_phy_wrong_address_and_c45_off_silent():
    # negative: frames for other PHY addresses, C45 frames to a C22-only build, ST 11 / C22 OP 00: MDIO never driven,
    # nothing pushed, the station reads the pull-up (no TA 0)
    ops = [("r22", 2, 1), ("w22", 2, 0, 0x8000), ("r45", 1, 3), ("a45", 1, 3, 5),
           ("bits", [1] * 32 + [1, 1, 1, 0] + [0, 0, 0, 0, 1] + [0] * 5 + [1, 0] + [0] * 16),
           ("bits", [1] * 32 + [0, 1, 0, 0] + [0, 0, 0, 0, 1] + [0] * 5 + [1, 0] + [0] * 16), ("r22", 1, 2)]
    b = PhyBench(phy_img(ADDR=1), ops, 40, 1)
    res = b.run()
    assert res == [(False, 0xFFFF), (False, 0xFFFF), (True, b.regs.r[2])]
    assert b.c.host_out[0] == [] and b.regs.r[0] == 0x1000 and b.clash == 0
    assert all(k >= b.st.k - 20 for k in b.drove)         # driven only in the last frame


def test_phy_bad_ta_short_preamble_ignored():
    # negative: write with TA 11 (no box change, no push); a read with a 16-bit preamble (< NPRE: ignored); a
    # read right after them still answers
    bad_ta = [1] * 32 + [0, 1, 0, 1] + [0, 0, 0, 0, 1] + [0, 0, 1, 0, 0] + [1, 1] + [1, 0] * 8
    ops = [("bits", bad_ta), ("r22", 1, 4, {"pre": 16}), ("idle", 4), ("r22", 1, 4)]
    b = PhyBench(phy_img(ADDR=1), ops, 40, 2)
    res = b.run()
    assert res == [(False, 0xFFFF), (True, b.regs.r[4])] and b.c.host_out[0] == [] and b.clash == 0


def test_phy_back_to_back_writes_host_slow():
    # 8 writes back to back with the host serving each 2000 clk later: the box keeps the raw value meanwhile
    ops = [("w22", 1, 16 + k, 0x1111 * k) for k in range(8)] + [("r22", 1, 16 + k) for k in range(8)]
    b = PhyBench(phy_img(ADDR=1), ops, 40, 0, lat=2000)
    res = b.run()
    assert res == [(True, 0x1111 * k) for k in range(8)] and b.c.eng[0].ovr == 0
    assert [x for x in b.regs.log] == [("w22", 16 + k, 0x1111 * k) for k in range(8)]


def c45_read_after_addr(T, lat, gap=0, dev=3):
    r = eth.PhyRegs()
    r.mmd[(3, 7)], r.mmd[(1, 0)] = 0xABCD, 0x1111
    b = PhyBench(phy_img(ADDR=1, C45=1), [("a45", 1, 3, 7), ("r45", 1, dev)], T, 0, lat=lat, regs=r, gap=gap)
    return b.run()[0][1]


@pytest.mark.parametrize("T", [20, 40])
def test_phy_c45_host_refill_bound(T):
    # header rule: the host refills word 32 < 45.5 MDC periods (+ the station's gap) after the address push
    assert c45_read_after_addr(T, int(45.5 * T)) == 0xABCD
    assert c45_read_after_addr(T, 46 * T) != 0xABCD                  # one period later: stale (the rule is real)
    assert c45_read_after_addr(T, 60 * T, gap=20) == 0xABCD


def test_phy_c45_read_other_devad_gets_last_addressed():
    # documented limit: one word 32 for all MMDs, a read of DEVAD 1 after an address frame to DEVAD 3 gets MMD 3's value
    assert c45_read_after_addr(40, 300, dev=1) == 0xABCD


def test_phy_invalid_st_aliases():
    # documented limit: ST 11 OP 10 PHYAD 11000 REGAD 00100 = 1 1 1 0 absorbed as preamble ones + the first 0, read as a
    # C22 read of PHYAD 1 three bits late: the emulator drives MDIO up to 3 bits into the next preamble; that frame
    # is still answered (32 ones >= NPRE); a 3-bit gap avoids the overlap
    hdr = [1] * 32 + [1, 1, 1, 0] + [1, 1, 0, 0, 0] + [0, 0, 1, 0, 0]
    for idle, clash in ((0, True), (3, False)):
        b = PhyBench(phy_img(ADDR=1), [("bits", hdr + [None] * 18), ("idle", idle), ("r22", 1, 2)], 40, 0)
        res = b.run()
        first = [k for k in b.drove if k < len(hdr) + 18 + idle + 3]
        assert min(first) == len(hdr) + 3 and max(first) == len(hdr) + 20, (min(first), max(first))
        assert res == [(True, b.regs.r[2])] and (b.clash > 0) == clash


def test_phy_rate():
    # header max MDC (station sampling just before each rise): C45 = 1 build 20 clk (2.5 MHz), C22 build 16 clk
    # (3.1 MHz), every slot phase; 12 clk fails (negative: the limit is real)
    def good(T, slot, c45):
        ops = ([(o[0], 1) + o[2:] for o in C45_OPS] if c45 else []) + c22_ops(1)
        try:
            b = PhyBench(phy_img(ADDR=1, C45=c45), ops, T, slot)
            res = b.run()
            if c45:
                assert res[:4] == [(True, 0x1234), (True, 0x1234), (True, 0x5678), (True, 0)]
            check_c22(res[4 if c45 else 0:], b.regs)
            return b.clash == 0 and b.c.eng[0].ovr == 0
        except AssertionError:
            return False
    assert all(good(20, s, 1) and good(16, s, 0) for s in range(4))
    assert not good(12, 1, 0)


# ---------------- lockstep in the ISS: mdio_ctrl.s (E0, MDC uio[4], MDIO uio[5]) <-> mdio_phy.s (E1, PINS2: MDC
# uio_in[6], MDIO uio[7]); uio[5] and uio[7] one wire with a pull-up, uio[4] wired to uio[6] ------------------------
def pair_img(bit=20, smp=10, **phy):
    from jspe_asm import assemble
    d = {"mdio_ctrl.s:BIT": bit, "mdio_ctrl.s:SMP": smp, "mdio_phy.s:ENG": 1, "mdio_phy.s:PINS2": 1}
    d.update({"mdio_phy.s:" + k: v for k, v in phy.items()})
    return assemble([os.path.join(PROG, n + ".s") for n in ("mdio_ctrl", "mdio_phy")],
                    {k: str(v) for k, v in d.items()})


class Pair:
    def __init__(self, img, slot=0, lat=300, bit=20):
        self.c, self.bit = boot(img, slot), bit
        self.regs = eth.PhyRegs()
        for i, w in enumerate(self.regs.image()):
            self.c.mem[BOX + i] = w
        self.lat, self.seen, self.buf, self.due, self.clash, self.got = lat, 0, [], [], 0, 0

    def inputs(self, t, c):
        out = c.host_out[1]
        while self.seen < len(out):
            self.buf.append(out[self.seen][1])
            self.seen += 1
            if len(self.buf) == eth.PhyRegs.item_len(self.buf[0]):
                self.due.append((c.cycle + self.lat, self.buf))
                self.buf = []
        while self.due and self.due[0][0] <= c.cycle:
            for a, w in self.regs.item_bytes(self.due.pop(0)[1]):
                c.mem[BOX + a] = w
        oe, o = c.uio_oe, c.uio_out
        drv = [o >> k & 1 for k in (5, 7) if oe >> k & 1]
        if len(drv) > 1:
            self.clash += 1
        lv = min(drv) if drv else 1
        return 8, (o >> 4 & 1) << 6 | lv << 5 | lv << 7

    def items(self):
        return [("ev", v & 63) if v & 0x100 else v for _, v in self.c.host_out[0]]

    def xfer(self, cmd):
        k = len(self.items())
        self.c.host_in[0] += cmd
        if eth.is_read(cmd):
            ok = simulate(self.c, 100000, self.inputs, until=lambda ch: len([x for x in self.items()[k:]
                                                                              if x != ("ev", 1)]) >= 2)
            assert ok, "no reply"
            return eth.mdio_parse(self.items()[k:])[0]
        simulate(self.c, 3000, self.inputs, until=lambda ch: not ch.host_in[0])
        simulate(self.c, 70 * self.bit + self.lat + 100, self.inputs)        # frame out, push served
        return None


def pair_session(p):
    r = p.regs
    assert p.xfer(eth.c22_read(1, 2)) == (r.r[2], True) and p.xfer(eth.c22_read(1, 3)) == (r.r[3], True)
    p.xfer(eth.c22_write(1, 4, 0x0061))
    p.xfer(eth.c22_write(1, 0, 0x9200))                         # reset + restart AN: self-clearing on the host
    assert p.xfer(eth.c22_read(1, 4)) == (0x0061, True)
    assert p.xfer(eth.c22_read(1, 0)) == (0x1000, True)
    assert p.xfer(eth.c22_read(2, 0)) == (0xFFFF, False)        # nobody at address 2: NOPHY
    p.xfer(eth.c45_addr(1, 7, 0x0010))
    p.xfer(eth.c45_write(1, 7, 0xC0DE))
    assert p.xfer(eth.c45_read(1, 7, inc=True)) == (0xC0DE, True)
    assert p.xfer(eth.c45_read(1, 7)) == (0, True)              # address 0x11 after the increment
    assert p.xfer(eth.c22_read(1, 4, pre=False)) == (0xFFFF, False)   # no preamble: the emulator does not answer


@pytest.mark.parametrize("bit,slot", [(20, 0), (20, 3), (40, 1)])
def test_lockstep_ctrl_phy(bit, slot):
    p = Pair(pair_img(bit, bit // 2, C45=1), slot, bit=bit)
    pair_session(p)
    assert p.clash == 0 and p.c.eng[0].ovr == 0 and p.c.eng[1].ovr == 0
    assert p.regs.mmd == {(7, 0x10): 0xC0DE} and p.regs.addr == {7: 0x11}


def phy_scenario(img, ph, pp, full=False):
    # T5/T6: C45 + C22 sessions at MDC 20 clk (C45 frames ignored by a C45 = 0 build), a bad TA, a foreign address
    bad_ta = [1] * 32 + [0, 1, 0, 1] + [0, 0, 0, 0, 1] + [0, 0, 1, 0, 0] + [1, 1] + [1, 0] * 8
    ops = [(o[0], 1) + o[2:] for o in C45_OPS] + [("bits", bad_ta), ("r22", 2, 1), ("w22", 3, 1, 0)]
    ops += c22_ops(1) if full else [("r22", 1, 4), ("w22", 1, 4, 0x01E1)]
    b = PhyBench(img, ops, (20, 22, 26, 40)[pp % 4], ph, t0=60.0 + pp * 0.25)
    b.run()
    return b.c
