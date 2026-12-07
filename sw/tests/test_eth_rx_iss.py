# ISS RX block (docs/spec/eth_rx.md) on the RX kit through host/eth.py: line impairments incl. DCD (RX2), noise
# and glitches (RX4), the slot ring with RXDROP (RX5), back-to-back frames at 96 bit times, long frames
import os
import sys

import pytest

from harness import boot
from jspe_asm import assemble_text
import eth_rx_stim as K
from test_eth_rx_host import _Host, play, SRC

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "host"))
import eth                                                            # noqa: E402

RX_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "spec", "programs", "rx.s")


def bench(src=SRC, **defs):
    img = assemble_text(src, {k: str(v) for k, v in defs.items()}, name=RX_SRC)
    rxb, sw, ns = eth.erx_ring(img, defs.get("RX_NS", 2))
    c = boot(img, trace=False)
    h = _Host(c)
    eth.erx_cfg(h, rxb, sw, ns)
    return c, h, (rxb, sw, ns)


def drain(h, ring, k0=0):
    out, k = [], k0
    while True:
        r = eth.erx_recv(h, *ring, k)
        if r is None:
            return out
        out.append(r)
        k += 1


def want(expected):
    return [(K.status_word(e), e.data) for e in expected]


# 802.3 TX clock +-100 ppm with the full edge budget; +-2000 ppm stress with 8 ns; DCD alone and with jitter
IMPAIR = [(100, 13.5, "uniform", 0.0), (-100, 12.0, "alt", 0.0), (100, 11.0, "alt", 0.0), (2000, 8.0, "alt", 0.0),
          (-2000, 8.0, "alt", 0.0), (0, 0.0, "uniform", 24.0), (100, 5.0, "uniform", 14.0)]


@pytest.mark.parametrize("ppm,jit,pat,dcd", IMPAIR)
def test_rx2_impaired_lines_all_frames(ppm, jit, pat, dcd):
    for seed in range(4):
        c, h, ring = bench()
        line = K.Line(ppm=ppm, jitter=jit, pattern=pat, dcd=dcd, seed=seed, max_len=2 * (ring[1] - 1))
        line.frame(K.arp_request())
        line.frame(K.sized_frame(110, seed))
        play(c, line)
        assert drain(h, ring) == want(line.expected), (ppm, jit, pat, dcd, seed)


def test_rx2_peak_edge_displacement_limit():
    # DCD / 2 + uniform jitter: 12 ns peak received on every seed, 13 ns on none (eth_rx.md 3)
    for dcd, jit, ok in ((14.0, 5.0, True), (16.0, 5.0, False)):
        for seed in range(3):
            c, h, ring = bench()
            line = K.Line(dcd=dcd, jitter=jit, seed=seed, max_len=2 * (ring[1] - 1))
            line.frame(K.udp_frame())
            play(c, line)
            assert (drain(h, ring) == want(line.expected)) == ok, (dcd, jit, seed)


def test_rx4_noise_gives_no_frame_glitch_never_wrong_bytes():
    c, h, ring = bench()
    line = K.Line(seed=3, max_len=2 * (ring[1] - 1))
    line.nlp()
    line.idle(20000, nlp_every=4000)
    line.glitch(line.t + 500, 30)
    line.idle(5000)
    play(c, line)
    assert drain(h, ring) == [] and c.erx.drop == 0
    for seed in range(6):
        c, h, ring = bench()
        line = K.Line(seed=seed, max_len=2 * (ring[1] - 1))
        a, b = line.frame(K.sized_frame(90, seed))
        line.glitch(a + (b - a) * (0.2 + 0.1 * seed), 40)
        line.frame(K.udp_frame())
        play(c, line)
        got = [K.Expected(d, st & 2047, bool(st & 0x800), bool(st & 0x1000), bool(st & 0x4000), bool(st & 0x2000))
               for st, d in drain(h, ring)]
        assert K.check_lossy(got, line) == [], seed


@pytest.mark.parametrize("frees", [None, "each"])
def test_rx5_ring_drop_and_order(frees):
    c, h, ring = bench(RX_NS=2, RX_SW=40)
    line = K.Line(seed=9, max_len=2 * (ring[1] - 1))
    frames = [K.sized_frame(60 + 4 * k, k) for k in range(4)]
    got, k = [], 0
    for f in frames:
        line = K.Line(seed=len(got), max_len=2 * (ring[1] - 1))
        line.frame(f)
        play(c, line)
        if frees:
            r = eth.erx_recv(h, *ring, k)
            got.append(r)
            k += r is not None
    if not frees:
        got = drain(h, ring)
    exp, drops = K.ring_expect([K.result(f, 0, 2 * (ring[1] - 1)) for f in frames], 2,
                               [1] * 4 if frees else None)
    assert got == want(exp) and c.erx.drop == drops, (len(got), c.erx.drop, drops)
    assert drops == (0 if frees else 2)


def test_back_to_back_at_96_bit_times():
    c, h, ring = bench(RX_NS=4, RX_SW=40)
    line = K.Line(seed=4, max_len=2 * (ring[1] - 1))
    for k in range(4):
        line.frame(K.sized_frame(64, k), gap=K.IFG - 300.0)       # TP_IDL 300 ns + gap = 96 bit times
    play(c, line)
    assert drain(h, ring) == want(line.expected)


@pytest.mark.slow
def test_long_frames_trunc_and_length_saturation():
    c, h, ring = bench(SRC.replace(".org 20", ".org 2"), RX_NS=1, RX_SW=500, RX_TOP=512)
    for n in (1518, 2100):
        line = K.Line(seed=n, max_len=2 * (ring[1] - 1))
        line.frame(K.sized_frame(n, 5))
        play(c, line)
        (st, data), = drain(h, ring)
        e = line.expected[0]
        assert st == K.status_word(e) and st & 0x2000 and data == e.data, (n, hex(st))
        assert (st & 2047) == min(n, 2047) and len(data) == 2 * 499
