# host/eth.py erx_ring / erx_cfg / erx_recv on the ISS RX block (eth_rx.md 6): the kit's frames land in the ring
# claimed by rx_ring.inc, are read back in slot order and freed, the next frames reuse the slots
import os
import sys

from harness import boot
from jspe_asm import assemble_text
import eth_rx_stim as K

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "host"))
import eth                                                            # noqa: E402

SRC = """.include "cleo_mem.inc"
.include "rx_ring.inc"
.engine 1
.entry go
.code
.org 20
go:     jmp   go
"""


class _Host:
    def __init__(self, c, B=16):
        self.c, self.B, self.reads = c, B, []

    def wrreg(self, r, v):
        self.c.link.wrreg(r, v)
        self.c.step(0x08, 0)                    # a register write takes effect at the end of the clock

    def rdreg(self, r):
        return self.c.link.rdreg(r)

    def wrmem(self, a, words):
        for i, w in enumerate(words):
            self.c.mem[(a + i) & 511] = w

    def rdmem(self, a, n):
        assert 1 <= n <= 256                    # RDMEM length field is one byte (HOSTIF 3)
        self.reads.append(n)
        return [self.c.mem[(a + i) & 511] for i in range(n)]


def play(c, line):
    for neg, pos in K.pairs(line.wave()):
        c.step(0x08, pos << 2, neg)


def test_erx_host_ring_roundtrip():
    img = assemble_text(SRC, name=os.path.join(os.path.dirname(eth.__file__), "..", "docs", "spec", "programs",
                                              "rxr.s"))
    rxb, sw, ns = eth.erx_ring(img)
    assert (rxb, sw, ns) == (294, 64, 2)
    c = boot(img, trace=False)
    h = _Host(c)
    eth.erx_cfg(h, rxb, sw, ns, rxg=3)
    assert h.rdreg(eth.ERXCFG) == 1 | 3 << 2
    k = 0
    for batch in ([K.arp_request(), K.udp_frame()], [K.sized_frame(100, 4)]):
        line = K.Line(max_len=2 * (sw - 1), seed=k + 1)
        for f in batch:
            line.frame(f)
        play(c, line)
        for e in line.expected:
            got = eth.erx_recv(h, rxb, sw, ns, k)
            assert got == (K.status_word(e), e.data), (k, got and hex(got[0]))
            assert got[0] & eth.RX_CRCOK
            k += 1
        assert eth.erx_recv(h, rxb, sw, ns, k) is None
    assert h.rdreg(eth.ERXST) & 0x1FF == 0


def test_erx_ring_from_image_symbols_and_rearm_clears_counters():
    name = os.path.join(os.path.dirname(eth.__file__), "..", "docs", "spec", "programs", "rxr.s")
    img = assemble_text(SRC, {"RX_NS": "4", "RX_SW": "40"}, name=name)
    assert eth.erx_ring(img) == (422 - 160, 40, 4)
    rxb, sw, ns = eth.erx_ring(img)
    c = boot(img, trace=False)
    h = _Host(c)
    eth.erx_cfg(h, rxb, sw, ns)
    line = K.Line(max_len=2 * (sw - 1))
    for k in range(ns + 1):                                   # one frame more than slots: RXDROP = 1
        line.frame(K.sized_frame(60, k))
    play(c, line)
    assert h.rdreg(eth.ERXST) & 0xFF == 1
    eth.erx_cfg(h, rxb, sw, ns)
    assert h.rdreg(eth.ERXST) & 0x1FF == 0


def test_erx_recv_long_slot_reads_in_chunks():
    name = os.path.join(os.path.dirname(eth.__file__), "..", "docs", "spec", "programs", "rxr.s")
    img = assemble_text(SRC, {"RX_NS": "1", "RX_SW": "400"}, name=name)
    rxb, sw, ns = eth.erx_ring(img)
    c = boot(img, trace=False)
    h = _Host(c)
    eth.erx_cfg(h, rxb, sw, ns)
    line = K.Line(max_len=2 * (sw - 1))
    line.frame(K.sized_frame(600, 1))
    play(c, line)
    e = line.expected[0]
    assert eth.erx_recv(h, rxb, sw, ns, 0) == (K.status_word(e), e.data) and len(e.data) > 512
    running = any(h.rdreg(0x08 + k) >> 9 & 1 for k in range(4))
    assert max(h.reads[1:]) == ((200 // h.B - 3) // 2 if running else 256)      # HOSTIF 8 / D088 while engines run


def test_erx_recv_underrun_trunc_returns_no_bytes():
    c = boot(assemble_text(SRC, name=os.path.join(os.path.dirname(eth.__file__), "..", "docs", "spec", "programs",
                                                   "rxr.s")), trace=False)
    h = _Host(c)
    h.wrmem(294, [eth.RX_FULL | eth.RX_TRUNC | 70] + [0xBEEF] * 35)       # L 70 within the 126-byte slot
    assert eth.erx_recv(h, 294, 64, 2, 0) == (eth.RX_FULL | eth.RX_TRUNC | 70, None)
    assert c.mem[294] == 0


def test_erx_recv_trunc_discarded_while_rxund():
    # D449: a slot-end TRUNC frame keeps its 2 (SW - 1) bytes only while RXUND is 0; RXUND stays until the host clears it
    img = assemble_text(SRC, name=os.path.join(os.path.dirname(eth.__file__), "..", "docs", "spec", "programs",
                                              "rxr.s"))
    rxb, sw, ns = eth.erx_ring(img)
    c = boot(img, trace=False)
    h = _Host(c)
    eth.erx_cfg(h, rxb, sw, ns)
    got = []
    for k in range(3):
        line = K.Line(max_len=2 * (sw - 1), seed=k + 1)
        line.frame(K.sized_frame(200, k + 1))
        play(c, line)
        e = line.expected[0]
        assert K.status_word(e) & eth.RX_TRUNC and len(e.data) == 2 * (sw - 1)
        if k == 1:
            c.erx.und = 1                                    # an underrun somewhere since the last clear
        if k == 2:
            h.wrreg(eth.ERXCMD, 2)
        got.append((eth.erx_recv(h, rxb, sw, ns, k), (K.status_word(e), e.data)))
    assert got[0][0] == got[0][1]
    assert got[1][0] == (got[1][1][0], None) and h.rdreg(eth.ERXST) >> 8 & 1 == 0  # cleared by the k = 2 write
    assert got[2][0] == got[2][1]
