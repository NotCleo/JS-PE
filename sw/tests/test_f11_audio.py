# S/PDIF transmitter on the ISS against a biphase-mark receiver model (f11_design.md): format, jitter, link rate.
import os
import random
import sys
import pytest
from harness import prog, boot, ROOT
from jspe_iss import Chip, HostLink
from f11_models import spdif_decode, spdif_check
from extras_models import uo_changes
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f11_layers as fl                                               # noqa: E402

ESC = 0x1B


def samples(n, seed=1):
    r = random.Random(seed)
    return [(r.getrandbits(24), r.getrandbits(16) << 8) for _ in range(n)]


def idle(c, n):
    for _ in range(n):
        c.step(0x08, 0xFF)


def decode(c, ui, t0=0.0):
    return spdif_decode([t for t, _ in uo_changes(c, 6, t0=t0)], ui)


def test_spdif_words():
    assert len(prog("spdif_tx").words) == 34


@pytest.mark.parametrize("clk,fs,ph", [(50000000, 48000, 0), (50000000, 44100, 1), (50000000, 32000, 2),
                                       (43000000, 47991, 3)])
def test_spdif_format_and_jitter(clk, fs, ph):
    img = prog("spdif_tx", CLK_HZ=clk, FS=fs)
    c = boot(img, ph, trace=False)
    smp = samples(196, ph)                                           # crosses a 192-frame block
    status = fl.spdif_status(48000 if fs > 47000 else fs)
    c.host_in[0] += fl.spdif_stream(smp, status)
    ui = clk / (fs * 128)
    idle(c, int(4200 + 196 * 128 * ui + 200))
    frames, jitter, got_ui = decode(c, ui)
    audio, cbits = spdif_check(frames)
    assert audio == [(a, b) for a, b in smp]
    assert cbits[:192] == [status[k // 8] >> (k % 8) & 1 for k in range(192)] and cbits[192:] == cbits[:4]
    assert stream(c) == [("ev", 1)]
    assert abs(got_ui / ui - 1) < 250e-6                             # sample rate error
    if clk == 43000000:
        assert jitter < 1e-3
    else:
        assert 0.8 < jitter * ui < 1.01, jitter                      # one clk peak to peak
    clean(c)


def test_spdif_underrun_inside_a_subframe_then_restart():
    c = boot(prog("spdif_tx"), trace=False)
    s = fl.spdif_stream(samples(10))
    c.host_in[0] += s[:2 + 4 * 7 + 1]                                 # one byte of the next A word
    idle(c, 20000)
    assert stream(c) == [("ev", 2)]
    t0 = c.cycle
    smp = samples(8, 5)
    c.host_in[0] += fl.spdif_stream(smp)
    idle(c, 4200 + 8 * 128 * 9)
    assert spdif_check(decode(c, 50e6 / 6144000, t0)[0])[0] == smp
    assert stream(c) == [("ev", 2), ("ev", 1)]


def test_spdif_bytes_dropped_after_underrun():
    c = boot(prog("spdif_tx"), trace=False)
    s = fl.spdif_stream(samples(10))
    c.host_in[0] += s[:2 + 4 * 3 + 1]
    idle(c, 7000)
    c.host_in[0] += s[:11]                                           # late bytes: dropped, nothing is sent
    t0 = c.cycle
    idle(c, 12000)
    assert uo_changes(c, 6, t0=t0) == [] or len(uo_changes(c, 6, t0=t0)) == 0
    assert stream(c) == [("ev", 2)] and not c.host_in[0]


@pytest.mark.parametrize("sent", [3, 4, 9])
def test_spdif_host_late_at_a_subframe_end(sent):
    # whole subframes sent, then the host stalls: an underrun (not "stream ended"), and no A / B swap
    c = boot(prog("spdif_tx"), trace=False)
    s = fl.spdif_stream(samples(40, sent))
    cut = 2 + 4 * sent
    c.host_in[0] += s[:cut]
    idle(c, 4300 + sent * 600)
    assert stream(c) == [("ev", 2)], stream(c)
    t0 = c.cycle
    c.host_in[0] += s[cut:]                                          # the late bytes: dropped
    idle(c, 15000)
    assert uo_changes(c, 6, t0=t0) == [] and not c.host_in[0] and stream(c) == [("ev", 2)]
    t0 = c.cycle
    smp = samples(8, 5)
    c.host_in[0] += fl.spdif_stream(smp)
    idle(c, 4200 + 8 * 128 * 9)
    assert spdif_check(decode(c, 50e6 / 6144000, t0)[0])[0] == smp and stream(c) == [("ev", 2), ("ev", 1)]


def test_spdif_chunked_stream():
    smp = samples(220, 7)                                            # crosses a block boundary
    enc = fl.SpdifStream()
    chunks = [enc.feed(smp[a:b]) for a, b in ((0, 1), (1, 7), (7, 7), (7, 200), (200, 220))]
    chunks.append(enc.end())
    assert b"".join(chunks) == fl.spdif_stream(smp)
    c = boot(prog("spdif_tx"), trace=False)
    q = [x for x in chunks if x]
    c.host_in[0] += q.pop(0)
    t0 = c.cycle
    while q:                                                         # the next chunk arrives as the FIFO empties
        if not c.host_in[0]:
            c.host_in[0] += q.pop(0)
        idle(c, 1)
    idle(c, 2000)
    assert stream(c) == [("ev", 1)]
    assert spdif_check(decode(c, 50e6 / 6144000, t0)[0])[0] == smp


def link_run(fs, B, frames, clk=50000000):
    img = prog("spdif_tx", CLK_HZ=clk, FS=fs)
    c = Chip(direct=False)
    for e in c.eng:
        e.trace = False
    c.ff1 = c.ff2 = 0xFF08                                           # idle pads: H_RX high
    c.fhist = [c.ff2, c.ff2]
    c.boot(img)
    hl = HostLink(16)

    def run(n):
        for _ in range(n):
            c.step(hl.level(c) << 3, 0xFF)
            hl.sample(c)
    run(1000)
    hl.send(bytes([ESC, 0x74]))
    run(2000)
    hl.got.clear()
    if B != 16:
        hl.send(bytes([ESC, 0x72, 0x01, {8: 1, 4: 2}[B], 0]))
        run(2000)
        hl.B = B
        hl.send(bytes([ESC, 0x74]))                                  # SYNC at the new rate (HOSTIF)
        run(3000)
        assert bytes(hl.got).find(bytes([ESC, 0xC4])) >= 0, hl.got
    hl.got.clear()
    smp = samples(frames, B)
    hl.send(bytes([ESC, 0, ESC, 0]))
    for b in fl.spdif_stream(smp):
        hl.send(bytes([ESC, ESC]) if b == ESC else bytes([b]), is_data=True)
    ui = clk / (fs * 128)
    t0 = c.cycle
    run(int(frames * 128 * ui + 20000))
    return c, hl, smp, ui, t0


@pytest.mark.parametrize("fs,B,ok", [(48000, 4, True), (48000, 8, True), (48000, 16, False), (44100, 8, True),
                                     (44100, 16, False), (32000, 16, True),
                                     (47991, 8, True)])
def test_spdif_link_rate(fs, B, ok):
    c, hl, smp, ui, t0 = link_run(fs, B, 96, 43000000 if fs == 47991 else 50000000)
    evs = [x for x in hl.got]
    under = c.eng[0].ovr or bytes([ESC, 0x42]) in bytes(evs)
    ended = bytes(evs).count(bytes([ESC, 0x41]))
    good = False
    if not under and ended == 1:
        good = spdif_check(decode(c, ui, t0)[0])[0] == smp
    assert good == ok, (under, ended)


def test_spdif_bound_covers_measured():
    # solo-map program: T5 / T6 here (the sweeps force other slot maps, where its deadlines cannot be met)
    from harness import deadline_delays, g_map
    from test_sweep import check, never
    chips, got = [], {}
    for clk, fs in ((43000000, 47991), (50000000, 48000)):
        img = prog("spdif_tx", CLK_HZ=clk, FS=fs, QUIET=600)
        for ph in range(4):
            c = boot(img, ph)
            s = fl.spdif_stream(samples(6, ph))
            c.host_in[0] += s[:2 + 4 * 5 + 1]                        # underrun, then bytes to drain
            idle(c, 5000)
            c.host_in[0] += [1, 2, 3]
            idle(c, 3000)
            c.host_in[0] += fl.spdif_stream(samples(5, ph + 9))
            idle(c, 9000)
            c.tx_block[0] = True
            for _ in range(6):                                       # events with a full reply FIFO
                c.host_in[0] += fl.spdif_stream(samples(1))
                idle(c, 3500)
            c.tx_block[0] = False
            idle(c, 100)
            chips.append(c)
        n, bad, seen = check(img, chips[-4:], [0])
        gs = {v[0] for a, v in g_map(img).items() if not never(img, v[0])}
        assert not bad and seen >= gs, (bad[:3], sorted(gs - seen))
        for d in img.deadlines:
            ms = [x for c in chips[-4:] for x in deadline_delays(c, d)]
            assert ms and max(ms) <= d["bound"], (d["line"], d["bound"], max(ms) if ms else None)
