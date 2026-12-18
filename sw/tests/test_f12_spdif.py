# S/PDIF receiver (12.10) on the ISS against an IEC 60958 line model written for it, and fed by spdif_tx.s on a
# second chip (f12_design.md).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT, changes
from f12_models import SpdifLine, spdif_slots
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f12_layers as fl                                               # noqa: E402
import f11_layers as f11                                              # noqa: E402


def test_spdif_rx_words():
    assert len(prog("spdif_rx").words) == 38


def subframes(r, n, first=0, status=None, vbit=0):
    out = []
    for k in range(n):
        f = (first + k // 2) % 192
        kind = "W" if k % 2 else ("B" if f == 0 else "M")
        c = status[f // 8] >> (f % 8) & 1 if status else r.randrange(2)
        out.append((kind, spdif_slots(r.getrandbits(24), vbit, r.randrange(2), c)))
    return out


def want(subs):
    return [(k, sum(b << i for i, b in enumerate(bits[:24])), bits[24], bits[25], bits[26], True) for k, bits in subs]


def rx(subs, fs=48000, ph=0, clk=50000000, scale=1.0, tail=400, **kw):
    c = boot(prog("spdif_rx", CLK_HZ=clk, FS=fs), ph, trace=False)
    line = SpdifLine(subs, clk / (fs * 128) * scale, t0=c.cycle + 300, **kw)
    simulate(c, int(line.end - c.cycle + tail), line.inputs)
    return c


def parsed(c):
    # the line stops after the last subframe: lock lost at the end, the last subframe not confirmed
    got = fl.spdif_parse(stream(c, 1))
    assert got[-1] == ("error", "lost"), got
    return got[:-1]


@pytest.mark.parametrize("fs,ph,scale,level", [(48000, 0, 1.0, 0), (48000, 1, 1.002, 1), (48000, 2, 0.998, 0),
                                               (48000, 3, 1.0, 1), (44100, 0, 1.001, 1), (44100, 2, 1.0, 0),
                                               (32000, 1, 0.999, 0), (32000, 3, 1.0, 1)])
def test_spdif_rx(fs, ph, scale, level):
    r = random.Random(fs + ph)
    subs = subframes(r, 24, first=190)                               # crosses a block start (B)
    c = rx(subs, fs, ph, scale=scale, level=level)
    got, w = parsed(c), want(subs)[:-1]
    # 48 kHz at 50 MHz: the first lock may be a frame late (header bound); nothing wrong is kept
    assert got == w or (fs == 48000 and got == [("error", "lost")] + w[2:]), got
    clean(c)


@pytest.mark.parametrize("ui,ph", [(8.0, 0), (8.0, 3), (12.0, 1)])
def test_spdif_rx_ui_limit(ui, ph):
    # UI 8 clk is the header limit (FS 48828 at 50 MHz); jitter +-0.5 clk per edge
    r = random.Random(int(ui) + ph)
    subs = subframes(r, 16)
    fs = round(50e6 / (128 * ui))
    c = rx(subs, fs, ph, jitter=lambda k: r.uniform(-0.5, 0.5))
    assert parsed(c) == want(subs)[:-1]
    clean(c)


@pytest.mark.parametrize("start", [3, 17, 40, 63, 64 + 5])
def test_spdif_rx_lock_mid_stream(start):
    # the line starts inside a subframe: the first whole subframe after the next preamble is the first one out
    r = random.Random(start)
    subs = subframes(r, 10)
    full = SpdifLine(subs, 50e6 / (48000 * 128))
    c = boot(prog("spdif_rx"), 1, trace=False)
    t0 = full.tr[0][0] + start * 50e6 / (48000 * 128)
    shift = c.cycle + 300 - t0
    tr = [(t + shift, v) for t, v in full.tr if t >= t0]
    st = {"i": 0, "v": 1 - tr[0][1]}

    def line(t, ch):
        while st["i"] < len(tr) and t >= tr[st["i"]][0]:
            st["v"] = tr[st["i"]][1]
            st["i"] += 1
        return 0x08 | st["v"] << 6, 0xFF
    simulate(c, int(full.end + shift - c.cycle + 400), line)
    got = parsed(c)
    ok = [g for g in got if g[0] != "error"]
    # the first whole subframe on the line, or the one after it if the search ended on a second 3-UI run (B, M)
    assert ("error", "type") not in got and ok in (want(subs)[start // 64 + 1:-1], want(subs)[start // 64 + 2:-1]), got
    clean(c)


def test_spdif_rx_dropout_and_relock():
    # the line stops for 40 UI inside subframe 5: lock lost (evt 2, subframe 5 dropped), found again later
    r = random.Random(5)
    subs = subframes(r, 16)
    c = rx(subs, cut=(5, 30), gap=40 * 50e6 / (48000 * 128))
    got = parsed(c)
    w = want(subs)
    assert got[:5] == w[:5] and ("error", "lost") in got[5:] and got[-4:] == w[-5:-1], got
    clean(c)


def test_spdif_rx_channel_status_block():
    # 196 frames: one whole block of channel status from the B preamble on, as spdif_tx.s's host layer builds it
    r = random.Random(196)
    status = f11.spdif_status(44100)
    subs = subframes(r, 2 * 196, first=191, status=status)            # the B after one frame
    c = rx(subs, 44100, 2)
    got = parsed(c)
    assert got == want(subs)[:-1] and fl.spdif_status(got) == bytes(status)
    clean(c)


def test_spdif_tx_to_rx():
    # spdif_tx.s on one chip (solo slot map), its pad replayed into spdif_rx.s on another
    smp = [(random.Random(k).getrandbits(24), random.Random(-k).getrandbits(24)) for k in range(24)]
    tx = boot(prog("spdif_tx"), 0, trace=False)
    tx.host_in[0] += f11.spdif_stream(smp)
    for _ in range(4200 + 24 * 128 * 9):
        tx.step(0x08, 0xFF)
    tr = changes(tx, lambda uo, a, b: uo >> 6 & 1)
    c = boot(prog("spdif_rx"), 2, trace=False)
    shift = c.cycle + 300 - tr[0][0]
    st = {"i": 0, "v": 0}

    def line(t, ch):
        while st["i"] < len(tr) and t >= tr[st["i"]][0] + shift:
            st["v"] = tr[st["i"]][1]
            st["i"] += 1
        return 0x08 | st["v"] << 6, 0xFF
    simulate(c, int(tr[-1][0] + shift - c.cycle + 600), line)
    got = parsed(c)
    assert len(got) == 2 * len(smp) - 1 and [g[0] for g in got[:3]] == ["B", "W", "M"]
    assert [(g[1], h[1]) for g, h in zip(got[0::2], got[1::2])] == smp[:-1] and got[-1][1] == smp[-1][0]
    assert all(g[5] and g[2] == 0 for g in got)
    clean(c)
