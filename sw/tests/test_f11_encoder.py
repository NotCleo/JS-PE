# SSI / BiSS-C master and encoder emulator on the ISS against reference models (f11_design.md).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, assemble, ROOT, PROG
from f11_models import SsiSlave, SsiMaster, poly_crc, int_bits
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f11_layers as fl                                               # noqa: E402


def biss_bits(pos, nb, err=0, warn=0, cds=0, bad=0):
    f = int_bits(pos, nb) + [1 - err, 1 - warn]
    crc = [1 - x for x in poly_crc(f)]
    crc[5] ^= bad
    return [cds] + f + crc


def master(half=25, ph=0):
    c = boot(prog("ssi", HALF=half), ph, trace=False)
    simulate(c, 20, lambda t, ch: (0x48, 0xFF))                       # MA pad high before a slave watches it
    return c


def read(c, m, cmd, n=7, limit=100000, e=0):
    k = len(c.host_out[e])
    c.host_in[e] += cmd
    assert simulate(c, limit, m.inputs, until=lambda ch: len(ch.host_out[e]) >= k + 1 and ch.host_out[e][-1][1] & 256)
    return stream(c, e)[k:]


def test_ssi_words():
    assert len(prog("ssi").words) == 69 and len(prog("ssi_enc").words) == 18


def test_crc6_models_agree():
    r = random.Random(1)
    for n in (8, 26, 34, 41):
        for _ in range(50):
            v = r.getrandbits(n)
            assert fl.crc6(v, n) == int("".join(map(str, poly_crc(int_bits(v, n)))), 2)


@pytest.mark.parametrize("n,half,ph,gray", [(1, 25, 0, False), (13, 25, 1, True), (16, 18, 2, False),
                                            (17, 18, 3, False), (25, 25, 0, True), (32, 50, 1, False),
                                            (48, 18, 2, False)])
def test_ssi_read(n, half, ph, gray):
    r = random.Random(n + half)
    c = master(half, ph)
    for k in range(3):
        v = (1 << n) - 1 if k == 0 else r.getrandbits(n)
        w = fl.gray_encode(v) if gray else v
        m = SsiSlave(int_bits(w, n), td=half / 50.0)                 # data half an MA period late
        got = read(c, m, fl.ssi_read(n))
        assert got[-1] == ("ev", 1) and fl.ssi_value(got, n, gray) == v, got
        assert m.frames == 1 and m.n == n + 1 and min(m.low_t) >= half / 50.0 - 0.021 and max(m.high_t) < 3.0
    clean(c)


@pytest.mark.parametrize("nb,half,ph,ack", [(8, 25, 0, 1), (18, 18, 1, 3), (26, 25, 2, 40), (32, 50, 3, 3),
                                            (39, 18, 0, 199)])
def test_biss_read(nb, half, ph, ack):
    r = random.Random(nb)
    c = master(half, ph)
    for k, (err, warn, cds, bad) in enumerate([(0, 0, 0, 0), (1, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)]):
        pos = r.getrandbits(nb)
        m = SsiSlave(biss_bits(pos, nb, err, warn, cds, bad), biss=True, ack=ack)
        got = read(c, m, fl.biss_read(nb))
        assert got[-1] == ("ev", 1) and fl.biss_parse(got, nb) == (pos, bool(err), bool(warn), cds, not bad), got
    clean(c)


@pytest.mark.parametrize("kw,cmd,ev", [
    (dict(forced=0), [12], 2), (dict(forced=0), [0x80 | 20], 2),
    (dict(present=False), [0x80 | 20], 3),
    (dict(biss=True, never_start=True), [0x80 | 20], 4),
    (dict(present=False), [12], 5),
    (dict(tm=100.0), [12], 6)])
def test_ssi_errors_then_recover(kw, cmd, ev):
    c = master()
    m = SsiSlave(int_bits(0x5A5, 12), **kw)
    assert read(c, m, cmd) == [("ev", ev)]
    idle = lambda t, ch: (0x48, 0xFF)
    simulate(c, 6000, idle)
    m = SsiSlave(int_bits(0x5A5, 12))
    assert fl.ssi_value(read(c, m, [12]), 12) == 0x5A5
    clean(c)


def test_ssi_wrong_length_is_reported():
    c = master()
    assert read(c, SsiSlave(int_bits(0xFFF, 12)), [10]) == [("ev", 5)]


# ---------------- emulator against the reference master
def emu_run(frames, nbits, biss, half, ph=0):
    c = boot(prog("ssi_enc"), ph, trace=False)
    m = SsiMaster([nbits] * len(frames), biss=biss, half=half, t0=c.cycle + 1000, gap=3000.0)
    feed, rest = list(frames), []

    def line(t, ch):
        if feed and not rest and len(ch.host_out[1]) == len(frames) - len(feed):
            rest.extend(feed.pop(0))
        if rest and len(ch.host_in[1]) < 1:
            ch.host_in[1].append(rest.pop(0))
        return m.inputs(t, ch)
    simulate(c, len(frames) * (2 * half * (nbits + 60) + 4000) + 3000, line)
    return c, m


@pytest.mark.parametrize("n,half,ph", [(8, 25, 0), (13, 10, 1), (16, 10, 2), (33, 25, 3), (48, 18, 0)])
def test_enc_ssi(n, half, ph):
    r = random.Random(n)
    vals = [r.getrandbits(n) for _ in range(3)]
    c, m = emu_run([fl.ssi_emu(v, n) for v in vals], n, False, half, ph)
    assert m.results == [int_bits(v, n) for v in vals] and m.after == [0] * 3
    assert stream(c, 1) == [("ev", 1)] * 3 and c.uo >> 7 & 1
    clean(c)


@pytest.mark.parametrize("nb,half,ph,ack", [(12, 10, 0, 1), (26, 25, 1, 3), (39, 18, 2, 12)])
def test_enc_biss(nb, half, ph, ack):
    r = random.Random(nb)
    vals = [r.getrandbits(nb) for _ in range(3)]
    c, m = emu_run([fl.biss_emu(v, nb, error=k == 1, ack=ack) for k, v in enumerate(vals)], nb + 9, True, half, ph)
    assert m.results == [biss_bits(v, nb, err=int(k == 1)) for k, v in enumerate(vals)] and m.after == [0] * 3
    clean(c)


@pytest.mark.parametrize("biss", [False, True])
def test_pair_on_one_chip(biss):
    img = assemble([os.path.join(PROG, "ssi.s"), os.path.join(PROG, "ssi_enc.s")], {})
    c = boot(img, trace=False)

    def wire(t, ch):
        return 0x08 | (ch.uo >> 6 & 1) << 5 | (ch.uo >> 7 & 1) << 6, 0xFF
    for v in (0x2ABCDEF, 5):
        k0 = len(c.host_out[0])
        c.host_in[1] += (fl.biss_emu(v, 26) if biss else fl.ssi_emu(v, 26, gray=True))[:4]
        rest = (fl.biss_emu(v, 26) if biss else [])[4:]
        c.host_in[0] += fl.biss_read(26) if biss else fl.ssi_read(26)

        def line(t, ch):
            if rest and len(ch.host_in[1]) < 1:
                ch.host_in[1].append(rest.pop(0))
            return wire(t, ch)
        assert simulate(c, 20000, line, until=lambda ch: len(ch.host_out[0]) >= k0 + 7)
        got = stream(c)[k0:]
        assert (fl.biss_parse(got, 26) == (v, False, False, 0, True)) if biss else (fl.ssi_value(got, 26, True) == v), got
        simulate(c, 2000, wire)
    assert stream(c, 1) == [("ev", 1)] * 2
    clean(c)


@pytest.mark.parametrize("half,biss", [(18, False), (25, True)])
def test_ssi_round_trip_limit(half, biss):
    # header: the data may come back up to 2 x HALF - 5 clk after the rising edge
    v = 0x15A5A
    for ph in range(4):
        c = master(half, ph)
        m = SsiSlave(biss_bits(v, 17) if biss else int_bits(v, 17), biss=biss, td=(2 * half - 5) / 50.0)
        got = read(c, m, fl.biss_read(17) if biss else [17])
        assert got[-1] == ("ev", 1) and (fl.biss_parse(got, 17)[0] if biss else fl.ssi_value(got, 17)) == v


@pytest.mark.parametrize("n,k", [(24, 8), (40, 12), (96, 5)])
def test_enc_master_reads_fewer_bits_than_the_string(n, k):
    # the rest of the string is dropped with its frame: the next frame starts with its own first bit
    c = boot(prog("ssi_enc"), 0, trace=False)
    r = random.Random(n)
    a, b = r.getrandbits(n), r.getrandbits(24)
    for frame, nbits, want in ((fl.ssi_emu(a, n), k, a >> (n - k)), (fl.ssi_emu(b, 24), 24, b),
                               (fl.ssi_emu(a, n), n, a), (fl.ssi_emu(b, 24), 24, b)):
        m = SsiMaster([nbits], half=25, t0=c.cycle + 600, gap=3000.0)
        rest, done = list(frame), len(c.host_out[1])

        def line(t, ch):
            if rest and len(ch.host_in[1]) < 4:
                ch.host_in[1].append(rest.pop(0))
            return m.inputs(t, ch)
        simulate(c, 50 * nbits + 5000, line)
        assert m.results == [int_bits(want, nbits)], (n, k, nbits)
        assert len(c.host_out[1]) == done + 1 and not c.host_in[1]
    clean(c)


def test_ssi_read_rejects_counts_the_chip_would_wrap():
    for n in (0, 49, 64):
        with pytest.raises(ValueError):
            fl.ssi_read(n)
    assert (fl.ssi_read(1), fl.ssi_read(48)) == ([1], [48])
