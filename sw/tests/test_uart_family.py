# UART options and layers (PROTOCOL_MATRIX 10 family 6, uart_options_design.md) against independent models.
import os
import random
import sys
import pytest
from harness import ROOT, PROG, prog, simulate, changes, assemble
from harness import boot as _boot
from models import UartSender, uart_decode, level_at

sys.path.insert(0, os.path.join(ROOT, "host"))


def boot(img, phase=0, trace=False):
    return _boot(img, phase, trace=trace)


def assemble_two(a, b, da, db):
    d = {a + ".s:" + k: str(v) for k, v in da.items()}
    d.update({b + ".s:" + k: str(v) for k, v in db.items()})
    return assemble([os.path.join(PROG, a + ".s"), os.path.join(PROG, b + ".s")], d)


def bytes_of(c, e):
    return [("ev", v & 63) if v & 0x100 else v for _, v in c.host_out[e]]


def line_of(c, bit=0, inv=0, t0=30):
    return [x for x in changes(c, lambda uo, a, b: (uo >> bit & 1) ^ inv, 1) if x[0] > t0]


# ---------------- 6.4 mark / space parity
@pytest.mark.parametrize("par,dbits,baud,slot", [(3, 8, 1000000, 0), (4, 8, 115200, 1), (3, 7, 921600, 2),
                                                 (4, 9, 1000000, 3)])
def test_mark_space_tx(par, dbits, baud, slot):
    nom = 50e6 / baud
    vals = [0x00, 0x55, (1 << dbits) - 1, 0x13]
    c = boot(prog("uart_tx", PARITY=par, DBITS=dbits, BAUD=baud), slot)
    simulate(c, 25)
    c.host_in[0] += [b for v in vals for b in ([v & 0xFF, v >> 8] if dbits == 9 else [v])]
    simulate(c, int(nom * 13 * (len(vals) + 1)))
    dec = uart_decode(line_of(c), nom, dbits + 1, 0)                  # the parity bit read as one more data bit
    mark = 1 if par == 3 else 0
    assert [d[1] for d in dec] == [v | mark << dbits for v in vals] and all(d[3] for d in dec), dec
    assert c.eng[0].ovr == 0 and c.eng[0].late == 0


@pytest.mark.parametrize("par,dbits,baud,slot", [(3, 8, 1000000, 1), (4, 8, 115200, 2), (3, 7, 1000000, 0),
                                                 (4, 9, 921600, 3)])
def test_mark_space_rx(par, dbits, baud, slot):
    # parity bit sent as data bit `dbits`; wrong value on some characters -> the character, then event 2
    nom = 50e6 / baud
    good = 1 if par == 3 else 0
    vals = [0x00, 0x55, (1 << dbits) - 1, 0x2A, 0x11]
    bad = {1, 3}
    c = boot(prog("uart_rx", PARITY=par, DBITS=dbits, BAUD=baud), slot)
    s = UartSender(nom * 1.015, [v | (good ^ (k in bad)) << dbits for k, v in enumerate(vals)], dbits=dbits + 1,
                   t0=c.cycle + 30, gap=nom)
    simulate(c, int(s.end) + 300, lambda t, ch: (s.level(t) << 7 | 8, 0))
    want = []
    for k, v in enumerate(vals):
        want += [v & 0xFF] + ([v >> 8] if dbits == 9 else []) + ([("ev", 2)] if k in bad else [])
    assert bytes_of(c, 1) == want and c.eng[1].ovr == 0, bytes_of(c, 1)


# ---------------- 6.1 CTS (transmitter)
@pytest.mark.parametrize("bit,slot,stop2", [(50, 0, 0), (27, 1, 0), (434, 2, 1), (50, 3, 1)])
def test_tx_cts(bit, slot, stop2):
    data = [0x55, 0xA3, 0x00, 0xFF, 0x81, 0x7E, 0x12, 0x34]
    frame = (10 + stop2) * bit
    c = boot(prog("uart_tx", CTS=1, STOP2=stop2, BIT=bit), slot)
    blocks = []                                      # [from, to): CTS high
    simulate(c, 25)
    t_on = c.cycle + 3 * frame                       # blocked before the first character
    blocks.append((0, t_on))

    def inputs(t, ch):
        hi = any(a <= t < b for a, b in blocks)
        return 8 | hi << 2, 0
    c.host_in[0] += data
    simulate(c, int(t_on) - c.cycle - 2, inputs)
    assert line_of(c) == []                          # nothing while CTS is high from idle
    simulate(c, 3 * frame // 2 + 4 * bit, inputs)
    st = [d[0] for d in uart_decode(line_of(c), bit)]
    assert t_on < st[0] <= t_on + bit + 12
    # drop CTS in the second character: before the middle of its stop bit -> nothing follows;
    mid = lambda s: s + frame - bit // 2
    t_off = st[1] + 3 * bit
    t_back = t_off + 4 * frame
    blocks.append((t_off, t_back))
    simulate(c, int(t_back) - c.cycle, inputs)
    st = [d[0] for d in uart_decode(line_of(c), bit)]
    assert len(st) == 2, st
    # then after the middle of the stop bit of the next-but-one: exactly one more character follows
    simulate(c, 3 * bit, inputs)
    s3 = [d[0] for d in uart_decode(line_of(c), bit)][2]
    s4 = s3 + frame
    t_off2, t_back2 = mid(s4) + 8, s4 + 5 * frame
    blocks.append((t_off2, t_back2))
    simulate(c, int(t_back2) - c.cycle, inputs)
    dec = uart_decode(line_of(c), bit)
    assert len(dec) == 5 and dec[3][0] == s4 and dec[4][0] == s4 + frame, [d[0] for d in dec]
    simulate(c, 6 * frame, inputs)
    dec = uart_decode(line_of(c), bit)
    assert [d[1] for d in dec] == data and all(d[3] for d in dec)
    assert c.eng[0].ovr == 0 and c.eng[0].late == 0


# ---------------- 6.1 RTS (receiver)
class FlowSender:
    # UART sender honouring RTS (low = send): it looks `look` bits before the end of the running frame (and
    # continuously while idle) and then sends back to back or waits
    def __init__(self, bit, data, t0, look=0.5, rate=1.0, bad_stop=()):
        self.bit, self.data, self.look, self.bad = bit * rate, list(data), look, set(bad_stop)
        self.t0, self.k, self.start, self.go, self.sent_at = t0, 0, None, False, []

    def level(self, t, rts):
        b = self.bit
        if self.start is not None and t >= self.start + 10 * b:
            nxt = self.start + 10 * b
            self.start = None
            if self.k in self.bad:                # after a low stop bit the line idles before the next start
                self.t0, self.go = nxt + 2 * b, False
            self.k += 1
            if self.go and self.k < len(self.data):
                self.start = nxt
                self.sent_at.append(nxt)
            self.go = False
        if self.start is None:
            if t >= self.t0 and self.k < len(self.data) and not rts:
                self.start = t
                self.sent_at.append(t)
            else:
                return 1
        n = int((t - self.start) / b)
        if t < self.start + (10 - self.look) * b:
            self.go = not rts
        if n == 0:
            return 0
        if n <= 8:
            return self.data[self.k] >> (n - 1) & 1
        return 0 if self.k in self.bad else 1


def rts_run(bit, slot, data, blocks, look=0.5, rate=1.0, extra=40, bad_stop=()):
    c = boot(prog("uart_rx", RTS=1, BIT=bit, ENG=1), slot)
    simulate(c, 25)
    s = FlowSender(bit, data, c.cycle + 30, look, rate, bad_stop)
    rts_log = []

    def inputs(t, ch):
        c.tx_block[1] = any(a <= t < b for a, b in blocks)
        rts = ch.uo >> 1 & 1
        if not rts_log or rts_log[-1][1] != rts:
            rts_log.append((t, rts))
        return s.level(t, rts) << 7 | 8, 0
    simulate(c, int(s.t0 + 10 * s.bit * (len(data) + extra)) - c.cycle, inputs)
    return c, s, rts_log


@pytest.mark.parametrize("bit,slot,look,rate", [(50, 0, 0.5, 1.0), (23, 1, 0.5, 1.02), pytest.param(434, 2, 0.45, 0.98, marks=pytest.mark.slow),
                                                (50, 3, 0.6, 0.98)])
def test_rx_rts_stops_the_sender(bit, slot, look, rate):
    data = [(37 * k + 5) & 0xFF for k in range(14)]
    t_free = 100 + bit * 10 * 12
    c, s, rts = rts_run(bit, slot, data, [(0, t_free)], look, rate)
    assert [v for _, v in c.host_out[1]] == data and c.eng[1].ovr == 0
    held = [t for t in s.sent_at if t < t_free]
    assert len(held) == 4, held                      # the FIFO and not one character more
    assert [v for _, v in rts][:3] == [0, 1, 0] and rts[-1][1] == 0


@pytest.mark.parametrize("bit,slot", [(50, 1), (23, 2), pytest.param(434, 0, marks=pytest.mark.slow)])
def test_rx_rts_late_partner(bit, slot):
    # a partner that decides before RTS can move (look = 1.6 bits): one more character, still received
    data = [0x11 * k & 0xFF for k in range(1, 11)]
    t_free = 100 + bit * 10 * 9
    c, s, rts = rts_run(bit, slot, data, [(0, t_free)], look=1.9)
    assert len([t for t in s.sent_at if t < t_free]) == 5
    assert [v for _, v in c.host_out[1]] == data and c.eng[1].ovr == 0, c.host_out[1]


@pytest.mark.parametrize("bad", [1, 3])
def test_rx_rts_framing_error_while_full(bad):
    # a low stop bit while the FIFO fills: byte, event 1, flow control continues
    data = [0x40 + k for k in range(8)]
    c, s, rts = rts_run(50, 0, data, [(0, 100 + 500 * 9)], bad_stop=(bad,))
    want = []
    for k, v in enumerate(data):
        want += [v] + ([0x101] if k == bad else [])
    assert [v for _, v in c.host_out[1]] == want, [hex(v) for _, v in c.host_out[1]]


def test_rx_rts_ignoring_partner_is_bounded():
    # a partner that never looks: characters are lost while blocked, reception resumes afterwards
    c = boot(prog("uart_rx", RTS=1, ENG=1), 0)
    s = UartSender(50, list(range(1, 13)), t0=c.cycle + 30)
    t_free = s.end + 200
    s2 = UartSender(50, [0xC5, 0x3A], t0=t_free + 600)

    def inputs(t, ch):
        c.tx_block[1] = t < t_free
        return (s.level(t) & s2.level(t)) << 7 | 8, 0
    simulate(c, int(s2.end) + 300, inputs)
    got = [v for _, v in c.host_out[1]]
    assert got[:4] == [1, 2, 3, 4] and got[-2:] == [0xC5, 0x3A] and len(got) <= 8, got


# ---------------- sweep hooks (test_sweep.py): structured traffic and the in-contract runs for `.assume`
class Wire:
    # a UART-like stimulus: frames at `bit`, random gaps, bad stop bits, glitches and long low times
    def __init__(self, bit, t0, r, n=14, dbits=8, extra=0, wild=True, pool=()):
        self.ed, t = [], t0
        for _ in range(n):
            v = r.choice(pool) if pool else r.choice((0x00, 0x55, 0xFF, r.getrandbits(dbits)))
            bits = [0] + [v >> i & 1 for i in range(dbits)] + [r.getrandbits(1) for _ in range(extra)]
            kind = r.random() if wild else 1.0
            bits.append(0 if kind < 0.12 else 1)
            for b in bits:
                self.ed.append((t, b))
                t += bit * (r.uniform(0.98, 1.02) if wild else 1.0)
            if 0.12 <= kind < 0.2:                    # long low: break
                self.ed.append((t, 0))
                t += bit * r.choice((1, 3, 14, 30))
            self.ed.append((t, 1))
            t += bit * r.choice((0, 0, 0, 0.6, 2, 5, 25, 60) if wild else (0, 0, 3))
            if 0.2 <= kind < 0.28:                    # short pulse in the gap
                self.ed += [(t, 0), (t + r.uniform(0.5, bit * 0.4), 1)]
                t += 2 * bit
        self.end, self.ts = t, [e[0] for e in self.ed]

    def level(self, t):
        import bisect
        k = bisect.bisect_right(self.ts, t) - 1
        return 1 if k < 0 else self.ed[k][1]


def fam_stress(name, img, ph, r):
    boot = _boot                                      # the sweep needs the fire log
    bit = img.defs.get("BIT", 50)
    e = sorted(img.engines)[0]
    c = boot(img, ph)
    if name == "irda_rx":
        ed, end = sir_edges([r.getrandbits(8) for _ in range(30)], bit, c.cycle + 30, bit * 3 / 16, r,
                            jitter=bit / 12, gap=0.2, stop_pulse=(3, 9, 20))
        sp = [(x, x + r.uniform(1, bit / 4)) for x in (c.cycle + r.uniform(0, 300 * bit) for _ in range(40))]

        def inputs(t, ch):
            v = level_at(ed, t, 0) | any(a <= t < b for a, b in sp)
            return (1 - v) << 7 | 8, 0
        simulate(c, 320 * bit, inputs)
        return c
    if name == "lin_resp":
        import uart_layers as ul
        for k, x in enumerate(ul.lin_records([(1, [9, 8]), (2, [7]), (3, [6, 5, 4]), (4, [0x5A])])):
            c.mem[372 + k] = x
        bus = LinBus(bit, c.cycle + 40)
        for _ in range(14):
            bus.low(r.choice((10, 11, 13, 13, 13, 20)), r.choice((1, 2)))
            bus.byte(r.choice((0x55, 0x55, 0x55, 0x54)), r.choice((0, 1)), bad_stop=r.random() < 0.08)
            bus.byte(ul.lin_pid(r.choice((1, 2, 3, 4, 5, 9))), r.choice((0, 1)), bad_stop=r.random() < 0.08)
            if r.random() < 0.3:
                bus.wait(40)
            for _ in range(r.choice((0, 1, 3, 9))):
                bus.byte(r.choice((0, 0x55, r.getrandbits(8))), r.choice((0, 1)), bad_stop=r.random() < 0.15)
            bus.wait(r.choice((1, 30)))
        simulate(c, min(int(bus.t - c.cycle), 900 * bit), lambda t, ch: ((level_at(bus.ed, t, 1) & ch.uo & 1) << 7 | 8, 0))
        return c
    if name == "iso7816":
        w = Wire(bit, c.cycle + 30, r, n=80, extra=1)
        force = [(x, x + r.uniform(bit / 2, 2 * bit)) for x in (c.cycle + r.uniform(0, 900 * bit) for _ in range(60))]

        rest = []

        def inputs(t, ch):
            if not ch.host_in[e] and not rest and r.random() < 0.6 / (14 * bit):
                n = r.choice((1, 2, 4))
                ch.host_in[e].append(n)
                rest.extend(r.getrandbits(8) for _ in range(n))
            if rest and not ch.host_in[e] and r.random() < 1.0 / (8 * bit):       # data bytes late
                ch.host_in[e].append(rest.pop(0))
            low = ch.uio_oe >> 4 & 1 and not ch.uio_out >> 4 & 1
            quiet = int(t // (130 * bit)) % 3 == 2
            v = (1 if quiet else w.level(t)) & (0 if low or any(a <= t < b for a, b in force) else 1)
            return 8, 0xEF | v << 4
        simulate(c, 1000 * bit, inputs)
        return c
    if name == "irda_tx":
        def inputs(t, ch):
            if r.random() < 2.0 / bit and len(ch.host_in[e]) < 4:
                ch.host_in[e].append(r.getrandbits(8))
            return 8, 0
        simulate(c, 150 * bit, inputs)
        return c
    if name == "uart_tx":
        def inputs(t, ch):
            if r.random() < 2.0 / bit and len(ch.host_in[e]) < 4:
                ch.host_in[e].append(r.getrandbits(8))
            return 8 | (int(t // (7 * bit)) % 3 == 1) << 2, 0
        simulate(c, 150 * bit, inputs)
        return c
    if name == "uart_frm":
        def inputs(t, ch):
            if not ch.host_in[e] and not getattr(ch, "stash", None) and r.random() < 1.0 / bit:
                d = [r.getrandbits(8) for _ in range(r.choice((0, 1, 2, 3)))]
                ch.host_in[e] += [r.choice((0, 1, 2, 5)), len(d), 0]
                ch.stash = d
            if getattr(ch, "stash", None) and len(ch.host_in[e]) < 2:  # slow stretches reach the late-byte path
                if r.random() < (1.0 / (12 * bit) if int(t // (60 * bit)) % 2 else 4.0 / bit):
                    ch.host_in[e].append(ch.stash.pop(0))
            return 8, 0
        simulate(c, 500 * bit, inputs)
        return c
    if name in ("uart_gap", "uart_brk", "uart_md", "uart_maj"):
        bit = img.defs.get("BIT") or 50000000 // img.defs.get("BAUD", 1000000)
        nine = name == "uart_md"
        w = Wire(bit, c.cycle + 30, r, n=26, dbits=9 if nine else 8, extra=int(bool(img.defs.get("PARITY"))),
                 pool=(0x142, 0x100, 0x143, 0x11, 0x142, 0x42, 0x1FF) if nine else ())
        sp = [(x, x + r.uniform(1, bit / 5)) for x in (c.cycle + r.uniform(0, 250 * bit) for _ in range(30))]

        def inputs(t, ch):
            v = w.level(t)
            if name == "uart_maj" and any(a <= t < b for a, b in sp):
                v ^= 1
            return v << 7 | 8, 0
        simulate(c, min(int(w.end) - c.cycle + 60 * bit, 900 * bit), inputs)
        return c
    if name == "uart_hd":
        w = Wire(bit, c.cycle + 30, r, n=40, extra=int(bool(img.defs.get("PARITY"))))
        force = [(x, x + r.uniform(bit / 2, 3 * bit)) for x in (c.cycle + r.uniform(0, 400 * bit) for _ in range(12))]

        rest = []

        def inputs(t, ch):
            if not ch.host_in[e] and not rest and r.random() < 0.5 / (11 * bit):
                n = r.choice((0, 1, 3))
                ch.host_in[e] += [r.choice((0, 2)), n]
                rest.extend(r.getrandbits(8) for _ in range(n))
            if rest and not ch.host_in[e] and r.random() < 1.0 / (8 * bit):       # data bytes late
                ch.host_in[e].append(rest.pop(0))
            drv = (ch.uio_out >> 4 & 1) if ch.uio_oe >> 4 & 1 else 1
            quiet = int(t // (90 * bit)) % 2 == 0
            v = drv & (1 if quiet else w.level(t)) & (0 if any(a <= t < b for a, b in force) else 1)
            return 8, 0xEF | v << 4
        simulate(c, 520 * bit, inputs)
        return c
    if name == "uart_rx":
        rts = bool(img.defs.get("RTS"))
        w = Wire(bit, c.cycle + 30, r, n=60 if rts else 24)
        block = (40 if rts else 9) * bit                  # RTS: long enough to fill the FIFO

        def inputs(t, ch):
            ch.tx_block[e] = (t // block) % 5 in (1, 2, 3)
            return w.level(t) << 7 | 8, 0
        simulate(c, min(int(w.end) - c.cycle + 20 * bit, (900 if rts else 400) * bit), inputs)
        return c
    return None


def contract(build):
    # (label, image, chips, engines): header minimum bit times, senders +-2 %
    boot = _boot                                      # the sweep needs the fire log
    out = []
    img = build("uart_tx", 0xE4, CTS=1, BIT=27, ENG=0)
    chips = []
    for ph in range(4):
        c = boot(img, ph)
        simulate(c, 30)
        c.host_in[0] += [0x55, 0xA3, 0x00, 0xFF] * 3
        simulate(c, 27 * 10 * 14, lambda t, ch: (8 | (1500 < t < 2100) << 2, 0))
        chips.append(c)
    out.append(("uart_tx CTS BIT 27", img, chips, [0]))
    img = build("uart_rx", 0xE4, RTS=1, BIT=23, ENG=0)
    chips = []
    for ph in range(4):
        for rate in (0.98, 1.02):
            c = boot(img, ph)
            s = UartSender(23 * rate, [0x55, 0x00, 0xFF, 0xA3] * 2, t0=c.cycle + 20 + ph * 0.3)
            simulate(c, int(s.end) + 60, lambda t, ch, s=s: (s.level(t) << 7 | 8, 0))
            chips.append(c)
    out.append(("uart_rx RTS BIT 23", img, chips, [0]))
    V = [0x55, 0x00, 0xFF, 0xA3] * 2
    for name, defs, bit, vals, dbits, par in (("uart_brk", {}, 29, V, 8, 0), ("uart_brk", {"PARITY": 1}, 39, V, 8, 1),
                                              ("uart_md", {}, 47, [0x142, 0x11, 0x143, 0x33, 0x100, 0x44] * 2, 9, 0),
                                              ("uart_maj", {"BAUD": 555555}, 90, V, 8, 0),
                                              ("uart_maj", {"BAUD": 520833, "PARITY": 1}, 96, V, 8, 1)):
        d = dict(defs, ENG=0) if "BAUD" in defs else dict(defs, BIT=bit, FRAC=0, ENG=0)
        img = build(name, 0xE4, **d)
        chips = []
        for ph in range(4):
            for rate in (0.98, 1.02):
                c = boot(img, ph)
                s = UartSender(bit * rate, vals, dbits=dbits, parity=par, t0=c.cycle + 30 + ph * 0.3)
                simulate(c, int(s.end) + 12 * bit, lambda t, ch, s=s: (s.level(t) << 7 | 8, 0))
                chips.append(c)
        out.append(("%s BIT %d %s" % (name, bit, defs), img, chips, [0]))
    img = build("irda_tx", 0xE4, BAUD=1785714, ENG=0)                   # BIT 28
    chips = []
    for ph in range(4):
        c = boot(img, ph)
        simulate(c, 30)
        c.host_in[0] += [0x55, 0x00, 0xFF, 0xA3] * 2
        simulate(c, 28 * 10 * 10)
        chips.append(c)
    out.append(("irda_tx BIT 28", img, chips, [0]))
    return out


@pytest.mark.slow
def test_maj_parity_sweep():
    # T6 with parity on slot maps E4, 00, 44, 24 (map 24: the D294 first-step case, bounded since D297)
    import test_sweep as S
    S.sweep("uart_maj", {"ENG": 0, "BAUD": 500000, "PARITY": 1}, (0xE4, 0x00, 0x44, 0x24), cover=False)


def t5(name):
    # test_bounds scenario: every .deadline path of the program in an in-contract run
    def sc(img, ph, pp, eng):
        c = _boot(img, ph)
        simulate(c, 30)
        if name == "uart_frm":
            items = [0, 6, 0, 0x55, 0xA3, 0x00, 0xFF, 0x81, 0x7E]
            t0 = c.cycle

            def inputs(t, ch):
                if items and len(ch.host_in[0]) < 1 and (len(items) > 3 or (t - t0) > (3 - len(items) + 9) * 700 + 9 * pp):
                    ch.host_in[0].append(items.pop(0))
                return 8, 0
            simulate(c, 7000, inputs)
            return c
        if name == "irda_tx":
            c.host_in[0] += [0x55, 0x00, 0xFF, 0xA3]
            simulate(c, 6000)
            return c
        bit = {"uart_brk": 40, "uart_md": 50, "uart_maj": 100}[name]
        vals = [0x142, 0x11, 0x143, 0x33, 0x142] if name == "uart_md" else [0x55, 0x00, 0xFF, 0xA3]
        s = UartSender(bit * 1.0, vals, dbits=9 if name == "uart_md" else 8, t0=c.cycle + 30 + pp * 0.25)
        simulate(c, int(s.end) + 3 * bit, lambda t, ch: (s.level(t) << 7 | 8, 0))
        return c
    return sc


# ---------------- reference decoder for a line with breaks, and a reference CRC-16/MODBUS (MSB-first mirror form)
def line_items(ch, bit, dbits=8, parity=0):
    # changes of an idle-high line -> [("brk", start, length) | ("ch", start, value, parity_bit, stop_ok)]
    out, k = [], 0
    while k < len(ch):
        t, v = ch[k]
        if v:
            k += 1
            continue
        rise = ch[k + 1][0] if k + 1 < len(ch) else t + 1000 * bit
        n = dbits + (1 if parity else 0)
        if rise - t > (n + 2.5) * bit:
            out.append(("brk", t, rise - t))
            k += 2
            continue
        bits = [level_at(ch, t + bit * (i + 1.5), 1) for i in range(n + 1)]
        out.append(("ch", t, sum(b << i for i, b in enumerate(bits[:dbits])), bits[dbits] if parity else None,
                    bits[-1] == 1))
        end = t + bit * (n + 1.4)
        while k < len(ch) and ch[k][0] <= end:
            k += 1
    return out


def par_ok(v, p, parity):
    return p == {1: bin(v).count("1") & 1, 2: 1 - (bin(v).count("1") & 1), 3: 1, 4: 0, 0: None}[parity]


def ref_crc16(data):
    reg = 0xFFFF
    for d in data:
        reg ^= int(format(d, "08b")[::-1], 2) << 8
        for _ in range(8):
            reg = ((reg << 1) ^ (0x8005 if reg & 0x8000 else 0)) & 0xFFFF
    return int(format(reg, "016b")[::-1], 2)


def exact(defs):
    # a BIT override needs FRAC = 0 (the default BAUD may leave a fraction)
    return dict(defs, FRAC=0) if "BIT" in defs else dict(defs)


# ---------------- 6.6 break, 6.8 DE, 6.10 controller, 6.11 / 6.12 transmit: uart_frm.s
def frm_run(frames, slot=0, late=None, extra=60, **defs):
    # frames: [(brk, bytes)]; late: {(frame, byte): clk} extra host delay before that byte
    bit = defs.get("BIT") or 50e6 / defs.get("BAUD", 19200)
    c = boot(prog("uart_frm", **dict(exact(defs))), slot)
    simulate(c, 30)
    items = []
    for f, (brk, data) in enumerate(frames):
        for k, b in enumerate(bytes((brk, len(data) & 255, len(data) >> 8)) + bytes(data)):
            items.append(((late or {}).get((f, k - 3), 0), b))
    wait, t0 = [0], c.cycle

    def feed(t, ch):
        while items and len(ch.host_in[0]) < 4:
            d, b = items[0]
            if d:
                if not wait[0]:
                    wait[0] = ch.cycle + d
                if ch.cycle < wait[0]:
                    break
                wait[0] = 0
            ch.host_in[0].append(b)
            items.pop(0)
        return 8, 0
    want = len(frames)
    n = sum((brk + 12 * len(d) + 40 + defs.get("GAP", 0)) for brk, d in frames) * bit + sum((late or {}).values())
    simulate(c, int(n + 2000), feed, until=lambda ch: len(ch.host_out[0]) == want)
    simulate(c, extra, feed)
    tx = line_of(c, 0, defs.get("INV", 0), 10)
    de = [x for x in changes(c, lambda uo, a, b: uo >> 1 & 1, 0) if x[0] > 10]
    assert [v for _, v in c.host_out[0]] == [0x101] * want and c.eng[0].ovr == 0 and not c.eng[0].trap
    return c, tx, de


def frm_check(frames, tx, de, bit, dbits=8, parity=0, stop=1, mab=1, lead=1, tail=0, crc=False, tight=True):
    it = line_items(tx, bit, dbits, parity)
    assert len(de) == 2 * len(frames), de
    k = 0
    for f, (brk, data) in enumerate(frames):
        on, off = de[2 * f][0], de[2 * f + 1][0]
        full = list(data) + ([ref_crc16(data) & 255, ref_crc16(data) >> 8] if crc and data else [])
        first = None
        if brk:
            x = it[k]
            k += 1
            assert x[0] == "brk" and abs(x[2] - brk * bit) <= 1.5, (x, brk * bit)
            first = x[1]
            if full:
                gap = it[k][1] - (x[1] + x[2])
                assert gap >= mab * bit - 1.5 and (not tight or gap <= mab * bit + 1.5), (gap, mab * bit)
        got = it[k:k + len(full)]
        k += len(full)
        assert [g[2] for g in got] == [v & ((1 << dbits) - 1) for v in full], (got, full)
        assert all(g[4] and par_ok(g[2], g[3], parity) for g in got), got
        frame = (1 + dbits + (1 if parity else 0) + stop) * bit
        st = [g[1] for g in got]
        assert all(b - a >= frame - 1.5 for a, b in zip(st, st[1:]))
        if tight:
            assert all(b - a <= frame + 1.5 for a, b in zip(st, st[1:])), [b - a for a, b in zip(st, st[1:])]
        if first is None:
            first = st[0] if st else None
        if first is not None:
            d = first - on
            assert lead * bit - 8 <= d and (not tight or d <= lead * bit + 1.5), (d, lead * bit)
        if st:
            end = st[-1] + frame
            assert tail * bit - 1.5 <= off - end <= tail * bit + 12, (off - end, tail * bit)
    assert k == len(it), it[k:]


@pytest.mark.parametrize("defs,slot", [
    ({"BIT": 50}, 0), ({"BIT": 31, "PARITY": 1}, 1), ({"BIT": 434, "STOP2": 1, "MAB": 3, "LEAD": 4, "TAIL": 2}, 2),
    ({"BIT": 100, "DBITS": 7, "PARITY": 4, "TAIL": 1, "INV": 1}, 3),
    ({"BIT": 60, "PARITY": 3}, 1)])
def test_frm_break_de(defs, slot):
    db = defs.get("DBITS", 8)
    frames = [(13, [0x55, 0x80, 0x00, 0xFF]), (0, [0x12, 0x34]), (25, []), (30, [0xA5]), (0, [0x7F])]
    c, tx, de = frm_run(frames, slot, **defs)
    frm_check(frames, tx, de, defs["BIT"], db, defs.get("PARITY", 0), 1 + defs.get("STOP2", 0), defs.get("MAB", 1),
              defs.get("LEAD", 1), defs.get("TAIL", 0))


def test_frm_late_bytes():
    # a host that stalls inside a frame: driver stays on, line idles, nothing lost
    frames = [(13, [1, 2, 3, 4, 5, 6])]
    c, tx, de = frm_run(frames, 1, late={(0, 0): 2000, (0, 3): 3000}, BIT=50)
    frm_check(frames, tx, de, 50, tight=False)


@pytest.mark.parametrize("defs,slot", [({"BIT": 50, "CRC": 1, "PARITY": 1, "GAP": 39}, 0),
                                       ({"BIT": 100, "CRC": 1, "STOP2": 1}, 2),
                                       pytest.param({"BAUD": 115200, "CRC": 1, "PARITY": 1, "GAP": 202}, 3, marks=pytest.mark.slow)])
def test_frm_crc16(defs, slot):
    assert ref_crc16(b"123456789") == 0x4B37                           # CRC-16/MODBUS check value
    r = random.Random(slot)
    frames = [(0, [1, 3, 0, 0, 0, 10]), (0, [0]), (0, [r.getrandbits(8) for _ in range(r.randint(2, 40))])]
    bit = defs.get("BIT") or 50e6 / defs["BAUD"]
    c, tx, de = frm_run(frames, slot, **defs)
    frm_check(frames, tx, de, bit, 8, defs.get("PARITY", 0), 1 + defs.get("STOP2", 0), crc=True)
    it = line_items(tx, bit, 8, defs.get("PARITY", 0))
    assert [x[2] for x in it[6:8]] == [0xC5, 0xCD]                     # known ADU 01 03 00 00 00 0A C5 CD
    evt = [t for t, _ in c.host_out[0]]
    for f in range(len(frames)):
        off = de[2 * f + 1][0]
        assert evt[f] - off >= defs.get("GAP", 0) * bit - bit - 2


@pytest.mark.parametrize("baud,slot", [(115200, 0), (250000, 1),
                                       pytest.param(19200, 2, marks=pytest.mark.slow),
                                       pytest.param(1000000, 3, marks=pytest.mark.slow)])
def test_modbus_tx_into_rx(baud, slot):
    # two queued frames with the documented preset gap must arrive as two good frames at a uart_gap receiver
    import uart_layers as ul
    bit = 50e6 / baud
    t35 = 38.5 * bit if baud <= 19200 else 87500
    frames = [(0, [1, 3, 0, 0, 0, 10]), (0, [2, 3, 0, 0, 0, 1])]
    c, tx, de = frm_run(frames, slot, BAUD=baud, CRC=1, PARITY=1, GAP=ul.modbus_gap(baud))
    assert de[2][0] - de[1][0] >= t35, (de, t35)
    r = boot(prog("uart_gap", MODBUS=1, BAUD=baud, PARITY=1), 3 - slot)
    t0 = r.cycle + 100
    ed = [(t0 + t - tx[0][0], v) for t, v in tx]
    simulate(r, int(ed[-1][0] + 1.3 * t35 + 12 * bit - r.cycle), lambda t, ch: (8 | level_at(ed, t, 1) << 7, 0))
    assert ul.modbus_parse(bytes_of(r, 1)) == [(True, f) for _, f in frames], bytes_of(r, 1)


def test_host_midi_t0_edges():
    import uart_layers as ul
    items = [0x90, 1, ("ev", 1), 2, 0x101, 3, 4]                  # events in a stream, either form, are not data
    assert ul.MidiParser().run(items) == [(0x90, 1, 2), (0x90, 3, 4)]
    for bad in ([], [0] * 256):                                  # uart count 0 would wrap to 65536 in iso7816.s
        with pytest.raises(ValueError):
            ul.t0_block(bad)
    assert ul.t0_block([0x55]) == bytes((1, 0x55))


def test_host_lin_modbus_vectors():
    import uart_layers as ul
    assert [ul.lin_pid(i) for i in (0, 1, 0x3C, 0x3D)] == [0x80, 0xC1, 0x3C, 0x7D]
    assert ul.lin_pid_check(0xC1) == 1 and ul.lin_pid_check(0x01) is None
    assert ul.lin_checksum([0x55, 0x93, 0xE5], 0x4A) == 0xE6            # LIN 2.2A 2.8.3 worked example
    assert ul.lin_checksum([0x4A, 0x55, 0x93, 0xE5]) == 0xE6            # classic: the same sum without a PID
    assert ul.lin_check_response(0x0A, ul.lin_response(0x0A, [1, 2, 3])) == [1, 2, 3]
    assert ul.lin_check_response(0x0A, ul.lin_response(0x0A, [1, 2, 3], True)) is None
    assert ul.lin_response(0x3C, [9, 8]) == ul.lin_response(0x3C, [9, 8], True)
    assert ul.modbus_crc(b"123456789") == 0x4B37 and ul.modbus_adu(1, [3, 0, 0, 0, 10])[-2:] == [0xC5, 0xCD]
    for _ in range(50):
        d = [random.getrandbits(8) for _ in range(random.randint(1, 30))]
        assert ul.modbus_crc(d) == ref_crc16(d)


@pytest.mark.slow
def test_frm_lin_controller():
    import uart_layers as ul
    bit = 2604
    host = [ul.lin_header(0x10), ul.lin_frame(0x23, [0x11, 0x22, 0x33, 0x44]), ul.lin_frame(0x3C, [0] * 8)]
    frames = [(h[0], list(h[3:])) for h in host]
    c, tx, de = frm_run(frames, 0)                                     # defaults: 19200 baud
    frm_check(frames, tx, de, 50e6 / 19200)
    it = line_items(tx, 50e6 / 19200)
    brks = [x for x in it if x[0] == "brk"]
    assert len(brks) == 3 and all(x[2] >= 13 * bit - 2 for x in brks)
    assert [x[2] for x in it[1:3]] == [0x55, 0x50]                     # sync, PID of 0x10


@pytest.mark.parametrize("slots,slot", [(24, 1), pytest.param(512, 0, marks=pytest.mark.slow)])
def test_frm_dmx(slots, slot):
    import uart_layers as ul
    r = random.Random(slots)
    data = [r.getrandbits(8) for _ in range(slots)]
    h = ul.dmx_packet(data)
    frames = [(h[0], list(h[3:])), (h[0], [0] + data[::-1])]
    c, tx, de = frm_run(frames, slot, BAUD=250000, STOP2=1, MAB=3)
    frm_check(frames, tx, de, 200, stop=2, mab=3)
    it = line_items(tx, 200)
    assert it[0][2] >= 88 * 50 and it[1][1] - it[0][1] - it[0][2] >= 8 * 50    # break >= 88 us, MAB >= 8 us
    assert len([x for x in it if x[0] == "ch"]) == 2 * (slots + 1)


# ---------------- 6.5 idle timeout, 6.11 Modbus RTU receive: uart_gap.s
class Seg:
    # RXD built from characters at given gaps (idle between the end of the stop bit and the next start, in bits)
    def __init__(self, bit, t0, parity=0, rate=1.0):
        self.bit, self.t, self.parity, self.rate, self.ed, self.ends, self.starts = bit, t0, parity, rate, [], [], []

    def char(self, v, gap=0.0, bad_stop=False, bad_par=False, stop=1):
        b = self.bit * self.rate
        self.t += gap * self.bit
        bits = [0] + [v >> i & 1 for i in range(8)]
        if self.parity:
            p = {1: bin(v).count("1") & 1, 2: 1 - (bin(v).count("1") & 1), 3: 1, 4: 0}[self.parity]
            bits.append(p ^ bad_par)
        bits.append(0 if bad_stop else 1)
        self.starts.append(self.t)
        for x in bits:
            self.ed.append((self.t, x))
            self.t += b
        self.ed.append((self.t, 1))
        self.t += b * (stop - 1)
        self.ends.append(self.t)
        return self

    def pulse(self, gap, width):
        self.t += gap * self.bit
        self.ed += [(self.t, 0), (self.t + width, 1)]
        self.t += width

    def level(self, t):
        return level_at(self.ed, t, 1)


def rx_feed(c, s, extra, e=1, pin=7):
    simulate(c, int(s.t - c.cycle + extra), lambda t, ch: (8 | s.level(t) << pin, 0xFF))
    assert c.eng[e].ovr == 0 and not c.eng[e].trap
    return bytes_of(c, e)


@pytest.mark.parametrize("defs,slot,rate", [({"BAUD": 1000000, "IDLEB": 20}, 0, 1.0),
                                            ({"BAUD": 115200, "IDLEB": 12, "PARITY": 2}, 1, 1.02),
                                            pytest.param({"BAUD": 9600, "IDLEB": 40}, 2, 0.98, marks=pytest.mark.slow),
                                            ({"BAUD": 1612903, "IDLEB": 10, "PARITY": 1}, 3, 0.98)])
def test_gap_idle(defs, slot, rate):
    bit, n = 50e6 / defs["BAUD"], defs["IDLEB"]
    c = boot(prog("uart_gap", **defs), slot)
    s = Seg(bit, c.cycle + 40, defs.get("PARITY", 0), rate)
    s.char(0x55).char(0x00).char(0xFF, gap=n - 2.5).char(0x13, gap=0.5)     # inside the burst
    s.char(0xA5, gap=n + 1.5)                                                # after one idle event
    s.char(0x7E, gap=3 * n)                                                  # one event per idle period
    got = rx_feed(c, s, (n + 4) * bit + 200)
    assert got == [0x55, 0x00, 0xFF, 0x13, ("ev", 3), 0xA5, ("ev", 3), 0x7E, ("ev", 3)], got
    ev = [t for t, v in c.host_out[1] if v & 0x100]
    for t, k in zip(ev, (3, 4, 5)):                       # from the middle of the stop bit, within 2 % and 24 clk
        d = t - (s.ends[k] - bit * rate / 2)
        assert abs(d - n * bit) <= 0.021 * n * bit + 24 + 50e6 / defs["BAUD"] * 0.02, (d, n * bit)


def test_gap_errors_and_glitch():
    c = boot(prog("uart_gap", BAUD=1000000, IDLEB=20, PARITY=1), 1)
    s = Seg(50, c.cycle + 40, 1)
    s.char(0x11).char(0x22, gap=2, bad_stop=True).char(0x33, gap=2, bad_par=True)
    s.pulse(3, 8)                                                            # glitch: restarts the gap
    s.char(0x44, gap=4)
    got = rx_feed(c, s, 1500)
    assert got == [0x11, 0x22, ("ev", 1), 0x33, ("ev", 2), 0x44, ("ev", 3)], got


def test_gap_expiry_race():
    # a start edge swept across the clock in which the idle timer expires: the character is never lost
    img = prog("uart_gap", BAUD=1000000, IDLEB=12)
    for k in range(-12, 13, 1):
        c = boot(img, k & 3)
        s = Seg(50, c.cycle + 40)
        s.char(0x31)
        s.char(0x96, gap=11.5 + k / 50)
        got = rx_feed(c, s, 900)
        assert got in ([0x31, 0x96, ("ev", 3)], [0x31, ("ev", 3), 0x96, ("ev", 3)]), (k, got)


# Modbus: a frame list as sent on the wire
def mb_wire(bit, t0, parity, frames, rate=1.0, stop=1):
    s = Seg(bit, t0, parity, rate)
    for f in frames:
        for k, v in enumerate(f["data"]):
            s.char(v, gap=f.get("gaps", {}).get(k, f.get("lead", 45.0) if k == 0 else 0.0), stop=stop,
                   bad_par=k == f.get("bad_par"), bad_stop=k == f.get("bad_stop"))
    return s


def mb_adu(d):
    c = ref_crc16(d)
    return list(d) + [c & 255, c >> 8]


@pytest.mark.slow
@pytest.mark.parametrize("baud,parity,stop,slot,rate", [(19200, 1, 1, 0, 1.0), (9600, 0, 2, 1, 1.01),
                                                        (115200, 1, 1, 2, 0.99), (1000000, 2, 1, 3, 1.0)])
def test_gap_modbus(baud, parity, stop, slot, rate):
    import uart_layers as ul
    bit = 50e6 / baud
    slow = baud <= 19200
    b15 = 16.5 if slow else (750e-6 * baud)                    # t1.5 / t3.5 in bit times of idle
    b35 = 38.5 if slow else (1750e-6 * baud)
    c = boot(prog("uart_gap", MODBUS=1, BAUD=baud, PARITY=parity), slot)
    a, b = mb_adu([1, 3, 0, 0, 0, 10]), mb_adu([0x11, 6, 1, 2, 3])
    bad = list(a)
    bad[3] ^= 0x40
    frames = [{"data": a, "lead": b35 + 2},
              {"data": b, "lead": b35 + 0.5, "gaps": {3: b15 - 1.0}},      # a gap under t1.5: good
              {"data": bad, "lead": b35 + 3},                               # CRC error
              {"data": b, "lead": b35 + 3, "gaps": {4: b15 + 2.0}},        # over t1.5, under t3.5: flagged
              {"data": a, "lead": b35 + 3},
              {"data": a, "lead": b35 + 3, "bad_stop": 7},
              {"data": a, "lead": b35 + 3, "gaps": {7: 1.0}}] + \
             ([{"data": a, "lead": b35 + 3, "bad_par": 2}] if parity else []) + [{"data": b, "lead": b35 + 3}]
    s = mb_wire(bit, c.cycle + 40, parity, frames, rate, stop)
    got = rx_feed(c, s, int((b35 + 6) * bit) + 200)
    res = ul.modbus_parse(got)
    want = [(True, a[:-2]), (True, b[:-2]), (False, bad), (False, b), (True, a[:-2]), (False, a), (True, a[:-2])] + \
           ([(False, a)] if parity else []) + [(True, b[:-2])]
    assert res == want, res
    assert got.count(("ev", 6)) == 1


@pytest.mark.slow
def test_gap_modbus_split_at_t35():
    # a frame cut by a gap over t3.5: two bad frames
    import uart_layers as ul
    c = boot(prog("uart_gap", MODBUS=1, BAUD=19200, PARITY=1), 0)
    a = mb_adu([2, 4, 0, 1, 0, 1])
    s = mb_wire(50e6 / 19200, c.cycle + 40, 1, [{"data": a, "gaps": {4: 40.0}}])
    got = rx_feed(c, s, 50 * 2604)
    assert ul.modbus_parse(got) == [(False, a[:4]), (False, a[4:])], got


def test_gap_modbus_short():
    # the gap rules at a raised rate with shortened t1.5 / t3.5 (17.5 / 38 bit): good, bad CRC, t1.5 violation
    import uart_layers as ul
    c = boot(prog("uart_gap", MODBUS=1, PARITY=1, BAUD=1000000, C15=875, C35=1900), 1)
    a = mb_adu([1, 3, 0, 0, 0, 10])
    bad = list(a)
    bad[2] ^= 0x04
    s = mb_wire(50, c.cycle + 40, 1, [{"data": a}, {"data": bad}, {"data": a, "gaps": {4: 24.0}},
                                      {"data": a, "gaps": {4: 15.0}}])
    got = ul.modbus_parse(rx_feed(c, s, 45 * 50))
    assert [g for g, _ in got] == [True, False, False, True] and got[0][1] == a[:-2], got


@pytest.mark.parametrize("modbus,slot,bits", [(0, 0, 400), (1, 1, 400), (0, 2, 10), (1, 3, 60)])
def test_gap_line_stuck_low(modbus, slot, bits):
    # a long break or a cable fault: one 0x00 + framing event, the gap is timed from the release
    defs = dict(MODBUS=1, PARITY=1, C15=875, C35=1900) if modbus else dict(IDLEB=12)
    c = boot(prog("uart_gap", BAUD=1000000, **defs), slot)
    t0 = c.cycle + 40
    release = t0 + bits * 50
    ed = [(t0, 0), (release, 1)]
    simulate(c, int(release + 100 * 50 - c.cycle), lambda t, ch: (8 | level_at(ed, t, 1) << 7, 0))
    end = ("ev", 5 if modbus else 3)
    assert bytes_of(c, 1) == [0, ("ev", 1), end] and c.eng[1].ovr == 0, bytes_of(c, 1)[:8]
    assert [t for t, v in c.host_out[1] if v == 0x100 | end[1]][0] > release
    s = Seg(50, c.cycle + 40, int(modbus))
    a = mb_adu([1, 3, 0, 0, 0, 10])
    for v in a:
        s.char(v)
    n = len(c.host_out[1])
    simulate(c, int(s.t + 60 * 50 - c.cycle), lambda t, ch: (8 | s.level(t) << 7, 0))
    assert bytes_of(c, 1)[n:] == a + [("ev", 4 if modbus else 3)], bytes_of(c, 1)[n:]


@pytest.mark.parametrize("gap,good", [(16.2, True), (16.45, True), (18.0, False)])
def test_gap_modbus_two_stop_bits(gap, good):
    # 8N2: t1.5 is counted from the end of the second stop bit
    import uart_layers as ul
    bit = 50e6 / 19200
    c = boot(prog("uart_gap", MODBUS=1, BAUD=19200, STOP2=1), 1)
    a = mb_adu([7, 3])
    s = mb_wire(bit, c.cycle + 40, 0, [{"data": a, "gaps": {2: gap}}], stop=2)
    got = ul.modbus_parse(rx_feed(c, s, int(45 * bit)))
    assert [g for g, _ in got] == [good], (gap, got)


# ---------------- 6.12 DMX receive / break by length: uart_brk.s
@pytest.mark.parametrize("baud,brkb,parity,slot,rate", [(250000, 22, 0, 0, 1.0), (250000, 22, 0, 1, 1.02),
                                                        pytest.param(19200, 11, 0, 2, 0.98, marks=pytest.mark.slow),
                                                        (500000, 13, 1, 3, 0.98),
                                                        (2272727, 22, 0, 1, 1.02)])
def test_brk_threshold(baud, brkb, parity, slot, rate):
    bit = 50e6 / baud
    c = boot(prog("uart_brk", BAUD=baud, BRKB=brkb, PARITY=parity), slot)
    s = Seg(bit, c.cycle + 40, parity, rate)
    want = []

    def low(nbits):
        s.t += 2 * bit
        s.ed += [(s.t, 0), (s.t + nbits * bit, 1)]
        s.t += nbits * bit + 2 * bit
    s.char(0x00).char(0x5A, stop=2)
    want += [0x00, 0x5A]
    low(brkb + 0.2)                       # just long enough
    want += [("ev", 3)]
    s.char(0x00).char(0xFF)
    want += [0x00, 0xFF]
    low(brkb - 1.4)                       # too short: a bad character 0x00
    want += [0x00, ("ev", 1)]
    low(4 * brkb)
    want += [("ev", 3)]
    s.char(0x81).char(0x42, bad_stop=True)
    want += [0x81, 0x42, ("ev", 1)]
    s.char(0x24, gap=3)
    want += [0x24]
    assert rx_feed(c, s, 40 * bit) == want, bytes_of(c, 1)


@pytest.mark.parametrize("queued,late,slot", [(4, 1.0, 0), (4, 2.5, 1), (2, 1.0, 2), (4, -1.0, 3)])
def test_brk_event_blocked(queued, late, slot):
    # the host drains `late` bits after the break end (MAB 3 bits): the start code must not be lost
    bit = 200
    c = boot(prog("uart_brk", BAUD=250000), slot)
    s = Seg(bit, c.cycle + 40)
    for v in range(1, queued + 1):
        s.char(v, stop=2)
    s.t += 2 * bit
    s.ed += [(s.t, 0), (s.t + 25 * bit, 1)]
    rise = s.t + 25 * bit
    s.t = rise + 3 * bit
    for v in (0x00, 0x00, 0x22, 0x33):
        s.char(v, stop=2)

    def inp(t, ch):
        ch.tx_block[1] = t < rise + late * bit
        return 8 | s.level(t) << 7, 0

    simulate(c, int(s.t + 40 * bit - c.cycle), inp)
    assert bytes_of(c, 1) == list(range(1, queued + 1)) + [("ev", 3), 0x00, 0x00, 0x22, 0x33]
    assert c.eng[1].ovr == (queued == 4), "OVR marks a break that found the FIFO full"


@pytest.mark.slow
def test_dmx_loopback():
    # uart_frm (E0, DMX preset) -> uart_brk (E1) on one chip: two packets, start code and slots
    import uart_layers as ul
    img = assemble_two("uart_frm", "uart_brk", {"BAUD": 250000, "STOP2": 1, "MAB": 3}, {"BAUD": 250000})
    c = boot(img, 0)
    slots = [(7 * k) & 255 for k in range(48)]
    c.host_in[0] += ul.dmx_packet(slots) + ul.dmx_packet(slots[::-1], 0xCC)
    simulate(c, 200 * 11 * 110, lambda t, ch: (8 | (ch.uo & 1) << 7, 0))
    assert ul.dmx_parse([v for _, v in c.host_out[1]]) == [(0, slots), (0xCC, slots[::-1])]
    assert c.eng[0].ovr == 0 and c.eng[1].ovr == 0


# ---------------- 6.2 nine-bit multidrop: uart_md.s
def ninth(vals):
    return [(v, a) for v, a in vals]


@pytest.mark.parametrize("addr,bcast,baud,slot,rate", [(0x42, 1, 1000000, 0, 1.0), (0x00, 0, 115200, 1, 1.02),
                                                       (0xFF, 1, 1063829, 2, 0.98), (0x7E, 0, 921600, 3, 0.98)])
def test_md_address_match(addr, bcast, baud, slot, rate):
    bit = 50e6 / baud
    r = random.Random(addr * 7 + slot)
    other = [a for a in (0x01, 0x43, 0x80) if a != addr]
    stream, want, sel = [(0x33, 0), (addr, 0)], [], False            # data before any address: ignored
    for k in range(12):
        a = r.choice((addr, addr, 0x00, other[0], other[1]))
        stream.append((a, 1))
        sel = a == addr or (bcast and a == 0)
        if sel:
            want += [("ev", 4), a]
        for _ in range(r.randint(0, 4)):
            d = r.choice((addr, 0x00, r.getrandbits(8)))             # data equal to the address does not select
            stream.append((d, 0))
            if sel:
                want.append(d)
    c = boot(prog("uart_md", ADDR=addr, BCAST=bcast, BAUD=baud), slot)
    s = UartSender(bit * rate, [d | m << 8 for d, m in stream], dbits=9, t0=c.cycle + 40)
    simulate(c, int(s.end) + 200, lambda t, ch: (8 | s.level(t) << 7, 0))
    assert bytes_of(c, 1) == want and c.eng[1].ovr == 0, (bytes_of(c, 1), want)


def test_md_framing_error():
    c = boot(prog("uart_md", ADDR=5), 0)
    s = UartSender(50, [0x105, 0x11, 0x22, 0x109, 0x33, 0x105, 0x44], dbits=9, t0=c.cycle + 40, gap=100,
                   bad_stop=(2, 4))
    simulate(c, int(s.end) + 200, lambda t, ch: (8 | s.level(t) << 7, 0))
    assert bytes_of(c, 1) == [("ev", 4), 0x05, 0x11, 0x22, ("ev", 1), ("ev", 4), 0x05, 0x44]


# ---------------- 6.7 three-sample majority: uart_maj.s
def maj_run(s, slot, extra=400, spikes=(), **defs):
    c = boot(prog("uart_maj", **defs), slot)

    def inputs(t, ch):
        v = s.level(t)
        if any(a <= t < b for a, b in spikes):
            v ^= 1
        return 8 | v << 7, 0
    simulate(c, int(s.end if hasattr(s, "end") else s.t) + extra - c.cycle, inputs)
    assert c.eng[1].ovr == 0 and not c.eng[1].trap
    return bytes_of(c, 1)


@pytest.mark.parametrize("defs,slot,rate", [({"BAUD": 115200}, 0, 1.02), ({"BAUD": 500000}, 1, 0.98),
                                            ({"BAUD": 460800, "PARITY": 1}, 2, 1.0),
                                            ({"BAUD": 230400, "DBITS": 7, "PARITY": 2}, 3, 0.98),
                                            ({"BAUD": 115200, "DBITS": 5}, 1, 1.02)])
def test_maj_clean(defs, slot, rate):
    db, par = defs.get("DBITS", 8), defs.get("PARITY", 0)
    bit = 50e6 / defs["BAUD"]
    vals = [v & ((1 << db) - 1) for v in (0x00, 0xFF, 0x55, 0xAA, 0x13, 0x80)]
    s = UartSender(bit * rate, vals, dbits=db, parity=par, t0=200)
    assert maj_run(s, slot, **defs) == vals


@pytest.mark.parametrize("defs,slot", [({"BAUD": 115200}, 0), ({"BAUD": 500000}, 2), ({"BAUD": 115200, "PARITY": 1}, 3)])
def test_maj_noise(defs, slot):
    # one disturbed sample per hit bit: byte correct, evt 5 on exactly the hit characters
    par = defs.get("PARITY", 0)
    bit = 50e6 / defs["BAUD"]
    bit_clk = 50000000 // defs["BAUD"]
    delta = max(bit_clk // 16, 12)
    vals = [0x00, 0xFF, 0x5A, 0xC3, 0x3C, 0x81, 0x18, 0xE7]
    s = UartSender(bit, vals, parity=par, t0=200, gap=2 * bit)
    r = random.Random(slot)
    spikes, hit = [], {1: [-1], 2: [0], 4: [1], 5: [-1, 0, 1], 7: [1]}
    width = delta - 3
    for k, offs in hit.items():
        nb = [r.randrange(8)] if len(offs) == 1 else [1, 6]
        for b, o in zip(nb, offs if len(offs) == 1 else (-1, 1)):
            mid = s.starts[k] + (1.5 + b) * bit + o * delta + 3
            spikes.append((mid - width / 2, mid + width / 2))
    got = maj_run(s, slot, spikes=spikes, **defs)
    want = []
    for k, v in enumerate(vals):
        want += [v] + ([("ev", 5)] if k in hit else [])
    assert got == want, (got, want)


def test_maj_errors():
    bit = 50e6 / 115200
    s = UartSender(bit, [0x41, 0x42, 0x43, 0x44], parity=1, t0=200, gap=3 * bit, bad_stop=(1,), bad_parity=(2,))
    s.edges.insert(0, (60.0, 0))                       # a glitch before the first start: rejected at the start sample
    s.edges.insert(1, (90.0, 1))
    assert maj_run(s, 0, PARITY=1, BAUD=115200) == [0x41, 0x42, ("ev", 1), 0x43, ("ev", 2), 0x44]


# ---------------- 6.3 half duplex, 6.14 SDI-12: uart_hd.s
class Wire1:
    # one wire in logical levels: the chip's pad (od or push-pull / released, optionally inverted) and a partner
    def __init__(self, od=True, inv=False, pin=4):
        self.od, self.inv, self.pin = od, inv, pin
        self.ed, self.hist = [], []
        self.force = []                                  # (from, to, logical level) partner overrides

    def chip(self, c):
        # logical level the chip drives, or None
        oe = c.uio_oe >> self.pin & 1
        if not oe:
            return None
        return (c.uio_out >> self.pin & 1) ^ self.inv

    def level(self, t, c):
        drv = self.chip(c)
        p = level_at(self.ed, t, 1)
        for a, b, v in self.force:
            if a <= t < b:
                p = v
        if drv is None:
            return p
        v = drv & p                                      # logical wired-AND (a partner space wins)
        if not self.hist or self.hist[-1][1] != (drv, v):
            self.hist.append((t, (drv, v)))
        return v

    def inputs(self, t, c):
        lv = self.level(t, c) ^ self.inv
        return 8, 0xFF & ~(1 << self.pin) | lv << self.pin


def wire_changes(c, od, inv, pin=4):
    # logical level of the wire as the chip alone drives it: released = 1
    return [x for x in changes(c, lambda uo, out, oe: ((out >> pin & 1) ^ inv) if oe >> pin & 1 else 1, 1)
            if x[0] > 10]


SDI = {"BAUD": 1200, "DBITS": 7, "PARITY": 1, "INV": 1, "OD": 0, "MARKB": 10}


@pytest.mark.parametrize("defs,slot", [({"BAUD": 115200}, 0), ({"BAUD": 1000000, "PARITY": 1}, 1),
                                       ({"BAUD": 460800, "DBITS": 7, "PARITY": 2}, 2),
                                       ({"BAUD": 230400, "OD": 0, "INV": 1, "MARKB": 3}, 3),
                                       ({"BAUD": 460800, "PIN2": 1}, 1)])
def test_hd_turnaround(defs, slot):
    import uart_layers as ul
    db, par = defs.get("DBITS", 8), defs.get("PARITY", 0)
    od, inv = defs.get("OD", 1), defs.get("INV", 0)
    pin = 7 if defs.get("PIN2") else 4
    bit = 50e6 / defs["BAUD"]
    mask = (1 << db) - 1
    tx = [v & mask for v in (0x55, 0x00, 0xFF, 0xA7, 0x31)]
    rx = [v & mask for v in (0x12, 0xFF, 0x00, 0x6C)]
    c = boot(prog("uart_hd", **defs), slot)
    simulate(c, 30)
    w = Wire1(od, inv, pin)
    c.host_in[0] += ul.frm_hd(tx, 0)
    simulate(c, int(bit * 13 * (len(tx) + 2)), w.inputs)
    n = len(wire_changes(c, od, inv, pin))
    it = line_items(wire_changes(c, od, inv, pin), bit, db, par)
    assert [x[2] for x in it] == tx and all(x[4] and par_ok(x[2], x[3], par) for x in it), it
    assert bytes_of(c, 0) == [("ev", 6)] and not c.uio_oe >> pin & 1          # released, own frame not returned
    s = UartSender(bit * 1.015, rx, dbits=db, parity=par, t0=c.cycle + 3 * bit)
    w.ed = s.edges
    simulate(c, int(s.end - c.cycle + 3 * bit), w.inputs)
    assert bytes_of(c, 0)[1:] == rx and len(wire_changes(c, od, inv, pin)) == n  # silent while receiving
    # a frame queued while the partner is sending starts after that character
    s = UartSender(bit, [rx[0]], dbits=db, parity=par, t0=c.cycle + 2 * bit)
    w.ed = s.edges
    simulate(c, int(s.starts[0] + 4 * bit - c.cycle), w.inputs)
    c.host_in[0] += ul.frm_hd([tx[3]], 0)
    simulate(c, int(30 * bit), w.inputs)
    assert bytes_of(c, 0)[5:] == [rx[0], ("ev", 6)], bytes_of(c, 0)
    assert c.eng[0].ovr == 0 and not c.eng[0].trap and not c.uio_oe & ~(1 << pin) & 0xFF & 0xF0


@pytest.mark.parametrize("defs,slot,at", [({"BAUD": 115200}, 0, (1, 3.5)), ({"BAUD": 115200, "PARITY": 1}, 1, (0, 9.5)),
                                          ({"BAUD": 1000000}, 2, (2, 9.5)), ({"BAUD": 115200}, 3, (3, 5.5))])
def test_hd_collision(defs, slot, at):
    # another driver pulls the wire low in bit `at` of the frame: evt 5, released, rest dropped, then usable again
    import uart_layers as ul
    par = defs.get("PARITY", 0)
    bit = 50e6 / defs["BAUD"]
    frame = (10 + (par > 0)) * bit
    c = boot(prog("uart_hd", **defs), slot)
    simulate(c, 30)
    w = Wire1()
    data = [0x7F] * 5
    c.host_in[0] += ul.frm_hd(data, 0)
    simulate(c, int(bit), w.inputs, until=lambda ch: ch.uio_oe >> 4 & 1)
    st = [x for x in wire_changes(c, 1, 0) if x[1] == 0]
    simulate(c, int(2 * bit), w.inputs, until=lambda ch: bool([x for x in wire_changes(ch, 1, 0) if x[1] == 0]))
    t0 = [x for x in wire_changes(c, 1, 0) if x[1] == 0][0][0]
    k, b = at
    w.force = [(t0 + k * frame + (b - 0.4) * bit, t0 + k * frame + (b + 0.4) * bit, 0)]
    simulate(c, int(8 * frame), w.inputs)
    got = bytes_of(c, 0)
    assert got[0] == ("ev", 5) and not c.uio_oe >> 4 & 1, got
    falls = [x for x in wire_changes(c, 1, 0) if x[1] == 0]
    assert max(x[0] for x in falls) < t0 + (k + 1) * frame, falls
    assert not c.host_in[0] and c.eng[0].ovr == 0
    c.host_in[0] += ul.frm_hd([0x5A], 0)
    simulate(c, int(3 * frame), w.inputs)
    assert bytes_of(c, 0)[-1] == ("ev", 6)


@pytest.mark.slow
@pytest.mark.parametrize("baud", [19200, 1200])
def test_hd_sdi12(baud):
    # recorder command (break, marking, 7E1 inverted, push-pull, released afterwards) and the sensor's reply;
    # 19200: the same bit counts at a 16 x rate, so the times scale by 1200 / baud
    import uart_layers as ul
    bit, k = 50e6 / baud, 1200.0 / baud
    c = boot(prog("uart_hd", **dict(SDI, BAUD=baud)), 0)
    simulate(c, 30)
    w = Wire1(od=False, inv=True)
    c.host_in[0] += ul.sdi_command("0M!")
    simulate(c, int(bit * 70), w.inputs, until=lambda ch: len(ch.host_out[0]) == 1)
    ch = wire_changes(c, 0, 1)
    it = line_items(ch, bit, 7, 1)
    assert it[0][0] == "brk" and it[0][2] >= 12e-3 * 50e6 * k              # spacing >= 12 ms
    assert it[1][1] - it[0][1] - it[0][2] >= 8.33e-3 * 50e6 * k - 2        # marking >= 8.33 ms
    assert "".join(chr(x[2]) for x in it[1:]) == "0M!" and all(x[4] and par_ok(x[2], x[3], 1) for x in it[1:])
    off = [x for x in changes(c, lambda uo, a, oe: oe >> 4 & 1, 0)][-1]
    end = it[-1][1] + 10 * bit
    assert off[1] == 0 and end - 2 <= off[0] <= end + 7.5e-3 * 50e6 * k    # relinquished within 7.5 ms
    reply = [ord(x) for x in "00352\r\n"]
    s = UartSender(bit * 0.99, reply, dbits=7, parity=1, t0=c.cycle + 9e-3 * 50e6 * k)
    w.ed = s.edges
    simulate(c, int(s.end - c.cycle + 2 * bit), w.inputs)
    assert ul.sdi_text(bytes_of(c, 0)) == "00352\r\n"
    # sensor side: a break arrives as 0x00 + framing event
    w.ed = [(c.cycle + 100, 0), (c.cycle + 100 + 12e-3 * 50e6 * k, 1)]
    simulate(c, int(20e-3 * 50e6 * k), w.inputs)
    assert bytes_of(c, 0)[-2:] == [0x00, ("ev", 1)]
    assert c.eng[0].ovr == 0 and not c.eng[0].trap


# ---------------- 6.9 IrDA SIR: irda_tx.s, irda_rx.s
def sir_decode(ch, bit, width):
    # changes of the pulse line (idle 0) -> characters [(start, value, stop_clean)]; pulse widths checked
    pulses = [(a[0], b[0] - a[0]) for a, b in zip(ch[::2], ch[1::2]) if a[1] == 1]
    assert len(pulses) * 2 == len(ch) and all(abs(w - width) <= 1.01 for _, w in pulses), (width, pulses[:6])
    out, k = [], 0
    while k < len(pulses):
        t0 = pulses[k][0]
        k += 1
        v, stop = 0xFF, True
        while k < len(pulses) and pulses[k][0] < t0 + 9.5 * bit:
            n = round((pulses[k][0] - t0) / bit)
            assert abs(pulses[k][0] - t0 - n * bit) <= 2, (pulses[k][0] - t0, bit)
            if n <= 8:
                v &= ~(1 << (n - 1))
            else:
                stop = False
            k += 1
        out.append((t0, v, stop))
    return out


def sir_edges(vals, bit, t0, width, r=None, jitter=0.0, gap=0.0, stop_pulse=()):
    # receive-side pulse train: [(time, line level)] with the pulse high
    ed, t = [], t0
    for k, v in enumerate(vals):
        slots = [0] + [i + 1 for i in range(8) if not v >> i & 1] + ([9] if k in stop_pulse else [])
        for s in slots:
            a = t + s * bit + (r.uniform(-jitter, jitter) if r and s else 0)
            ed += [(a, 1), (a + width, 0)]
        t += (10 + gap) * bit
    return ed, t


@pytest.mark.parametrize("baud,slot", [(115200, 0), pytest.param(9600, 1, marks=pytest.mark.slow), (57600, 2), (1562500, 3)])
def test_irda_tx(baud, slot):
    bit = 50e6 / baud
    vals = [0x55, 0x00, 0xFF, 0x13, 0x80]
    c = boot(prog("irda_tx", BAUD=baud), slot)
    simulate(c, 25)
    c.host_in[0] += vals
    simulate(c, int(bit * 10 * 6.5))
    ch = changes(c, lambda uo, a, b: uo & 1, 0)
    dec = sir_decode([x for x in ch if x[0] > 25], bit, (50000000 // baud * 3 + 8) // 16)
    assert [d[1] for d in dec] == vals and all(d[2] for d in dec), dec
    st = [d[0] for d in dec]
    assert all(abs(b - a - 10 * bit) <= 1.5 for a, b in zip(st, st[1:])), st
    assert c.eng[0].ovr == 0


@pytest.mark.parametrize("baud,slot,rate,fixed", [(115200, 0, 1.02, False), (115200, 1, 0.98, True),
                                                  pytest.param(9600, 2, 1.0, True, marks=pytest.mark.slow),
                                                  (1000000, 3, 1.02, False)])
def test_irda_rx(baud, slot, rate, fixed):
    bit = 50e6 / baud
    r = random.Random(slot + 5)
    width = 80.0 if fixed else bit * rate * 3 / 16            # 1.6 us or 3/16
    vals = [0xFF, 0x00, 0x55, 0xAA] + [r.getrandbits(8) for _ in range(6)]
    c = boot(prog("irda_rx", BAUD=baud), slot)
    ed, end = sir_edges(vals, bit * rate, c.cycle + 40, width, r, jitter=bit * 0.08, stop_pulse=(5,))
    ed = [(c.cycle + 12.3, 1), (c.cycle + 13.9, 0)] + ed                  # a short glitch first
    got = rx_feed_inv(c, ed, int(end + 3 * bit))
    want = []
    for k, v in enumerate(vals):
        want += [v] + ([("ev", 1)] if k == 5 else [])
    assert got == want, (got, want)


def rx_feed_inv(c, ed, end):
    # pulse-high edge list, driven active low on ui_in[7]
    simulate(c, int(end - c.cycle), lambda t, ch: (8 | (1 - level_at(ed, t, 0)) << 7, 0))
    assert c.eng[1].ovr == 0 and not c.eng[1].trap
    return bytes_of(c, 1)


@pytest.mark.parametrize("baud", [115200, 1000000])
@pytest.mark.parametrize("win", [0, 3, 9])
def test_irda_rx_bounce(baud, win):
    # two RXD falls 1..8 clk apart (a bouncing pulse) in the start, a data or the stop window
    bit = 50e6 / baud
    want = {0: [0xFF], 3: [0xFB], 9: [0xFF, ("ev", 1)]}[win] + [0x55, 0xA3, 0x00]
    for g in (1, 2, 3, 4, 6, 8):
        for ph in range(4):
            c = boot(prog("irda_rx", BAUD=baud), ph)
            ed, end = sir_edges([0xFF], bit, c.cycle + 40, bit * 3 / 16)
            s = c.cycle + 40 + win * bit - (4 * g if win == 0 else 0)
            ed = sorted(ed + [(s, 1), (s + g, 0), (s + 2 * g, 1), (s + 3 * g, 0)])
            e2, end2 = sir_edges([0x55, 0xA3, 0x00], bit, end + 5 * bit, bit * 3 / 16)
            simulate(c, int(end2 + 5 * bit - c.cycle), lambda t, ch, e=ed + e2: (8 | (1 - level_at(e, t, 0)) << 7, 0))
            got = bytes_of(c, 1)
            # before the start pulse a spike may cost that character (glitch rule); the next ones must arrive
            assert (got == want or (win == 0 and got[-3:] == want[1:])) and not c.eng[1].trap, (g, ph, got)


@pytest.mark.parametrize("rate", [0.98, 1.02])
def test_irda_stop_pulse_at_max_rate(rate):
    # 1 Mbaud, sender +-2 % and jitter, back to back: every stop-bit pulse is flagged and no byte or start is lost
    for ph in range(4):
        r = random.Random(ph)
        vals = [0x6A, 0x00, 0xFF, 0x0E, 0xA6, 0x80] * 3
        stop = tuple(range(0, len(vals), 2))
        c = boot(prog("irda_rx", BAUD=1000000), ph)
        ed, end = sir_edges(vals, 50 * rate, c.cycle + 40, 7.0, r, jitter=3.0, stop_pulse=stop)
        got = rx_feed_inv(c, ed, int(end + 150))
        assert got == [x for k, v in enumerate(vals) for x in [v] + ([("ev", 1)] if k in stop else [])], (ph, got)


def test_irda_loopback():
    img = assemble_two("irda_tx", "irda_rx", {}, {"INV": 1})
    c = boot(img, 1)
    vals = [(31 * k + 7) & 255 for k in range(16)]
    c.host_in[0] += vals
    simulate(c, 434 * 10 * 19, lambda t, ch: (8 | (ch.uo & 1) << 7, 0))
    assert bytes_of(c, 1) == vals and c.eng[0].ovr == 0 and c.eng[1].ovr == 0


# ---------------- 6.10 LIN responder: lin_resp.s
def ref_lin_sum(data, preset=0):
    s = sum(data) + preset
    while s > 255:
        s = (s & 255) + (s >> 8)
    return 255 - s


class LinBus:
    # the controller's drive of the bus; RXD = controller AND the chip's TXD (the transceiver echoes)
    def __init__(self, bit, t0):
        self.bit, self.t, self.ed = bit, t0, []

    def low(self, n, after=1.0):
        self.ed += [(self.t, 0), (self.t + n * self.bit, 1)]
        self.t += (n + after) * self.bit
        return self

    def byte(self, v, gap=0.0, bad_stop=False):
        self.t += gap * self.bit
        for x in [0] + [v >> i & 1 for i in range(8)] + [0 if bad_stop else 1]:
            self.ed.append((self.t, x))
            self.t += self.bit
        self.ed.append((self.t, 1))
        return self

    def wait(self, n):
        self.t += n * self.bit
        return self


def lin_run(c, bus, extra):
    def inputs(t, ch):
        return 8 | (level_at(bus.ed, t, 1) & ch.uo & 1) << 7, 0
    simulate(c, int(bus.t + extra - c.cycle), inputs)
    assert c.eng[1].ovr == 0 and not c.eng[1].trap, c.eng[1].ovr


@pytest.mark.parametrize("baud,slot,rate,rsp", [pytest.param(19200, 0, 1.0, 1, marks=pytest.mark.slow),
                                                pytest.param(19200, 1, 1.015, 3, marks=pytest.mark.slow),
                                                (115200, 2, 0.99, 1), (125000, 3, 1.01, 2)])
def test_lin_responder(baud, slot, rate, rsp):
    import uart_layers as ul
    bit = 50e6 / baud
    img = prog("lin_resp", BAUD=baud, RSP=rsp)
    c = boot(img, slot)
    pub = {0x10: ([0x4A, 0x55, 0x93, 0xE5], False), 0x3D: ([1, 2, 3, 4, 5, 6, 7, 8], True), 0x22: ([0x99], False)}
    words = ul.lin_records([(f, d, cl) for f, (d, cl) in pub.items()])
    for k, w in enumerate(words):
        c.mem[372 + k] = w
    pid = {f: ul.lin_pid(f) for f in (0x10, 0x3D, 0x22, 0x05)}
    bus = LinBus(bit * rate, c.cycle + 40)
    bus.byte(0x33, 2)                                                      # noise before any break: ignored
    bus.low(13).byte(0x55).byte(pid[0x10], 0.5)
    t_pid = bus.t
    bus.wait(75)
    other = [0x21, 0x43]
    bus.low(18, 2).byte(0x55, 0).byte(pid[0x05], 1)
    for v in other + [ref_lin_sum(other, pid[0x05])]:
        bus.byte(v, 0.3)
    bus.low(13).byte(0x55).byte(pid[0x3D]).wait(120)
    bus.low(14).byte(0x55).byte(pid[0x22] ^ 0x40).byte(0x77)                 # bad parity: not published
    bus.low(13).byte(0x54).byte(pid[0x10])                                   # bad sync
    bus.low(10, 12)                                                          # too short for a break
    bus.low(13).byte(0x55).byte(pid[0x22]).wait(40)
    lin_run(c, bus, 20 * bit)
    got = ul.lin_parse(bytes_of(c, 1))
    sent = [("sent",)]
    fwd = ("frame", pid[0x05], other + [ref_lin_sum(other, pid[0x05])])
    assert got[:3] == [("sent",), fwd, ("sent",)], got
    assert got[3] == ("frame", pid[0x22] ^ 0x40, [0x77]) and ("sync_error",) in got and got[-1] == ("sent",), got
    assert ul.lin_pid_check(got[3][1]) is None
    tx = line_items(line_of(c), bit)
    chars = [x for x in tx if x[0] == "ch"]
    want = []
    for f in (0x10, 0x3D, 0x22):
        d, classic = pub[f]
        want += d + [ref_lin_sum(d, 0 if classic or f >= 60 else pid[f])]
    assert [x[2] for x in chars] == want and all(x[4] for x in chars), (chars, want)
    d = chars[0][1] - t_pid                                                # response space after the PID stop bit
    assert (rsp + 0.3) * bit <= d <= (rsp + 0.6) * bit + 150, (d, bit)
    st = [x[1] for x in chars[:5]]
    assert all(b - a <= 10 * 50e6 / baud + 2 for a, b in zip(st, st[1:]))


def test_lin_framing_error_and_empty_table():
    import uart_layers as ul
    bit = 400
    c = boot(prog("lin_resp", BAUD=125000), 0)
    bus = LinBus(bit, c.cycle + 40)
    bus.low(13).byte(0x55).byte(ul.lin_pid(1)).byte(0x12).byte(0x34, bad_stop=True).wait(3).byte(0x56)
    bus.low(13).byte(0x55, 0).byte(ul.lin_pid(2), bad_stop=True).wait(3).byte(0x57)
    lin_run(c, bus, 30 * bit)
    assert bytes_of(c, 1) == [("ev", 2), 0xC1, 0x12, 0x34, ("ev", 1), 0x56, ("ev", 4)], bytes_of(c, 1)
    assert line_of(c) == []


def lin_once(slot, drive, extra=20, bit=400):
    import uart_layers as ul
    c = boot(prog("lin_resp", BAUD=125000), slot)
    for k, w in enumerate(ul.lin_records([(1, [9, 8])])):
        c.mem[372 + k] = w
    bus = LinBus(bit, c.cycle + 40)
    drive(bus, ul.lin_pid(1))
    lin_run(c, bus, extra * bit)
    return c, ul.lin_parse(bytes_of(c, 1))


@pytest.mark.parametrize("abort,slot", [("break", 0), ("sync", 1), ("pid", 2)])
def test_lin_aborted_header(abort, slot):
    # a break in any header state restarts the header: no following frame is lost
    def drive(bus, pid):
        bus.low(13)
        if abort != "break":
            bus.byte(0x55)
        if abort == "pid":
            bus.t += 2 * bus.bit
            for k in range(4):                          # the identifier is cut after 3 data bits by the next break
                bus.ed.append((bus.t + k * bus.bit, pid >> (k - 1) & 1 if k else 0))
            bus.t += 4 * bus.bit
        else:
            bus.wait(40)
        for _ in range(3):
            bus.low(13).byte(0x55).byte(pid).wait(50)
    _, got = lin_once(slot, drive)
    if abort == "pid":                                  # cut mid-byte: the header after the cut one must work
        assert got[-2:] == [("sent",)] * 2, got
    else:
        assert got == [("sync_error",)] + [("sent",)] * 3, got


@pytest.mark.parametrize("length,rate,seen", [(11.0, 0.98, True), (11.0, 1.0, True), (11.4, 1.02, True),
                                              (10.2, 1.0, False)])
def test_lin_break_length(length, rate, seen):
    for slot in range(4):
        def drive(bus, pid):
            bus.bit *= rate
            bus.low(length).byte(0x55).byte(pid).wait(50)
        _, got = lin_once(slot, drive)
        assert got == ([("sent",)] if seen else []), (slot, got)


@pytest.mark.parametrize("cuts,slot", [((3, 7.5, 22, 55), 0), ((88.5, 91.25, 93), 1),
                                       pytest.param(tuple(k * 3.75 + 1.5 for k in range(25)), 2, marks=pytest.mark.slow)])
def test_lin_break_during_response(cuts, slot):
    # a new break and header while 9 response bytes are being sent: release at the next stop bit, answer the new one
    import uart_layers as ul
    bit = 400
    for cut in cuts:
        c = boot(prog("lin_resp", BAUD=125000), slot)
        for k, w in enumerate(ul.lin_records([(1, list(range(1, 9))), (2, [7])])):
            c.mem[372 + k] = w
        bus = LinBus(bit, c.cycle + 40)
        bus.low(13).byte(0x55).byte(ul.lin_pid(1))
        bus.t += cut * bit
        new = bus.t
        bus.low(13).byte(0x55).byte(ul.lin_pid(2)).wait(45)
        lin_run(c, bus, 10 * bit)
        got = ul.lin_parse(bytes_of(c, 1))
        assert got in ([("bit_error",), ("sent",)], [("sent",), ("sent",)]), (cut, got)
        after = [x for x in line_items(line_of(c), bit) if x[0] == "ch" and x[1] > new + 13 * bit]
        assert [x[2] for x in after] == [7, ref_lin_sum([7], ul.lin_pid(2))] and all(x[4] for x in after), (cut, after)


# ---------------- 6.15 ISO 7816 T=0: iso7816.s
def iso_bits(v, inverse):
    # physical levels of the 8 data bits and the parity bit (logical even parity)
    logical = [v >> i & 1 for i in range(8)]
    if inverse:
        logical = logical[::-1]
    logical.append(bin(v).count("1") & 1)
    return [1 - b for b in logical] if inverse else logical


class Card:
    # the other end of the I/O line. tx: [(value, bad_attempts)] sent when the line is ours; nak: {index: times}
    # = error signals given to the chip's characters
    def __init__(self, etu, inverse, tx=(), t0=1000.0, nak=None, give_up=4, signal=(10.5, 12.0), rate=1.0):
        self.etu, self.inv, self.nak = etu, inverse, dict(nak or {})
        self.tx, self.next, self.give_up, self.signal, self.rate = [list(x) for x in tx], t0, give_up, signal, rate
        self.ed, self.mine, self.attempts, self.seen_err = [], [], [], []
        self.rx, self.rx_st, self.rx_bits, self.low = [], None, None, []
        self.cur, self.tries, self.was_low = None, 0, False

    def drive(self, t):
        v = level_at(self.ed, t, 1)
        for a, b in self.low:
            if a <= t < b:
                v = 0
        return v

    def step(self, t, chip_low):
        e = self.etu
        fall, self.was_low = chip_low and not self.was_low, bool(chip_low)
        if self.cur is None and self.tx and t >= self.next and self.rx_st is None and not chip_low:
            v, bad = self.tx[0]
            bits = [0] + iso_bits(v, self.inv)
            if self.tries < bad:
                bits[-1] ^= 1
            b = e * self.rate
            self.ed = [(t + i * b, x) for i, x in enumerate(bits)] + [(t + 10 * b, 1)]
            self.cur = t
            self.attempts.append((t, v))
        if self.cur is not None:
            if t >= self.cur + 11 * e:                       # look for the chip's error signal
                err = bool(chip_low)
                self.seen_err.append(err)
                if err:
                    self.tries += 1
                    if self.tries >= self.give_up:
                        self.tx.pop(0)
                        self.tries = 0
                    self.next = self.cur + 14 * e
                else:
                    self.tx.pop(0)
                    self.tries = 0
                    self.next = self.cur + 12 * e
                self.cur = None
        elif self.rx_st is None:
            if fall and not any(a <= t < b for a, b in self.low):
                self.rx_st, self.rx_bits = t, []
        if self.rx_st is not None:
            n = len(self.rx_bits)
            if n < 9 and t >= self.rx_st + (n + 1.5) * e:
                self.rx_bits.append(0 if chip_low else 1)
                if len(self.rx_bits) == 9:
                    k = len(self.rx)
                    self.rx.append((self.rx_st, self.rx_bits))
                    if self.nak.get(k, 0):
                        self.low.append((self.rx_st + self.signal[0] * e, self.rx_st + self.signal[1] * e))
            if t >= self.rx_st + 11.6 * e:
                if self.nak and self.low and self.low[-1][1] > t:
                    return self.drive(t)
                self.rx_st = None
        return self.drive(t)


def card_run(c, card, n, until=None):
    log = []

    def inputs(t, ch):
        chip_low = ch.uio_oe >> 4 & 1 and not ch.uio_out >> 4 & 1
        assert not (ch.uio_oe >> 4 & 1 and ch.uio_out >> 4 & 1), "I/O driven high"
        v = card.step(t, chip_low)
        return 8, 0xEF | (0 if chip_low else v) << 4
    simulate(c, n, inputs, until=until)
    assert not c.eng[0].trap and c.eng[0].ovr == 0


def chip_lows(c):
    return changes(c, lambda uo, out, oe: 0 if (oe >> 4 & 1) and not (out >> 4 & 1) else 1, 1)


@pytest.mark.parametrize("baud,inv,slot,rate", [(115200, 0, 0, 1.0), (115200, 1, 1, 1.015), pytest.param(9600, 0, 2, 0.99, marks=pytest.mark.slow),
                                                (806451, 1, 3, 1.0)])
def test_iso7816_receive(baud, inv, slot, rate):
    etu = 50e6 / baud
    c = boot(prog("iso7816", BAUD=baud, INVC=inv), slot)
    simulate(c, 30)
    data = [(0x3B, 0), (0x00, 2), (0xFF, 0), (0xA5, 1), (0x13, 3), (0x80, 0)]
    card = Card(etu, inv, data, t0=c.cycle + 3 * etu, rate=rate)
    card_run(c, card, int(etu * 14 * 15))
    assert bytes_of(c, 0) == [v for v, _ in data], bytes_of(c, 0)
    assert card.seen_err == [False, True, True, False, False, True, False, True, True, True, False, False]
    lows = chip_lows(c)
    sig = [(a[0], b[0]) for a, b in zip(lows[::2], lows[1::2])]
    errs = [t for (t, _), e in zip(card.attempts, card.seen_err) if e]
    assert len(sig) == len(errs)
    for (a, b), t in zip(sig, errs):                        # from 10.5 +- 0.2 etu, 1 to 2 etu long
        assert 10.3 * etu <= a - t <= 10.7 * etu + 8 and etu <= b - a <= 2 * etu, ((a - t) / etu, (b - a) / etu)


def test_iso7816_receive_bounded():
    # a card that keeps sending a bad character: 3 error signals, then evt 8 and no signal; recovery afterwards
    etu = 50e6 / 115200
    c = boot(prog("iso7816", BAUD=115200), 0)
    simulate(c, 30)
    card = Card(etu, 0, [(0x11, 9), (0x22, 0)], t0=c.cycle + 3 * etu, give_up=4)
    card_run(c, card, int(etu * 14 * 8))
    assert card.seen_err == [True, True, True, False, False], card.seen_err
    assert bytes_of(c, 0) == [("ev", 8), 0x22]


@pytest.mark.parametrize("baud,inv,slot,signal", [(115200, 0, 0, (10.3, 11.6)), (115200, 1, 1, (10.7, 12.5)),
                                                  pytest.param(9600, 0, 2, (10.5, 12.0), marks=pytest.mark.slow),
                                                  (806451, 0, 3, (10.5, 12.0))])
def test_iso7816_transmit(baud, inv, slot, signal):
    import uart_layers as ul
    etu = 50e6 / baud
    c = boot(prog("iso7816", BAUD=baud, INVC=inv), slot)
    simulate(c, 30)
    data = [0x00, 0xA4, 0x04, 0x00, 0x02]
    card = Card(etu, inv, nak={1: 1, 3: 1, 4: 1, 5: 1}, signal=signal)
    c.host_in[0] += ul.t0_block(data)
    card_run(c, card, int(etu * 16 * 16), until=lambda ch: len(ch.host_out[0]) == 1)
    assert bytes_of(c, 0) == [("ev", 6)], bytes_of(c, 0)
    got = [b for _, b in card.rx]
    exp = []
    k = 0
    for v in data:                                          # a refused character is repeated until it passes
        while True:
            exp.append(iso_bits(v, inv))
            k += 1
            if not card.nak.get(k - 1, 0):
                break
    assert got == exp, (got, exp)
    st = [t for t, _ in card.rx]
    for i, (a, b) in enumerate(zip(st, st[1:])):
        d = (b - a) / etu
        assert (d >= 12.99 if card.nak.get(i) else 11.99 <= d <= 12.05), (i, d)


@pytest.mark.parametrize("nretry,slot", [(3, 0), (1, 2)])
def test_iso7816_transmit_bounded(nretry, slot):
    import uart_layers as ul
    etu = 50e6 / 115200
    c = boot(prog("iso7816", BAUD=115200, NRETRY=nretry, GUARD=2), slot)
    simulate(c, 30)
    card = Card(etu, 0, nak={k: 1 for k in range(1, 20)})
    c.host_in[0] += ul.t0_block([0x10, 0x20, 0x30, 0x40])
    card_run(c, card, int(etu * 20 * 14))
    assert bytes_of(c, 0) == [("ev", 7)] and len(card.rx) == 1 + nretry + 1 and not c.host_in[0], len(card.rx)
    assert abs((card.rx[1][0] - card.rx[0][0]) / etu - 14) < 0.05          # GUARD = 2: 14 etu per character
    card.nak = {}
    c.host_in[0] += ul.t0_block([0x55])
    card_run(c, card, int(etu * 30))
    assert bytes_of(c, 0)[-1] == ("ev", 6) and card.rx[-1][1] == iso_bits(0x55, 0)


@pytest.mark.parametrize("invc", [0, 1])
def test_iso7816_ts_convention(invc):
    # a card of the build's convention is read; the other convention is a parity error, never a byte
    import uart_layers as ul
    etu = 50e6 / 115200
    for inverse, ts in ((0, 0x3B), (1, 0x3F)):
        c = boot(prog("iso7816", BAUD=115200, INVC=invc), 0)
        simulate(c, 30)
        card = Card(etu, inverse, [(ts, 0)], t0=c.cycle + etu)
        card_run(c, card, int(etu * 14 * 2))
        got = bytes_of(c, 0)
        assert ul.iso_ts_ok(got, invc) == (inverse == invc), (inverse, got)
        assert got == ([ts] if inverse == invc else []) and card.seen_err[0] == (inverse != invc), (got, card.seen_err)


# ---------------- 6.13 MIDI: uart_tx.s / uart_rx.s at 31250, running status on the host
MIDI_MSGS = [(0x90, 60, 100), (0x90, 64, 90), (0xF8,), (0x90, 60, 0), (0xB0, 7, 127), (0xC1, 5),
             (0xF0, 0x7E, 0x7F, 0x06, 0x01, 0xF7), (0x90, 67, 1)]
MIDI_WIRE = [0x90, 60, 100, 64, 90, 0xF8, 60, 0, 0xB0, 7, 127, 0xC1, 5, 0xF0, 0x7E, 0x7F, 0x06, 0x01, 0xF7, 0x90, 67, 1]


@pytest.mark.parametrize("slot,rate", [(0, 1.01), pytest.param(2, 0.99, marks=pytest.mark.slow)])
def test_midi(slot, rate):
    import uart_layers as ul
    enc = ul.MidiEncoder()
    wire = list(b"".join(enc.encode(m) for m in MIDI_MSGS))
    assert wire == MIDI_WIRE                                     # running status; real time leaves it alone
    bit = 50e6 / 31250
    img = prog("uart_tx", BAUD=31250)
    c = boot(img, slot)
    simulate(c, 25)
    c.host_in[0] += wire[:5]
    simulate(c, int(bit * 10 * 5.5))
    it = line_items([x for x in changes(c, lambda uo, a, b: uo & 1, 1) if x[0] > 25], bit)
    assert [x[2] for x in it] == wire[:5] and all(x[4] for x in it), it
    c = boot(prog("uart_rx", BAUD=31250), slot)
    s = UartSender(bit * rate, wire[:6], t0=c.cycle + 40)
    simulate(c, int(s.end + 2 * bit), lambda t, ch: (8 | s.level(t) << 7, 0))
    assert bytes_of(c, 1) == wire[:6]
    assert ul.MidiParser().run(wire) == MIDI_MSGS
    assert ul.MidiParser().run([5, 6, 0x80, 1, 2, 3, 4, 0xF6, 9]) == [(0x80, 1, 2), (0x80, 3, 4), (0xF6,)]


@pytest.mark.parametrize("inv,slot", [(0, 0), (1, 2)])
def test_iso7816_card_role(inv, slot):
    # the chip as the card: answer to reset, then a command header from the terminal model and the response, which
    # starts at least 16 etu after the leading edge of the last command character; a refused character is repeated
    import uart_layers as ul
    etu = 50e6 / 115200
    c = boot(prog("iso7816", BAUD=115200, INVC=inv), slot)
    simulate(c, 30)
    term = Card(etu, inv, t0=0)
    atr = [0x3B, 0x02, 0x41, 0x42]
    c.host_in[0] += ul.t0_block(atr)
    card_run(c, term, int(etu * 14 * (len(atr) + 1)))
    assert [x for _, x in term.rx] == [iso_bits(v, inv) for v in atr] and bytes_of(c, 0) == [("ev", 6)]
    head = [0x00, 0xB0, 0x00, 0x00, 0x02]
    term.tx, term.next = [[v, 0] for v in head], c.cycle + 4 * etu
    card_run(c, term, int(etu * 200), until=lambda ch: len(ch.host_out[0]) == 1 + len(head))
    assert bytes_of(c, 0)[1:] == head, bytes_of(c, 0)
    resp = [0xB0, 0x11, 0x22, 0x90, 0x00]
    term.nak = {len(atr) + 2: 1}
    c.host_in[0] += ul.t0_block(resp)
    card_run(c, term, int(etu * 14 * 8))
    got = term.rx[len(atr):]
    assert [x for _, x in got] == [iso_bits(v, inv) for v in resp[:3] + resp[2:]], got
    assert got[0][0] - term.attempts[-1][0] >= 16 * etu, (got[0][0] - term.attempts[-1][0]) / etu
    assert bytes_of(c, 0)[-1] == ("ev", 6)


# ---------------- data checks at every stated maximum rate: 4 slot phases, receivers with a sender +-2 % off
RATES = [(ph, r) for ph in range(4) for r in (0.98, 1.02)]


@pytest.mark.parametrize("bit,parity", [(29, 0), (39, 1)])
def test_max_brk(bit, parity):
    for ph, rate in RATES:
        c = boot(prog("uart_brk", BIT=bit, FRAC=0, PARITY=parity), ph)
        s = Seg(bit, c.cycle + 40, parity, rate)
        vals = [0x00, 0x55, 0xFF, 0xA3]
        for v in vals:
            s.char(v)
        s.ed += [(s.t + 2 * bit, 0), (s.t + 27 * bit, 1)]
        s.t += 30 * bit
        for v in vals:
            s.char(v)
        assert rx_feed(c, s, 20 * bit) == vals + [("ev", 3)] + vals, (ph, rate, bytes_of(c, 1))


def test_max_gap_idle():
    for ph, rate in RATES:
        c = boot(prog("uart_gap", BAUD=1724137, IDLEB=10), ph)                  # BIT 29
        s = Seg(50e6 / 1724137, c.cycle + 40, 0, rate)
        for v in (0x00, 0xFF, 0x55, 0xA3):
            s.char(v)
        s.char(0x81, gap=16)
        assert rx_feed(c, s, 30 * 29) == [0x00, 0xFF, 0x55, 0xA3, ("ev", 3), 0x81, ("ev", 3)], (ph, rate, bytes_of(c, 1))


@pytest.mark.parametrize("parity", [0, 1])
def test_max_gap_modbus(parity):
    import uart_layers as ul
    for ph, rate in RATES:
        c = boot(prog("uart_gap", MODBUS=1, BAUD=1562500, PARITY=parity, C15=560, C35=1216), ph)     # BIT 32
        a = mb_adu([1, 3, 0, 0xFF, 0x55, 10])
        s = mb_wire(32, c.cycle + 40, parity, [{"data": a}, {"data": a, "lead": 41.0}], rate=rate)
        got = ul.modbus_parse(rx_feed(c, s, 45 * 32))
        assert got == [(True, a[:-2])] * 2, (ph, rate, got)


@pytest.mark.parametrize("baud,parity", [(555555, 0), (520833, 1)])             # BIT 90, 96
def test_max_maj(baud, parity):
    vals = [0x00, 0xFF, 0x55, 0xAA, 0x13, 0x80]
    for ph, rate in RATES:
        s = UartSender(50e6 / baud * rate, vals, parity=parity, t0=200 + 0.3 * ph)
        assert maj_run(s, ph, BAUD=baud, PARITY=parity) == vals, (ph, rate)


def test_max_hd():
    import uart_layers as ul
    bit = 40
    tx, rx = [0x55, 0x00, 0xFF, 0xA7], [0x12, 0xFF, 0x00, 0x6C]
    for ph, rate in RATES:
        c = boot(prog("uart_hd", BAUD=1250000, PARITY=1), ph)
        simulate(c, 30)
        w = Wire1()
        c.host_in[0] += ul.frm_hd(tx, 0)
        simulate(c, bit * 13 * 6, w.inputs)
        it = line_items(wire_changes(c, 1, 0), bit, 8, 1)
        assert [x[2] for x in it] == tx and all(x[4] and par_ok(x[2], x[3], 1) for x in it), (ph, it)
        s = UartSender(bit * rate, rx, parity=1, t0=c.cycle + 3 * bit)
        w.ed = s.edges
        simulate(c, int(s.end - c.cycle + 3 * bit), w.inputs)
        assert bytes_of(c, 0) == [("ev", 6)] + rx and c.eng[0].ovr == 0, (ph, rate, bytes_of(c, 0))


def test_max_irda_tx():
    vals = [0x55, 0x00, 0xFF, 0x13, 0x80]
    bit = 50e6 / 1785714                                                       # BIT 28
    for ph in range(4):
        c = boot(prog("irda_tx", BAUD=1785714), ph)
        simulate(c, 25)
        c.host_in[0] += vals
        simulate(c, int(bit * 10 * 6.5))
        dec = sir_decode([x for x in changes(c, lambda uo, a, b: uo & 1, 0) if x[0] > 25], bit, (28 * 3 + 8) // 16)
        assert [d[1] for d in dec] == vals and all(d[2] for d in dec) and c.eng[0].ovr == 0, (ph, dec)


def test_max_frm_crc():
    frames = [(13, [0x55, 0x00, 0xFF, 0xA3]), (0, [1, 3, 0, 0, 0, 10])]
    for ph in range(4):
        for bit, defs in ((31, {}), (32, {"CRC": 1, "PARITY": 1, "GAP": 39})):
            c, tx, de = frm_run(frames, ph, BIT=bit, **defs)
            frm_check(frames, tx, de, bit, 8, defs.get("PARITY", 0), crc=bool(defs.get("CRC")))


@pytest.mark.parametrize("ph", range(4))
def test_max_lin(ph):
    import uart_layers as ul
    baud = 277777                                                              # BIT 180
    bit = 50e6 / baud
    pub = list(range(0x31, 0x39))
    for rate in (0.98, 1.02):
        c = boot(prog("lin_resp", BAUD=baud), ph)
        for k, w in enumerate(ul.lin_records([(4, [1]), (5, [2]), (6, [3]), (1, pub)])):
            c.mem[372 + k] = w                                                 # the match is the last record
        bus = LinBus(bit * rate, c.cycle + 40)
        bus.low(13).byte(0x55).byte(ul.lin_pid(1)).wait(130)
        bus.low(13).byte(0x55).byte(ul.lin_pid(2)).byte(0x00).byte(0xFF).byte(0x5A).wait(3)
        lin_run(c, bus, 20 * bit)
        got = ul.lin_parse(bytes_of(c, 1))
        assert got == [("sent",), ("frame", ul.lin_pid(2), [0x00, 0xFF, 0x5A])], (ph, rate, got)
        tx = line_items(line_of(c), bit)
        assert [x[2] for x in tx] == ul.lin_response(1, pub) and all(x[4] for x in tx), (ph, rate, tx)


@pytest.mark.parametrize("inv", [0, 1])
def test_max_iso7816(inv):
    import uart_layers as ul
    baud = 1086956                                                             # etu 46 clk
    etu = 50e6 / baud
    data = [0x3B, 0x00, 0xFF, 0xA5]
    for ph, rate in RATES:
        c = boot(prog("iso7816", BAUD=baud, INVC=inv), ph)
        simulate(c, 30)
        card = Card(etu, inv, [(v, int(k == 2)) for k, v in enumerate(data)], t0=c.cycle + 3 * etu, rate=rate)
        card_run(c, card, int(etu * 14 * 7))
        assert bytes_of(c, 0) == data, (ph, rate, bytes_of(c, 0))
        card.nak, card.rate = {1: 1}, rate
        c.host_in[0] += ul.t0_block(data)
        card_run(c, card, int(etu * 16 * 12))
        assert bytes_of(c, 0)[len(data):] == [("ev", 6)], (ph, rate, bytes_of(c, 0))
        want = [data[0], data[1], data[1], data[2], data[3]]
        assert [x for _, x in card.rx] == [iso_bits(v, inv) for v in want], (ph, rate, card.rx)
