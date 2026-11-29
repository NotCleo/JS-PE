# PROTOCOL_MATRIX 3.6 probe (eth_design.md (f)): RMII-10 / MII TX from one engine, measured in the ISS.
# RMII at 10 Mb/s: TXD[1:0] dibit held 10 REF_CLK (50 MHz = clk) cycles, both bits valid in every cycle. MII at
# 10 Mb/s: TXD[3:0] nibble per TX_CLK (2.5 MHz = 20 clk) + TX_EN + TX_CLK input; 100 Mb/s: 25 MHz (2 clk).
from harness import boot, simulate, assemble_text, record

WORDS = [0x5555, 0xD555, 0x1234, 0xBEEF, 0x0F0F, 0xA5C3]


def rmii_src(slots=""):
    # one dibit per timer tick (period 10 clk): TXD0 = p0, TXD1 = p1, LSB first; words from memory
    return """.engine 0
.pad uio0, p0
.pad uio1, p1
.init
        li    R0, #9
        mov   P, R0
        li    R0, #0x1F
        wcfg  SHCFG, R0
        li    R0, #199
.entry go
.code
.org 100
go:     ld    S, [R0+1]!
        tsync
w:      loop {
          @tick : p0 <- out
          p1 <- out
        }
        ld    S, [R0+1]!
        jmp   w
.org 200
.word %s
""" % ", ".join("0x%04X" % w for w in WORDS) + slots


def probe(slots):
    img = assemble_text(rmii_src(slots))
    c = boot(img, 0)
    simulate(c, 1000)
    ch = {0: [], 1: []}
    prev = None
    for t, uo, out, oe in c.pad_trace:
        for k in (0, 1):
            if prev is not None and (out ^ prev) >> k & 1:
                ch[k].append(t)
        prev = out
    heads = [cy for cy, pc, late, nm, le in c.eng[0].fires if pc == img.label("w")]
    gaps = [b - a for a, b in zip(heads, heads[1:])]
    return {"dibit clk": sorted(set(gaps)), "p0/p1 skew": min(b - a for a in ch[0] for b in ch[1] if b >= a)
            if ch[0] and ch[1] else None, "late ticks": c.eng[0].ovr}


def test_rmii10_mii_tx_probe():
    # measured: dibit spacing per slot map (10 needed every time), TXD0/TXD1 skew (0 needed), the word reload
    res = {m: probe(s) for m, s in (("default", ""), ("solo", "\n.slots 0, 0, 0, 0\n"))}
    record("3.6 RMII-10/MII TX probe", True, str(res))
    print("eth probe", res)
    for r in res.values():
        assert r["p0/p1 skew"] == 1                    # TXD1 one clk after TXD0: a mixed dibit for 1 of 10 cycles
    assert max(res["default"]["dibit clk"]) > 10       # default map: the reload every 8 dibits stretches one (12 + 8)
    assert res["solo"]["dibit clk"] == [10]


# ---------------- mii_tx.s: MII 10 Mb/s TX from memory on two engines, sampled by models.MiiTxPhy -----------------
import os                                                             # noqa: E402
import random                                                         # noqa: E402
import sys                                                            # noqa: E402
import pytest                                                         # noqa: E402
from harness import prog, ROOT, deadline_delays, arm_steps            # noqa: E402
from jspe_asm import slot_gap, slot_chain                             # noqa: E402
from models import MiiTxPhy                                           # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "host"))
import eth                                                            # noqa: E402


MINT = 9                                                              # measured (header)


class _Host:
    def __init__(self, c):
        self.c = c

    def wrmem(self, a, words):
        for i, w in enumerate(words):
            self.c.mem[a + i] = w

    def send(self, e, b):
        self.c.host_in[e] += list(b)


def mii_run(frames, T=20.0, slot=0, nw=18, duty=0.5, jit=0.0, seed=0, start=None, ipg=480, skew=0, **defs):
    # frames sent one after the other: start bytes after `start` clk (random offset vs TX_CLK), the next after SENT
    img = prog("mii_tx", NW=nw, **defs)
    c = boot(img, slot)
    r = random.Random(seed)
    phy = MiiTxPhy(T, t0=c.cycle + 30 + r.random() * T, duty=duty, jit=jit, seed=seed)
    ea = img.owner[img.label("fra")]
    h, sent = _Host(c), 0
    inp = (lambda t, ch: (8, phy.clk(t) << 7))
    for fr in frames:
        simulate(c, int(start if start is not None else r.random() * 3 * T), inp)
        if skew:                                       # one engine's start bytes |skew| clk after the other's
            wa, wb, st = eth.mii_words(fr, nw)
            h.wrmem(img.label("bufa"), wa)
            h.wrmem(img.label("bufb"), wb)
            eb = img.owner[img.label("frb")]
            first, second = (eb, ea) if skew > 0 else (ea, eb)
            h.send(first, st)
            simulate(c, abs(skew), inp)
            h.send(second, st)
        else:
            eth.mii_load(h, img, fr, nw)
        ok = simulate(c, int((len(fr) * 2 + 40) * T * 1.2) + 400, inp,
                      until=lambda ch: sum(1 for x in ch.host_out[ea] if x[1] & 0x100) > sent)
        assert ok, "no SENT"
        sent += 1
        simulate(c, ipg, inp)
    got, viol, idle_bad = phy.decode(c.pad_trace, c.cycle - 1)
    return c, img, got, viol, idle_bad


def frame(n, seed=1, pad=True):
    r = random.Random(seed)
    return eth.mii_frame(bytes(r.randrange(256) for _ in range(n)), pad=pad)


def check(res, frames):
    c, img, got, viol, idle_bad = res
    assert got == frames and viol == 0 and idle_bad == 0, (len(got), viol, idle_bad)
    ea = img.owner[img.label("fra")]
    assert [x[1] for x in c.host_out[ea]] == [0x100 | eth.MII_SENT] * len(frames)
    assert all(e.ovr == 0 for e in c.eng)


@pytest.mark.parametrize("T,slot,duty", [(20.0, 0, 0.5), (20.13, 1, 0.35), (19.9, 2, 0.65), (40.0, 3, 0.5)])
def test_mii_tx_min_frames(T, slot, duty):
    # 72-byte frames (46-byte payload padded to 60 + FCS + preamble / SFD) = NW 18 exactly, two back to back
    fr = [frame(46, 1), frame(60, 2)]
    check(mii_run(fr, T, slot, duty=duty, seed=slot), fr)


@pytest.mark.parametrize("n,slot", [(61, 0), (62, 1), (63, 2), (100, 3), (180, 1)])
def test_mii_tx_any_length_other_engines(n, slot):
    # second config: ENGA 2, ENGB 3, NW 60, ORG 100; lengths with k = 1..8 nibbles in the last word, TX_CLK +-100 ppm
    # x 50 and jitter
    fr = [frame(n, n, pad=False), frame(n + 1, n + 1, pad=False)]
    check(mii_run(fr, 20.0 * (1 + 0.0025 * (slot - 1.5)), slot, nw=60, jit=1.0, seed=n, ENGA=2, ENGB=3, ORG=100), fr)


def test_mii_tx_start_offset_sweep():
    # the start bytes at every clk offset over two TX_CLK periods: both engines always begin on the same rise
    for off in range(40):
        fr = [frame(46, off)]
        check(mii_run(fr, 20.0, off % 4, start=off, seed=0), fr)


@pytest.mark.parametrize("skew", [7, 200, -7, -200])
def test_mii_tx_start_bytes_skewed(skew):
    # ENGB's bytes first (ENGA still waiting on @hrx when GR rises: GR is a level guard) or ENGA's first (ENGA waits
    # for GR); found on the RTL (ETH-R3) with a latched @rise on GR
    fr = [frame(46, 5), frame(50, 6)]
    check(mii_run(fr, 20.0, abs(skew) % 4, skew=skew, seed=1), fr)


def test_mii_tx_rate_limit():
    # header: period 16 clk (static bound) and MINT clk (measured) work at every slot phase; MINT - 1 fails
    def good(T):
        try:
            fr = [frame(46, 3)]
            for s in range(4):
                check(mii_run(fr, T, s, seed=s), fr)
            return True
        except AssertionError:
            return False
    assert good(16) and good(MINT) and not good(MINT - 1)


def test_mii_host_rejects_bad_lengths():
    with pytest.raises(ValueError):
        eth.mii_words(b"\x55" * 3, 18)                                 # 1 word: minimum is 2
    with pytest.raises(ValueError):
        eth.mii_words(frame(100), 18)                                  # 112 bytes > 72
    wa, wb, st = eth.mii_words(frame(46), 18)
    assert len(wa) == len(wb) == 18 and st == [17, 0x1F]
    assert eth.mii_words(b"\x55" * 9, 18)[2] == [2, 0x13]              # 18 nibbles: 2 full words + 2


def test_mii_tx_bounds():
    # every .deadline and every guarded step of both engines, 4 slot phases: measured arming delay <= bound
    rows, n, bad = [], 0, []
    for ph in range(4):
        c, img, got, viol, idle = mii_run([frame(46, ph), frame(61, ph, pad=False)], 20.0, ph, nw=19, seed=ph,
                                          jit=1.0)
        for d in img.deadlines:
            ms = deadline_delays(c, d)
            rows.append((d["line"], d["bound"], max(ms) if ms else None))
            if not ms or max(ms) > d["bound"]:
                bad.append(rows[-1])
        sm = img.slots()
        for e in (0, 1):
            for s in arm_steps(c, img, e, slot_gap(sm, e), slot_chain(sm, e)):
                n += 1
                if s["bound"] is None or s["measured"] > s["bound"] or s["target"] != s["next"] or s["miss"]:
                    bad.append((ph, e, hex(s["g"]), s["measured"], s["bound"]))
    record("T5 mii_tx: bound >= measured, 4 phases", not bad, " ".join("L%d %s/%s" % r for r in rows[:6]))
    assert n > 300 and not bad, (n, bad[:8])


RMII2 = """
.engine 0
.pad uio0, p0
.pad uio1, p1
.init
        li    R0, #24 | (24 << 8)
        wcfg  BIND01, R0
        li    R0, #0 | (24 << 8)
        wcfg  BIND23, R0
        li    R0, #0x1F
        wcfg  SHCFG, R0
        li    R0, #9
        mov   P, R0
        li    R0, #199
        li    R1, #%(n)d
.entry g0
.code
.org 100
g0:     ld    S, [R0+1]!
        @rise p2 : tsync
w0:     loop { @tick : p0 <- out, p1 <- 1 }
        ld    S, [R0+1]!
        add   R1, #-1
        jnz   w0
        @tick : p0 <- 0, p1 <- 0
h0:     jmp   h0
.engine 1
.pad uio2, p0
.init
        li    R0, #24
        wcfg  BIND01, R0
        li    R0, #0x1F
        wcfg  SHCFG, R0
        li    R0, #9
        mov   P, R0
        li    R0, #279
        li    R1, #%(n)d
.entry g1
.code
.org 150
g1:     ld    S, [R0+1]!
        @rise p1 : tsync
w1:     loop { @tick : p0 <- out }
        ld    S, [R0+1]!
        add   R1, #-1
        jnz   w1
        @tick : p0 <- 0
h1:     jmp   h1
.org 200
.word %(a)s
.org 280
.word %(b)s
"""


def rmii2(slots, ph):
    # RMII 10 Mb/s from two timer-locked engines (TXD0 + TX_EN on E0, TXD1 on E1), both timers started by one
    # external pin (ui_in[0]); a PHY sampling every REF_CLK (= clk) while TX_EN: each dibit must hold 10 clk
    fr = frame(46, 9)
    dib = [b >> s & 3 for b in fr for s in (0, 2, 4, 6)]
    ws = [[sum((dib[16 * w + i] >> k & 1) << i for i in range(16)) for w in range(len(dib) // 16)] for k in (0, 1)]
    img = assemble_text(RMII2 % dict(n=len(ws[0]), a=", ".join(map(str, ws[0])), b=", ".join(map(str, ws[1])))
                        + slots)
    c = boot(img, ph)
    simulate(c, 300 + len(dib) * 10 + 200, lambda t, ch: (8 | (1 if t > 200 else 0), 0))
    lv, o, v = [], 0, {t: out for t, uo, out, oe in c.pad_trace}
    for t in range(1, c.cycle + 1):
        o = v.get(t, o)
        if o & 2:
            lv.append((o & 1) | (o >> 2 & 1) << 1)
    return lv == [d for d in dib for _ in range(10)]


def test_rmii10_two_engine_probe():
    # 3.6 measured: two engines with slots 0,1,0,1 hold every dibit exactly 10 clk with zero TXD0/TXD1 skew (the
    # data path is feasible); the default map stretches dibits at the word reloads (not feasible)
    assert all(rmii2("\n.slots 0, 1, 0, 1\n", ph) for ph in range(4))
    assert not any(rmii2("", ph) for ph in range(4))
