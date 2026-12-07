# The 10BASE-T RX kit checked on itself (docs/spec/eth_rx_kit.md).
import random
import zlib
import pytest
import eth_rx_model
from eth_rx_stim import (BIT, Line, Wave, check, corrupt, decode, eth_frame, fcs_ok, from_samples, golden,
                         golden_line, inet_sum, result, sized_frame, udp_frame)

SHORT = ["arp_request", "arp_reply", "udp", "min64", "bad_crc", "runt32", "dribble1", "dribble7", "misaligned"]


def test_golden_frames():
    g = golden()
    sizes = {k: len(v[0]) for k, v in g.items()}
    assert sizes["arp_request"] == sizes["arp_reply"] == sizes["udp"] == sizes["min64"] == 64
    assert (sizes["max1518"], sizes["long2100"], sizes["runt32"]) == (1518, 2100, 32)
    for k, (f, _) in g.items():
        assert fcs_ok(f) == (k not in ("bad_crc", "misaligned")), k
        if fcs_ok(f):
            assert zlib.crc32(f) == 0x2144DF1C, k
    u = udp_frame(b"abc")
    ip, udp = u[14:34], u[34:34 + 11]
    assert inet_sum(ip) == 0
    assert inet_sum(ip[12:20] + b"\0\x11\0\x0b" + udp) == 0
    assert g["arp_request"][0][12:22] == bytes.fromhex("08060001080006040001")
    e = result(*g["misaligned"])
    assert e.align and not e.crc_ok and not result(*g["dribble7"]).align


def test_waveform_timing():
    line = Line(start=1000.0)
    line.frame(b"\x55", pre_bits=64)
    w = line.wave()
    t = w.times
    assert w.edges[0] == (1050.0, 1)                  # first preamble bit 1: mid-bit rise
    assert all(t[i + 1] - t[i] == BIT for i in range(60))
    assert w.level(1000.0) == 0 and w.level(w.end) == 0
    assert w.samples(25.0)[:44] == [0] * 42 + [1] * 2
    nlp = Line(start=0.0)
    nlp.nlp()
    nlp.idle(100e3, nlp_every=20e3)
    e = nlp.wave().edges
    assert len(e) == 10 and all(e[i + 1][0] - e[i][0] == 100.0 for i in range(0, 10, 2))


@pytest.mark.parametrize("ppm", [-100, 100])
def test_ppm_and_jitter_bounds(ppm):
    ref, bad = Line(), Line(ppm=ppm)
    for x in (ref, bad):
        x.frame(sized_frame(1518))
    span = lambda x: x.edges[-2][0] - x.edges[0][0]
    assert span(bad) / span(ref) - 1 == pytest.approx(ppm * 1e-6, rel=1e-3)
    for pattern in ("uniform", "alt"):
        j = Line(ppm=ppm, jitter=13.5, pattern=pattern, seed=1)
        j.frame(sized_frame(1518))
        d = [a[0] - b[0] for a, b in zip(j.edges, bad.edges)]
        assert max(map(abs, d)) <= 13.5 + 1e-6 and max(d) > 13 and min(d) < -13
        assert all(j.edges[i][0] < j.edges[i + 1][0] for i in range(len(j.edges) - 1))


@pytest.mark.parametrize("ppm,jitter,pattern", [(0, 0, "uniform"), (100, 13.5, "uniform"), (-100, 13.5, "uniform"),
                                                (100, 13.5, "alt"), (-100, 13.5, "alt")])
def test_reference_decodes_golden(ppm, jitter, pattern):
    line = golden_line(ppm=ppm, jitter=jitter, pattern=pattern, seed=7)
    assert check(decode(line.wave()), line.expected) == []


def test_reference_many_seeds_and_short_preamble():
    for seed in range(60):
        r = random.Random(seed)
        line = Line(ppm=r.choice((-100, 100)), jitter=13.5, pattern=r.choice(("uniform", "alt")), seed=seed)
        line.frame(sized_frame(r.randrange(64, 200), seed), pre_bits=r.randrange(24, 65), gap=r.uniform(1000, 9600))
        line.frame(sized_frame(64, seed + 1))
        assert check(decode(line.wave()), line.expected) == [], seed


def test_truncation():
    line = golden_line(["long2100", "max1518", "min64"], max_len=1518)
    assert [e.trunc for e in line.expected] == [True, False, False]
    got = decode(line.wave(), max_len=1518)
    assert check(got, line.expected) == []
    assert got[0].length == 2100 and len(got[0].data) == 1518 and got[0].crc_ok


def test_nlps_noise_and_idle_glitches_give_no_frame():
    line = Line(jitter=13.5)
    line.idle(1e6, nlp_every=16e3)
    assert decode(line.wave()) == []
    r = random.Random(3)
    edges, t = [], 0.0
    for k in range(20000):
        t += r.uniform(20, 150)
        edges.append((t, 1 - k % 2))
    assert decode(Wave(edges, t)) == []
    line = Line()
    for _ in range(300):
        line.glitch(line.t + r.uniform(100, 2000), r.uniform(1, 60))
    line.frame(sized_frame(64))
    for _ in range(100):
        line.glitch(line.t + r.uniform(100, 2000), r.uniform(1, 60))
    assert check(decode(line.wave()), line.expected) == []


def test_glitch_in_frame_never_accepts_wrong_bytes():
    data = sized_frame(64)
    lost = 0
    for seed in range(300):
        r = random.Random(seed)
        line = Line()
        t0, t1 = line.frame(data)
        line.glitch(r.uniform(t0, t1 - 400), r.uniform(5, 80))
        line.frame(sized_frame(64, 9))
        got = decode(line.wave())
        assert check(got[-1:], line.expected[-1:]) == [], seed
        assert all(f.data[:len(data)] == data for f in got[:-1] if f.crc_ok), seed
        lost += not any(f.data == data for f in got)
    assert lost > 0


def test_check_reports_mismatch():
    line = golden_line(["min64"])
    got = decode(line.wave())
    assert check([], line.expected) == ["frame count 0, expected 1"]
    wrong = [got[0]._replace(data=corrupt(got[0].data), crc_ok=False)]
    assert len(check(wrong, line.expected)) == 2
    assert check(wrong, line.expected, fields=("length",)) == []


def test_samples_round_trip_and_other_decoder():
    line = golden_line(SHORT, ppm=100, jitter=10.0, seed=2)
    w = line.wave()
    assert check(decode(from_samples(w.samples(5.0, 1.3), 5.0, 1.3)), line.expected) == []
    # the independent sample-level model (4 samples per half-bit) reads the same stimulus
    for seed in range(20):
        line = Line(ppm=100, jitter=10.0, seed=seed)
        data = eth_frame(b"\xff" * 6, b"\x02" * 6, 0x88B5, bytes([seed]) * 46)
        line.frame(data, gap=0)
        bits = eth_rx_model.decode(line.wave(tail=600).samples(12.5, 3.0))
        got = bytes(sum(bits[i + k] << k for k in range(8)) for i in range(0, len(bits) // 8 * 8, 8))
        assert got == data, seed
