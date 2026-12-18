# SMPTE LTC transmitter and receiver (12.9) on the ISS against the biphase-mark model and the frame layout written
# from SMPTE 12M (f12_design.md). Bit times scaled through CLK_HZ (400 clk per bit) except where stated.
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, assemble, ROOT, PROG, changes
from f12_models import BmcLine, bmc_decode, ltc_bits_ref, ltc_find
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f12_layers as fl                                               # noqa: E402

WIRE = (lambda t, ch: (0x08 | (ch.uo >> 6 & 1) << 6, 0xFF))


def scaled(fps, ntsc=0, bit=400):
    return bit * 80 * fps * 1000 // (1000 + ntsc)                    # CLK_HZ for `bit` clk per bit


def times(r, n, fps=30):
    out = []
    h, m, s, f = r.randrange(24), r.randrange(60), r.randrange(60), r.randrange(fps)
    for _ in range(n):
        out.append(dict(hour=h, minute=m, sec=s, frame=f, user=r.getrandbits(32), bgf=r.randrange(8),
                        drop=r.randrange(2) if fps == 30 else 0, color=r.randrange(2)))
        f += 1
        if f == fps:
            f, s = 0, s + 1
    return out


def bits_of(t, fps):
    d = dict(t, bgf=tuple(t["bgf"] >> k & 1 for k in range(3)))
    return ltc_bits_ref(d.pop("hour"), d.pop("minute"), d.pop("sec"), d.pop("frame"), fps, **d)


def test_ltc_words():
    assert len(prog("ltc_tx").words) == 6 and len(prog("ltc_rx").words) == 21


@pytest.mark.parametrize("fps", [24, 25, 30])
def test_ltc_host_matches_model(fps):
    r = random.Random(fps)
    for t in times(r, 50, fps) + [dict(hour=23, minute=59, sec=59, frame=fps - 1, user=0xFFFFFFFF, bgf=7, drop=1,
                                       color=1), dict(hour=0, minute=0, sec=0, frame=0, user=0, bgf=0, drop=0, color=0)]:
        by = fl.ltc_frame(t["hour"], t["minute"], t["sec"], t["frame"], fps, t["drop"], t["color"], t["user"], t["bgf"])
        bits = bits_of(t, fps)
        assert [b >> i & 1 for b in by for i in range(8)] == bits
        f = fl.ltc_fields(by[:8], fps)
        assert f["parity_ok"] and all(f[k] == t[k] for k in t), (f, t)


def tx_frames(ts, fps):
    return [b for t in ts for b in fl.ltc_frame(t["hour"], t["minute"], t["sec"], t["frame"], fps, t["drop"],
                                                t["color"], t["user"], t["bgf"])]


@pytest.mark.parametrize("fps,ntsc,ph", [(30, 0, 0), (25, 0, 1), (24, 0, 2), (30, 1, 3)])
def test_ltc_tx(fps, ntsc, ph):
    r = random.Random(fps + ph)
    ts = times(r, 3, fps)
    clk = scaled(fps, ntsc)
    c = boot(prog("ltc_tx", CLK_HZ=clk, FPS=fps, NTSC=ntsc), ph, trace=False)
    c.host_in[0] += tx_frames(ts, fps)
    simulate(c, 3 * 80 * 400 + 2000)
    tr = changes(c, lambda uo, a, b: uo >> 6 & 1)
    bits = bmc_decode(tr, 400.0)
    assert bits[:240] == [b for t in ts for b in bits_of(t, fps)]     # back to back: no gap between frames
    gaps = [b[0] - a[0] for a, b in zip(tr, tr[1:])]
    assert all(min(abs(g - 400), abs(g - 200)) <= 1.0 for g in gaps), sorted(set(gaps))
    assert stream(c) == [("ev", fl.LTC_FRAME)]
    clean(c)


def frames(c, fps=30):
    # the line stops after the last frame: the receiver reports that frame broken off (evt 2) at the end
    got = fl.ltc_parse(stream(c, 1), fps)
    assert got[-1] == ("error", "lost"), got
    return got[:-1]


def rx(ts, fps, ph=0, speed=1.0, level=0, skip=0, gaps=None, jitter=None, flip=None, ntsc=0, bit=400):
    c = boot(prog("ltc_rx", CLK_HZ=scaled(fps, ntsc, bit), FPS=fps, NTSC=ntsc), ph, trace=False)
    bits = [b for t in ts for b in bits_of(t, fps)][skip:]
    if flip is not None:
        bits[flip] ^= 1
    line = BmcLine(bits, bit / speed, t0=c.cycle + 300, level=level, jitter=jitter, gaps=gaps)
    simulate(c, int(line.end - c.cycle + 3 * bit), line.inputs)
    return c


@pytest.mark.parametrize("fps,ph,speed,level,skip", [(30, 0, 1.0, 0, 0), (25, 1, 0.85, 1, 37), (24, 2, 1.25, 0, 70),
                                                     (30, 3, 1.1, 1, 5), (25, 0, 0.9, 0, 64)])
def test_ltc_rx(fps, ph, speed, level, skip):
    # the first frame reported is the one after the first whole sync word on the line
    r = random.Random(fps * 3 + ph)
    ts = times(r, 5, fps)
    c = rx(ts, fps, ph, speed, level, skip)
    got = frames(c, fps)
    first = 1 if skip <= 64 else 2
    assert got == [dict(t, parity_ok=True) for t in ts[first:]], got
    clean(c)


def test_ltc_rx_ntsc_jitter():
    r = random.Random(2997)
    ts = times(r, 4)
    c = rx(ts, 30, 1, ntsc=1, jitter=lambda k: r.uniform(-40, 40))
    assert frames(c) == [dict(t, parity_ok=True) for t in ts[1:]]
    clean(c)


@pytest.mark.parametrize("kind", ["dropout", "sync", "data"])
def test_ltc_rx_errors(kind):
    # dropout: 2 bits of silence inside frame 2; sync: a sync bit of frame 2 flipped; data: a data bit flipped (the
    # parity bit shows it); the frames after the damage are found again
    r = random.Random(7)
    ts = times(r, 6)
    kw = {"dropout": {"gaps": {2 * 80 + 30: 800}}, "sync": {"flip": 2 * 80 + 70}, "data": {"flip": 2 * 80 + 17}}[kind]
    c = rx(ts, 30, 2, **kw)
    got = frames(c)
    good = [dict(t, parity_ok=True) for t in ts]
    if kind == "data":
        assert got[0] == good[1] and got[1]["parity_ok"] is False and got[2:] == good[3:], got
    else:
        assert got[0] == good[1] and ("error", "lost") in got and got[-2:] == good[-2:], got
    clean(c)


@pytest.mark.parametrize("ph", [0, 3])
def test_ltc_loopback(ph):
    clk = scaled(25)
    img = assemble([os.path.join(PROG, n + ".s") for n in ("ltc_tx", "ltc_rx")], {"CLK_HZ": str(clk), "FPS": "25"})
    c = boot(img, ph, trace=False)
    r = random.Random(ph)
    ts = times(r, 4, 25)
    c.host_in[0] += tx_frames(ts, 25)
    simulate(c, 4 * 80 * 400 + 3000, WIRE)
    assert frames(c, 25) == [dict(t, parity_ok=True) for t in ts[1:]]
    assert stream(c, 0) == [("ev", 1)]


def test_ltc_fastest():
    # the header maxima: transmit HALF 7 (3.5 Mbit/s), receive BIT 50 (1 Mbit/s)
    r = random.Random(1)
    ts = times(r, 3)
    c = boot(prog("ltc_tx", CLK_HZ=scaled(30, 0, 14)), 1, trace=False)
    c.host_in[0] += tx_frames(ts, 30)
    simulate(c, 3 * 80 * 14 + 200)
    bits = bmc_decode(changes(c, lambda uo, a, b: uo >> 6 & 1), 14.0)
    assert bits[:240] == [b for t in ts for b in bits_of(t, 30)]
    clean(c)
    c = rx(ts, 30, 2, bit=50)
    assert frames(c) == [dict(t, parity_ok=True) for t in ts[1:]]
    clean(c)


@pytest.mark.slow
def test_ltc_rx_real_rate():
    # 24 fps at 50 MHz, not scaled: 26042 clk per bit, the one-shot at 32552 of 65535
    r = random.Random(24)
    ts = times(r, 3, 24)
    c = boot(prog("ltc_rx", FPS=24), 1, trace=False)
    line = BmcLine([b for t in ts for b in bits_of(t, 24)], 50e6 / 1920, t0=c.cycle + 1000)
    simulate(c, int(line.end - c.cycle + 40000), line.inputs)
    assert frames(c, 24) == [dict(t, parity_ok=True) for t in ts[1:]]
    clean(c)
