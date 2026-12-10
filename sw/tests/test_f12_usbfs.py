# USB full speed feasibility probe (f12_design.md): what one engine does per bit at 12 Mbit/s, 4 clk at 48 MHz and
# 4.17 clk at 50 MHz. Measurement only, no product program. Probe code = the shortest straight-line form found, in the
# solo slot map; a better form may move a limit, the transmit jitter at 50 MHz is a property of the clock grid.
import random
import pytest
from harness import assemble_text, boot, simulate


def nrzi(bytes_, stuff=True):
    lv, run, out = 1, 0, []
    for b in bytes_:
        for i in range(8):
            v = b >> i & 1
            if not v: lv ^= 1
            out.append(lv)
            run = run + 1 if v else 0
            if run == 6 and stuff:
                lv ^= 1; out.append(lv); run = 0
    return out

def rx_src(slots, period):
    head = """.slots %s
.engine 0
.init
        li    R0, #%d
        mov   P, R0
        li    R0, #%d
        mov   C, R0
        li    R0, #0x0C00
        wcfg  TCFG, R0
        li    R0, #0x00E0
        wcfg  TAPCFG, R0
        li    R0, #0x0397
        wcfg  SHCFG, R0
        li    R0, #6
        wcfg  BIND01, R0
.entry go
.code
.org 16
go:     smp
        @fall p0 : wrst
""" % (slots, period - 1, period - 2)
    body = "".join("b%d:     @tock : shin\n        jrun  s%d\nr%d:\n" % (k, k, k) for k in range(8))
    tail = "        jmp   b0\n" + "".join("s%d:     @tock : smp\n        jmp   r%d\n" % (k, k) for k in range(8))
    return head + body + tail                      # auto-push: the byte costs no instruction

def rx_ok(slots, T, period, trials=8):
    r = random.Random(3)
    for k in range(trials):
        data = [0x80] + [r.choice((0xFF, 0x00, r.randrange(256), 0x7E)) for _ in range(10)]
        lv = nrzi(data)
        img = assemble_text(rx_src(slots, period))
        c = boot(img, k % 4, trace=False)
        t0 = c.cycle + 60 + r.random()
        def f(t, ch):
            i = int((t - t0) // T)
            v = 1 if i < 0 else lv[i] if i < len(lv) else lv[-1]
            return 0x08 | v << 6, 0xFF
        simulate(c, int(len(lv) * T + 200), f)
        got = [b for _, b in c.host_out[0]]
        if got[:len(data)] != data:
            return False
    return True

def tx_src(slots, bit):
    head = """.slots %s
.engine 0
.pad uo6, p0
.init
        li    R0, #%d
        mov   P, R0
        li    R0, #0x00E2
        wcfg  TAPCFG, R0
        li    R0, #0x0017
        wcfg  SHCFG, R0
        p0 <- 1
.entry go
.code
.org 16
go:     @hrx : pull S
        tsync
""" % (slots, bit - 1)
    body = ""
    for k in range(8):
        body += "b%d:     p3 <- out\n        jb    h%d\n        @tick : p0 <- t\nn%d:\n" % (k, k, k)
    body += "        pull  S\n        jmp   b0\n"
    for k in range(8):
        body += "h%d:     @tick : nop\n        jrun  t%d\n        jmp   n%d\nt%d:     p3 <- q\n        @tick : p0 <- t\n        jmp   n%d\n" % (k, k, k, k, k)
    return head + body

def tx_ok(slots, bit):
    r = random.Random(5)
    for k in range(4):
        data = [0x80] + [r.choice((0xFF, 0x00, r.randrange(256), 0x7E)) for _ in range(10)]
        img = assemble_text(tx_src(slots, bit))
        c = boot(img, k % 4, trace=False)
        todo = list(data)
        def f(t, ch):
            while todo and len(ch.host_in[0]) < 4:
                ch.host_in[0].append(todo.pop(0))
            return 0x08, 0xFF
        simulate(c, len(data) * 10 * bit + 200, f)
        tr, last = [], 1
        for t, uo, a, b in c.pad_trace:
            v = uo >> 6 & 1
            if v != last:
                tr.append((t, v)); last = v
        if not tr:
            return False
        want = nrzi(data)
        # sample mid-bit from the first transition (first bit of the stream is a 0)
        t0 = tr[0][0]
        def lv(t):
            v = 1
            for tt, x in tr:
                if tt > t: break
                v = x
            return v
        if any((tt - t0) % bit for tt, _ in tr[:60]) or [lv(t0 + i * bit + bit / 2) for i in range(len(want))] != want:
            return False
    return True

RAW = """.slots 0,0,0,0
.engine 0
.pad uo6, p0
.init
        li    R0, #3
        mov   P, R0
        li    R0, #%d
        wcfg  TCFG, R0
        li    R0, #0x0417
        wcfg  SHCFG, R0
        p0 <- 1
.entry go
.code
.org 16
go:     @hrx : pull S
        tsync
        loop { @tick : p0 <- out }
        jmp   go
"""


@pytest.mark.parametrize("clk,frac,worst", [(48000000, 0, 0.0), (50000000, 43, 8.0)])
def test_fs_raw_levels_jitter(clk, frac, worst):
    # play levels the host has already NRZI-coded and stuffed: 1 instruction per bit; edge error against 12 Mbit/s
    data = [0x00, 0xFF, 0x2D, 0xA5, 0x01, 0x80, 0x33, 0x0F] * 6
    c = boot(assemble_text(RAW % frac), 0, trace=False)
    todo = list(data)

    def f(t, ch):
        while todo and len(ch.host_in[0]) < 4:
            ch.host_in[0].append(todo.pop(0))
        return 0x08, 0xFF
    simulate(c, 8 * len(data) * 5 + 100, f)
    edges, last = [], 1
    for t, uo, a, b in c.pad_trace:
        if uo >> 6 & 1 != last:
            last = uo >> 6 & 1
            edges.append(t)
    ui = clk / 12e6
    err = [((t - edges[0]) - round((t - edges[0]) / ui) * ui) / clk * 1e9 for t in edges]
    pp = max(err) - min(err)
    gaps = [(b - a - round((b - a) / ui) * ui) / clk * 1e9 for a, b in zip(edges, edges[1:])]
    if worst:
        assert pp > 15 and max(abs(g) for g in gaps) > worst, (pp, gaps)   # USB 2.0 FS source jitter: +-3.5 ns
    else:
        assert pp == 0, pp


def test_fs_encode_on_chip():
    # NRZI + bit stuffing decided per bit: 14 clk per bit is the shortest that works, 4 are available
    assert not tx_ok("0,0,0,0", 12) and tx_ok("0,0,0,0", 14)


@pytest.mark.parametrize("T,period,ok", [(4.0, 4, False), (50 / 12, 4, False), (5.0, 5, True)])
def test_fs_receive(T, period, ok):
    # sample, NRZI decode and destuff, no CRC check, no EOP, no PID decision: 5 clk per bit at best
    assert rx_ok("0,0,0,0", T, period) == ok
