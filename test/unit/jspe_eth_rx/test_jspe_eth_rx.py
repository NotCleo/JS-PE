# jspe_eth_rx block test: RX verification kit lines as sample pairs, random grants and register writes, every clock
# against the ISS EthRx; received frames against the kit's expected frames.
import os
import random
import sys
from types import SimpleNamespace

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../sw/tests"))
from jspe_iss import EthRx            # noqa: E402
import eth_rx_stim as K               # noqa: E402

SEED = int(os.environ.get("JSPE_SEED", "1"))
WE = {0x20: 1, 0x21: 2, 0x22: 4, 0x24: 8}


def val(dut, name, n):
    try:
        return int(getattr(dut, name).value)
    except ValueError:
        raise AssertionError("clk %d: %s is %s" % (n, name, getattr(dut, name).value)) from None


class Bench:
    def __init__(self, dut, seed, p_gnt=0.4):
        self.dut, self.r, self.p_gnt = dut, random.Random(seed), p_gnt
        self.mem = [self.r.randrange(0x8000) for _ in range(512)]
        self.chip = SimpleNamespace(cycle=0, undef_reads=0)
        self.m = EthRx(self.chip)
        self.m.frames = []
        self.n, self.rd = 0, None
        self.cov = dict(frames=0, drop=0, und=0, bad=0, trunc=0)

    async def reset(self):
        d = self.dut
        for s in ("we", "wdata", "s_neg", "s_pos", "lp", "gnt", "mem_rdata"):
            getattr(d, s).value = 0
        d.rst_n.value = 0
        await RisingEdge(d.clk)
        await RisingEdge(d.clk)
        await FallingEdge(d.clk)
        d.rst_n.value = 1

    async def clock(self, s_neg=0, s_pos=0, wr=None, grant=None):
        d, m, n = self.dut, self.m, self.n
        r, v = wr if wr else (None, 0)
        d.we.value = WE.get(r, 0)
        d.wdata.value = v
        lp = s_neg ^ (n & 1)              # loop source: a different signal than the pin
        d.s_neg.value, d.s_pos.value, d.lp.value = s_neg, s_pos, lp
        if m.loop:
            s_neg = s_pos = lp
        xr = m.req()
        g = (self.r.random() < self.p_gnt) if grant is None else grant
        take = xr is not None and g
        d.gnt.value = int(take)
        d.mem_rdata.value = self.mem[self.rd] if self.rd is not None else self.r.randrange(65536)
        await Timer(1, unit="ns")          # inputs set at the falling edge, outputs compared before the rising edge
        if r is not None:
            m.we[r] = v
        want_bad = r is not None and m.refused(r, v)
        assert val(d, "req", n) == int(xr is not None), "clk %d req" % n
        if xr is not None:
            assert val(d, "x_we", n) == int(xr[0] != "r"), "clk %d we" % n
            assert val(d, "addr", n) == xr[1], "clk %d addr %x %x" % (n, val(d, "addr", n), xr[1])
            if xr[0] != "r":
                assert val(d, "x_wdata", n) == xr[2], "clk %d wdata %x %x" % (n, val(d, "x_wdata", n), xr[2])
        assert val(d, "bad", n) == int(want_bad), "clk %d bad" % n
        assert val(d, "st", n) == m.st(), "clk %d st %x %x" % (n, val(d, "st", n), m.st())
        assert val(d, "cfg", n) == m.cfg() and val(d, "rxb", n) == m.rxb, "clk %d cfg" % n
        assert val(d, "slots", n) == m.sw | m.ns << 9, "clk %d slots" % n
        env = SimpleNamespace(mem=self.mem, sig_clr=0, sig_xset=0, mem_write_h=None)
        m.step(env, take, s_neg, s_pos)
        assert val(d, "sig_set", n) == env.sig_xset and val(d, "sig_clr", n) == env.sig_clr, "clk %d sig" % n
        self.rd = xr[1] if take and xr[0] == "r" else None
        if env.mem_write_h is not None:
            self.mem[env.mem_write_h[0]] = env.mem_write_h[1]
        self.cov["bad"] += want_bad
        await RisingEdge(d.clk)
        await FallingEdge(d.clk)
        self.n += 1
        self.chip.cycle += 1

    async def arm(self, rxb, sw, ns, rxg=0):
        await self.clock(wr=(0x21, rxb))
        await self.clock(wr=(0x22, sw | (ns - 1) << 9))
        for k in range(ns):
            self.mem[(rxb + k * sw) & 511] = 0
        await self.clock(wr=(0x20, 1 | rxg << 2))

    def take_frames(self, sw, free=True):
        out = []
        for _, sb, stw in self.m.frames:
            L = stw & 2047
            b = bytearray()
            for i in range(min(L, 2 * (sw - 1))):
                b.append(self.mem[(sb + 1 + i // 2) & 511] >> (8 * (i & 1)) & 255)
            out.append(SimpleNamespace(data=bytes(b), status=stw))
            if free:
                self.mem[sb] = 0
        self.m.frames = []
        self.cov["frames"] += len(out)
        return out


def compare(got, expected):
    errs = []
    if len(got) != len(expected):
        errs.append("frame count %d, expected %d" % (len(got), len(expected)))
    for i, (g, e) in enumerate(zip(got, expected)):
        if g.status != K.status_word(e):
            errs.append("frame %d status %04x, expected %04x" % (i, g.status, K.status_word(e)))
        if g.data != e.data:
            errs.append("frame %d data %s.., expected %s.." % (i, g.data[:8].hex(), e.data[:8].hex()))
    return errs


async def play(b, line, sw, phase, free_every=1):
    got = []
    for k, (sn, sp) in enumerate(K.pairs(line.wave(), 25.0, phase)):
        await b.clock(sn, sp)
        if k % free_every == 0 and b.m.frames:
            got += b.take_frames(sw)
    got += b.take_frames(sw)
    return got


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 25, unit="ns").start())


@cocotb.test()
async def rx1_golden(dut):
    await start(dut)
    b = Bench(dut, SEED)
    await b.reset()
    await b.arm(294, 64, 2)
    line = K.golden_line(max_len=126)
    got = await play(b, line, 64, 7.0)
    assert compare(got, line.expected) == [], compare(got, line.expected)[:4]
    assert b.m.drop == 0 and b.m.und == 0
    dut._log.info("RX1 %d frames, %d clk" % (len(got), b.n))


@cocotb.test()
async def rx2_impair(dut):
    await start(dut)
    for seed, (ppm, jit, pat) in enumerate([(200, 13.5, "uniform"), (-200, 13.5, "uniform"), (2000, 10, "uniform"),
                                            (-2000, 10, "uniform"), (0, 12, "alt"), (-200, 12, "alt")]):
        b = Bench(dut, SEED * 100 + seed)
        await b.reset()
        await b.arm(100, 80, 3, rxg=5)
        line = K.Line(ppm=ppm, jitter=jit, pattern=pat, seed=seed, max_len=158)
        for d in (K.arp_request(), K.udp_frame(), K.sized_frame(64 + seed * 17, seed)):
            line.frame(d)
        got = await play(b, line, 80, b.r.uniform(0, 25))
        assert compare(got, line.expected) == [], (ppm, jit, pat, compare(got, line.expected)[:4])


@cocotb.test()
async def rx3_flags(dut):
    await start(dut)
    b = Bench(dut, SEED + 7)
    await b.reset()
    await b.arm(300, 40, 2)
    line = K.Line(seed=3, max_len=78)
    line.frame(K.corrupt(K.sized_frame(70, 2)), dribble=3)   # ALIGN
    line.frame(K.sized_frame(63, 4))                          # RUNT
    line.frame(K.sized_frame(120, 5))                         # TRUNC
    line.frame(K.sized_frame(64, 6), dribble=5)               # dribble, CRC good
    got = await play(b, line, 40, 3.0)
    assert compare(got, line.expected) == [], compare(got, line.expected)[:4]
    b.cov["trunc"] += 1


@cocotb.test()
async def rx5_ring(dut):
    # consumer never frees a slot: 2 frames land, 3 are dropped; low grant rate; refused writes mid-traffic
    await start(dut)
    b = Bench(dut, SEED + 11, p_gnt=0.05)
    await b.reset()
    await b.arm(400, 50, 2, rxg=3)
    line = K.Line(seed=9, max_len=98)
    for i in range(5):
        line.frame(K.sized_frame(64 + 9 * i, i))
    for sn, sp in K.pairs(line.wave(), 25.0, 11.0):
        x = b.r.random()
        wr = (b.r.choice([0x21, 0x22]), b.r.randrange(65536)) if x < 0.001 else (0x24, 1) if x < 0.002 else None
        await b.clock(sn, sp, wr=wr)
    got = b.take_frames(50, free=False)
    assert compare(got, line.expected[:2]) == [], compare(got, line.expected[:2])[:4]
    assert b.m.drop == 3 and b.cov["bad"] > 0, (b.m.drop, b.cov)


@cocotb.test()
async def rx_random_regs(dut):
    # lockstep only: random register writes incl. en on/off and loop, random grants, kit traffic with a glitch
    await start(dut)
    b = Bench(dut, SEED + 13, p_gnt=0.3)
    await b.reset()
    await b.arm(10, 30, 4, rxg=1)
    line = K.Line(seed=4, jitter=8.0, max_len=58)
    for i in range(6):
        line.frame(K.sized_frame(64 + 20 * i, i), gap=3000.0)
        line.nlp()
    line.glitch(line.spans[2][0] + 20000.0, 30.0)
    for k, (sn, sp) in enumerate(K.pairs(line.wave(), 25.0, 5.0)):
        wr = None
        if b.r.random() < 0.0005:
            wr = (b.r.choice([0x20, 0x20, 0x21, 0x22, 0x24]), b.r.randrange(65536))
        await b.clock(sn, sp, wr=wr)
        if b.m.frames:
            b.take_frames(b.m.sw)
    dut._log.info("RXR frames %d drop %d und %d bad %d" % (b.cov["frames"], b.m.drop, b.m.und, b.cov["bad"]))


@cocotb.test()
async def rx_sfd_while_closing(dut):
    # status write of frame 0 starved past the next SFD (96 bit times): frame 1 ignored (RXDROP + 1), frame 2 normal
    await start(dut)
    b = Bench(dut, SEED + 17, p_gnt=1.0)
    await b.reset()
    await b.arm(300, 40, 4, rxg=2)
    line = K.Line(seed=6, max_len=78)
    for i in range(3):
        line.frame(K.sized_frame(64 + 4 * i, i), gap=K.IFG - 300.0)
    seen_ign = False
    for sn, sp in K.pairs(line.wave(), 25.0, 7.0):
        hold = b.m.fs == 2 and b.m.drop == 0
        seen_ign |= bool(b.m.ign)
        await b.clock(sn, sp, grant=False if hold else None)
    got = b.take_frames(40)
    exp = [line.expected[0], line.expected[2]]
    assert compare(got, exp) == [], compare(got, exp)[:4]
    assert seen_ign and b.m.drop == 1 and not b.m.ign, (seen_ign, b.m.drop, b.m.ign)
