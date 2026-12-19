# eth_tx.s on the ISS (clk 20 MHz): frames from memory through the feeder, FCS from crc32.s, NLPs between frames;
# the line is decoded by eth_line.py (clock recovery, SFD, LSB-first bytes) and checked with zlib.
import random
import zlib
from harness import prog
from jspe_iss import Chip
from eth_probe_src import line
from eth_line import decode, fcs_ok, stream_words
from test_crc32 import run as crc32_run

TP = 20000000 // 16000


def frame(n, seed=1):
    # n bytes destination .. payload (FCS not included)
    r = random.Random(seed)
    hdr = bytes([0xFF] * 6 + [0x02, 0, 0, 0, 0, 0x01, 0x88, 0xB5])     # broadcast, local MAC, local ethertype
    return hdr + bytes(r.randrange(256) for _ in range(n - len(hdr)))


def with_fcs(f):
    crc = crc32_run([f])[1][0]                      # crc32.s on the ISS (the chip computes the FCS)
    assert crc == zlib.crc32(f)
    return f + crc.to_bytes(4, "little")


def chip(**d):
    img = prog("eth_tx", **d)
    c = Chip()
    c.boot(img)
    return c, img


def send(c, img, data):
    words, n = stream_words(data)
    fb = min(img.reserved)                        # FBUF: the image's .reserve
    assert n <= 2 * len(img.reserved)
    for k, w in enumerate(words):
        c.mem[fb + k] = w
    c.feed.arm(fb, n, eng=0, sidx=7)


def run_frame(c, img, data, extra=200):
    send(c, img, data)
    for _ in range(2 * TP + 16 * (len(data) + 8) + extra):     # header: start <= 2 TP after arming
        c.step()
        if not c.feed.en and c.rx[0].empty() and c.sig >> 7 & 1 and c.uio_oe == 0 and c.cycle > 0:
            break
    for _ in range(extra):
        c.step()
    c.sig = 0


def frames(c):
    return [f for f in decode(line(c)) if f["kind"] == "frame"]


def check(f, data):
    assert f["err"] is None, f["err"]
    assert f["data"] == data and f["dribble"] == (0 if data[-1] >> 7 else 1)
    assert fcs_ok(f["data"]) and zlib.crc32(f["data"]) == 0x2144DF1C
    assert f["idl_ok"] and f["idl"] in (8, 9)             # TP_IDL 400-450 ns >= 250 (DP83848 T2.16.1/2)
    return f


def test_min_frame_and_largest():
    c, img = chip()
    fbn = 422 - 18
    big = 2 * fbn - 8 - 4                                 # buffer words -> frame bytes before the FCS
    for n in (60, big):
        f = with_fcs(frame(n, n))
        c2, img2 = chip()
        run_frame(c2, img2, f)
        fr = frames(c2)
        assert len(fr) == 1
        check(fr[0], f)
        assert len(f) in (64, 2 * fbn - 8)
        assert not c2.eng[0].ovr


def test_half_bits_and_tp_idl():
    for seed in range(4):
        f = with_fcs(frame(60 + seed, seed))
        c, img = chip()
        run_frame(c, img, f)
        lv = line(c)
        fr = check(frames(c)[0], f)
        t0, t1 = fr["t"], fr["end"]
        runs, k = [], t0
        for t in range(t0 + 1, t1 + 1):
            if t == t1 or lv[t] != lv[k]:
                runs.append(t - k)
                k = t
        assert set(runs[1:-2]) <= {1, 2}, runs          # 1 clk per half-bit (2 = two equal halves)
        assert runs[0] in (1, 2, 4) and runs[-2] in (1, 2, 3)


def test_nlp_between_frames():
    c, img = chip(NTICK=3)
    f1, f2 = with_fcs(frame(60, 1)), with_fcs(frame(70, 2))
    for _ in range(5 * TP):
        c.step()
    run_frame(c, img, f1)
    run_frame(c, img, f2, extra=10)
    for _ in range(9 * TP):
        c.step()
    ev = decode(line(c))
    kinds = [x["kind"] for x in ev]
    assert kinds.count("frame") == 2 and kinds.count("nlp") >= 3
    a, b = [x for x in ev if x["kind"] == "frame"]
    check(a, f1)
    check(b, f2)
    assert b["t"] - a["end"] >= 192                       # inter-frame gap >= 9.6 us
    nlps = [x for x in ev if x["kind"] == "nlp"]
    assert all(x["width"] == 2 for x in nlps)             # 100 ns
    sp = [y["t"] - x["t"] for x, y in zip(nlps, nlps[1:]) if not any(x["t"] < g["t"] < y["t"] for g in (a, b))]
    assert sp and all(s == 4 * TP for s in sp), sp         # (NTICK + 1) positions apart while idle
    last_frame_end = b["end"]
    assert all(x["t"] - last_frame_end >= 3 * TP for x in nlps if x["t"] > last_frame_end)


def test_nlp_as_written():
    c, img = chip()
    for _ in range(3 * 257 * TP + 10):
        c.step()
    nl = [x for x in decode(line(c)) if x["kind"] == "nlp"]
    assert len(nl) >= 2 and all(x["width"] == 2 for x in nl)
    assert all(y["t"] - x["t"] == 257 * TP for x, y in zip(nl, nl[1:]))   # 16.06 ms (DP83848 T2.21.2: 16 ms)


def test_40mhz_two_clk_half_bits_rx_loop():
    # -D CLK_HZ=40000000 (D428): half-bits of 2 clk, TP_IDL >= 250 ns, frames decoded by the RX block in loop mode
    c, img = chip(CLK_HZ=40000000)
    rxb, sw = 300, 64
    for r, v in ((0x21, rxb), (0x22, sw | 1 << 9)):
        c.erx.we[r] = v
        c.step()
    c.mem[rxb] = c.mem[rxb + sw] = 0
    c.erx.we[0x20] = 1 | 2
    c.step()
    c.erx.frames = []
    sent = []
    for seed in range(2):
        f = with_fcs(frame(60 + 3 * seed, seed))
        sent.append(f)
        t = c.cycle
        send(c, img, f)
        while not c.erx.frames or c.erx.frames[-1][0] < t:
            c.step()
            assert c.cycle < t + 4 * TP + 40 * len(f)
        while c.uio_oe & 3:
            c.step()
        lv = line(c)[t:]
        runs, k = [], 0
        for i in range(1, len(lv)):
            if lv[i] != lv[k]:
                runs.append((lv[k], i - k))
                k = i
        body = [n for v, n in runs if v != 0][2:-3]
        assert set(body) <= {2, 4}, body
        assert any(v == 1 and n >= 10 for v, n in runs[-3:]), runs[-4:]
        c.sig = 0
    got = []
    for _, sb, st in c.erx.frames:
        got.append((st, bytes(c.mem[sb + 1 + i // 2] >> (8 * (i & 1)) & 255 for i in range(st & 2047))))
    assert got == [(0x8800 | len(f), f) for f in sent], [hex(s) for s, _ in got]
    assert not c.eng[0].ovr and c.erx.drop == 0
