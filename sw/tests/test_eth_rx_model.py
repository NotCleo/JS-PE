# eth_rtl_design.md 3: RX decoder choices measured on the sample-level model (sw/tests/eth_rx_model.py).
import random
import zlib
import pytest
from eth_rx_model import wave, sample, decode, frame_bits


def bad_frames(gain, jit, step=12.5, spb=8, pattern="uniform", ppm=200, dcd=0.0, n=40):
    bad = 0
    for k in range(n):
        r = random.Random(k)
        pay = bytes(r.randrange(256) for _ in range(64))
        e, l0, te = wave(frame_bits(pay), jit, ppm * (1 if k % 2 else -1), dcd, seed=k, pattern=pattern)
        d = decode(sample(e, l0, te, step, phase=r.uniform(0, step)), gain, spb)
        exp = [x >> i & 1 for x in pay for i in range(8)]
        if d is None or d[:len(exp)] != exp or len(d) - len(exp) > 1:
            bad += 1
    return bad


def test_dpll_jitter_tolerance():
    # 4 samples per half-bit (40 MHz both edges), recovered point moved by 1/8 of the error: no frame lost up to
    # +-12 ns per edge worst case (alternating extremes) and +-13.5 ns uniform, +-200 ppm; 12.5 ns = one sample
    # is the bound by construction (edge position known to one sample)
    assert bad_frames(0.125, 12.0, pattern="alt") == 0
    assert bad_frames(0.125, 13.5) == 0
    assert bad_frames(0.125, 12.5, pattern="alt") > 0
    assert bad_frames(0.125, 10.0, ppm=2000) == 0


def test_hard_retime_and_single_edge_rejected():
    # hard re-time on every mid-bit edge doubles the edge jitter in the interval: fails above +-6 ns;
    # posedge only (2 samples per half-bit) loses frames with no jitter at all
    assert bad_frames(1.0, 6.0, pattern="alt") == 0
    assert bad_frames(1.0, 7.5, pattern="alt") == 40
    assert bad_frames(0.125, 0.0, 25.0, 4) > 0


def test_fcs_residue_and_end_of_frame():
    # the decoded bits after the SFD = payload + FCS (at most 1 dribble bit from TP_IDL), CRC residue 0x2144DF1C
    r = random.Random(5)
    pay = bytes(r.randrange(256) for _ in range(60))
    fr = pay + zlib.crc32(pay).to_bytes(4, "little")
    e, l0, te = wave(frame_bits(fr), 8.0, 200, seed=3)
    d = decode(sample(e, l0, te, 12.5, phase=3.0), 0.125)
    n = len(d) // 8 * 8
    got = bytes(sum(d[8 * i + k] << k for k in range(8)) for i in range(n // 8))
    assert got == fr and len(d) - n <= 1 and zlib.crc32(got) ^ 0xFFFFFFFF == 0x2144DF1C ^ 0xFFFFFFFF


@pytest.mark.parametrize("kind", ["nlp", "noise"])
def test_squelch_by_pattern(kind):
    # no frame from a link pulse (one 100 ns pulse) or from random edges (2000 bursts of 60 edges, spacing
    # 10..150 ns): carrier needs 16 mid-bit edges in a row one bit apart (measured: 8 in a row let 47 of 4000
    # bursts through, 12 one, 16 none)
    r = random.Random(11)
    found = 0
    for k in range(1 if kind == "nlp" else 2000):
        if kind == "nlp":
            e = [(200.0, 1), (300.0, 0)]
        else:
            t, lv, e = 200.0, 0, []
            for _ in range(60):
                t += r.uniform(10, 150)
                lv ^= 1
                e.append((t, lv))
        found += decode(sample(e, 0, e[-1][0] + 100, 12.5, phase=r.uniform(0, 12.5)), 0.125) is not None
    assert found == 0
