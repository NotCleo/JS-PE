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
    def __init__(self, c):
        self.c = c

    def wrreg(self, r, v):
        self.c.link.wrreg(r, v)
        self.c.step(0x08, 0)                    # a register write takes effect at the end of the clock

    def rdreg(self, r):
        return self.c.link.rdreg(r)

    def wrmem(self, a, words):
        for i, w in enumerate(words):
            self.c.mem[(a + i) & 511] = w

    def rdmem(self, a, n):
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
