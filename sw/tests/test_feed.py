# Feeder (ARCH 2.8, D249) on the ISS: order, exact length, flag, pause/resume, no overflow, link priority, refusals.
import random
from harness import assemble_text
from jspe_iss import Chip, HostLink
from test_hostlink import link_step, drain, rdmem

ECHO = """.engine %d
.entry go
.code
.org 100
go:     @hrx : pull R0
        push  R0
        jmp   go
"""
STALL = """.engine 0
.entry go
.code
.org 100
go:     @never : nop
"""


def stream(n, base=300, seed=1):
    r = random.Random(seed)
    data = [r.randrange(256) for _ in range(n)]
    words = {base + k // 2: 0 for k in range(n)}
    for k, b in enumerate(data):
        words[base + k // 2] |= b << (8 * (k & 1))
    return data, words


def chip_with(src, words, direct=True):
    c = Chip(direct=direct)
    c.boot(assemble_text(src))
    for a, w in words.items():
        c.mem[a] = w
    return c


def run_until(c, cond, n=20000, step=None):
    for _ in range(n):
        (step or c.step)()
        if cond():
            return True
    return False


def test_order_length_flag():
    for n, e in ((1, 0), (7, 1), (64, 2), (255, 3)):
        data, words = stream(n, seed=n)
        if n & 1:
            words[300 + n // 2] |= 0xAB00        # the byte past the end is never written
        c = chip_with(ECHO % e, words)
        c.feed.writes = []
        c.feed.arm(300, n, eng=e, sidx=5)
        assert run_until(c, lambda: c.sig >> 5 & 1)
        assert c.feed.en == 0 and c.feed.len == 0 and c.feed.ptr == 300 + (n + 1) // 2
        run_until(c, lambda: False, 200)
        assert c.host_bytes(e) == data
        assert [b for _, _, b in c.feed.writes] == data and all(x == e for _, x, _ in c.feed.writes)
        assert not any(g.ovr for g in c.eng)


def test_no_overflow_and_pause_resume():
    data, words = stream(40)
    c = chip_with(STALL, words)
    c.feed.writes = []
    c.feed.arm(300, 40)
    run_until(c, lambda: False, 200)
    assert c.rx[0].q == data[:4] and len(c.feed.writes) == 4 and not c.eng[0].ovr
    c.feed.we[0x0C] = 0                          # pause with a word buffered
    c.step()
    c.rx[0].q = []
    run_until(c, lambda: False, 100)
    assert len(c.feed.writes) == 4 and c.rx[0].q == []
    c.feed.we[0x0C] = 1
    run_until(c, lambda: False, 100)
    assert [b for _, _, b in c.feed.writes] == data[:8]


def test_flag_off_and_zero_length():
    c = chip_with(STALL, {})
    c.feed.arm(0, 0)
    c.feed.dsig = 0
    c.step()
    c.step()
    assert c.feed.en == 0 and c.sig == 0 and c.rx[0].empty()


def wrreg(c, hl, r, v):
    hl.send(bytes([0x1B, 0x72, r, v & 0xFF, v >> 8]))
    drain(c, hl, 4)


def rdreg(c, hl, r):
    hl.got = []
    hl.send(bytes([0x1B, 0x73, r]))
    assert run_until(c, lambda: len(hl.got) >= 4, 4000, lambda: link_step(c, hl))
    return hl.got[2] | hl.got[3] << 8


def test_host_registers_refusal_and_link_priority():
    data, words = stream(200)
    c = chip_with(STALL, words, direct=False)
    hl = HostLink(16)
    wrreg(c, hl, 0x0D, 300)
    wrreg(c, hl, 0x0E, 200)
    assert (rdreg(c, hl, 0x0D), rdreg(c, hl, 0x0E), rdreg(c, hl, 0x0C)) == (300, 200, 0)
    wrreg(c, hl, 0x0C, 1 | 2 << 4 | 8)
    assert rdreg(c, hl, 0x0C) == 0x29
    hl.got = []
    wrreg(c, hl, 0x0D, 5)                        # refused while busy: error notice, pointer unchanged
    drain(c, hl, 400)
    assert hl.got[-2:] == [0x1B, 0x8C] and c.feed.ptr == 303     # 4 bytes in the FIFO + 1 word buffered
    # the engine drains its FIFO while the host reads memory: link reads first, stream stays in order
    c.feed.writes = []
    got = []
    for _ in range(60):
        got += c.rx[0].q
        c.rx[0].q = []
        assert rdmem(c, hl, 300, 4) == [words[300 + k] for k in range(4)]
    while c.feed.en:
        got += c.rx[0].q
        c.rx[0].q = []
        link_step(c, hl)
    got += c.rx[0].q
    assert got == data and c.sig >> 2 & 1


def test_uart_tx_streams_memory_buffer():
    # non-Ethernet demo (D249): uart_tx.s at 3.125 Mbaud sends a 624-byte memory buffer back to back, no host bytes
    from harness import prog, changes
    from models import uart_decode
    img = prog("uart_tx", BAUD=3125000)
    c = Chip()
    c.boot(img)
    r = random.Random(5)
    data = [r.randrange(256) for _ in range(624)]
    for k in range(0, len(data), 2):
        c.mem[100 + k // 2] = data[k] | data[k + 1] << 8
    c.feed.arm(100, len(data), eng=0, sidx=1)
    assert run_until(c, lambda: c.sig >> 1 & 1, 110000)
    run_until(c, lambda: False, 16 * 10 * 6)
    ch = changes(c, lambda uo, a, b: uo & 1, 1)
    dec = uart_decode(ch, 16)
    assert [d[1] for d in dec] == data and all(d[3] for d in dec)
    st = [d[0] for d in dec]
    assert all(b - a == 160 for a, b in zip(st, st[1:]))            # back to back: 10 bits of 16 clk
    assert c.eng[0].ovr == 0 and c.eng[0].late == 0


def test_undefined_memory_counted():
    c = chip_with(ECHO % 0, {300: 0x1234})
    c.feed.arm(300, 4)                            # word 301 never written
    run_until(c, lambda: not c.feed.en, 200)
    assert c.undef_reads == 1 and c.feed.ptr == 302


def test_reload_stops_feeder():
    # D252: an image's RST record is followed by REG FEED = 0, so a reload never runs into an armed feeder
    from jspe_iss import play_bin
    data, words = stream(100)
    c = chip_with(STALL, words, direct=False)
    hl = HostLink(16)
    wrreg(c, hl, 0x0D, 300)
    wrreg(c, hl, 0x0E, 100)
    wrreg(c, hl, 0x0C, 1)
    assert c.feed.en and c.feed.len
    for op in play_bin(assemble_text(ECHO % 0).bin_bytes()):
        hl.send(op)
    drain(c, hl, 200)
    assert c.feed.en == 0 and c.feed.len > 0          # stopped mid-stream
    c.feed.writes = []
    run_until(c, lambda: False, 500, lambda: link_step(c, hl))
    assert c.feed.writes == []                        # no FIFO write after the load
