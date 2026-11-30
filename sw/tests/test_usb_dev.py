# usb_ls.s device options (usb_ls_design.md 14) on the ISS, against the host line model: CRC5, RSTDET, PWR.
import random
import pytest
from harness import prog, boot, arm_steps
from jspe_asm import AsmError, slot_gap, slot_chain
from models import (USB_PID, UsbHostLine, UsbEdges, usb_token, usb_data, usb_key, usb_key5, usb_crc5,
                    usb_crc_preset, usb_crc16_reg)
from test_usb import run, stream, chip_packets, transaction, ADDR, BIT, ERX, PAY, STUFFY
from test_usb_enum import enumerate_iss, common, no_late
from usb_host import DEV_DESC, CFG_DESC, REPORT_DESC, REPORTS

PHASES = range(4)
ACK, NAK, STALL = USB_PID["ACK"], USB_PID["NAK"], USB_PID["STALL"]


def setup(defs, addr=ADDR, bit=BIT, phase=0):
    img = prog("usb_ls", **defs)
    c = boot(img, phase)
    k, key = img.label("keys"), usb_key5 if defs.get("CRC5") else usb_key
    c.mem[k], c.mem[k + 1], c.mem[k + 2] = key(addr, 0), 0, key(addr, 1)
    return c, UsbHostLine(bit), img


def arm(c, img, defs, ep, pid, data=(), stall=False, addr=ADDR):
    b, k = img.label("inbuf"), img.label("keys")
    if stall:
        words = [16, 0, 0x80 | STALL << 8]
    else:
        d = list(data) + [0] * (len(data) & 1)
        words = [32 + 8 * len(data), usb_crc_preset(USB_PID[pid]), 0x80 | USB_PID[pid] << 8] + \
            [d[i] | d[i + 1] << 8 for i in range(0, len(d), 2)]
    for i, w in enumerate(words):
        c.mem[b + i] = w
    c.mem[k + 1] = (usb_key5 if defs.get("CRC5") else usb_key)(addr, ep)


def packets(log, host):
    return [p[2] for p in chip_packets(log, host)]


def turn(log, host):
    return (chip_packets(log, host)[0][0] - host.eop_ends[-1]) / BIT


# ---------------- CRC5=1 ----------------
CFG5 = [dict(CRC5=1)]
CFGR = [dict(RSTDET=1), dict(CRC5=1, RSTDET=1)]
ALL = dict(CRC5=1, RSTDET=1, PWR=1)
CFGP = [dict(RSTDET=1, PWR=1), ALL]
CFGD = CFG5 + CFGR + CFGP                                        # every option set


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("defs", CFG5)
@pytest.mark.parametrize("tok,pid", [("SETUP", "DATA0"), ("OUT", "DATA1")])
def test_crc5_setup_out(defs, tok, pid, phase):
    c, host, _ = setup(defs, phase=phase)
    pkt = usb_data(pid, PAY)
    log, clash, occ = transaction(c, host, usb_token(tok, ADDR, 0), pkt, link_b=16)
    assert stream(c) == pkt + [USB_PID[tok], 0x101] and packets(log, host) == [[ACK]] and not clash
    assert 2.0 <= turn(log, host) <= 6.5 and occ <= 3 and c.eng[ERX].ovr == 0


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("defs", CFG5)
def test_crc5_in_handshakes_and_data(defs, phase):
    c, host, img = setup(defs, phase=phase)
    turns = []
    for ep in (0, 1):
        log, clash, _ = transaction(c, host, usb_token("IN", ADDR, ep), after=160)
        assert packets(log, host) == [[NAK]] and not clash
        turns.append(turn(log, host))
    for pid, data in [("DATA1", []), ("DATA0", [0xFF] * 8), ("DATA1", list(range(1, 8)))]:
        arm(c, img, defs, 1, pid, data)
        log, clash, _ = transaction(c, host, usb_token("IN", ADDR, 1), after=160)
        r = chip_packets(log, host)
        assert [p[2] for p in r] == [usb_data(pid, data)] and r[0][3] and not clash
        turns.append(turn(log, host))
        log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)   # EP0 not armed: NAK, buffer kept
        assert packets(log, host) == [[NAK]]
        log, _, _ = transaction(c, host, usb_token("IN", ADDR, 1), after=160)
        assert packets(log, host) == [usb_data(pid, data)]
        transaction(c, host, [ACK], after=20)
        assert c.mem[img.label("keys") + 1] == 0
    arm(c, img, defs, 0, None, stall=True)
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
    assert packets(log, host) == [[STALL]]
    assert stream(c) == [0x103] * 3 and 2.0 <= min(turns) and max(turns) <= 6.5, turns
    assert c.eng[ERX].ovr == 0


@pytest.mark.parametrize("addr", [0, 1, 7, 0x3F, 0x55, 0x7E, 0x7F])
def test_crc5_every_endpoint_and_address(addr):
    # SETUP to every endpoint of this address and its neighbours: only (addr, 0) is accepted
    defs = dict(CRC5=1)
    c, host, _ = setup(defs, addr=addr)
    others = [(addr ^ 1, 0), (addr ^ 0x40, 0)] + [(addr, e) for e in range(1, 16)]
    for a, e in others:
        log, clash, _ = transaction(c, host, usb_token("SETUP", a, e), usb_data("DATA0", PAY))
        assert packets(log, host) == [] and stream(c) == [] and not clash, (a, e)
    pkt = usb_data("DATA0", PAY)
    log, _, _ = transaction(c, host, usb_token("SETUP", addr, 0), pkt)
    assert stream(c) == pkt + [USB_PID["SETUP"], 0x101] and packets(log, host) == [[ACK]]
    n = len(stream(c))
    for a, e in [(addr ^ 2, 1), (addr, 2), (addr, 3), (addr, 8), (addr, 9)]:      # IN: silence
        log, _, _ = transaction(c, host, usb_token("IN", a, e), after=160)
        assert packets(log, host) == [], (a, e)
    assert len(stream(c)) == n


@pytest.mark.slow
def test_crc5_sweep_all_addresses():
    # every address: its own EP0 / EP1 IN is NAKed (the chip computes every CRC-5)
    defs = dict(CRC5=1)
    c, host, img = setup(defs)
    k = img.label("keys")
    for a in range(128):
        c.mem[k], c.mem[k + 2] = usb_key5(a, 0), usb_key5(a, 1)
        log, _, _ = transaction(c, host, usb_token("IN", a, a >> 3 & 1), after=100)
        assert packets(log, host) == [[NAK]], a


@pytest.mark.parametrize("defs", CFG5)
@pytest.mark.parametrize("kind", ["SETUP", "IN"])
def test_crc5_bit_errors_ignored(defs, kind):
    # every single-bit error of the 16 token bits (address, endpoint, CRC-5): silence, buffer untouched
    c, host, img = setup(defs)
    arm(c, img, defs, 0, "DATA1", [1, 2])
    for bit in range(16):
        t = usb_token(kind, ADDR, 0)
        t[1 + bit // 8] ^= 1 << bit % 8
        if kind == "SETUP":
            log, clash, _ = transaction(c, host, t, usb_data("DATA0", PAY))
        else:
            log, clash, _ = transaction(c, host, t, after=160)
        assert packets(log, host) == [] and stream(c) == [] and not clash, bit
        assert c.mem[img.label("keys") + 1] == usb_key5(ADDR, 0)
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
    assert packets(log, host) == [usb_data("DATA1", [1, 2])]


@pytest.mark.parametrize("defs", CFG5)
def test_crc5_malformed_tokens(defs):
    # truncated tokens, a bare PID, bad PIDs, SOF and a 3-byte token body: nothing answered, then all works
    c, host, img = setup(defs)
    t = usb_token("IN", ADDR, 0)
    bad = [t[:1], t[:2], [t[0] ^ 0x10] + t[1:], [0xA5] + t[1:], [0x3C], [NAK], [STALL]]
    for k, p in enumerate(bad):
        log, clash, _ = transaction(c, host, p, after=160)
        assert packets(log, host) == [] and not clash, k
    assert stream(c) == []
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
    assert packets(log, host) == [[NAK]]
    pkt = usb_data("DATA0", PAY)
    log, _, _ = transaction(c, host, usb_token("SETUP", ADDR, 0), pkt)
    assert stream(c) == pkt + [USB_PID["SETUP"], 0x101] and packets(log, host) == [[ACK]]


@pytest.mark.parametrize("defs", CFG5)
@pytest.mark.parametrize("pid", [0xC2, 0xC1])
def test_crc5_corrupted_data_pid(defs, pid):
    c, host, _ = setup(defs)
    pkt = usb_data("DATA0", [0x02])
    pkt[0] = pid
    log, _, _ = transaction(c, host, usb_token("OUT", ADDR, 0), pkt)
    assert packets(log, host) == []
    # PID bit 1 = 0 takes the token path: the event carries no bytes
    assert stream(c) == (pkt if pid & 2 else []) + [USB_PID["OUT"], 0x102]
    ok = usb_data("DATA0", [0x02])
    log, _, _ = transaction(c, host, usb_token("OUT", ADDR, 0), ok)
    assert packets(log, host) == [[ACK]]


@pytest.mark.parametrize("pay", STUFFY)
@pytest.mark.parametrize("drift", [0.0, -0.015, 0.015])
@pytest.mark.parametrize("addr", [0x3F, 0x7F])
def test_crc5_stuffing_and_drift(pay, drift, addr):
    c, host, _ = setup(dict(CRC5=1), addr=addr, bit=BIT * (1 + drift))
    pkt = usb_data("DATA0", pay)
    log, _, _ = transaction(c, host, usb_token("OUT", addr, 0), pkt, gap=2)
    assert stream(c) == pkt + [USB_PID["OUT"], 0x101] and packets(log, host) == [[ACK]]


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("rise,fall,xse0", [((5, 14), (4, 5), 10), ((4, 5), (5, 14), 0)])
@pytest.mark.parametrize("defs", CFG5)
def test_crc5_slow_edges(defs, rise, fall, xse0, phase, seed):
    c, host, img = setup(defs, phase=phase)
    v = UsbEdges(random.Random(seed * 4 + phase), rise, fall)
    for addr_pay in (PAY, [0xF9, 0x00, 0xFF, 0x7E]):
        n = len(stream(c))
        pkt = usb_data("DATA0", addr_pay)
        log, clash, _ = transaction(c, host, usb_token("SETUP", ADDR, 0), pkt, view=v)
        assert packets(log, host) == [[ACK]] and not clash and stream(c)[n:] == pkt + [0x2D, 0x101]
    arm(c, img, defs, 1, "DATA1", [0xFF] * 7)
    log, clash, _ = transaction(c, host, usb_token("IN", ADDR, 1), after=160, view=v)
    r = chip_packets(log, host)
    assert [p[2] for p in r] == [usb_data("DATA1", [0xFF] * 7)] and r[0][3] and not clash
    transaction(c, host, [ACK], after=20, view=v)
    host.keepalive(host.t + 20 * BIT)
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=60, view=v)
    assert packets(log, host) == [[NAK]] and c.mem[img.label("keys") + 1] == 0
    assert v.xmax >= xse0 - 1


@pytest.mark.parametrize("defs", CFGD)
def test_dev_protocol_rules(defs):
    # keep-alive, stray ACK, other EP keeps the buffer, resend until ACK, SETUP disarms, min gap, reset mid-packet
    c, host, img = setup(defs)
    k = img.label("keys")
    for _ in range(3):
        host.keepalive(host.t + 30 * BIT)
    log, _, _ = run(c, host, int(host.t + 40 * BIT) - c.cycle)
    assert stream(c) == [] and packets(log, host) == []
    log, _, _ = transaction(c, host, [ACK])
    assert stream(c) == [] and packets(log, host) == []
    arm(c, img, defs, 0, "DATA1", PAY)
    for _ in range(3):
        log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
        assert packets(log, host) == [usb_data("DATA1", PAY)]
    pkt = usb_data("DATA0", PAY)
    log, _, _ = transaction(c, host, usb_token("SETUP", ADDR, 0), pkt, gap=2)
    assert packets(log, host) == [[ACK]] and stream(c) == pkt + [0x2D, 0x101] and c.mem[k + 1] == 0
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
    assert packets(log, host) == [[NAK]]
    n = len(stream(c))
    transaction(c, host, usb_token("SETUP", ADDR, 0))
    host.t = max(host.t, c.cycle)
    host._seg(1500 / BIT, (0, 0))
    host._seg(1, (0, 1))
    log, _, _ = transaction(c, host, usb_token("SETUP", 0 if defs.get("RSTDET") else ADDR, 0), pkt)
    got = [v for v in stream(c)[n:] if v != 0x104]
    assert packets(log, host) == [[ACK]] and got == [0x2D, 0x102] + pkt + [0x2D, 0x101]


@pytest.mark.parametrize("defs", CFGD)
def test_dev_host_ack_after_2_bits(defs):
    c, host, img = setup(defs)
    arm(c, img, defs, 0, "DATA1", [0xF9])
    host.packet(usb_token("IN", ADDR, 0), t=c.cycle + 20 * BIT)
    full, seen = [None] * c.cycle, False
    while True:
        lg, _, _ = run(c, host, 8)
        full += lg[len(full):]
        d = bool(c.oelog[-1] & 0x30)
        if seen and not d:
            break
        seen |= d
    resp = chip_packets(full, host)
    assert [p[2] for p in resp] == [usb_data("DATA1", [0xF9])] and resp[0][3]
    host.packet([ACK], t=resp[0][1] + 2 * BIT)
    run(c, host, 40 * BIT)
    assert stream(c) == [0x103] and c.mem[img.label("keys") + 1] == 0


def mixed(c, host, img, defs):
    transaction(c, host, usb_token("SETUP", ADDR, 0), usb_data("DATA0", PAY))
    arm(c, img, defs, 0, "DATA1", [0xFF] * 7)
    transaction(c, host, usb_token("IN", ADDR, 0), after=160)
    transaction(c, host, [ACK], after=20)
    transaction(c, host, usb_token("IN", ADDR, 1), after=40)
    transaction(c, host, usb_token("IN", ADDR, 0), after=40)
    transaction(c, host, usb_token("OUT", ADDR, 0), usb_data("DATA1", [0xFF] * 8, bad_crc=True))
    host.keepalive(host.t + 30 * BIT)
    arm(c, img, defs, 0, None, stall=True)
    transaction(c, host, usb_token("IN", ADDR, 0), after=40)
    transaction(c, host, usb_token("IN", ADDR + 3, 1), after=40)
    bad = usb_token("IN", ADDR, 0)
    bad[2] ^= 0x40
    transaction(c, host, bad, after=40)
    transaction(c, host, [0xC1, 1, 2], after=40)


def bound_check(defs, seq):
    n, bad = 0, []
    for phase in PHASES:
        c, host, img = setup(defs, phase=phase)
        seq(c, host, img, defs)
        for e in (0, ERX):
            for s in arm_steps(c, img, e, slot_gap(0x44, e), slot_chain(0x44, e)):
                n += 1
                if s["bound"] is None or s["measured"] > s["bound"] or s["target"] != s["next"] or s["miss"]:
                    bad.append((phase, e, hex(s["g"]), s["measured"], s["bound"]))
    assert n > 1000 and not bad, (n, bad[:8])


@pytest.mark.parametrize("defs", CFGD)
def test_dev_bound_vs_iss(defs):
    bound_check(defs, mixed)


@pytest.mark.parametrize("defs", CFG5)
def test_crc5_words(defs):
    img = prog("usb_ls", **defs)
    assert max(a for a in img.words if a < 400) < 422
    with pytest.raises(AsmError):
        prog("usb_ls", MEMWORDS=128, **defs)


def test_crc5_enum_address():
    # bus reset (pins), GET_DESCRIPTOR, SET_ADDRESS (corrupted once), GET_DESCRIPTOR at 7; keys are address words
    c, host, rp = enumerate_iss(full=False, corrupt_req=5, defs=dict(CRC5=1), key=usb_key5)
    assert host.result["dev0"] == DEV_DESC and host.result["dev"] == DEV_DESC
    common(host, rp, 5)
    assert [e.ovr for e in c.eng] == [0] * 4


@pytest.mark.parametrize("se0", [26, 40, 60, 72])
@pytest.mark.parametrize("defs", CFGD)
def test_dev_turnaround_vs_se0_length(defs, se0):
    # the IN decision is fixed to the SE0 start (late > 0): every accepted EOP length answers inside 6.5 bits
    worst = 0
    for phase in PHASES:
        c, host, img = setup(defs, phase=phase)
        host.eop = lambda t=None, drive_j=True, h=host: (h._seg(se0 / BIT, (0, 0)), h.eop_ends.append(h.t),
                                                           h._seg(1, (0, 1)))
        for ep, armed in [(0, False), (1, False), (0, True)]:
            if armed:
                arm(c, img, defs, 0, "DATA1", PAY)
            log, clash, _ = transaction(c, host, usb_token("IN", ADDR, ep), after=160)
            assert packets(log, host) == [usb_data("DATA1", PAY) if armed else [NAK]] and not clash
            worst = max(worst, turn(log, host))
    assert 2.0 <= worst <= 5.0, worst


def cut(c, host, pkt, extra=()):
    # the packet's bits without its EOP, then the host lets go (extra: further line states, one bit each)
    host.packet(pkt, t=max(host.t, c.cycle) + 20 * BIT, eop=False)
    for s in extra:
        host._seg(1, s)


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("defs", CFG5)
def test_crc5_lost_eop_then_foreign_token(defs, phase):
    # our IN loses its EOP; the next EOP belongs to another device's token: the chip must stay silent
    c, host, img = setup(defs, phase=phase)
    arm(c, img, defs, 0, "DATA1", PAY)
    cut(c, host, usb_token("IN", ADDR, 0))
    host.idle(30)
    log, clash, _ = transaction(c, host, usb_token("IN", ADDR + 9, 0), after=160)
    assert packets(log, host) == [] and not clash and stream(c) == []
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
    assert packets(log, host) == [usb_data("DATA1", PAY)]


@pytest.mark.parametrize("extra", [1, 2])
@pytest.mark.parametrize("kind", ["IN", "SETUP"])
def test_crc5_overlong_token_ignored(kind, extra):
    defs = dict(CRC5=1)
    c, host, img = setup(defs)
    arm(c, img, defs, 0, "DATA1", PAY)
    for tail in (0x00, 0xFF, 0x5A):
        t = usb_token(kind, ADDR, 0) + [tail] * extra
        if kind == "IN":
            log, clash, _ = transaction(c, host, t, after=160)
        else:
            log, clash, _ = transaction(c, host, t, usb_data("DATA0", PAY))
        assert packets(log, host) == [] and stream(c) == [] and not clash, tail
        assert c.mem[img.label("keys") + 1] == usb_key5(ADDR, 0)


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("addr,ep", [(ADDR, 0), (ADDR, 1), (124, 1), (1, 1)])
def test_crc5_dribble_bit(addr, ep, phase):
    # one extra bit before the EOP (hub dribble) is accepted; two are not
    defs = dict(CRC5=1)
    for n, ok in [(1, True), (3, False)]:
        c, host, img = setup(defs, addr=addr, phase=phase)
        cut(c, host, usb_token("IN", addr, ep))
        last = host.segs[-1][2]
        for _ in range(n):
            host._seg(1, last)
        host.eop()
        host.idle(160)
        log, clash, _ = run(c, host, int(host.t) - c.cycle)
        assert packets(log, host) == ([[NAK]] if ok else []) and not clash, n


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("defs", CFG5)
def test_crc5_token_while_data_expected(defs, phase):
    # an OUT token whose data packet never comes, then an IN: the lost expectation is reported (evt 2 closes the
    # token PID), the buffer the OUT disarmed is the RP2350's to re-arm, and the IN is answered
    c, host, img = setup(defs, phase=phase)
    arm(c, img, defs, 1, "DATA0", [9])
    transaction(c, host, usb_token("OUT", ADDR, 0), after=30)
    assert c.mem[img.label("keys") + 1] == 0
    log, clash, _ = transaction(c, host, usb_token("IN", ADDR, 1), after=160)
    assert packets(log, host) == [[NAK]] and stream(c) == [USB_PID["OUT"], 0x102] and not clash
    assert c.eng[ERX].ovr == 0


# ---------------- RSTDET=1 ----------------
EV_RESET, EV_SUSP, EV_RESUME, EV_WAKE = 0x104, 0x105, 0x106, 0x107


def keys0(defs):
    return [0x100, 0, 0x180] if defs.get("CRC5") else [usb_key(0, 0), 0, usb_key(0, 1)]


def hold(c, host, state, clk, before=30, after=40):
    # host drives `state` for clk, then J one bit
    host.t = max(host.t, c.cycle) + before * BIT
    host._seg(clk / BIT, state)
    host._seg(1, (0, 1))
    host.idle(after)
    return run(c, host, int(host.t) - c.cycle)


def regs(c, img):
    k = img.label("keys")
    return c.mem[k:k + 3]


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("defs", CFGR)
def test_rst_reset_sets_address_0(defs, phase):
    c, host, img = setup(defs, phase=phase)
    assert keys0(defs)[0] == img.words[img.label("keys")]                # the boot image holds the same keys
    arm(c, img, defs, 0, "DATA1", PAY)
    log, clash, _ = hold(c, host, (0, 0), 1500)
    assert stream(c) == [EV_RESET] and regs(c, img) == keys0(defs) and packets(log, host) == [] and not clash
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
    assert packets(log, host) == []                                     # the old address is gone
    log, _, _ = transaction(c, host, usb_token("IN", 0, 0), gap=3, after=160)
    assert packets(log, host) == [[NAK]]                                # disarmed
    pkt = usb_data("DATA0", PAY)
    log, _, _ = transaction(c, host, usb_token("SETUP", 0, 0), pkt)
    assert packets(log, host) == [[ACK]] and stream(c) == [EV_RESET] + pkt + [0x2D, 0x101]
    assert c.eng[ERX].ovr == 0


@pytest.mark.parametrize("defs", CFGR)
def test_rst_short_se0_is_not_a_reset(defs):
    # keep-alives and SE0 up to 2.5 us (120 clk): no event, address kept
    c, host, img = setup(defs)
    before = regs(c, img)
    for k in range(6):
        host.keepalive(host.t + 30 * BIT)
    run(c, host, int(host.t + 40 * BIT) - c.cycle)
    for n in (64, 80, 100, 120):
        for _ in range(3):
            hold(c, host, (0, 0), n, before=11)
    assert stream(c) == [] and regs(c, img) == before
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
    assert packets(log, host) == [[NAK]]


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("defs", CFGR)
def test_rst_threshold(defs, phase):
    # shortest SE0 detected: above 2.5 us (120 clk), at most 5 us (240 clk) with RSTT = 5
    def detected(n):
        c, host, img = setup(defs, phase=phase)
        for k in range(2):
            host.keepalive(host.t + (30 + phase) * BIT)
        hold(c, host, (0, 0), n)
        return EV_RESET in stream(c)
    below, lo = 120, 300
    assert not detected(below) and detected(lo)
    while lo - below > 2:
        m = (below + lo) // 2
        below, lo = (below, m) if detected(m) else (m, lo)
    assert 130 <= lo <= 240, lo
    assert all(detected(n) for n in (lo + 4, lo + 40, 400, 3000))


@pytest.mark.parametrize("defs", CFGR)
@pytest.mark.parametrize("where", ["token", "data", "idle"])
def test_rst_mid_transaction(defs, where):
    c, host, img = setup(defs)
    host.t = c.cycle + 30 * BIT
    pkt = usb_data("DATA0", PAY)
    if where == "token":
        host.packet(usb_token("SETUP", ADDR, 0)[:2], eop=False)
    elif where == "data":
        host.packet(usb_token("SETUP", ADDR, 0))
        host.idle(4)
        host.packet(pkt[:5], eop=False)
    host._seg(1500 / BIT, (0, 0))
    host._seg(1, (0, 1))
    host.idle(20)
    log, clash, _ = run(c, host, int(host.t) - c.cycle)
    got = stream(c)
    assert got.count(EV_RESET) == 1 and got[-1] == EV_RESET and regs(c, img) == keys0(defs) and not clash
    assert packets(log, host) == []
    n = len(got)
    log, _, _ = transaction(c, host, usb_token("SETUP", 0, 0), pkt)
    assert packets(log, host) == [[ACK]] and stream(c)[n:] == pkt + [0x2D, 0x101]


@pytest.mark.slow
@pytest.mark.parametrize("defs", CFGR)
def test_rst_10ms_threshold(defs):
    # RSTT = 15000 ticks: only the host's full 10 ms reset counts
    d = dict(defs, RSTT=15000)
    c, host, img = setup(d)
    hold(c, host, (0, 0), 470_000)                     # 9.8 ms
    assert stream(c) == []
    hold(c, host, (0, 0), 490_000)                     # 10.2 ms
    assert stream(c) == [EV_RESET] and regs(c, img) == keys0(d)


@pytest.mark.slow
def test_rst_bound_vs_iss():
    def seq(c, host, img, defs):
        mixed(c, host, img, defs)
        hold(c, host, (0, 0), 600)
        hold(c, host, (0, 0), 100)
        transaction(c, host, usb_token("SETUP", 0, 0), usb_data("DATA0", PAY))
    for d in CFGR:
        bound_check(d, seq)


@pytest.mark.parametrize("defs", CFGR)
def test_rst_enum_without_pins(defs):
    # the RP2350 never reads the lines: the chip's event is its bus reset; address enumeration as before
    k5 = {"key": usb_key5} if defs.get("CRC5") else {}
    c, host, rp = enumerate_iss(full=False, corrupt_req=5, defs=defs, pins=False, **k5)
    assert host.result["dev0"] == DEV_DESC and host.result["dev"] == DEV_DESC
    common(host, rp, 5)
    assert [e for _, e in rp.power] == [4] and [e.ovr for e in c.eng] == [0] * 4


@pytest.mark.parametrize("defs", CFGD)
@pytest.mark.parametrize("phase", PHASES)
def test_dev_back_to_back_after_eop(defs, phase):
    # the next SYNC follows the EOP's J at once (1 bit), after an ACK, a token and a keep-alive
    c, host, img = setup(defs, phase=phase)
    arm(c, img, defs, 0, "DATA1", [5])
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
    assert packets(log, host) == [usb_data("DATA1", [5])]
    for first in ([ACK], None):
        host.t = max(host.t, c.cycle) + 10 * BIT
        if first:
            host.packet(first)
        else:
            host.keepalive()
        host.packet(usb_token("IN", ADDR, 1))
        host.idle(160)
        log, clash, _ = run(c, host, int(host.t) - c.cycle)
        assert packets(log, host) == [[NAK]] and not clash, first
    assert stream(c) == [0x103] and c.eng[ERX].ovr == 0


@pytest.mark.parametrize("seed", range(2))
@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("rise,fall", [((5, 14), (4, 5)), ((4, 5), (5, 14))])
@pytest.mark.parametrize("defs", CFGR)
def test_rst_slow_edges(defs, rise, fall, phase, seed):
    test_crc5_slow_edges(defs, rise, fall, 10 if rise[1] > fall[1] else 0, phase, seed)


# ---------------- PWR=1 ----------------
SC = dict(SUSPT=400, WAKEG=200, WAKET=100)                        # scaled: 12 800 / 6 400 / 3 200 clk
SUS, GAP, WK = (SC[k] * BIT for k in ("SUSPT", "WAKEG", "WAKET"))
K, J, SE0 = (1, 0), (0, 1), (0, 0)


def quiet(c, host, clk):
    # host drives nothing for clk: -> (log, clash), event times appended to c.ev as (cycle, value)
    host.t = max(host.t, c.cycle) + clk
    log, clash, _ = run(c, host, int(host.t) - c.cycle)
    return log, clash


def events(c):
    return [v for v in stream(c) if v >= 0x104]


def wait_event(c, host, ev, limit):
    t0, n = c.cycle, stream(c).count(ev)
    while stream(c).count(ev) == n:
        assert c.cycle - t0 < limit, "no event %x" % ev
        quiet(c, host, 32)
    return c.cycle


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("defs", CFGP)
def test_pwr_suspend_after_idle(defs, phase):
    d = dict(defs, **SC)
    c, host, img = setup(d, phase=phase)
    arm(c, img, d, 1, "DATA0", [9])
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=40)
    assert packets(log, host) == [[NAK]]
    t0 = chip_packets(log, host)[0][1]                       # end of the last packet
    t = wait_event(c, host, EV_SUSP, SUS + 2000)
    assert SUS <= t - t0 <= SUS + 200, t - t0
    quiet(c, host, 4 * SUS)                                  # once only; the buffer is untouched
    assert events(c) == [EV_SUSP] and c.mem[img.label("keys") + 1] != 0 and c.eng[ERX].ovr == 0


@pytest.mark.parametrize("defs", CFGP)
def test_pwr_keepalives_prevent_suspend(defs):
    d = dict(defs, **SC)
    c, host, img = setup(d)
    for k in range(8):
        host.keepalive(max(host.t, c.cycle) + SUS - 600)
        run(c, host, int(host.t) + 4 - c.cycle)
    for k in range(4):                                       # packets count as activity too
        quiet(c, host, SUS - 1500)
        transaction(c, host, usb_token("IN", ADDR + 1, 0), after=8)
    assert stream(c) == []
    wait_event(c, host, EV_SUSP, SUS + 400)


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("defs", CFGP)
def test_pwr_host_resume(defs, phase):
    d = dict(defs, **SC)
    c, host, img = setup(d, phase=phase)
    arm(c, img, d, 0, "DATA1", PAY)
    wait_event(c, host, EV_SUSP, SUS + 400)
    quiet(c, host, 3 * SUS)
    t0 = c.cycle
    host.t = t0 + 100
    host._seg(300, K)                                        # resume K (scaled), then the LS EOP
    host.eop()
    host.idle(8)
    log, clash, _ = run(c, host, int(host.t) - c.cycle)
    assert events(c) == [EV_SUSP, EV_RESUME] and packets(log, host) == [] and not clash
    assert stream(c) == [EV_SUSP, EV_RESUME]
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
    assert packets(log, host) == [usb_data("DATA1", PAY)]
    transaction(c, host, [ACK], after=20)
    wait_event(c, host, EV_SUSP, SUS + 400)                  # and again
    assert c.eng[ERX].ovr == 0


@pytest.mark.parametrize("defs", CFGP)
def test_pwr_reset_while_suspended(defs):
    d = dict(defs, **SC)
    c, host, img = setup(d)
    wait_event(c, host, EV_SUSP, SUS + 2000)
    quiet(c, host, 2 * SUS)
    hold(c, host, SE0, 1500)
    assert events(c) == [EV_SUSP, EV_RESET] and regs(c, img) == keys0(d)
    log, _, _ = transaction(c, host, usb_token("IN", 0, 0), after=160)
    assert packets(log, host) == [[NAK]]
    wait_event(c, host, EV_SUSP, SUS + 400)


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("defs", CFGP)
def test_pwr_remote_wakeup(defs, phase):
    d = dict(defs, **SC)
    c, host, img = setup(d, phase=phase)
    arm(c, img, d, 1, "DATA0", [9])
    wait_event(c, host, EV_SUSP, SUS + 2000)
    quiet(c, host, GAP + 400)                                # the window is open
    c.host_in[ERX].append(1)
    t0 = c.cycle
    host.t = t0 + WK + 2000
    log, clash, _ = run(c, host, WK + 2000)
    drv = [i for i in range(t0, c.cycle) if c.oelog[i] & 0x30]
    assert drv and not clash and drv[-1] - drv[0] + 1 == len(drv), "one drive burst"
    assert drv[0] - t0 <= 150 and WK - 40 <= len(drv) <= WK + 80, (drv[0] - t0, len(drv))
    assert set(log[i] for i in drv[2:-4]) == {K}
    assert events(c) == [EV_SUSP, EV_WAKE]
    assert c.mem[img.label("inbuf")] == 0 and c.mem[img.label("keys") + 1] == 0 and not c.uio_oe & 0x30
    host.t = c.cycle + 50                                    # the host takes over: K, EOP
    host._seg(300, K)
    host.eop()
    host.idle(20)
    run(c, host, int(host.t) - c.cycle)
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 1), after=160)
    assert packets(log, host) == [[NAK]]
    arm(c, img, d, 1, "DATA0", [9])
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 1), after=160)
    assert packets(log, host) == [usb_data("DATA0", [9])]
    assert events(c) == [EV_SUSP, EV_WAKE] and [e.ovr for e in c.eng[:2]] == [0, 0]


@pytest.mark.parametrize("defs", CFGP)
def test_pwr_wakeup_refused(defs):
    # a byte while active or inside the 5 ms window is dropped; a host resume wins over the open window
    d = dict(defs, **SC)
    c, host, img = setup(d)
    c.host_in[ERX].append(1)                                 # while active
    wait_event(c, host, EV_SUSP, SUS + 2000)
    c.host_in[ERX].append(2)                                 # too early
    quiet(c, host, GAP + 3000)
    assert events(c) == [EV_SUSP] and not any(o & 0x30 for o in c.oelog) and not c.host_in[ERX]
    host.t = c.cycle + 50
    host._seg(300, K)
    host.eop()
    host.idle(20)
    run(c, host, int(host.t) - c.cycle)
    assert events(c) == [EV_SUSP, EV_RESUME] and not any(o & 0x30 for o in c.oelog)
    wait_event(c, host, EV_SUSP, SUS + 400)
    host.t = c.cycle + 100                                   # resume before the window opens
    host._seg(300, K)
    host.eop()
    host.idle(20)
    run(c, host, int(host.t) - c.cycle)
    assert events(c) == [EV_SUSP, EV_RESUME] * 2


@pytest.mark.parametrize("defs", CFGP)
def test_pwr_lost_ack_then_keepalive(defs):
    # the idle counter lives in S, which the ACK test reads: a keep-alive after a lost ACK must not disarm
    d = dict(defs, **SC)
    for wait in (40, SUS // 4, SUS - 7000):
        c, host, img = setup(d)
        arm(c, img, d, 0, "DATA1", PAY)
        log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
        assert packets(log, host) == [usb_data("DATA1", PAY)]
        quiet(c, host, wait)
        host.keepalive(c.cycle + 20)
        run(c, host, int(host.t) + 200 - c.cycle)
        assert stream(c) == [] and c.mem[img.label("keys") + 1] != 0
        log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=160)
        assert packets(log, host) == [usb_data("DATA1", PAY)]
        transaction(c, host, [ACK], after=20)
        assert stream(c) == [0x103]


@pytest.mark.slow
@pytest.mark.parametrize("defs", CFGP)
def test_pwr_as_written_3ms_10ms(defs):
    # default counts at 48 MHz: suspend after 3 ms, wake-up K 10 ms after >= 5 ms idle
    c, host, img = setup(defs)
    log, _, _ = transaction(c, host, usb_token("IN", ADDR, 0), after=40)
    t0 = chip_packets(log, host)[0][1]
    quiet(c, host, 142_000)
    assert events(c) == []
    t = wait_event(c, host, EV_SUSP, 4000)
    assert 144_000 <= t - t0 <= 144_300, t - t0
    quiet(c, host, 96_500)
    c.host_in[ERX].append(1)
    t1 = c.cycle
    quiet(c, host, 481_000)
    drv = [i for i in range(t1, c.cycle) if c.oelog[i] & 0x30]
    assert events(c) == [EV_SUSP, EV_WAKE] and 479_900 <= len(drv) <= 480_100, len(drv)


@pytest.mark.slow
def test_pwr_bound_vs_iss():
    def seq(c, host, img, defs):
        mixed(c, host, img, defs)
        hold(c, host, SE0, 600)
        wait_event(c, host, EV_SUSP, SUS + 2000)
        host.t = c.cycle + 100
        host._seg(300, K)
        host.eop()
        host.idle(20)
        run(c, host, int(host.t) - c.cycle)
        wait_event(c, host, EV_SUSP, SUS + 2000)
        quiet(c, host, GAP + 400)
        c.host_in[ERX].append(1)
        quiet(c, host, WK + 600)
        transaction(c, host, usb_token("IN", 0, 0), after=60)
    for d in CFGP:
        bound_check(dict(d, **SC), seq)


def dev_stress(img, ph, r):
    # test_sweep: all device options under random packets (bit 3..40 clk, gaps from 0), SE0 runs, host bytes,
    # armed and disarmed buffers, a blocked host FIFO
    d = dict(CRC5=1)
    c = boot(img, ph)
    host = UsbHostLine(BIT)
    k0 = img.label("keys")
    c.mem[k0], c.mem[k0 + 2] = usb_key5(ADDR, 0), usb_key5(ADDR, 1)
    # in contract: stuff bits inside and right after both token bytes (124/1, 1/9), then a good SETUP and its ACK
    for a, e in [(124, 1), (1, 9), (0, 15), (0x7F, 15), (0x3F, 14), (0x7E, 7), (ADDR, 0)]:
        for pid in ("SETUP", "IN"):
            host.packet(usb_token(pid, a, e), t=max(host.t, c.cycle) + 8 * BIT)
            if pid == "SETUP":
                host.packet(usb_data("DATA0", [0xFF] * 8), t=host.t + 4 * BIT)
            host.idle(40)
            run(c, host, int(host.t) - c.cycle)
    for tail in ([0x00], [0xFF, 0x5A]):                      # overlong tokens (also after a DATA expectation)
        for pid in ("OUT", "IN"):
            host.packet(usb_token(pid, ADDR, 0), t=max(host.t, c.cycle) + 8 * BIT)
            host.packet(usb_token("IN", ADDR, 1) + tail, t=host.t + 8 * BIT)
            host.idle(40)
            run(c, host, int(host.t) - c.cycle)
    for k in range(7):
        host.bit = r.choice((32, 32, 32, 3, 11, 40))
        host.t = max(host.t, c.cycle) + r.choice((0, 1, 40))
        arm(c, img, d, r.randrange(2), r.choice(("DATA0", "DATA1")), [r.getrandbits(8)] * r.randrange(9),
            addr=r.choice((ADDR, 0)))
        for _ in range(3):
            a, e = r.choice((ADDR, 0)), r.randrange(3)
            tok = usb_token(r.choice(("IN", "OUT", "SETUP")), a, e)
            if r.random() < 0.2:
                tok = tok[:r.randint(1, 3)]
            host.packet(tok, t=host.t + r.choice((0, 2, 8)) * host.bit)
            host.packet(r.choice((usb_data("DATA0", [r.getrandbits(8)] * r.randrange(9)), [ACK], [0xC1, 5])),
                        t=host.t + r.choice((0, 2, 8)) * host.bit)
        host._seg(r.choice((20, 100, 400, 2500)) / host.bit, (0, 0))
        host._seg(1, (0, 1))
        host.idle(r.choice((5, 1600 / host.bit)))
        if r.random() < 0.7:
            c.host_in[ERX] += [1]
        c.tx_block[ERX] = k == 4
        run(c, host, max(int(host.t) - c.cycle, 1) + r.choice((0, 3000)))
    c.tx_block[ERX] = False
    for wake in (True, False):                               # suspend, then the wake-up request or a host resume
        host.t = max(host.t, c.cycle)
        run(c, host, c.cycle - int(host.t) + 12000)
        if wake:
            c.host_in[ERX] += [1]
            run(c, host, 4000)
        else:
            host.t = max(host.t, c.cycle) + 50
            host._seg(10, (1, 0))
            host.eop()
            run(c, host, int(host.t) - c.cycle + 600)
    return c


@pytest.mark.parametrize("seed", range(2))
@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("rise,fall", [((5, 14), (4, 5)), ((4, 5), (5, 14))])
@pytest.mark.parametrize("defs", CFGP)
def test_pwr_slow_edges(defs, rise, fall, phase, seed):
    test_crc5_slow_edges(defs, rise, fall, 10 if rise[1] > fall[1] else 0, phase, seed)


@pytest.mark.parametrize("defs", CFGP)
def test_pwr_enum_all_options(defs):
    k5 = {"key": usb_key5} if defs.get("CRC5") else {}
    c, host, rp = enumerate_iss(full=False, corrupt_req=5, defs=defs, pins=False, **k5)
    assert host.result["dev0"] == DEV_DESC and host.result["dev"] == DEV_DESC
    common(host, rp, 5)
    assert [e for _, e in rp.power] == [4] and [e.ovr for e in c.eng] == [0] * 4


@pytest.mark.slow
@pytest.mark.parametrize("defs", [dict(CRC5=1), ALL])
def test_usb_enum_keyboard_options(defs):
    c, host, rp = enumerate_iss(defs=defs, key=usb_key5, pins=not defs.get("RSTDET"))
    r = host.result
    assert r["dev0"] == DEV_DESC and r["dev"] == DEV_DESC and r["cfg9"] == CFG_DESC[:9] and r["cfg"] == CFG_DESC
    assert r["report"] == REPORT_DESC and r["report2"] == REPORT_DESC and r["reports"] == REPORTS and rp.configured
    common(host, rp, 9)
    assert [e.ovr for e in c.eng] == [0] * 4
