# mdio_ctrl.s against an independent MDIO PHY model (models.MdioPhy); host side = host/eth.py frame encoders.
import os
import sys
import pytest
from harness import prog, boot, simulate, ROOT
from models import MdioPhy, mdio_frame_bits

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
