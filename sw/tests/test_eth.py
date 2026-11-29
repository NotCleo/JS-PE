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
