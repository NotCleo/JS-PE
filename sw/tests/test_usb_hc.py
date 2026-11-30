# usb_hc.s (D265) on the ISS: the LS host against an independent device model, and against usb_ls.s on a second chip.
import random
import pytest
from harness import prog, boot, arm_steps
from jspe_asm import slot_gap, slot_chain
from jspe_iss import Chip, HostLink
from models import (USB_J, USB_K, USB_SE0, USB_PID, UsbEdges, UsbDevModel, usb_token, usb_data, usb_hc_words,
                    usb_key, usb_key5, usb_crc16_reg)
from usb_host import Rp2350, bus_state, req, DEV_DESC, REPORTS, EV_RESET

BIT = 32
BUF = 465                                                       # USB_BUF (cleo_mem.inc)
ACK, NAK, STALL = USB_PID["ACK"], USB_PID["NAK"], USB_PID["STALL"]
OK, BAD, HS, TMO, RSTD, RSMD = 0x101, 0x102, 0x103, 0x104, 0x105, 0x106
IN_, TWO, RESET, SUSP, RESUME = 1, 2, 3, 4, 5
ETX, ERX = 0, 1
PAY = [0x80, 0x06, 0x00, 0x01, 0x00, 0x00, 0x12, 0x00]
STUFFY = [[], [0x02], [0xFF] * 8, [0x00] * 8, [0x7F, 0xFE, 0x3F, 0xFC, 0xFF, 0x01, 0xFF], [0xF9, 0x1B, 0x7E]]
SC = dict(KAT=200, RSTLEN=47, RSMLEN=80)                        # scaled: 6 400 / 1 504 / 2 560 clk
CFG = [dict(), dict(KAT=200, RSTLEN=47, RSMLEN=80, TMO=24)]


class Bench:
    def __init__(self, defs=None, phase=0, bit=BIT, gap=3.0):
        self.img = prog("usb_hc", **(defs or {}))
        self.c = boot(self.img, phase)
        self.dev = UsbDevModel(bit, gap)
        self.view, self.n = None, 0
        self.oe = [False] * self.c.cycle

    def step(self):
        c, d = self.c, self.dev
        t = c.cycle
        chip = bool(c.uio_oe & 0x30)
        st, _ = bus_state(c.uio_out, c.uio_oe, d.state(t))
        d.tick(t, st, chip)
        self.oe.append(chip)
        v = self.view(t, st) if self.view else st
        c.step(0x08, v[0] << 4 | v[1] << 5)

    def run(self, n):
        for _ in range(n):
            self.step()

    def out(self, e):
        return [v for _, v in self.c.host_out[e]]

    def cmd(self, code, words=None):
        if words:
            self.c.mem[BUF:BUF + 10] = words
        self.c.host_in[ETX].append(code)

    def txn(self, tok, data=None, reply=None, limit=20000):
        # one command; returns the E1 stream of it (reply bytes + event)
        self.dev.script = [reply] if reply else []
        n, t0 = len(self.out(ERX)), self.c.cycle
        self.cmd(TWO if data else IN_, usb_hc_words(tok, data))
        while not any(v & 0x100 for v in self.out(ERX)[n:]):
            self.step()
            assert self.c.cycle - t0 < limit, "no result"
        self.run(900)                                       # the host ACK, if any
        assert not self.dev.clash and [e.ovr for e in self.c.eng[:2]] == [0, 0]
        return self.out(ERX)[n:]

    def sent(self, k=1):
        return [p[2] for p in self.dev.packets[-k:]]


@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("defs", CFG)
def test_hc_setup_out_handshakes(defs, phase):
    b = Bench(defs, phase)
    b.run(300)
    cases = [("SETUP", "DATA0", PAY, "ACK"), ("OUT", "DATA1", [], "ACK"), ("OUT", "DATA0", [0xFF] * 8, "NAK"),
             ("OUT", "DATA1", [0x1B] * 7, "STALL"), ("SETUP", "DATA0", [0] * 8, "ACK")]
    for k, (kind, pid, pay, hs) in enumerate(cases):
        tok = usb_token(kind, 0x7F >> k, k)
        r = b.txn(tok, (pid, pay), ("hs", hs))
        assert r == [USB_PID[hs], HS] and b.sent(2) == [tok, usb_data(pid, pay)], (k, r)
        (_, te, _), (ts, _, _) = b.dev.packets[-2:]
        assert 2.0 <= (ts - te) / BIT <= 7.5, (ts - te) / BIT       # token -> data
    assert b.dev.acks == []


@pytest.mark.parametrize("pay", STUFFY)
@pytest.mark.parametrize("drift", [0.0, -0.015, 0.015])
def test_hc_in_data_acked(pay, drift):
    b = Bench(phase=1, bit=BIT * (1 + drift))
    for k, pid in enumerate(("DATA0", "DATA1")):
        tok = usb_token("IN", 7, k)
        r = b.txn(tok, reply=("data", pid, pay))
        assert r == usb_data(pid, pay) + [OK], r
        assert b.sent(2) == [tok, [ACK]] and len(b.dev.acks) == k + 1
        assert 2.0 <= b.dev.acks[-1] <= 6.5, b.dev.acks


@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("gap", [2.0, 2.5, 4.0, 7.5, 12.0, 16.0])
def test_hc_reply_delay(phase, gap):
    # a reply from 2 to 16 bit times after the host's EOP is taken, data and handshake
    b = Bench(phase=phase, gap=gap)
    tok = usb_token("IN", 3, 1)
    assert b.txn(tok, reply=("data", "DATA1", [1, 2, 3])) == usb_data("DATA1", [1, 2, 3]) + [OK]
    assert b.txn(tok, reply=("hs", "NAK")) == [NAK, HS]
    assert b.txn(usb_token("OUT", 3, 0), ("DATA0", [9]), ("hs", "ACK")) == [ACK, HS]
    assert len(b.dev.acks) == 1


@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("defs", CFG)
def test_hc_timeout(defs, phase):
    b = Bench(defs, phase)
    tok = usb_token("IN", 3, 1)
    assert b.txn(tok) == [TMO]
    te = b.dev.packets[-1][1]
    t = next(cy for cy, v in b.c.host_out[ERX] if v == TMO)
    tmo = defs.get("TMO", 18)
    assert tmo - 1 <= (t - te) / BIT <= tmo + 4, (t - te) / BIT
    assert b.txn(usb_token("SETUP", 0, 0), ("DATA0", PAY)) == [TMO] and b.dev.acks == []
    b.dev.gap = tmo + 6                                     # too late: reported as a timeout, never ACKed
    assert b.txn(tok, reply=("data", "DATA0", [1])) == [TMO]
    b.run(2000)
    b.dev.gap = 3.0
    assert b.txn(tok, reply=("data", "DATA0", [1])) == usb_data("DATA0", [1]) + [OK]


@pytest.mark.parametrize("phase", range(4))
def test_hc_bad_replies_not_acked(phase):
    b = Bench(phase=phase)
    tok = usb_token("IN", 3, 1)
    bad = [("data", "DATA0", [1, 2], True), ("data", "DATA1", [], True), ("raw", [USB_PID["DATA0"]]),
           ("raw", [ACK, 0]), ("raw", [NAK, 0x55, 0xAA]), ("raw", [0xC2] + usb_data("DATA0", [1])[1:])]
    for r in bad:
        got = b.txn(tok, reply=r)
        want = usb_data(r[1], r[2], True) if r[0] == "data" else r[1]
        assert got == want + [BAD], (r, got)
        assert b.dev.acks == []
    flips = usb_data("DATA0", [0x12, 0x34])
    for k in range(8, 8 * len(flips), 5):                   # single-bit errors in payload and CRC
        p = list(flips)
        p[k // 8] ^= 1 << k % 8
        assert b.txn(tok, reply=("raw", p)) == p + [BAD], k
    assert b.dev.acks == []
    assert b.txn(tok, reply=("data", "DATA0", [0x12, 0x34])) == flips + [OK]


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("rise,fall", [((5, 14), (4, 5)), ((4, 5), (5, 14))])
def test_hc_slow_edges(rise, fall, phase, seed):
    b = Bench(phase=phase)
    b.view = UsbEdges(random.Random(seed * 4 + phase), rise, fall)
    tok = usb_token("IN", 0x55, 2)
    for pay in ([0xFF] * 7, [0xF9, 0x00, 0xFF, 0x7E]):
        assert b.txn(tok, reply=("data", "DATA1", pay)) == usb_data("DATA1", pay) + [OK]
    assert b.txn(usb_token("OUT", 1, 0), ("DATA0", PAY), ("hs", "ACK")) == [ACK, HS]
    assert len(b.dev.acks) == 2


def eop_bursts(b):
    return [x for x in b.dev.bursts if x[2] <= BIT and x[3] <= 3 * BIT]


@pytest.mark.parametrize("defs,kat", [(dict(), 1500), (dict(KAT=200), 200)])
def test_hc_keepalive_when_idle(defs, kat):
    b = Bench(defs)
    b.run(kat * BIT * 3 + 400)
    ka = eop_bursts(b)
    assert len(ka) == 3 and b.dev.packets == []
    assert all(2 * BIT - 2 <= x[3] <= 2 * BIT + 2 for x in ka)
    gaps = [y[0] - x[0] for x, y in zip(ka, ka[1:])]
    assert all(kat * BIT <= g <= kat * BIT + 200 for g in gaps), gaps
    assert b.out(0) == [] and b.out(1) == []


def test_hc_keepalive_restarts_after_traffic():
    b = Bench(SC)
    tok = usb_token("IN", 3, 1)
    for k in range(6):                                      # transactions closer than 1 ms: no keep-alive
        b.txn(tok, reply=("hs", "NAK"))
        b.run(3000)
    assert eop_bursts(b) == []
    t0 = b.c.cycle
    b.run(8000)
    assert len(eop_bursts(b)) == 1 and eop_bursts(b)[0][0] - t0 <= SC["KAT"] * BIT


@pytest.mark.parametrize("offset", range(0, 200, 7))
def test_hc_command_during_keepalive(offset):
    # a command arriving anywhere around a keep-alive runs after it, the packet intact
    b = Bench(SC)
    b.run(SC["KAT"] * BIT - 60 + offset)
    assert b.txn(usb_token("IN", 3, 1), reply=("data", "DATA0", [7])) == usb_data("DATA0", [7]) + [OK]


@pytest.mark.parametrize("defs", [pytest.param(dict(), marks=pytest.mark.slow), SC])
def test_hc_bus_reset(defs):
    b = Bench(defs)
    n = defs.get("RSTLEN", 15000)
    b.cmd(RESET)
    b.run(n * BIT + 600)
    assert b.out(0) == [RSTD]
    r = [x for x in b.dev.bursts if x[3] > 4 * BIT]
    assert len(r) == 1 and n * BIT <= r[0][3] <= n * BIT + 5 * BIT, (r, n * BIT)
    if not defs:
        assert r[0][3] >= 480_000                           # >= 10 ms at 48 MHz
    assert b.txn(usb_token("IN", 0, 0), reply=("hs", "NAK")) == [NAK, HS]


def test_hc_suspend_resume():
    b = Bench(SC)
    b.cmd(SUSP)
    b.run(60_000)
    assert b.dev.bursts == []                               # no keep-alives while suspended
    b.cmd(RESUME)
    b.run(SC["RSMLEN"] * BIT + 600)
    assert b.out(0) == [RSMD] and len(b.dev.bursts) == 1
    t0, t1, k, se0 = b.dev.bursts[0]
    assert SC["RSMLEN"] * BIT <= k <= SC["RSMLEN"] * BIT + 3 * BIT and 2 * BIT - 2 <= se0 <= 2 * BIT + 2
    b.run(SC["KAT"] * BIT + 400)
    assert len(eop_bursts(b)) == 1                          # keep-alives again
    b.cmd(SUSP)
    b.run(10_000)
    assert b.txn(usb_token("IN", 3, 1), reply=("hs", "STALL")) == [STALL, HS]
    n = len(eop_bursts(b))
    b.run(SC["KAT"] * BIT + 400)
    assert len(eop_bursts(b)) == n + 1                      # a transaction ends a suspend too


@pytest.mark.parametrize("phase", range(4))
def test_hc_broken_sync_and_bare_se0(phase):
    # a reply whose SYNC is corrupted, and an SE0 with no packet, are reported bad and not ACKed
    b = Bench(phase=phase)
    tok = usb_token("IN", 3, 1)
    flip = {USB_J: USB_K, USB_K: USB_J}                     # one SYNC bit of the reply inverted
    b.view = lambda t, st: (flip.get(st, st) if b.dev.replies and
                            b.dev.replies[-1][0] + 3 * BIT <= t < b.dev.replies[-1][0] + 4 * BIT else st)
    got = b.txn(tok, reply=("data", "DATA0", [1, 2]))
    assert got == [BAD] and b.dev.acks == [], got
    b.view = None
    b.dev.script = []
    n = len(b.out(ERX))
    b.cmd(IN_, usb_hc_words(tok))
    while len(b.dev.packets) < 2:
        b.step()
    b.dev.line.keepalive(b.c.cycle + 3 * BIT)
    b.run(3000)
    assert b.out(ERX)[n:] == [BAD] and b.dev.acks == []
    assert b.txn(tok, reply=("data", "DATA0", [1])) == usb_data("DATA0", [1]) + [OK]


@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("width", [4, 8, 20, 60])
def test_hc_glitch_in_reply_window(width, phase):
    # a D+ pulse from a silent bus must not hang the command: one result event, then the host works as before
    b = Bench(SC, phase)
    tok = usb_token("IN", 3, 1)
    b.dev.script = []
    n = len(b.out(ERX))
    b.cmd(IN_, usb_hc_words(tok))
    while not b.dev.packets:
        b.step()
    t0 = b.c.cycle + 5 * BIT
    b.view = lambda t, st: USB_K if t0 <= t < t0 + width else st
    b.run(14_000)
    got = b.out(ERX)[n:]
    assert got in ([BAD], [TMO]) and b.dev.acks == [], got
    b.view = None
    assert len(eop_bursts(b)) >= 1                          # keep-alives came back
    assert b.txn(tok, reply=("data", "DATA0", [1])) == usb_data("DATA0", [1]) + [OK]


@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("keep", [2, 5, 9])
def test_hc_reply_without_eop(keep, phase):
    # the device's packet loses its EOP: reported bad (stuff error on the idle J), never ACKed, no byte flood
    b = Bench(phase=phase)
    tok = usb_token("IN", 3, 1)
    b.dev.script = []
    n = len(b.out(ERX))
    b.cmd(IN_, usb_hc_words(tok))
    while not b.dev.packets:
        b.step()
    b.run(40)
    b.dev.line.packet(usb_data("DATA0", [1, 2, 3, 4, 5, 6])[:keep], t=b.c.cycle + 2 * BIT, eop=False)
    b.run(16_000)
    got = b.out(ERX)[n:]
    assert got[-1] == BAD and len(got) <= keep + 2 and b.dev.acks == [], got
    assert b.txn(tok, reply=("data", "DATA0", [1])) == usb_data("DATA0", [1]) + [OK]


@pytest.mark.parametrize("phase", range(4))
def test_hc_next_command_at_once(phase):
    # the next command queued the moment the result appears: every inter-packet gap stays >= 2 bit times
    b = Bench(phase=phase)
    for r in [("hs", "NAK"), ("data", "DATA0", [1]), ("hs", "ACK"), None, ("hs", "STALL"), ("hs", "NAK")]:
        b.dev.script = [r] if r else []
        n = len(b.out(ERX))
        b.cmd(IN_, usb_hc_words(usb_token("IN", 3, 1)))
        while not any(v & 0x100 for v in b.out(ERX)[n:]):
            b.step()
    b.run(900)
    ev = sorted([(p[0], p[1]) for p in b.dev.packets] + [(r[0], r[1]) for r in b.dev.replies])
    assert len(ev) == 12 and not b.dev.clash
    assert min((y[0] - x[1]) / BIT for x, y in zip(ev, ev[1:])) >= 2.0


def hc_stress(img, ph, r):
    # test_sweep: random commands and replies (bit 3..40 clk, gaps from 0), junk on the bus, a blocked host FIFO
    b = Bench.__new__(Bench)
    b.img, b.c, b.dev, b.view = img, boot(img, ph), UsbDevModel(32.0, 3.0), None
    b.oe = [False] * b.c.cycle
    for k in range(7):
        b.dev.line.bit = 32 if k == 0 else r.choice((32, 32, 32, 20, 40))
        b.dev.gap = 3 if k == 0 else r.choice((0.5, 2, 3, 20))
        b.dev.script = [("data", "DATA0", [0xFF] * 8) if k == 0 else
                        r.choice((("data", "DATA0", [r.getrandbits(8)] * r.randrange(9)), ("hs", "NAK"),
                                  ("raw", [r.getrandbits(8)]), None))]
        b.c.tx_block[ERX] = k == 3
        b.c.mem[BUF:BUF + 10] = usb_hc_words(usb_token("IN", r.randrange(128), 0),
                                             ("DATA1", [r.getrandbits(8) for _ in range(r.randrange(9))]))
        b.c.host_in[ETX] += [1 if k == 0 else r.choice((1, 2, 2, 1, 3, 4, 5))]
        try:
            for _ in range(5000):
                if k and r.random() < 0.0005:
                    b.view = (lambda s: (lambda t, st: s))(r.choice(((0, 0), (1, 0), (0, 1))))
                elif r.random() < 0.05:
                    b.view = None
                b.step()
        except AssertionError:                               # a junk burst broke the device model's decoder
            b.dev = UsbDevModel(32.0, 3.0)
            b.dev.log = [USB_J] * b.c.cycle
    return b.c


# ---------------- host chip <-> usb_ls.s device chip ----------------
class Pair:
    def __init__(self, devdefs, phase):
        self.h = Bench(dict(RSTLEN=47), phase)
        self.img = prog("usb_ls", **devdefs)
        self.d = Chip(direct=False)
        self.d.boot(self.img, phase=3 - phase)
        self.hl = HostLink(16)
        for _ in range(800):
            self.d.step(0x08, 0x20)
            self.hl.sample(self.d)
        self.hl.got = []
        args = {"key": usb_key5} if devdefs.get("CRC5") else {}
        self.rp = Rp2350(self.img, self.hl.send, lambda: len(self.hl.q), pins=not devdefs.get("RSTDET"), **args)
        self.t = self.h.c.cycle
        self.clash, self.naks = 0, 0

    def step(self):
        h, d = self.h.c, self.d
        a, b = bool(h.uio_oe & 0x30), bool(d.uio_oe & 0x30)
        self.clash += a and b
        st = bus_state(h.uio_out, h.uio_oe, None)[0] if a else bus_state(d.uio_out, d.uio_oe, None)[0]
        t = d.cycle
        self.rp.tick(t, st, self.hl.got)
        pins = st[0] << 4 | st[1] << 5
        h.step(0x08, pins)
        d.step(self.hl.level(d) << 3, pins)
        self.hl.sample(d)

    def run(self, n):
        for _ in range(n):
            self.step()

    def txn(self, tok, data=None):
        n = len(self.h.out(ERX))
        self.h.cmd(TWO if data else IN_, usb_hc_words(tok, data))
        for _ in range(20000):
            self.step()
            r = self.h.out(ERX)[n:]
            if any(v & 0x100 for v in r):
                self.run(900)
                return r
        raise AssertionError("no result")

    # transfers: the host RP2350's part
    def setup(self, addr, s):
        assert self.txn(usb_token("SETUP", addr, 0), ("DATA0", s)) == [ACK, HS]

    def read_in(self, addr, ep, tog):
        for _ in range(60):
            r = self.txn(usb_token("IN", addr, ep))
            if r == [NAK, HS]:
                self.naks += 1
                self.run(1500)
                continue
            assert r[-1] == OK and r[0] == USB_PID["DATA1" if tog else "DATA0"], r
            return r[1:-3]
        raise AssertionError("NAK forever")

    def control_read(self, addr, s):
        self.setup(addr, s)
        n, got, tog = s[6] | s[7] << 8, [], 1
        while len(got) < n:
            p = self.read_in(addr, 0, tog)
            got, tog = got + p, tog ^ 1
            if len(p) < 8:
                break
        for _ in range(60):
            r = self.txn(usb_token("OUT", addr, 0), ("DATA1", []))
            if r == [ACK, HS]:
                return got
            self.run(1500)
        raise AssertionError("status stage")


@pytest.mark.slow
@pytest.mark.parametrize("phase,devdefs", [(0, {}), (2, dict(CRC5=1, RSTDET=1, PWR=1))])
def test_hc_enumerates_usb_ls_device(phase, devdefs):
    p = Pair(devdefs, phase)
    p.run(2000)
    p.h.cmd(RESET)
    p.run(47 * BIT + 4000)
    assert p.h.out(0) == [RSTD] and p.rp.resets >= 1
    assert p.control_read(0, req(0x80, 6, 0x0100, 0, 18)) == DEV_DESC
    p.setup(0, req(0x00, 5, 7, 0, 0))                       # SET_ADDRESS
    assert p.read_in(0, 0, 1) == []
    p.run(6000)
    assert p.control_read(7, req(0x80, 6, 0x0100, 0, 18)) == DEV_DESC
    p.setup(7, req(0x00, 9, 1, 0, 0))                       # SET_CONFIGURATION
    assert p.read_in(7, 0, 1) == []
    p.run(6000)
    assert p.read_in(7, 1, 0) == REPORTS[0] and p.read_in(7, 1, 1) == REPORTS[1]
    assert p.txn(usb_token("IN", 9, 0)) == [TMO]            # nobody at address 9
    assert p.naks >= 1 and p.clash == 0 and p.rp.notes == []
    assert [e.ovr for e in p.h.c.eng[:2]] == [0, 0] and [e.ovr for e in p.d.eng[:2]] == [0, 0]


@pytest.mark.parametrize("defs", CFG)
def test_hc_bound_vs_iss(defs):
    n, bad = 0, []
    for phase in range(4):
        b = Bench(dict(defs, **SC), phase)
        b.run(SC["KAT"] * BIT + 300)
        tok = usb_token("IN", 3, 1)
        b.txn(tok, reply=("data", "DATA0", [0xFF] * 8))
        b.txn(tok, reply=("data", "DATA1", [], True))
        b.txn(tok, reply=("hs", "NAK"))
        b.txn(tok)
        b.txn(usb_token("SETUP", 0x7F, 0), ("DATA0", [0xFF] * 8), ("hs", "ACK"))
        b.txn(usb_token("OUT", 1, 2), ("DATA1", []), ("hs", "STALL"))
        b.cmd(RESET)
        b.run(SC["RSTLEN"] * BIT + 600)
        b.cmd(SUSP)
        b.run(2000)
        b.cmd(RESUME)
        b.run(SC["RSMLEN"] * BIT + 600)
        for e in (ETX, ERX):
            for s in arm_steps(b.c, b.img, e, slot_gap(0x44, e), slot_chain(0x44, e)):
                n += 1
                if s["bound"] is None or s["measured"] > s["bound"] or s["target"] != s["next"] or s["miss"]:
                    bad.append((phase, e, hex(s["g"]), s["measured"], s["bound"]))
    assert n > 1000 and not bad, (n, bad[:8])
