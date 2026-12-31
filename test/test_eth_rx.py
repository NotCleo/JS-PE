# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# 10BASE-T RX block (docs/spec/eth_rx.md, D422) at clk = 40 MHz, RTL == ISS every clock (RX8). RXD (uio_in[2]) is
# driven from the RX verification kit at its own edge times: the falling-edge sampler sees the level at mid-clock,
# the pin synchronizer the level at the rising edge, and the ISS gets both (Chip.step uio_neg).

import os
import sys

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from cocotb.utils import get_sim_time

from test_uart import Bench, img_of, ESC, MEM_WORDS, divergence   # noqa: E402 (sets sys.path)
from jspe_asm import assemble_text                                # noqa: E402
import edge_delay                                                 # noqa: E402

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sw", "tests"))  # appended: names clash with test/ (D542)
import eth_rx_stim as K                                           # noqa: E402

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "host"))
import eth                                                        # noqa: E402

TCLK = float(os.environ.get("JSPE_ETH_TCLK", "25"))             # 20: line and clock both 5/4 faster (sdf.yaml)
LAG = int(os.environ.get("JSPE_RXD_LAG_PS", "1"))               # RXD change after the rising edge; > clock latency with SDF
ERXCFG, ERXB, ERXS, ERXST, ERXCMD = 0x20, 0x21, 0x22, 0x23, 0x24


class RxBench(Bench):
    wave, w0 = None, 0.0
    smp, out = None, 0

    def rxd(self, t):
        v = self.wave.level((t - self.w0) * 25.0 / TCLK) if self.wave is not None else 0
        if not edge_delay.SLACK:
            return v
        k = round(2 * t / TCLK)                                   # one sample per clock edge; both callers ask for each
        if k != self.smp:                                         # edge delay: 0 or 1 sample, the same for both samplers
            self.smp, self.out = k, self.late(0, v << 2)[1] >> 2 & 1
        return self.out

    def play(self, line, lead=0.0):
        self.wave, self.w0 = line.wave(), get_sim_time(unit="ns") + lead
        return self.w0 + self.wave.end * TCLK / 25.0

    async def driver(self):
        # after each rising edge: the level the falling-edge sampler will see in the middle of this clock
        d = self.dut
        while True:
            await RisingEdge(d.clk)
            await Timer(LAG, unit="ps")
            t = get_sim_time(unit="ns")
            v = int(d.uio_in.value)
            d.uio_in.value = (v & ~4) | self.rxd(t - LAG / 1000.0 + TCLK / 2) << 2

    async def run(self, n, until=None, what="condition"):
        d, c, hl = self.dut, self.chip, self.hl
        for _ in range(n):
            await FallingEdge(d.clk)
            exp = (c.uo, c.uio_out, c.uio_oe)
            try:
                got = (int(d.uo_out.value), int(d.uio_out.value), int(d.uio_oe.value))
            except ValueError:
                got = None
            if got != exp:
                raise AssertionError(divergence(c.cycle, d, exp))
            t = get_sim_time(unit="ns")
            neg = self.rxd(t)
            ui = self.hl.level(c) << 3
            uio = ((~c.uio_oe | c.uio_out) & 0xFB) | self.rxd(t + TCLK / 2) << 2
            d.ui_in.value = ui
            d.uio_in.value = uio
            c.step(ui, uio, neg)
            hl.sample(c)
            if until is not None and until():
                return
        if until is not None:
            raise AssertionError("timeout at cycle %d waiting for %s" % (c.cycle, what))

    async def wrreg(self, r, v):
        await self.op([ESC, 0x72, r, v & 0xFF, v >> 8 & 0xFF])

    async def arm(self, rxb, sw, ns, rxg=0, loop=0):
        await self.wrreg(ERXB, rxb)
        await self.wrreg(ERXS, sw | (ns - 1) << 9)
        for k in range(ns):
            await self.wrmem((rxb + k * sw) & 511, [0])
        await self.wrreg(ERXCFG, 1 | loop << 1 | rxg << 2)

    async def frames(self, rxb, sw, ns, first=0, count=None):
        out = []
        for k in range(ns if count is None else count):
            sb = (rxb + ((first + k) % ns) * sw) & 511
            w = await self.rdmem(sb, sw)
            if not w[0] & 0x8000:
                break
            n = min(w[0] & 2047, 2 * (sw - 1))
            out.append((w[0], bytes(w[1 + i // 2] >> (8 * (i & 1)) & 255 for i in range(n))))
        return out


async def rxbench(dut, seed):
    cocotb.start_soon(Clock(dut.clk, TCLK, unit="ns").start())
    b = RxBench(dut, seed)
    await b.reset()
    cocotb.start_soon(b.driver())
    await b.sync()
    await b.set_link(2)
    b.fill = [b.r.getrandbits(16) for _ in range(MEM_WORDS)]
    for a in range(0, MEM_WORDS, 256):
        await b.wrmem(a, b.fill[a:a + 256])
    return b


def compare(got, expected):
    errs = [] if len(got) == len(expected) else ["frame count %d, expected %d" % (len(got), len(expected))]
    for i, ((st, data), e) in enumerate(zip(got, expected)):
        if st != K.status_word(e) or data != e.data:
            errs.append("frame %d: %04x %s.., expected %04x %s.." % (i, st, data[:6].hex(), K.status_word(e),
                                                                    e.data[:6].hex()))
    return errs


async def until_time(b, t_end):
    await b.run(10 ** 7, lambda: get_sim_time(unit="ns") > t_end, "end of the line")


# RX1 + RX2 + RX3 at system level (RX8 lockstep): golden frames, an impaired line, the status flags
@cocotb.test()
async def test_eth_rx_frames(dut):
    b = await rxbench(dut, 811)
    rxb, sw, ns = 294, 64, 2
    await b.arm(rxb, sw, ns, rxg=6)
    line = K.Line(max_len=2 * (sw - 1), seed=1)
    line.frame(K.arp_request())
    line.frame(K.udp_frame())
    await until_time(b, b.play(line))
    got = await b.frames(rxb, sw, ns)
    assert compare(got, line.expected) == [], compare(got, line.expected)
    assert await b.rdreg(0x03) >> 6 & 1, "flag G6 set by the status writes"
    await b.op([ESC, 0x72, 0x03, 0, 0])
    await b.wrmem(rxb, [0])
    await b.wrmem(rxb + sw, [0])
    for ppm, jit, pat, data, dribble in ((2000, 10.0, "uniform", K.sized_frame(126, 3), 0),
                                         (-200, 12.0, "alt", K.corrupt(K.sized_frame(70, 2)), 3)):
        jit -= 6.25 * edge_delay.SLACK                                # an edge 0 or 12.5 ns late is +-6.25 ns of jitter itself
        line = K.Line(ppm=ppm, jitter=jit, pattern=pat, seed=7, max_len=2 * (sw - 1))
        line.frame(data, dribble=dribble)
        k0 = (await b.rdreg(ERXST)) >> 11 & 7
        await until_time(b, b.play(line))
        got = await b.frames(rxb, sw, ns, first=k0, count=1)
        assert compare(got, line.expected) == [], (ppm, jit, compare(got, line.expected))
        await b.wrmem((rxb + k0 * sw) & 511, [0])
    assert await b.rdreg(ERXST) & 0x1FF == 0
    assert b.notes() == []


# RX5 ring + RX6 host-leg starvation: 4 engines spin on their own slots while a frame arrives; when they stop, the
# buffered words and the status land (TRUNC, RXUND); a second frame finds the ring full (RXDROP); nothing outside
# the ring is written
@cocotb.test()
async def test_eth_rx_starve(dut):
    b = await rxbench(dut, 812)
    for e in range(4):
        await b.load(assemble_text(".engine %d\n.entry go\n.code\n.org %d\ngo:     jmp   go\n" % (e, 20 + 4 * e)))
    rxb, sw, ns = 400, 40, 1
    await b.arm(rxb, sw, ns, rxg=2)
    mem0 = list(b.chip.mem[a] for a in range(512))
    await b.op([ESC, 0x3F])                                      # RUN all: every slot taken by its owner
    line = K.Line(seed=5, max_len=2 * (sw - 1))
    line.frame(K.sized_frame(64, 9), expect=False)
    line.frame(K.sized_frame(64, 10), expect=False)
    t_end = b.play(line)
    await b.run(10 ** 6, lambda: b.chip.erx.und, "RXUND")
    await b.op([ESC, 0x2F])                                      # STOP all
    await until_time(b, t_end)
    got = await b.frames(rxb, sw, ns)
    assert len(got) == 1 and got[0][0] & 0xA800 == 0xA800 and got[0][0] & 2047 == 64, hex(got[0][0])
    assert got[0][1][:4] == K.sized_frame(64, 9)[:4]
    st = await b.rdreg(ERXST)
    assert st & 0xFF == 1 and st >> 8 & 1, hex(st)             # second frame dropped, RXUND sticky
    ring = set(range(rxb, rxb + ns * sw))
    assert all(b.chip.mem[a] == mem0[a] for a in range(512) if a not in ring), "write outside the ring"
    await b.wrreg(ERXCMD, 2)
    assert await b.rdreg(ERXST) & 0x1FF == 0
    assert b.notes() == []


# RX9: RX off (ERXCFG en = 0), kit traffic with link pulses on uio_in[2] while lp_rx.s runs on it: RTL == ISS
# every clock and no memory write by the RX block
@cocotb.test()
async def test_eth_rx_off(dut):
    b = await rxbench(dut, 813)
    await b.load(img_of(["lp_rx"]))
    await b.op([ESC, 0x31])
    mem0 = list(b.chip.mem[a] for a in range(512))
    line = K.golden_line(names=["arp_request", "udp"], max_len=126)
    await until_time(b, b.play(line))
    assert all(b.chip.mem[a] == mem0[a] for a in range(512)), "memory written with RX off"
    assert await b.rdreg(ERXST) == 0 and await b.rdreg(ERXCFG) == 0


# RX7: eth_tx.s at 40 MHz (2 clk per half-bit) fed by the feeder, received by the RX block from the TXP pad register
# (ERXCFG loop = 1): the bytes received equal the bytes sent, CRC good
@cocotb.test()
async def test_eth_rx_loop(dut):
    from eth_line import stream_words
    b = await rxbench(dut, 814)
    img = img_of(["eth_tx"], CLK_HZ=40000000)
    img.clk = None                                               # the bench runs at 40 MHz
    fb = min(img.reserved)
    await b.load(img)
    await b.op([ESC, 0x31])
    rxb, sw, ns = 300, 64, 2
    await b.arm(rxb, sw, ns, rxg=1, loop=1)
    frames = [K.arp_request(), K.udp_frame()]
    for k, f in enumerate(frames):
        words, n = stream_words(f)
        await b.wrmem(fb, words)
        for reg, v in ((0x0D, fb), (0x0E, n), (0x0C, 1)):
            await b.wrreg(reg, v)
        await b.run(10 ** 6, lambda: b.chip.erx.ki == (k + 1) % ns and b.chip.erx.fs == 0, "frame %d received" % k)
        await b.run(10 ** 6, lambda: b.chip.uio_oe & 3 == 0, "line idle")
    got = await b.frames(rxb, sw, ns)
    assert [d for _, d in got] == frames and all(st == 0x8840 for st, _ in got), [(hex(s), d[:6].hex()) for s, d in got]
    assert b.notes() == []


# link memory traffic during reception: WRMEM / RDMEM bursts outside the ring while frames arrive (host-leg mux,
# link > rx), RTL == ISS every clock; the frames and the burst data both arrive intact
@cocotb.test()
async def test_eth_rx_link_contention(dut):
    b = await rxbench(dut, 813)
    rxb, sw, ns = 294, 64, 2
    await b.arm(rxb, sw, ns, rxg=5)
    line = K.Line(max_len=2 * (sw - 1), seed=3)
    line.frame(K.sized_frame(120, 4))
    line.frame(K.udp_frame())
    t_end = b.play(line)
    n = 0
    while get_sim_time(unit="ns") < t_end:
        a = 20 + 4 * (n % 48)
        words = [b.r.getrandbits(16) for _ in range(4)]
        await b.wrmem(a, words)
        assert await b.rdmem(a, 4) == words, "burst %d at %d" % (n, a)
        n += 1
    got = await b.frames(rxb, sw, ns)
    assert compare(got, line.expected) == [], compare(got, line.expected)
    assert n >= 6 and await b.rdreg(ERXST) & 0x1FF == 0 and b.notes() == [], n


# lp_rx.s (E1) on the receive line next to eth_tx.s (E0) and the RX block, all at 40 MHz: link pulses bring the link up,
# then frames arrive while others are sent. The frames are whole both ways, the link stays up, silence ends it. lp_rx.s has
# its real prescaler, TH and TEND; only the pulse period is scaled (400 us for 16 ms: TMIN 320 us, LOSS 2 ms).
@cocotb.test()
async def test_eth_rx_tx_with_link_pulses(dut):
    from eth_line import decode, stream_words
    b = await rxbench(dut, 815)
    img = img_of(["eth_tx", "lp_rx"], CLK_HZ=40000000, **{"eth_tx.s:FBUF_N": 160, "lp_rx.s:TMIN": 50, "lp_rx.s:LOSS": 312})
    img.clk = None                                               # the bench runs at 40 MHz
    fb = min(img.reserved)
    await b.load(img)
    rxb, sw, ns = 300, 64, 3
    await b.arm(rxb, sw, ns, rxg=6)
    line = K.Line(max_len=2 * (sw - 1), seed=11)
    for _ in range(3):
        line.nlp()
        line.idle(400e3)
    t_up = line.t
    for f in (K.arp_request(), K.udp_frame(), K.sized_frame(126, 4)):
        line.frame(f)
        line.idle(30e3)
    line.nlp()                                                   # the partner's next pulse
    w0 = get_sim_time(unit="ns")
    t_end = b.play(line)
    await b.run(10 ** 6, lambda: get_sim_time(unit="ns") > w0 + t_up, "three link pulses")
    assert eth.rx_parse(b.stream(1)) == [("up",)], b.stream(1)
    t_tx, sent = b.now, [K.arp_reply(), K.sized_frame(100, 6)]
    for f in sent:                                               # sent while the partner sends its frames
        words, n = stream_words(f)
        await b.wrmem(fb, words)
        for reg, v in ((0x0D, fb), (0x0E, n), (0x0C, 1)):
            await b.wrreg(reg, v)
        await b.run(10 ** 5, lambda: b.chip.uio_oe & 1 == 1, "frame starts")
        assert get_sim_time(unit="ns") < t_end, "not at the same time"
        await b.run(10 ** 5, lambda: b.chip.uio_oe & 3 == 0, "line idle")
    await until_time(b, t_end)
    await b.run(12000)                                           # the group end of lp_rx.s: 205 us
    got = await b.frames(rxb, sw, ns)
    assert compare(got, line.expected) == [], compare(got, line.expected)
    ev = eth.rx_parse(b.stream(1))
    cocotb.log.info("link events with frames on the line: %s", ev)
    # frames are a group that is no link pulse: one BAD at its end, and edges missed inside a frame set the overrun flag of E1
    assert ev == [("up",), ("bad",)], ev
    assert b.chip.uio_out >> 3 & b.chip.uio_oe >> 3 & 1, "link LED off"
    await b.run(100000)                                          # LOSS = 79 872 clk without a pulse
    assert eth.rx_parse(b.stream(1))[-1] == ("down",) and not b.chip.uio_out >> 3 & 1
    assert b.notes() == [0x81] and [e.ovr for e in b.chip.eng] == [0, 1, 0, 0], b.notes()
    tr = [(t, 0 if not oe & 3 else 1 if o & 1 else -1) for t, _, o, oe in b.chip.pad_trace if t > t_tx]
    lv = [v for (t, v), (t2, _) in zip(tr, tr[1:]) for _ in range(t2 - t)]
    out = [f for f in decode(lv, 2) if f["kind"] == "frame"]
    assert [f["data"] for f in out] == sent and not any(f["err"] for f in out), out
