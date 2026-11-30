# usb_sniff.s (D264) on the ISS: a passive LS sniffer against packet lists and the independent usb_decode.
import random
import pytest
from harness import prog, boot, arm_steps
from jspe_asm import slot_gap, slot_chain
from models import USB_PID, UsbHostLine, UsbEdges, usb_token, usb_data, usb_crc5, usb_crc16_reg, usb_decode
from test_usb_enum import enumerate_iss

BIT = 32
J, K, SE0 = (0, 1), (1, 0), (0, 0)
OK, BAD, KA, RST, LOST = 0x101, 0x102, 0x103, 0x104, 0x13F
ACK, NAK, STALL = [USB_PID["ACK"]], [USB_PID["NAK"]], [USB_PID["STALL"]]
PRE, SOF = 0x3C, 0xA5
CFG = [dict(), dict(ENG=1, ORG=64)]


def verdict(p):
    if not p:
        return BAD
    kind = p[0] & 3
    if kind == 1:                                            # token / SOF: 11 bits + CRC-5
        v = p[1] | p[2] << 8 if len(p) == 3 else None
        return OK if v is not None and usb_crc5(v & 0x7FF) == v >> 11 else BAD
    if kind == 3:
        return OK if len(p) >= 3 and usb_crc16_reg(p[1:]) == 0xB001 else BAD
    return OK if len(p) == 1 else BAD


def sof(frame):
    return [SOF, frame & 0xFF, (frame >> 8 & 7) | usb_crc5(frame) << 3]


def sniff(defs=None, phase=0):
    img = prog("usb_sniff", **(defs or {}))
    e = (defs or {}).get("ENG", 0)
    c = boot(img, phase)
    c.run_sniff = e
    return c, UsbHostLine(BIT), img


def run(c, line, until=None, view=None, link_b=None, block=None, log=None):
    e = c.run_sniff
    end = int(line.t) + 40 * BIT if until is None else until
    free, seen, occ = 0, len(c.host_out[e]), 0
    while c.cycle < end:
        t = c.cycle
        st = (log[t] if t < len(log) else J) if log is not None else line.state(t)
        st = st if st is not None else J
        v = view(t, st) if view else st
        if link_b:
            c.tx_block[e] = t < free
        if block:
            c.tx_block[e] = block(t)
        c.step(0x08, v[0] << 4 | v[1] << 5)
        assert c.uio_oe == 0 and c.uio_out == 0, "the sniffer drives nothing"
        occ = max(occ, 4 - c.tx[e].free())
        if link_b and len(c.host_out[e]) > seen:
            x = c.host_out[e][seen][1]
            seen += 1
            free = c.cycle + 10 * link_b * (2 if x & 0x100 or x == 0x1B else 1)
    return occ


def stream(c):
    return [v for _, v in c.host_out[c.run_sniff]]


def traffic(line, pkts, gaps, t0):
    # pkts: byte lists, "ka" or ("se0", clk); -> expected stream (SE0 events by length: < 200 keep-alive)
    want, line.t = [], max(line.t, t0)
    for p, g in zip(pkts, gaps):
        line.t += g * BIT
        if p == "ka":
            line.eop()
            want.append(KA)
        elif isinstance(p, tuple):
            line._seg(p[1] / BIT, SE0)
            line._seg(1, J)
            want.append(KA if p[1] < 200 else RST)
        else:
            line.packet(p)
            want += p + [verdict(p)]
    return want


def session(rng, n=40):
    out = []
    for _ in range(n):
        a, ep = rng.randrange(128), rng.randrange(16)
        data = [rng.choice((0, 0xFF, 0x7E, 0x1B, rng.randrange(256))) for _ in range(rng.randint(0, 8))]
        kind = rng.choice(("setup", "in", "innak", "out", "stall", "sof", "pre", "ka"))
        d = rng.choice(("DATA0", "DATA1"))
        out += {"setup": lambda: [usb_token("SETUP", a, 0), usb_data("DATA0", data), ACK],
                "in": lambda: [usb_token("IN", a, ep), usb_data(d, data), ACK],
                "innak": lambda: [usb_token("IN", a, ep), NAK],
                "out": lambda: [usb_token("OUT", a, ep), usb_data(d, data), ACK],
                "stall": lambda: [usb_token("OUT", a, ep), usb_data(d, data), STALL],
                "sof": lambda: [sof(rng.randrange(2048))],
                "pre": lambda: [[PRE]],
                "ka": lambda: ["ka"]}[kind]()
    return out


@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("drift", [0.0, -0.015, 0.015])
@pytest.mark.parametrize("defs", CFG)
def test_sniff_both_directions(defs, drift, phase):
    rng = random.Random(phase * 3 + int(drift * 1000))
    c, line, _ = sniff(defs, phase)
    line.bit = BIT * (1 + drift)
    pkts = session(rng, 14)
    want = traffic(line, pkts, [rng.choice((2, 2, 3, 6, 12)) for _ in pkts], c.cycle + 600)
    run(c, line)
    assert stream(c) == want
    assert c.eng[c.run_sniff].ovr == 0


@pytest.mark.parametrize("phase", range(4))
def test_sniff_back_to_back_one_bit(phase):
    # the next SYNC starts at the end of the EOP's J bit
    c, line, _ = sniff(phase=phase)
    pkts = [usb_token("IN", 3, 1), NAK, "ka", usb_token("IN", 3, 1), usb_data("DATA0", [0xFF] * 8), ACK, "ka", "ka",
            usb_token("SETUP", 0, 0), usb_data("DATA0", [0] * 8), ACK]
    want = traffic(line, pkts, [0] * len(pkts), c.cycle + 600)
    run(c, line)
    assert stream(c) == want and c.eng[0].ovr == 0


@pytest.mark.parametrize("phase", range(4))
def test_sniff_errors(phase):
    c, line, _ = sniff(phase=phase)
    run(c, line, c.cycle + 600)
    t = usb_token("IN", 5, 1)
    cases = []
    for bit in range(16):                                    # every single-bit token error
        x = list(t)
        x[1 + bit // 8] ^= 1 << bit % 8
        cases.append(x)
    cases += [usb_data("DATA0", [1, 2, 3], bad_crc=True), usb_data("DATA1", [], bad_crc=True),
              [USB_PID["DATA0"]], [USB_PID["DATA0"], 0], [USB_PID["ACK"], 0], [USB_PID["NAK"], 0x12, 0x34],
              t[:2], t + [0], [t[0]], sof(5)[:2], [PRE, 1]]
    want = traffic(line, cases, [4] * len(cases), c.cycle + 100)
    run(c, line)
    assert stream(c) == want
    n = len(want)
    # SE0 inside a byte (stuck for 100 clk) and an EOP right after SYNC
    line.t = c.cycle + 300
    line.packet(usb_data("DATA0", [0xA5])[:2], eop=False)
    line._seg(4, J if line.segs[-1][2] == K else K)
    line.eop(drive_j=True)
    line.t += 8 * BIT
    line.packet([], eop=True)
    line.t += 8 * BIT
    good = usb_token("IN", 1, 0)
    line.packet(good)
    run(c, line)
    got = stream(c)[n:]
    assert got[:2] == usb_data("DATA0", [0xA5])[:2] and got[-4:] == good + [OK], got
    assert got.count(BAD) == 2 and KA not in got and c.eng[0].ovr == 0


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("rise,fall", [((5, 14), (4, 5)), ((4, 5), (5, 14))])
def test_sniff_slow_edges(rise, fall, phase, seed):
    rng = random.Random(seed)
    c, line, _ = sniff(phase=phase)
    v = UsbEdges(random.Random(seed * 4 + phase), rise, fall)
    pkts = session(rng, 10)
    want = traffic(line, pkts, [rng.choice((3, 4, 7)) for _ in pkts], c.cycle + 600)
    run(c, line, view=v)
    assert stream(c) == want


@pytest.mark.parametrize("phase", range(4))
def test_sniff_crossover_glitch_and_long_se0(phase):
    # an SE0 of up to 12 clk at a transition is ignored; 30 clk ends the packet (bad)
    for n, ok in [(6, True), (12, True), (30, False)]:
        c, line, _ = sniff(phase=phase)
        pkt = usb_data("DATA1", [0xF9, 0x00, 0xFF, 0x7E])
        want = traffic(line, [pkt], [2], c.cycle + 600)
        te = int([b[0] for a, b in zip(line.segs, line.segs[1:]) if (a[2], b[2]) == (K, J)][6])
        run(c, line, view=lambda t, st: SE0 if te <= t < te + n else st)
        assert (stream(c) == want) == ok, (n, stream(c))
        assert ok or BAD in stream(c)


@pytest.mark.parametrize("phase", range(4))
def test_sniff_reset_and_keepalive(phase):
    c, line, _ = sniff(phase=phase)
    pkts = [("se0", 64), ("se0", 120), ("se0", 190), ("se0", 260), "ka", ("se0", 2000), usb_token("IN", 0, 0)]
    want = traffic(line, pkts, [20] * len(pkts), c.cycle + 600)
    run(c, line)
    assert stream(c) == want
    n = len(want)
    line.t = c.cycle + 300                                   # a reset cuts a data packet
    d = usb_data("DATA0", [1, 2, 3, 4])
    line.packet(d[:3], eop=False)
    line._seg(1500 / BIT, SE0)
    line._seg(1, J)
    good = usb_token("SETUP", 0, 0)
    line.packet(good, t=line.t + 3 * BIT)
    run(c, line)
    assert stream(c)[n:] == d[:3] + [BAD, RST] + good + [OK] and c.eng[0].ovr == 0


@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("drift", [0.0, -0.015, 0.015])
def test_sniff_50mhz_option(drift, phase):
    # CLK_HZ 50 MHz: the grid is 33 clk against a 33.33-clk bit; receive only, so the edges re-time it
    rng = random.Random(phase)
    c, line, _ = sniff(dict(CLK_HZ=50000000), phase)
    line.bit = 50 / 1.5 * (1 + drift)
    pkts = session(rng, 10) + [usb_data("DATA0", [0xFF] * 8), usb_data("DATA1", [0] * 8)]
    want = traffic(line, pkts, [rng.choice((2, 3, 6)) for _ in pkts], c.cycle + 600)
    run(c, line)
    assert stream(c) == want and c.eng[0].ovr == 0


def test_sniff_reset_10ms_option():
    c, line, _ = sniff(dict(RSTT=15000))
    want = traffic(line, [("se0", 470_000), ("se0", 490_000)], [30, 30], c.cycle + 600)
    run(c, line)
    assert stream(c) == [KA, RST] and want == [RST, RST]


@pytest.mark.parametrize("phase", range(2))
def test_sniff_link_b16_keeps_up(phase):
    # 3 Mbaud link, back-to-back traffic at the 2-bit minimum, incl. payloads of ESC bytes (2 link bytes each)
    c, line, _ = sniff(phase=phase)
    pkts = []
    for k in range(12):
        pkts += [usb_token("IN", 0x1B, 1), usb_data("DATA0", [0x1B] * 8 if k % 2 else [0] * 8), ACK,
                 usb_token("IN", 1, 0), NAK]
    want = traffic(line, pkts, [2] * len(pkts), c.cycle + 600)
    occ = run(c, line, int(line.t) + 60 * BIT, link_b=16)
    assert stream(c) == want and occ <= 4 and c.eng[0].ovr == 0, occ


def test_sniff_lost_then_recovers():
    c, line, _ = sniff()
    pkts = [usb_data("DATA0", list(range(8)))] * 3 + [usb_token("IN", 1, 0)]
    traffic(line, pkts, [4] * 4, c.cycle + 600)
    t0 = c.cycle + 600
    run(c, line, block=lambda t: t0 <= t < t0 + 2500)
    got = stream(c)
    assert LOST in got and got[-4:] == usb_token("IN", 1, 0) + [OK]
    assert len(got) < sum(len(p) + 1 for p in pkts)


def sniff_stress(img, ph, r):
    # test_sweep: LS traffic far outside the header rates (bit 3..40 clk, gaps from 0) and a blocked host FIFO
    c = boot(img, ph)
    c.run_sniff = 0
    line = UsbHostLine(BIT)
    for k in range(4):
        line.bit = r.choice((32, 32, 3, 9, 20, 40))
        pkts = session(r, 4) + [("se0", r.choice((10, 40, 90, 700)))]
        traffic(line, pkts, [r.choice((0, 0, 1, 2, 5)) for _ in pkts], c.cycle + 20)
        run(c, line, block=(lambda t: True) if k == 1 else None)
    return c


def packets_of(got):
    out, cur = [], []
    for v in got:
        if v & 0x100:
            if v in (OK, BAD):
                out.append((cur, v))
                cur = []
        else:
            cur.append(v)
    return out


def test_sniff_enumeration_capture():
    # the wire log of a usb_ls.s device enumerating (host + chip-driven packets), replayed into the sniffer
    _, host, rp = enumerate_iss(own=2, full=False, corrupt_req=5)
    log = host.log
    decoded = usb_decode(log, BIT, next(k for k, v in enumerate(log) if v is not None))
    pk = [(p[2], verdict(p[2])) for p in decoded if p[3]]
    chip = sum(host.oe[p[0]] for p in decoded)
    assert chip > 15 and len(pk) - chip > 20 and any(v == BAD for _, v in pk)
    c, line, _ = sniff()
    log = [None] * 600 + log
    log = [v if v is not None else J for v in log]
    run(c, line, len(log) + 400, log=log)
    got = stream(c)
    assert packets_of(got) == pk and got.count(RST) == 1 and LOST not in got
    assert got.count(KA) == len(host.line.eop_ends) - sum(not host.oe[p[0]] for p in decoded)
    assert c.eng[0].ovr == 0


@pytest.mark.parametrize("defs", CFG)
def test_sniff_bound_vs_iss(defs):
    n, bad = 0, []
    for phase in range(4):
        rng = random.Random(phase)
        c, line, img = sniff(defs, phase)
        pkts = session(rng, 8) + [("se0", 100), ("se0", 600), usb_data("DATA0", [0xFF] * 8, bad_crc=True)]
        traffic(line, pkts, [rng.choice((1, 2, 5)) for _ in pkts], c.cycle + 600)
        run(c, line)
        e = c.run_sniff
        for s in arm_steps(c, img, e, slot_gap(0x44, e), slot_chain(0x44, e)):
            n += 1
            if s["bound"] is None or s["measured"] > s["bound"] or s["target"] != s["next"] or s["miss"]:
                bad.append((phase, hex(s["g"]), s["measured"], s["bound"]))
    assert n > 1000 and not bad, (n, bad[:8])
