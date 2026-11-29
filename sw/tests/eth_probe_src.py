# eth_rtl_design.md 1: probe programs and line analysis, shared by sw/tests/test_eth_probe.py and test/test_eth.py
# (no harness import: the cocotb run must not put sw/tests ahead of test/ on sys.path)
HDR = """.engine 0
.pad uio0, p0
.pad uio1, p0, inv
.init
        li    R0, #%(shcfg)d
        wcfg  SHCFG, R0
        li    R0, #%(base)d
.entry go
.code
.org 100
"""
# A: bytes from the host stream, auto-pull at wend keeps the pair looping while the RX FIFO has a byte
SRC_FIFO = HDR + """go:     @hrx : pull S
        loop {
          p0 <- out
          p0 <- t
        }
        p0 <- t
        p0 <- z
        jmp   go
"""
# A at clk = 40 MHz: 2 clk per half-bit, the pair paced by the timer (P = 3: tick every 4 clk, C = 2: tock 2 clk after it)
SRC_FIFO40 = HDR.replace(".init\n", ".init\n        li    R1, #3\n        mov   P, R1\n        li    R1, #2\n        mov   C, R1\n") + """go:     @hrx : pull S
        tsync
        loop {
          @tick : p0 <- out
          @tock : p0 <- t
        }
        @tock : p0 <- t
        p0 <- z
        jmp   go
"""
# A on the RTL: the host link fills the FIFO first (R0 = delay), then one byte per 40 clk (B = 4) keeps coming
SRC_FIFO_DLY = HDR + """go:     @hrx : nop
        tset  R0
        @tick : pull S
        loop {
          p0 <- out
          p0 <- t
        }
        p0 <- t
        p0 <- z
        @never : nop
"""
# B: 16-bit words from memory, the loop ends at every word: reload by ld, then back into the pair
SRC_MEM = HDR + """go:     ld    S, [R0+1]!
w:      loop {
          p0 <- out
          p0 <- t
        }
        p0 <- t
        ld    S, [R0+1]!
        jmp   w
.org 200
.word %(words)s
"""
FIFO_CFG = 0x7 | 0x10 | 0x80 | 0x400            # 8 bits, LSB first, inverted data, apull
MEM_CFG = 0xF | 0x10 | 0x80                     # 16 bits, LSB first, inverted data
SLOTS = {"default": "", "solo": "\n.slots 0, 0, 0, 0\n"}


def line(c):
    # differential state per clock from the pad trace: +1 TXP driven high, -1 TXN driven high, 0 released
    v, cur, out = {t: (o, e) for t, uo, o, e in c.pad_trace}, (0, 0), []
    for t in range(c.cycle + 1):
        cur = v.get(t, cur)
        o, e = cur
        p, n = o & e & 1, o >> 1 & e >> 1 & 1
        assert not (p and n), "TXP and TXN both high at %d" % t
        out.append(p - n)
    return out


def runs(lv):
    # (start, level, length) of the driven stretches
    r, t0 = [], None
    for t in range(1, len(lv)):
        if lv[t] != lv[t - 1]:
            if t0 is not None and lv[t0]:
                r.append((t0, lv[t0], t - t0))
            t0 = t
    return r


def decode(lv, t0, n, h=1):
    # n Manchester bits from clock t0, h clk per half-bit: bit = second half (1 = low then high)
    bits = []
    for k in range(n):
        a, b = lv[t0 + 2 * h * k], lv[t0 + 2 * h * k + h]
        if a == b or 0 in (a, b):
            return bits, k
        bits.append(1 if b > 0 else 0)
    return bits, n


def to_bits(data, w):
    return [x >> i & 1 for x in data for i in range(w)]
