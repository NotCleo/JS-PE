# can2b.s (D268) on the ISS against models.Can2Node (ISO 11898-1 rules, independent of the program).
import bisect, os, sys
import pytest
from harness import ROOT, PROG, assemble, prog, boot, record
from models import Can2Node, can_bits, can_stuff, can_host_tx2, canfd_frame, CAN_FD_LEN, UartSender, uart_decode
sys.path.insert(0, os.path.join(ROOT, "host"))
import canfd                                                       # noqa: E402

ETX, ERX = 0, 1
SLOW = pytest.mark.slow
EV_OK, EV_CRC, EV_STUFF, EV_FORM, EV_OVLD = range(1, 6)
E = 0x100                                                          # event flag in a stream item
# build variants: (name, defines)
V = {"base": {}, "sjw": {"SJW": 12}, "triple": {"TRIPLE": 1}, "all": {"SJW": 12, "TRIPLE": 1}}


def chip_dom(c):
    return (c.uio_oe >> 4 & 1) and not (c.uio_out >> 4 & 1)


def run(c, nodes, n, glitch=None, log=None, line=None, flip=None, delay=0):
    # wired AND of the chip, every node and line(t); glitch(t): dominant pulse, flip(t): inverted, at the chip input;
    # delay: clk from the wire to the chip input (transceiver loop delay)
    if delay and not hasattr(c, "wire"):
        c.wire = {}
    for _ in range(n):
        t = c.cycle
        bus = 0 if chip_dom(c) or any(x.drive(t) == 0 for x in nodes) or (line and line(t) == 0) else 1
        for x in nodes:
            x.observe(t, bus)
        if log is not None:
            log.append((t, bus, chip_dom(c)))
        if delay:
            c.wire[t] = bus
            bus = c.wire.pop(t - delay, 1)
        v = 0 if glitch and glitch(t) else bus
        c.step(0x08, (v ^ 1 if flip and flip(t) else v) << 4)


def image(defs):
    return prog("can2b", **defs)


def setup(var="base", bit=100, phase=0, defs=None, nbit=None, img=None, **kw):
    d = dict(V[var], BIT=bit, **(defs or {}))
    if d.get("SJW"):
        d["SJW"] = d["SJW"] * bit // 100
    c = boot(img or image(d), phase)
    kw.setdefault("sjw", bit // 8)
    node = Can2Node(nbit or bit, **kw)
    run(c, [node], 13 * bit)                                       # bus integration of both
    return c, node


def clk(data, bit, ext=False):
    return (85 + (24 if ext else 0) + 10 * len(data)) * bit


def rx_expect(ident, data, rtr=0, ext=False, dlc=None, ev=EV_OK):
    n = len(data) if dlc is None else dlc
    if ext:
        base, low = ident >> 18, ident & 0x3FFFF
        h = [base >> 8 & 7, base & 0xFF, (base & 1) << 7 | 0x60 | low >> 13, low >> 5 & 0xFF,
             (low & 31) << 3 | rtr << 2, (low & 1) << 7 | rtr << 6 | n]
    else:
        h = [ident >> 8 & 7, ident & 0xFF, (ident & 1) << 7 | rtr << 6 | n]
    return h + ([] if rtr else list(data)) + ([] if ev is None else [E | ev])


def rx_stream(c):
    # byte 0 of a frame carries three ID bits; the bits above are left over: masked
    out, first = [], True
    for _, v in c.host_out[ERX]:
        out.append(v & 7 if first and not v & E else v)
        first = bool(v & E)
    return out


def tx_events(c):
    return [v & 0xFF for _, v in c.host_out[ETX]]


def runs(log, col, t_from=0):
    # dominant runs (start, length) of column col (1 = bus, 2 = chip drive)
    out, start = [], None
    for row in log:
        if row[0] < t_from:
            continue
        d = (row[1] == 0) if col == 1 else bool(row[2])
        if d and start is None:
            start = row[0]
        elif not d and start is not None:
            out.append((start, row[0] - start))
            start = None
    return out


FRAMES = [(False, 0x123, [0x00, 0xFF, 0xA5]), (True, 0x1ABCDE5, [0x55, 0x00]), (True, 0x00000000, [0] * 8),
          (True, 0x1FFFFFFF, [0xFF] * 8), (False, 0x7C1, [0x07, 0xC1, 0xF0, 0x7C, 0x1F]), (True, 0x07C1F07C, [])]


def check_ovr(c):
    assert all(e.ovr == 0 for e in c.eng), [e.ovr for e in c.eng]


# ---------------- 5.1: data and remote frames both ways
CASES = [(v, f) for v in V for f in range(2)] + [pytest.param(v, f, marks=SLOW) for v in V for f in range(2, 6)]


@pytest.mark.parametrize("var,f", CASES)
def test_chip_tx(var, f):
    ext, ident, data = FRAMES[f]
    c, node = setup(var, phase=f % 4)
    log = []
    c.host_in[ETX] += can_host_tx2(ident, data, ext=ext)
    run(c, [node], clk(data, 100, ext), log=log)
    assert node.frames == [(ident, data, 0, int(ext))] and not node.errors and not node.overloads, \
        (node.frames, node.errors, node.overloads)
    assert tx_events(c) == [1] and rx_stream(c) == rx_expect(ident, data, ext=ext), \
        (tx_events(c), [hex(v) for v in rx_stream(c)])
    want = can_stuff(can_bits(ident, data, ext=ext))
    t0, lv = runs(log, 2)[0][0], {t: b for t, b, _ in log}
    assert [lv[t0 + k * 100 + 50] for k in range(len(want))] == want
    check_ovr(c)


@pytest.mark.parametrize("var,f", CASES)
def test_chip_rx(var, f):
    ext, ident, data = FRAMES[f]
    c, node = setup(var, phase=(f + 1) % 4, nbit=100 * (1 + (0.004 if f & 1 else -0.004)))
    node.send(c.cycle + 37, ident, data, ext=ext)
    run(c, [node], clk(data, 100, ext))
    assert node.sent == [(ident, data, 0, int(ext))] and node.acked and not node.errors, (node.errors, node.acked)
    assert rx_stream(c) == rx_expect(ident, data, ext=ext), [hex(v) for v in rx_stream(c)]
    assert tx_events(c) == []
    check_ovr(c)


@pytest.mark.parametrize("var", ["base", "all"])
@pytest.mark.parametrize("ext", [False, True])
def test_remote_both_ways(var, ext):
    ident = 0x15500AA if ext else 0x355
    c, node = setup(var)
    node.send(c.cycle + 10, ident, [], rtr=True, ext=ext, dlc=5)
    run(c, [node], clk([], 100, ext))
    assert node.acked and rx_stream(c) == rx_expect(ident, [], 1, ext, dlc=5), [hex(v) for v in rx_stream(c)]
    c.host_in[ETX] += can_host_tx2(ident ^ 1, [], True, ext)
    run(c, [node], clk([], 100, ext) + 1000)
    assert node.frames == [(ident ^ 1, [], 1, int(ext))] and tx_events(c) == [1] and not node.errors


# ---------------- 5.1: arbitration across 11 and 29 bit identifiers
B = 0x123
X = B << 18
# (chip frame, node frame, winner); frame = (ident, rtr, ext)
ARB = [((X | 5, 0, 1), (B, 0, 0), "node"),             # SRR recessive against RTR dominant
       ((B, 0, 0), (X | 5, 0, 1), "chip"),
       ((B, 1, 0), (X | 5, 0, 1), "chip"),             # standard remote beats extended at IDE
       ((X | 5, 0, 1), (B, 1, 0), "node"),
       ((X | 4, 0, 1), (X | 5, 0, 1), "chip"),         # last extension bit
       ((X | 5, 0, 1), (X | 4, 0, 1), "node"),
       ((X | 5, 0, 1), (X | 5, 1, 1), "chip"),         # extended data beats extended remote
       ((X | 5, 1, 1), (X | 5, 0, 1), "node"),
       (((B - 1) << 18, 0, 1), (B, 0, 0), "chip"),     # base identifier decides before the format
       ((B + 1, 0, 0), (X, 0, 1), "node"),
       ((0x100, 0, 0), (0x101, 0, 0), "chip")]
ARBC = [(i, 0, "base") for i in range(len(ARB))] + [(i, 6, "all") for i in (0, 2, 3, 7, 9)] + \
       [pytest.param(i, d, v, marks=SLOW) for i in range(len(ARB)) for d in (3, 9) for v in V]


@pytest.mark.parametrize("i,delta,var", ARBC)
def test_arbitration(i, delta, var):
    (ci, cr, cx), (ni, nr, nx), winner = ARB[i]
    cd, nd = [] if cr else [0x33], [] if nr else [0x22]
    c, node = setup(var, phase=(i + delta) % 4)
    node.send_on_sof(delta, ni, nd, nr, nx)
    c.host_in[ETX] += can_host_tx2(ci, cd, cr, cx)
    run(c, [node], clk([1], 100, True) * 2)
    mine, theirs = (ci, cd, cr, cx), (ni, nd, nr, nx)
    assert not node.errors and not node.overloads, (node.errors, node.overloads)
    if winner == "chip":
        assert node.frames == [mine] and node.lost == 1 and tx_events(c) == [1], (node.frames, tx_events(c))
        assert rx_stream(c)[:len(rx_expect(ci, cd, cr, cx))] == rx_expect(ci, cd, cr, cx)
    else:
        assert node.sent == [theirs] and node.acked and tx_events(c) == [2], (node.sent, tx_events(c))
        assert rx_stream(c) == rx_expect(ni, nd, nr, nx), [hex(v) for v in rx_stream(c)]
        c.host_in[ETX] += can_host_tx2(ci, cd, cr, cx)             # retry: the host stream is aligned
        run(c, [node], clk(cd, 100, cx) + 1500)
        assert tx_events(c) == [2, 1] and node.frames == [mine], (tx_events(c), node.frames)
    check_ovr(c)


# ---------------- 5.3 / 5.4: delimiters, end of frame, overload frames
# bit k after the stuffed body (SOF..CRC, n bits): n CRC delimiter, n+1 ACK, n+2 ACK delimiter, n+3..n+9 EOF,
# n+10..n+12 intermission
def window(t0, k, bit=100, a=3, b=3):
    return [(t0 + k * bit + a, t0 + (k + 1) * bit - b)]


def flags_after(log, t, bit=100):
    # chip dominant runs of about six bits after time t
    return [r for r in runs(log, 2, t) if r[1] > 5 * bit - 25]


def one_flag(log, t_bit, bit=100):
    # exactly one active flag, from the bit that follows the disturbed bit starting at t_bit
    f = flags_after(log, t_bit, bit)
    return len(f) == 1 and bit - 5 <= f[0][0] - t_bit <= bit + 30 and 6 * bit - 30 <= f[0][1] <= 6 * bit + 30


RXF = (0x2A5, [0x81, 0x18, 0x00])


@pytest.mark.parametrize("var", ["base", "all"])
@pytest.mark.parametrize("pos", [0, 2, 3, 4, pytest.param(5, marks=SLOW), pytest.param(6, marks=SLOW),
                                 pytest.param(7, marks=SLOW), 8])   # CRC delim, ACK delim, EOF 1..6
def test_rx_form_errors(var, pos):
    c, node = setup(var, flags=False)
    log = []
    node.send(c.cycle + 20, *RXF)
    t = node.tx["t0"] + (node.tx["n"] + pos) * 100
    node.force = [(t + 3, t + 97)]
    run(c, [node], clk(RXF[1], 100), log=log)
    assert rx_stream(c) == rx_expect(*RXF, ev=EV_FORM), [hex(v) for v in rx_stream(c)]
    assert one_flag(log, t), flags_after(log, t)
    node = Can2Node(100)                                            # a fresh partner: the frame is repeated
    run(c, [node], 13 * 100)
    node.send(c.cycle + 20, *RXF)
    run(c, [node], clk(RXF[1], 100))
    assert node.acked and rx_stream(c)[-len(rx_expect(*RXF)):] == rx_expect(*RXF)
    check_ovr(c)


@pytest.mark.parametrize("var", ["base", "all"])
@pytest.mark.parametrize("pos", [9, 10, 11])                       # EOF bit 7, intermission bits 1 and 2
def test_rx_overload(var, pos):
    c, node = setup(var, flags=False)
    log = []
    node.send(c.cycle + 20, *RXF)
    t = node.tx["t0"] + (node.tx["n"] + pos) * 100
    node.force = [(t + 3, t + 97)]
    run(c, [node], clk(RXF[1], 100), log=log)
    assert rx_stream(c) == rx_expect(*RXF) + [E | EV_OVLD], [hex(v) for v in rx_stream(c)]    # frame stays valid
    assert one_flag(log, t), flags_after(log, t)
    node = Can2Node(100)
    run(c, [node], 13 * 100)
    node.send(c.cycle + 20, *RXF)
    run(c, [node], clk(RXF[1], 100))
    assert node.sent and node.acked and not node.errors and not node.overloads
    check_ovr(c)


@pytest.mark.parametrize("var", list(V))
@pytest.mark.parametrize("gap", [12, 13])                          # next SOF in intermission bit 3 / at idle
def test_rx_back_to_back(var, gap):
    c, node = setup(var)
    node.send(c.cycle + 20, 0x123, [0x11])
    t0, n = node.tx["t0"], node.tx["n"]
    run(c, [node], (n + gap) * 100 - 25)
    node.send(t0 + (n + gap) * 100, 0x124, [0x22])
    run(c, [node], clk([0], 100))
    assert not node.errors and not node.overloads and len(node.sent) == 2 and node.acked
    assert rx_stream(c) == rx_expect(0x123, [0x11]) + rx_expect(0x124, [0x22]), [hex(v) for v in rx_stream(c)]
    check_ovr(c)


@pytest.mark.parametrize("var", ["base", "all"])
@pytest.mark.parametrize("dbit,ev", [(2, EV_FORM), pytest.param(3, EV_FORM, marks=SLOW),
                                     pytest.param(4, EV_FORM, marks=SLOW), (5, EV_FORM),
                                     pytest.param(6, EV_FORM, marks=SLOW), (7, EV_FORM), (8, EV_OVLD)])
def test_error_delimiter(var, dbit, ev):
    # a dominant bit inside the delimiter that follows the chip's own error flag
    c, node = setup(var, flags=False, ack=False)
    log = []
    node.send(c.cycle + 20, *RXF)
    t = node.tx["t0"] + node.tx["n"] * 100                          # dominant CRC delimiter: form error, flag
    node.force = [(t + 3, t + 97)]
    run(c, [node], t - c.cycle + 750, log=log)
    f = flags_after(log, t)[0]
    t_d = f[0] + f[1] + (dbit - 1) * 100                            # delimiter bit 1 follows the flag
    node.force = [(t_d + 5, t_d + 95)]
    run(c, [node], 40 * 100, log=log)
    assert rx_stream(c) == rx_expect(*RXF, ev=EV_FORM) + [E | ev], [hex(v) for v in rx_stream(c)]
    g = flags_after(log, t_d)
    assert len(g) == 1 and 70 - 40 <= g[0][0] - t_d <= 135, (g, t_d)
    node = Can2Node(100)
    run(c, [node], 13 * 100)
    node.send(c.cycle + 20, *RXF)
    run(c, [node], clk(RXF[1], 100))
    assert node.acked and rx_stream(c)[-len(rx_expect(*RXF)):] == rx_expect(*RXF)


@pytest.mark.parametrize("var", ["base", "sjw"])
def test_other_nodes_overload_flag(var):
    # another node starts an overload frame in intermission bit 1: one overload frame here too, nothing else
    c, node = setup(var)
    node.send(c.cycle + 20, *RXF)
    t = node.tx["t0"] + (node.tx["n"] + 10) * 100
    node.force = [(t, t + 600)]
    run(c, [node], clk(RXF[1], 100))
    assert rx_stream(c) == rx_expect(*RXF) + [E | EV_OVLD], [hex(v) for v in rx_stream(c)]
    node.send(c.cycle + 20, 0x111, [7])
    run(c, [node], clk([0], 100))
    assert node.acked and rx_stream(c)[-5:] == rx_expect(0x111, [7])


TXF = (0x2C3, [0x0F, 0xF0, 0x3C])


def chip_send(var, **kw):
    # chip queues TXF; -> chip, node, log, time of the first stuffed bit (SOF), length of SOF..CRC
    c, node = setup(var, **kw)
    log = []
    c.host_in[ETX] += can_host_tx2(*TXF)
    run(c, [node], 400, log=log)
    return c, node, log, runs(log, 2)[0][0], len(can_stuff(can_bits(*TXF)))


def retry_ok(c):
    node = Can2Node(100)
    run(c, [node], 25 * 100)
    n0 = len(tx_events(c))
    c.host_in[ETX] += can_host_tx2(*TXF)
    run(c, [node], clk(TXF[1], 100) + 2000)
    assert tx_events(c)[n0:] == [1] and node.frames[-1] == (TXF[0], TXF[1], 0, 0), (tx_events(c), node.frames)


@pytest.mark.parametrize("var", ["base", "all"])
@pytest.mark.parametrize("pos", [0, 2, 3, 6, pytest.param(7, marks=SLOW), 8, 9])   # CRC delim, ACK delim, EOF
def test_tx_reports_sent_only_after_eof(var, pos):
    c, node, log, t0, n = chip_send(var, flags=False)
    t = t0 + (n + pos) * 100
    node.force = [(t + 6, t + 96)]
    run(c, [node], clk(TXF[1], 100), log=log)
    assert tx_events(c) == [3], tx_events(c)
    assert one_flag(log, t), (flags_after(log, t), t)
    rx = rx_stream(c)
    assert [v for v in rx if v & E] == [E | (EV_OK if pos == 9 else EV_FORM)], [hex(v) for v in rx]
    node.force = []
    retry_ok(c)


@pytest.mark.parametrize("var", ["base", "all"])
def test_tx_other_receiver_crc_flag(var):
    # another receiver's CRC error flag starts after the ACK delimiter: bit error, never "sent"
    c, node, log, t0, n = chip_send(var, flags=False)
    t = t0 + (n + 3) * 100
    node.force = [(t + 3, t + 600)]
    run(c, [node], clk(TXF[1], 100), log=log)
    assert tx_events(c) == [3]
    node.force = []
    retry_ok(c)


@pytest.mark.parametrize("var", ["base", "all"])
def test_tx_missing_ack(var):
    c, node, log, t0, n = chip_send(var, ack=False, flags=False)
    run(c, [node], clk(TXF[1], 100), log=log)
    assert tx_events(c) == [4], tx_events(c)
    assert one_flag(log, t0 + (n + 1) * 100), flags_after(log, t0 + (n + 1) * 100)
    retry_ok(c)


@pytest.mark.parametrize("var", ["base", "all"])
@pytest.mark.parametrize("pos", [10, 11])
def test_tx_overload_after_own_frame(var, pos):
    c, node, log, t0, n = chip_send(var, flags=False)
    t = t0 + (n + pos) * 100
    node.force = [(t + 6, t + 96)]
    run(c, [node], clk(TXF[1], 100), log=log)
    assert tx_events(c) == [1] and rx_stream(c) == rx_expect(*TXF) + [E | EV_OVLD], \
        (tx_events(c), [hex(v) for v in rx_stream(c)])
    assert one_flag(log, t), (flags_after(log, t), t)
    node.force = []
    retry_ok(c)


# a flagging reference node sees the same disturbance: both sides agree and the retry goes through
@pytest.mark.parametrize("var", ["base", "all"])
@pytest.mark.parametrize("pos,nerr,novl", [(2, ["form"], []), (5, ["form"], []), (9, [], ["eof7"]),
                                           (10, [], ["ifs1"])])
def test_tx_disturbed_with_flagging_node(var, pos, nerr, novl):
    c, node, log, t0, n = chip_send(var)
    t = t0 + (n + pos) * 100
    run(c, [node], t - c.cycle, log=log)
    run(c, [node], 100, line=lambda x: 0 if t + 6 <= x < t + 96 else 1, log=log)
    run(c, [node], clk(TXF[1], 100), log=log)
    assert node.errors == nerr and node.overloads == novl, (node.errors, node.overloads)
    got = 1 if pos >= 9 else 0                                     # a receiver accepts after EOF bit 6
    assert len(node.frames) == got and tx_events(c) == [3 if pos < 10 else 1], (node.frames, tx_events(c))
    c.host_in[ETX] += can_host_tx2(*TXF)
    run(c, [node], clk(TXF[1], 100) + 2000)
    assert len(node.frames) == got + 1 and tx_events(c)[-1] == 1 and node.st == "idle", (node.frames, node.st)


# ---------------- 5.2: resynchronisation limited to SJW
def wave(bits, t0, bit, step_at=None, d=0):
    # line level of a bit list whose bit boundaries move by d clk from bit step_at on (a transmitter phase step)
    starts = [t0 + k * bit + (d if step_at is not None and k >= step_at else 0) for k in range(len(bits) + 1)]

    def f(t):
        k = bisect.bisect_right(starts, t) - 1
        return bits[k] if 0 <= k < len(bits) else 1
    return f


def sample_fires(c, img, t_from):
    # clocks of the receiver's (first) sample of every data and stuff bit
    pcs = {a for a in img.words if img.owner[a] == ERX and
           img.src[a][2].split(";")[0].split(":")[0].strip() in ("dsmp", "ssmp")}
    return [f[0] for f in c.eng[ERX].fires if f[0] >= t_from and f[1] in pcs]


STEPF = (0x2A5, [0x00, 0x55, 0x13, 0xC8])


def step_run(d, which=0, sjw=12, phase=0, var="sjw", bit=100, slots=1):
    # -> chip, node, step bit j, chip - model sample clock per bit, chip sample - undisturbed grid per bit
    img = image(dict(V[var], BIT=bit, SJW=sjw, SLOTS=slots))
    sp = (60 if var == "all" else 70) * bit // 100
    c, node = setup(var, img=img, bit=bit, phase=phase, sjw=sjw, sp=sp, ack=False, flags=False)
    bits = can_stuff(can_bits(*STEPF))
    j = step_bits(bits)[which]
    t0 = c.cycle + 40
    node.samples = []
    run(c, [node], 40 + clk(STEPF[1], bit), line=wave(bits + [1] * 12, t0, bit, j, d))
    chip = sample_fires(c, img, t0)[:len(bits) - 1]
    ref = [t for t in node.samples if t >= t0][1:len(bits)]
    nom = [x - (t0 + (k + 1) * bit) for k, x in enumerate(chip)]
    return c, node, j, [a - b for a, b in zip(chip, ref)], [x - nom[j - 2] for x in nom]


def step_bits(bits):
    return [k for k in range(24, len(bits) - 18) if bits[k - 1] == 1 and bits[k] == 0]


# measured limits (clk) of |chip - model| (the chip's constant delay taken out): late edges, early edges. Early
# edges on the bit after a data byte are seen late (the byte is being stored) and made up on the next edge.
SJW_TOL = {"sjw": (1, 5), "all": (3, 7)}


def field_starts():
    # stuffed indices of the first bit of each field of STEPF (11 bit: ID, RTR IDE, r0 DLC, data bytes, CRC)
    want = [1, 12, 14] + [19 + 8 * k for k in range(len(STEPF[1]) + 1)]
    plain, run, last, out = 0, 0, None, []
    for k, x in enumerate(can_stuff(can_bits(*STEPF))):
        stuff = run == 5
        if not stuff:
            if plain in want:
                out.append(k)
            plain += 1
        run, last = 1 if stuff or x != last else run + 1, x
    return out


def sjw_compare(var, d, which):
    c, node, j, diff, nom = step_run(d, which, var=var)
    n = len(can_stuff(can_bits(*STEPF)))
    base = diff[0]                                                 # constant delay of the undisturbed bits
    assert rx_stream(c) == rx_expect(*STEPF), [hex(v) for v in rx_stream(c)]
    assert len(diff) == n - 1 and all(abs(x - base) <= 1 for x in diff[:j - 1]), diff
    # D521 / D524 (plain SJW build, early step): at a field start from the step on, the edge can arrive before the
    # receiver watches again; it is then read as late (or, on the step itself, early not at all): <= SJW for 4 bits
    loose = {k for f in field_starts() if f >= j for k in range(f - 1, f + 3)} if var == "sjw" and d < 0 else set()
    assert all(abs(diff[k] - base) <= 12 + 1 for k in loose if k < len(diff)), (j, base, diff)
    worst = max(abs(diff[k] - base) for k in range(j - 1, len(diff)) if k not in loose)
    assert worst <= SJW_TOL[var][d < 0] and abs(diff[-1] - base) <= 3, (j, base, diff)
    assert max(abs(x) for x in nom[:j]) <= 12 + 3                  # at most SJW at the first edge
    if d >= 12:
        assert abs(nom[j - 1] - 12) <= 3, (nom[j - 1], diff)       # late: SJW
    return worst


@pytest.mark.parametrize("var", ["sjw", "all"])
@pytest.mark.parametrize("d", [-20, -12, -6, 0, 6, 12, 20, 30])
def test_sjw_sample_point_follows_reference(var, d):
    worst = sjw_compare(var, d, 0)
    record("CAN %s SJW 12, BIT 100: phase step %+d clk, chip vs ISO model sample clock" % (var, d), True,
           "worst %d clk (plain SJW, early step: field starts apart, <= 13)" % worst)


@pytest.mark.slow
@pytest.mark.parametrize("var", ["sjw", "all"])
def test_sjw_every_edge(var):
    n = len(step_bits(can_stuff(can_bits(*STEPF))))
    res = {d: max(sjw_compare(var, d, w) for w in range(n)) for d in (-20, -12, -6, 6, 12, 30)}
    record("CAN %s SJW 12: worst chip vs ISO model sample clock, step on each of %d edges" % (var, n), True,
           ", ".join("%+d: %d" % kv for kv in res.items()))


def sjw_glitch(var, off, width=8):
    # node sends 0x7F0 [0x55]; one dominant pulse at the chip input only, `off` clk into the third recessive bit
    c, node = setup(var)
    node.send(c.cycle + 20, 0x7F0, [0x55])
    t_g = node.tx["t0"] + 3 * 100 + off
    run(c, [node], clk([0], 100), glitch=lambda t: t_g <= t < t_g + width)
    return rx_stream(c) == rx_expect(0x7F0, [0x55]) and node.acked


@pytest.mark.parametrize("var", ["sjw", "all"])
def test_sjw_glitch_does_not_drop_a_bit(var):
    bad = [o for o in range(0, 100, 12) if not sjw_glitch(var, o)]
    assert not bad, bad


@pytest.mark.slow
@pytest.mark.parametrize("var", list(V))
def test_sjw_glitch_sweep(var):
    # SJW alone loses the bit only when the pulse arrives at the sample point itself; with TRIPLE only when one
    # pulse covers two of the three samples
    bad = [o for o in sorted(set(range(0, 100, 5)) | set(range(52, 80))) if not sjw_glitch(var, o)]
    ok = {"sjw": all(70 <= o <= 73 for o in bad), "all": all(55 <= o <= 72 for o in bad),
          "base": len([o for o in bad if o < 70]) > 8, "triple": len([o for o in bad if o < 60]) > 2}[var]
    record("CAN %s: 8-clk dominant pulse into a recessive bit (BIT 100), corrupted offsets" % var, ok,
           str(bad or "none"))
    assert ok, bad


TOL = [(0x000, [0x00] * 8), (0x7FF, [0xFF] * 8), (0x155, [0xAA] * 8)]


def offset_ok(var, off, ident, data, bit=100, phase=0, tx=False):
    # node bit time off by `off`; one frame node -> chip (tx False) or chip -> node
    c, node = setup(var, bit=bit, phase=phase, nbit=bit * (1 + off))
    if tx:
        c.host_in[ETX] += can_host_tx2(ident, data)
        run(c, [node], clk(data, bit))
        return node.frames == [(ident, data, 0, 0)] and tx_events(c) == [1] and not node.errors
    node.send(c.cycle + 20, ident, data)
    run(c, [node], clk(data, bit))
    return bool(node.sent) and node.acked and rx_stream(c) == rx_expect(ident, data)


@pytest.mark.parametrize("var", ["sjw", "all"])
@pytest.mark.parametrize("off", [-0.005, 0.005])
def test_sjw_clock_offset(var, off):
    assert offset_ok(var, off, *TOL[0]) and offset_ok(var, off, *TOL[1], tx=True)


@pytest.mark.slow
@pytest.mark.parametrize("sign", [-1, 1])
@pytest.mark.parametrize("var", list(V))
def test_clock_offset_range(var, sign):
    k = 0
    while k < 20 and all(offset_ok(var, sign * (k + 1) / 800, *f, phase=p, tx=t)
                         for f, p, t in ((TOL[0], 0, False), (TOL[1], 1, False), (TOL[1], 2, True))):
        k += 1
    record("CAN %s: node clock offset passed in steps of 0.125 %%, 8-byte frames, BIT 100" % var, True,
           "%s%.3f %%" % ("-" if sign < 0 else "+", k / 8))
    assert k >= 14, k                                              # +-1.75 %


@pytest.mark.parametrize("bit", [200, pytest.param(400, marks=SLOW)])
@pytest.mark.parametrize("var", ["sjw", pytest.param("all", marks=SLOW)])
def test_slower_rates(bit, var):
    for k, (ext, ident, data) in enumerate(FRAMES[:2]):
        c, node = setup(var, bit=bit, phase=k, nbit=bit * 1.005)
        node.send(c.cycle + 20, ident, data, ext=ext)
        run(c, [node], clk(data, bit, ext))
        assert node.acked and not node.errors, node.errors
        c.host_in[ETX] += can_host_tx2(0x012, [k])
        run(c, [node], clk([0], bit))
        assert tx_events(c) == [1] and node.frames == [(0x012, [k], 0, 0)] and not node.errors
        assert rx_stream(c) == rx_expect(ident, data, ext=ext) + rx_expect(0x012, [k])


# ---------------- D521 / D524: a late edge must still resynchronise after an early one
class ArbTx:
    # arbitrating transmitter whose bit grid resynchronises to the bus (ISO; Can2Node keeps its transmit grid fixed)
    def __init__(self, bit, ident, data, t0, ext=False, sjw=12):
        body = can_stuff(can_bits(ident, data, 0, ext))
        self.bits, self.ack_k, self.t0 = body + [1] * 10, len(body) + 1, t0
        self.bit, self.sp, self.sjw = float(bit), 0.75 * bit, sjw
        self.k, self.phase, self.prev, self.last = 0, 0.0, 1, 1
        self.synced, self.sampled, self.lost, self.acked, self.errors = False, False, None, False, []

    def drive(self, t):
        return 1 if t < self.t0 or self.lost is not None or self.k >= len(self.bits) else self.bits[self.k]

    def observe(self, t, b):
        fall, self.prev = self.prev == 1 and b == 0, b
        if t < self.t0 or self.k >= len(self.bits):
            return
        if fall and t > self.t0 and not self.synced and self.last:
            if self.sampled:                                       # early edge: shorten this bit
                self.phase += min(self.bit - self.phase, self.sjw)
                self.synced = True
            elif self.drive(t):                                    # late edge, not from an own dominant bit
                self.phase -= min(self.phase, self.sjw)
                self.synced = True
        if self.phase >= self.sp and not self.sampled:
            self.sampled, self.synced, self.last = True, False, b
            if self.lost is None and self.k == self.ack_k:
                self.acked = b == 0
            elif self.lost is None and b != self.bits[self.k]:
                if self.bits[self.k] and self.k < self.arb:
                    self.lost = self.k
                else:
                    self.errors.append(self.k)
        self.phase += 1.0
        if self.phase >= self.bit:
            self.phase -= self.bit
            self.k, self.sampled = self.k + 1, False

    arb = 45


def stuffy(n=8):
    # data bytes with the most stuff bits: every free bit repeats the level on the wire
    head, bits = can_bits(0x0F0F0F0F, [0] * n, 0, True)[:39], []
    for _ in range(8 * n):
        bits.append(can_stuff(head + bits)[-1])
    return [int("".join(map(str, bits[8 * k:8 * k + 8])), 2) for k in range(n)]


# winner data: falling edges only on the first bit of each byte / most stuff bits
LATE_DATA = {"field-edges": [0x0F] * 8, "max-stuff": stuffy()}
# one clean sender passes (fast, slow) up to this: with the most stuff bits an edge comes only every 10 bits
LATE_WIN = {"field-edges": (-0.0175, 0.02), "max-stuff": (-0.0125, 0.015)}
# (loser, winner, extended): they differ in the last identifier bit
LATE_ID = {"base": (0x2AB, 0x2AA, False), "ext": (0x0AAAAAAB, 0x0AAAAAAA, True)}


def arb_run(fast, slow, kind, data, delta=0, phase=0):
    lose, win, ext = LATE_ID[kind]
    c, _ = setup("sjw", phase=phase)
    a = ArbTx(100 * (1 + fast), lose, LATE_DATA[data], c.cycle + 40, ext)
    b = ArbTx(100 * (1 + slow), win, LATE_DATA[data], c.cycle + 40 + delta, ext)
    log, fast_seen = [], False
    for _ in range(clk(LATE_DATA[data], 103, ext) // 500 + 1):
        run(c, [a, b], 500, log=log)
        fast_seen |= bool(c.sig & 0x20)
    ok = rx_stream(c) == rx_expect(win, LATE_DATA[data], ext=ext) and b.acked and not b.errors
    return ok, a, fast_seen


@pytest.mark.parametrize("data", list(LATE_DATA))
@pytest.mark.parametrize("kind", list(LATE_ID))
def test_sjw_arbitration_fast_loser_slow_winner(kind, data):
    bad, (lo, hi) = [], LATE_WIN[data]
    for fast, slow, delta, phase in ((lo, hi, 0, 0), (lo, -lo, 4, 1), (-0.01, 0.01, 0, 2)):
        ok, a, fast_seen = arb_run(fast, slow, kind, data, delta, phase)
        assert a.lost is not None and fast_seen, (a.lost, fast_seen)   # the case is exercised
        if not ok:
            bad.append((fast, slow, delta, phase))
    assert not bad, bad


def early_then_slow(data, off, j, d, phase=0):
    # extended 8-byte frame from a slow sender; every bit boundary from bit j on comes d clk early
    c, _ = setup("sjw", phase=phase)
    bits = can_stuff(can_bits(0x0AAAAAAA, LATE_DATA[data], 0, True))
    run(c, [], 40 + clk(LATE_DATA[data], 103, True), line=wave(bits + [1] * 12, c.cycle + 40, 100 * (1 + off), j, -d))
    return rx_stream(c) == rx_expect(0x0AAAAAAA, LATE_DATA[data], ext=True)


@pytest.mark.parametrize("data", list(LATE_DATA))
def test_sjw_early_edge_then_slow_sender(data):
    bits = can_stuff(can_bits(0x0AAAAAAA, LATE_DATA[data], 0, True))
    edges = [k for k in range(2, 45) if bits[k - 1] == 1 and bits[k] == 0][::3]
    hi = LATE_WIN[data][1]
    assert early_then_slow(data, hi, edges[0], 0)                  # control: no early edge
    bad = [(off, j, d) for off in (0.01, hi) for j in edges for d in (6, 12)
           if not early_then_slow(data, off, j, d)]
    assert not bad, bad


@pytest.mark.parametrize("kind", list(LATE_ID))
def test_sjw_max_stuff_clock_offset(kind):
    _, ident, ext = LATE_ID[kind]
    for off in LATE_WIN["max-stuff"]:
        c, _ = setup("sjw")
        bits = can_stuff(can_bits(ident, LATE_DATA["max-stuff"], 0, ext))
        run(c, [], 40 + clk(LATE_DATA["max-stuff"], 103, ext),
            line=wave(bits + [1] * 12, c.cycle + 40, 100 * (1 + off)))
        assert rx_stream(c) == rx_expect(ident, LATE_DATA["max-stuff"], ext=ext), off


# ---------------- 5.6: triple sampling
PULSEF = (0x2A5, [0x00, 0xFF, 0x13])


def pulse_bits():
    # a dominant and a recessive data bit that follow a bit of the same level (no edge at their start)
    bits = can_stuff(can_bits(*PULSEF))
    return [next(k for k in range(24, len(bits) - 18) if bits[k - 1] == bits[k] == v) for v in (0, 1)]


def pulse_ok(var, k, off, width):
    # node sends PULSEF; one inverted pulse at the chip input only, `off` clk into stuffed bit k
    c, node = setup(var)
    node.send(c.cycle + 20, *PULSEF)
    t = node.tx["t0"] + k * 100 + off
    run(c, [node], clk(PULSEF[1], 100), flip=lambda x: t <= x < t + width)
    return rx_stream(c) == rx_expect(*PULSEF) and node.acked is True and not node.errors


def test_triple_pulse_voted_out():
    k0, k1 = pulse_bits()
    all_bad = [(k, o) for k in (k0, k1) for o in (56, 60, 65, 69) if not pulse_ok("all", k, o, 4)]
    one_bad = [(k, o) for k in (k0, k1) for o in (72, 75) if not pulse_ok("sjw", k, o, 4)]
    assert not all_bad and one_bad, (all_bad, one_bad)


@pytest.mark.slow
@pytest.mark.parametrize("var,width", [("sjw", 1)] + [("all", w) for w in range(1, 7)])
def test_triple_pulse_widths(var, width):
    # one inverted pulse at every offset around the samples, dominant and recessive data bit
    bad = [(("dom", "rec")[i], o) for i, k in enumerate(pulse_bits()) for o in range(52, 80)
           if not pulse_ok(var, k, o, width)]
    ok = bool(bad) if var == "sjw" or width > 5 else not bad
    record("CAN %s: inverted pulse of %d clk at offsets 52..79 of a data bit (BIT 100)" % (var, width), ok,
           "corrupts at %d offsets %s" % (len(bad), bad[:4]))
    assert ok, bad


def test_triple_sample_spacing():
    c, node = setup("all")
    img = image(dict(V["all"], BIT=100, SJW=12))
    node.send(c.cycle + 20, *PULSEF)
    run(c, [node], clk(PULSEF[1], 100))
    first = {a for a in img.words if img.owner[a] == ERX and
             img.src[a][2].split(";")[0].split(":")[0].strip() in ("dsmp", "ssmp")}
    reads = [(f[0], f[1]) for f in c.eng[ERX].fires if "p0" in img.src[f[1]][2].split(";")[0] and
             f[1] >= min(first)]
    gaps, last = [], None
    for cy, pc in reads:
        if pc in first:
            last = cy
        elif last is not None and cy - last < 12 and img.src[pc][2].split(";")[0].split()[0] in ("jlo", "jhi"):
            gaps.append(cy - last)
            last = cy
    record("CAN TRIPLE BIT 100: clk between successive bus reads of a vote", bool(gaps),
           "%d..%d clk (%d votes)" % (min(gaps), max(gaps), len(gaps)))
    assert gaps and min(gaps) >= 5 and max(gaps) <= 11, sorted(set(gaps))


# ---------------- 5.5: listen-only
def listen(var="base", phase=0, **defs):
    img = image(dict(V[var], BIT=100, LISTEN=1, **defs))
    assert sorted(img.engines) == [ERX] and not img.engines[ERX]["pads"]       # nothing can be driven
    c = boot(img, phase)
    nodes = [Can2Node(100, sjw=12), Can2Node(100, sjw=12)]         # sender, and a receiver that ACKs
    log = []
    run(c, nodes, 13 * 100, log=log)
    return c, nodes, log


def silent(c, log):
    return c.uio_oe == 0 and not any(d for _, _, d in log) and all(oe == 0 for _, _, _, oe in c.pad_trace)


@pytest.mark.parametrize("var", list(V))
def test_listen_frames(var):
    c, nodes, log = listen(var, phase=1)
    exp = []
    for k, (ext, ident, data) in enumerate(FRAMES[:2] + [(False, 0x355, [])]):
        nodes[0].send(c.cycle + 20 + k, ident, data, ext=ext)
        run(c, nodes, clk(data, 100, ext), log=log)
        exp += rx_expect(ident, data, ext=ext)
    nodes[0].send(c.cycle + 20, 0x1F0F0F, [], rtr=True, ext=True, dlc=3)
    run(c, nodes, clk([], 100, True), log=log)
    exp += rx_expect(0x1F0F0F, [], 1, True, dlc=3)
    assert rx_stream(c) == exp and not nodes[0].errors and len(nodes[1].frames) == 4, \
        ([hex(v) for v in rx_stream(c)], nodes[0].errors)
    assert silent(c, log)
    check_ovr(c)


def bad_crc_bits(ident, data):
    b = can_bits(ident, data)
    b[-3] ^= 1
    return can_stuff(b)


def bad_stuff_bits(ident, data):
    body = can_stuff(can_bits(ident, data))
    k = [i for i in range(20, len(body)) if body[i] != body[i - 1] and
         all(body[i - j] == body[i - 1] for j in range(1, 6))][0]
    return body[:k] + [body[k - 1]] + body[k + 1:]


@pytest.mark.parametrize("var", ["base", "all"])
@pytest.mark.parametrize("case", ["crc", "stuff", "form", "noack", "overload"])
def test_listen_errors_without_a_flag(var, case):
    c, nodes, log = listen(var)
    a, b = nodes
    f = (0x123, [0x00, 0x42])
    want = {"crc": EV_CRC, "stuff": EV_STUFF, "form": EV_FORM, "noack": EV_FORM, "overload": EV_OVLD}[case]
    if case == "noack":
        b.ack = False                                              # the sender flags an ACK error at the delimiter
    bits = {"crc": bad_crc_bits(*f), "stuff": bad_stuff_bits(*f)}.get(case)
    a.send(c.cycle + 20, *f, bits=bits)
    if case in ("form", "overload"):
        t = a.tx["t0"] + (a.tx["n"] + (2 if case == "form" else 9)) * 100
        a.force = [(t + 3, t + 97)]
    run(c, nodes, clk(f[1], 100) + 2500, log=log)
    a.force = []
    got = rx_stream(c)
    assert E | want in got and silent(c, log), [hex(v) for v in got]
    assert (E | EV_OK in got) == (case == "overload")
    n0 = len(got)
    a, b = Can2Node(100), Can2Node(100)
    run(c, [a, b], 13 * 100, log=log)
    a.send(c.cycle + 20, 0x321, [0x5A])
    run(c, [a, b], clk([0], 100), log=log)
    assert rx_stream(c)[n0:] == rx_expect(0x321, [0x5A]) and silent(c, log)


@pytest.mark.parametrize("phase,fd", [(0, 0), (3, 1)])
def test_listen_default_map_next_to_uart(phase, fd):
    # one engine in the default slot map beside uart_tx and uart_rx: frames right, UART bytes right
    files = [os.path.join(PROG, f + ".s") for f in ("can2b", "uart_tx", "uart_rx")]
    img = assemble(files, {"can2b.s:LISTEN": "1", "can2b.s:SLOTS": "0", "can2b.s:FD": str(fd), "uart_tx.s:ENG": "2",
                           "uart_rx.s:ENG": "3", "uart_tx.s:ORG": "384", "uart_rx.s:ORG": "400"})
    c = boot(img, phase)
    a, b = Can2Node(100), Can2Node(100)
    utx, urx = [0x55, 0xA3, 0x00, 0xFF] * 4, [0x3C, 0x81] * 8
    line = UartSender(50, urx, t0=c.cycle + 2000)
    exp, sent = [], False
    frames = [(True, 0x1ABCDE5, [0x55] * 8), (False, 0x0F8, [0xFF] * 8)]
    if fd:
        a.flags = a.ack = b.flags = b.ack = False
    for k in range(40000):
        if k in (1500, 20000):
            ext, ident, data = frames[k > 1500]
            if fd:
                a.send_raw(c.cycle + 5, canfd_frame(ident, data, ext)[0])
                exp.append((ident, ext, data))
            else:
                a.send(c.cycle + 5, ident, data, ext=ext)
                exp += rx_expect(ident, data, ext=ext)
        if k == 2000:
            c.host_in[2] += utx
        t = c.cycle
        bus = 0 if a.drive(t) == 0 or b.drive(t) == 0 else 1
        for x in (a, b):
            x.observe(t, bus)
        c.step(line.level(t + 1 - 1e-6) << 7 | 8, bus << 4)
    if fd:
        got = [canfd.decode(chunk) for chunk, ev in frames_of(rx_stream(c)) if ev == 6]
        assert [(f["ident"], f["ext"], f["data"]) for f in got] == exp and all(f["ok"] for f in got), got
    else:
        assert rx_stream(c) == exp and not a.errors, [hex(v) for v in rx_stream(c)]
    assert c.host_bytes(3) == urx and c.uio_oe == 0
    txd, last = [], 1
    for t, uo, _, _ in c.pad_trace:
        if t > c.t_run and (uo & 1) != last:
            last = uo & 1
            txd.append((t, last))
    assert [d[1] for d in uart_decode(txd, 50)] == utx
    check_ovr(c)


def concurrent(bit, phase, uart=True, can=True):
    # can2b node in the default map (E_TX, E_RX) with uart_tx (E2) and uart_rx (E3), all at once
    files = (["can2b"] if can else []) + (["uart_tx", "uart_rx"] if uart else [])
    d = {"can2b.s:SLOTS": "0", "can2b.s:BIT": str(bit)} if can else {}
    if uart:
        d.update({"uart_tx.s:ENG": "2", "uart_rx.s:ENG": "3", "uart_tx.s:ORG": "384", "uart_rx.s:ORG": "400"})
    c = boot(assemble([os.path.join(PROG, f + ".s") for f in files], d), phase)
    a = Can2Node(bit)
    utx, urx = [0x55, 0xA3, 0x00, 0xFF] * 6, [0x3C, 0x81] * 12
    t0, log, txd, last = c.t_run, [], [], 1
    line = UartSender(51, urx if uart else [], t0=t0 + 13 * bit + 30)
    for k in range(260 * bit):
        if k == 13 * bit:
            if can:
                c.host_in[ETX] += can_host_tx2(0x1ABCDE5, [0x00, 0xFF, 0x5A, 0x81], ext=True)
            if uart:
                c.host_in[2] += utx
        if can and k == 140 * bit:
            a.send(c.cycle + 5, 0x0F8, [0xFF] * 4)
        t = c.cycle
        bus = 0 if chip_dom(c) or a.drive(t) == 0 else 1
        a.observe(t, bus)
        log.append((t - t0, bus, chip_dom(c)))
        c.step(line.level(t + 1 - 1e-6) << 7 | 8, bus << 4)
    for t, uo, _, _ in c.pad_trace:
        if t >= t0 and (uo & 1) != last:
            last = uo & 1
            txd.append((t - t0, last))
    return dict(c=c, a=a, log=log, txd=txd, urx=[(t - t0, v) for t, v in c.host_out[3]] if uart else [],
                utx=utx, urxd=urx)


@pytest.mark.parametrize("bit,phase", [(100, 0), (100, 3), pytest.param(67, 1, marks=SLOW),
                                       pytest.param(200, 2, marks=SLOW)])
def test_node_default_map_next_to_uart(bit, phase):
    both, can, uart = concurrent(bit, phase), concurrent(bit, phase, uart=False), concurrent(bit, phase, can=False)
    c, a = both["c"], both["a"]
    assert a.frames == [(0x1ABCDE5, [0x00, 0xFF, 0x5A, 0x81], 0, 1)] and a.acked and not a.errors
    assert tx_events(c) == [1] and rx_stream(c) == rx_expect(0x1ABCDE5, [0x00, 0xFF, 0x5A, 0x81], ext=True) + \
        rx_expect(0x0F8, [0xFF] * 4)
    assert [d[1] for d in uart_decode(both["txd"], 50)] == both["utx"] and [v for _, v in both["urx"]] == both["urxd"]
    assert both["log"] == can["log"] and both["txd"] == uart["txd"] and both["urx"] == uart["urx"]
    check_ovr(c)


# ---------------- 5.7: CAN FD without bit-rate switching, monitor only; CRC checked by host/canfd.py
def frames_of(stream):
    out, cur = [], []
    for v in stream:
        if v & E:
            out.append((cur, v & 0xFF))
            cur = []
        else:
            cur.append(v)
    return out


def fd_run(c, nodes, bits, log, tail=2500):
    nodes[0].send_raw(c.cycle + 20, bits)
    run(c, nodes, 20 + len(bits) * 100 + tail, log=log)


def fd_listen(var="base", phase=0):
    c, nodes, log = listen(var, phase, FD=1)
    for x in nodes:                                                # the model nodes are not FD receivers
        x.flags = x.ack = False
    return c, nodes, log


FD_FAST = [(False, 0x123, 0), (False, 0x7FF, 1), (False, 0x000, 8), (False, 0x2A5, 12), (False, 0x555, 16),
           (False, 0x0F8, 20), (False, 0x701, 64), (True, 0x1ABCDE5, 0), (True, 0x00000000, 8),
           (True, 0x1FFFFFFF, 64)]


def payload(n, seed):
    return [(seed * 37 + 11 * i) & 0xFF if i % 5 else (0x00, 0xFF)[i // 5 & 1] for i in range(n)]


def fd_check(c, nodes, log, ext, ident, data, **kw):
    n0 = len(frames_of(rx_stream(c)))
    fd_run(c, nodes, canfd_frame(ident, data, ext, **kw)[0], log)
    got = frames_of(rx_stream(c))[n0:]
    assert len(got) == 1 and got[0][1] == 6, (ident, len(data), [(len(g[0]), g[1]) for g in got])
    f = canfd.decode(got[0][0])
    assert f["ok"] and (f["ident"], f["ext"], f["data"], f["brs"], f["esi"]) == \
        (ident, ext, data, 0, kw.get("esi", 0)), (ident, len(data), f)


@pytest.mark.parametrize("var", ["base", "sjw"])
@pytest.mark.parametrize("ext,ident,n", FD_FAST[:6] + FD_FAST[7:9] +
                         [pytest.param(*f, marks=SLOW) for f in (FD_FAST[6], FD_FAST[9])])
def test_fd_frames(var, ext, ident, n):
    c, nodes, log = fd_listen(var, n % 4)
    fd_check(c, nodes, log, ext, ident, payload(n, ident & 255), esi=n & 1, ack_bits=1 + (n >> 3 & 1))
    assert silent(c, log)
    check_ovr(c)


@pytest.mark.slow
@pytest.mark.parametrize("var", ["base", "sjw"])
def test_fd_every_length(var):
    c, nodes, log = fd_listen(var, 2)
    for k, n in enumerate(CAN_FD_LEN):
        for ext in (False, True):
            ident = (0x1234567 * (k + 1) & 0x1FFFFFFF) if ext else (0x111 * k + 5) & 0x7FF
            fd_check(c, nodes, log, ext, ident, payload(n, k), esi=k & 1, ack_bits=k % 3)
    assert silent(c, log)
    check_ovr(c)


@pytest.mark.parametrize("var", [pytest.param("base", marks=SLOW), "sjw"])
@pytest.mark.parametrize("off", [-0.003, 0.003])
def test_fd_clock_offset_and_mixed(var, off):
    # FD and classic frames back to back, sender clock off by 0.3 %
    c, nodes, log = fd_listen(var, 1)
    nodes[0] = Can2Node(100 * (1 + off), ack=False, flags=False)
    run(c, nodes, 13 * 100, log=log)
    fd_check(c, nodes, log, False, 0x321, payload(24, 3))
    fb = can_stuff(can_bits(0x1ABCDE5, [1, 2, 3], ext=True)) + [1, 0, 1] + [1] * 7
    fd_run(c, nodes, fb, log)
    assert frames_of(rx_stream(c))[-1] == (rx_expect(0x1ABCDE5, [1, 2, 3], ext=True)[:-1], EV_OK)
    fd_check(c, nodes, log, True, 0x0ABCDEF, payload(64, 9))
    assert silent(c, log)


def fd_tail_start(bits, n, ack=1):
    # index of the fixed stuff bit that opens the CRC field
    w = 17 if n <= 16 else 21
    return len(bits) - (9 + ack) - (4 + w + (6 if w == 17 else 7))


@pytest.mark.parametrize("n", [8, pytest.param(32, marks=SLOW)])
@pytest.mark.parametrize("case", ["crc", "count", "data", "fsb", "fsb_last", "stuff", "delim"])
def test_fd_faults(case, n):
    c, nodes, log = fd_listen()
    data = [0x55 if case == "data" else 0x00] * n
    bits = list(canfd_frame(0x123, data)[0])
    s = fd_tail_start(bits, n)
    flip = {"crc": len(bits) - 10 - 1, "count": s + 1, "fsb": s, "fsb_last": len(bits) - 10 - 2,
            "delim": len(bits) - 10}.get(case)
    if case == "data":
        flip = next(k for k in range(40, s) if all(bits[j] != bits[j + 1] for j in range(k - 3, k + 3)))
    if case == "stuff":                                            # a stuff bit equal to the five before it
        flip = next(k for k in range(30, s - 1) if all(bits[k - j] == bits[k - 1] != bits[k] for j in range(1, 6)))
    bits[flip] ^= 1
    fd_run(c, nodes, bits, log)
    got = frames_of(rx_stream(c))
    if case in ("crc", "count", "data"):
        assert got[0][1] == 6 and not canfd.decode(got[0][0])["ok"], got[0]
        if case == "count":
            assert canfd.decode(got[0][0])["count_ok"] is False
    else:
        assert got[0][1] == (EV_STUFF if case == "stuff" else EV_FORM), (case, got[0][1], flip, s)
    fd_check(c, nodes, log, False, 0x321, payload(n, 1))           # the next frame is received
    assert silent(c, log)


def test_fd_bit_rate_switching_reported():
    c, nodes, log = fd_listen()
    bits = canfd_frame(0x123, [1, 2, 3, 4], brs=1)[0]
    fd_run(c, nodes, bits, log)
    assert frames_of(rx_stream(c))[0][1] == 7
    n0 = len(rx_stream(c))
    run(c, nodes, 13 * 100, log=log)
    fd_check(c, nodes, log, True, 0x100, payload(8, 2))
    assert silent(c, log) and len(rx_stream(c)) > n0


# an error only the chip's receiver sees in the chip's own frame (a pulse over its sample, not over E_TX's)
@pytest.mark.parametrize("var", ["base", "sjw"])
def test_own_frame_error_seen_by_receiver_only(var):
    c, node, log, t0, n = chip_send(var, flags=False)
    t = t0 + (n + 4) * 100                                         # EOF bit 2; receiver samples near +72
    run(c, [node], t - c.cycle, log=log)
    run(c, [node], clk(TXF[1], 100), log=log, glitch=lambda x: t + 66 <= x < t + 77)
    assert tx_events(c) == [3] and rx_stream(c) == rx_expect(*TXF, ev=EV_FORM), \
        (tx_events(c), [hex(v) for v in rx_stream(c)])
    assert len(flags_after(log, t)) == 1
    retry_ok(c)


def stress(img, ph, r):
    # a quarter of the paths of a node or monitor build per slot phase; the four phases cover all (test_sweep:
    # assembler bound >= measured on each step)
    names = {a: img.src[a][2].split(";")[0] for a in img.words}
    listen_only = len(img.engines) == 1
    fd = any("fdlen" in s for s in names.values())
    c = boot(img, ph)
    etx = None if listen_only else [e for e in img.engines if img.engines[e]["pads"]][0]
    a, b = Can2Node(100, sjw=12), Can2Node(100, sjw=12)

    def go(n, **kw):
        run(c, [a, b], n, **kw)

    def fresh(**kw):
        nonlocal a, b
        a, b = Can2Node(100 * r.uniform(0.996, 1.004), sjw=12, **kw), Can2Node(100, sjw=12, ack=listen_only)
        go(1400)

    def one(ident, data, ext=False, bits=None, force=(), tail=1800, **kw):
        a.send(c.cycle + 20 + r.randrange(9), ident, data, ext=ext, bits=bits, **kw)
        t0, n = a.tx["t0"], a.tx["n"]
        a.force = [(t0 + (n + k) * 100 + 3, t0 + (n + k) * 100 + 97) for k in force]
        go(clk(data, 100, ext) + tail)
    go(1400)
    part = ph % 4
    if part == 0:                                                  # frames received, pulses inside frames
        g = c.cycle + 30
        go(300, glitch=lambda t: g <= t < g + 9)                   # glitch on an idle bus
        one(0x123, [r.getrandbits(8) for _ in range(r.randint(1, 8))])
        one(r.getrandbits(29), [0xFF] * 4, True)
        one(r.getrandbits(29), [], True, rtr=True, dlc=r.randrange(16))
    for _ in range(3 if part == 0 else 0):                         # pulses inside a frame: resync paths
        t = c.cycle + 3000 + r.randrange(500)
        a.send(c.cycle + 20, 0x7F0, [0x55, 0xFF, 0x00])
        go(clk([0] * 3, 100) + 1500, flip=lambda x: t <= x < t + 6 or t + 900 <= x < t + 905)
        fresh()
    for bits in (bad_stuff_bits(0x123, [0, 0x42]), bad_crc_bits(0x2A5, [0x81])) if part == 1 else ():
        one(0, [0], bits=bits, tail=2800)
        fresh()
    for k in (0, 2, 5, 9, 10, 11) if part == 1 else ():            # delimiters, EOF, intermission
        one(0x2A5, [1], force=(k,), tail=3000)
        fresh()
    for dbit in (3, 8) if part == 1 else ():                       # inside the error delimiter
        a.send(c.cycle + 20, 0x2A5, [1])
        t = a.tx["t0"] + a.tx["n"] * 100
        a.force = [(t + 3, t + 97)]
        go(t - c.cycle + 750)
        t += 800 + (dbit - 1) * 100
        a.force = [(t + 5, t + 95)]
        go(4500)
        fresh()
    if part == 0:
        a.send(c.cycle + 20, 0x111, [2])                           # next SOF in intermission bit 3
        t0, n = a.tx["t0"], a.tx["n"]
        go((n + 12) * 100 - 25)
        a.send(t0 + (n + 12) * 100, 0x112, [3])
        go(9000)
    if fd and part >= 2:
        fresh()
        a.flags = a.ack = b.flags = False                          # the model nodes are not FD receivers
        for ext, ident, k, ack in ((False, 0x123, 0, 0), (True, 0x1ABCDE5, 12, 2), (False, 0x7FF, 64, 1),
                                   (True, 5, 3, 2)):
            a.send_raw(c.cycle + 20, canfd_frame(ident, payload(k, k), ext, ack_bits=ack)[0])
            go(100 * (90 + 11 * k) + 2000)
        for flip in (0, 1):
            bits = list(canfd_frame(0x123, [0] * 8)[0])
            bits[fd_tail_start(bits, 8) if flip == 0 else len(bits) - 11] ^= 1
            a.send_raw(c.cycle + 20, bits)
            go(17000)
        a.send_raw(c.cycle + 20, canfd_frame(0x123, [1], brs=1)[0])
        go(12000)
        fresh()
    if not listen_only and part >= 2:
        def send(ident, data, ext=False, rtr=False, wait=0, **kw):
            c.host_in[etx] += can_host_tx2(ident, data, rtr, ext)
            go(wait or clk(data, 100, ext) + 2000, **kw)
        if part == 3:
            return stress_tx_errors(c, go, fresh, send, etx)
        send(0x155, [r.getrandbits(8) for _ in range(r.randint(0, 8))])
        send(r.getrandbits(29), [0xAA] * 4, True)
        fresh()
        a.send_on_sof(r.randrange(9), 0x100, [1])
        send(0x101, [2], wait=9000)
        send(0x101, [2], wait=9000)
    return c


def stress_tx_errors(c, go, fresh, send, etx):
    fresh(ack=False)
    send(0x456, [1])
    n = len(can_stuff(can_bits(0x2C3, [0x0F, 0xF0])))
    for k in (0, 3, 9, 10):                                        # disturbances in the chip's own frame
        fresh()
        c.host_in[etx] += can_host_tx2(0x2C3, [0x0F, 0xF0])
        t = c.cycle + 18 + (n + k) * 100
        go(9000, line=lambda x, t=t: 0 if t <= x < t + 90 else 1)
    fresh()
    c.host_in[etx] += can_host_tx2(0x2C3, [0x0F, 0xF0])
    t = c.cycle + 18 + (n + 4) * 100                               # a pulse the receiver alone samples
    go(9000, glitch=lambda x: t + 66 <= x < t + 77)
    fresh()
    c.host_in[etx] += can_host_tx2(0x2C3, [0x0F, 0xF0])           # a bit error in the data
    t = c.cycle + 2500
    go(9000, line=lambda x: 0 if t <= x < t + 300 else 1)
    return c


# ---------------- rates: one battery of frames both ways, +-0.3 % sender clock, arbitration, delimiter errors
def battery(var, bit, defs=None, quick=False):
    d = dict(V[var], **({"SJW": bit * 12 // 100} if V[var].get("SJW") else {}))
    img = image(dict(d, BIT=bit, **(defs or {})))
    listen_only = len(img.engines) == 1
    bad = []
    for k, (off, ph) in enumerate(((0.003, 0), (-0.003, 1), (0.0, 2), (0.0, 3))[:2 if quick else 4]):
        c = boot(img, ph)
        log = []
        a, b = Can2Node(bit * (1 + off), sjw=bit // 8), Can2Node(bit, sjw=bit // 8, ack=listen_only)
        run(c, [a, b], 13 * bit)
        exp = []
        for ext, ident, data in (FRAMES[2 * (k & 1)], FRAMES[1 + 2 * (k & 1)]):
            a.send(c.cycle + 20 + ph, ident, data, ext=ext)
            run(c, [a, b], clk(data, bit, ext))
            exp += rx_expect(ident, data, ext=ext)
        if rx_stream(c) != exp or a.errors or not a.acked:
            bad.append((off, "rx"))
        if not listen_only:
            c.host_in[ETX] += can_host_tx2(0x1ABCDE5, [0x00, 0xFF, 0x3C], ext=True)
            run(c, [a, b], clk([0] * 3, bit, True))
            a.send_on_sof(bit // 20, 0x100, [0x22])
            c.host_in[ETX] += can_host_tx2(0x101, [0x11])
            run(c, [a, b], 3 * clk([0], bit))
            if tx_events(c) != [1, 2] or len(a.frames) != 1 or a.errors or b.errors:
                bad.append((off, "tx", tx_events(c)))
            c.host_in[ETX] += can_host_tx2(0x101, [0x11])
            run(c, [a, b], 2 * clk([0], bit))
            if tx_events(c) != [1, 2, 1]:
                bad.append((off, "retry", tx_events(c)))
        for pos, ev in ((5, EV_FORM), (10, EV_OVLD)):              # EOF bit 3, intermission bit 1
            a, b = Can2Node(bit * (1 + off), flags=False), Can2Node(bit, ack=listen_only, flags=False)
            run(c, [a, b], 14 * bit, log=log)
            n0 = len(rx_stream(c))
            a.send(c.cycle + 20, *RXF)
            t = int(a.tx["t0"] + (a.tx["n"] + pos) * a.bit)
            a.force = [(t + bit // 20 + 1, t + bit - bit // 20 - 1)]
            run(c, [a, b], clk(RXF[1], bit), log=log)
            want = rx_expect(*RXF, ev=EV_FORM) if ev == EV_FORM else rx_expect(*RXF) + [E | EV_OVLD]
            f = [r for r in runs(log, 2, t) if r[1] > 5 * bit - bit // 4]
            if rx_stream(c)[n0:] != want or (len(f) != 0 if listen_only else
                                             len(f) != 1 or not bit - 5 <= f[0][0] - t <= bit + 35):
                bad.append((off, "eof", pos, [hex(v) for v in rx_stream(c)[n0:]], f))
        if not listen_only:                                        # own frame: dominant EOF bit 7, then no ACK
            n = len(can_stuff(can_bits(*TXF)))
            for dist, ev, kw in (((n + 9), 3, {}), (None, 4, {"ack": False})):
                a, b = Can2Node(bit, flags=False, **kw), Can2Node(bit, ack=False, flags=False)
                run(c, [a, b], 14 * bit, log=log)
                del log[:]
                ev0 = len(tx_events(c))
                c.host_in[ETX] += can_host_tx2(*TXF)
                run(c, [a, b], 6 * bit, log=log)
                if dist is not None:
                    t = runs(log, 2)[0][0] + dist * bit
                    a.force = [(t + bit // 16 + 1, t + bit - bit // 16)]
                run(c, [a, b], clk(TXF[1], bit) + 20 * bit, log=log)
                if tx_events(c)[ev0:] != [ev]:
                    bad.append((off, "own", dist, tx_events(c)[ev0:]))
        if any(e.ovr for e in c.eng):
            bad.append((off, "ovr"))
    return bad


# claimed minimum clk per bit (50 MHz): name -> (variant, defines, BIT)
RATES = {"node": ("base", {}, 50), "node-sjw": ("sjw", {}, 64), "node-triple": ("triple", {}, 71),
         "node-all": ("all", {}, 80), "node-default-map": ("base", {"SLOTS": 0}, 67),
         "node-all-default-map": ("all", {"SLOTS": 0}, 140), "listen": ("base", {"LISTEN": 1}, 50),
         "listen-all": ("all", {"LISTEN": 1}, 64), "listen-default-map": ("base", {"LISTEN": 1, "SLOTS": 0}, 64),
         "listen-sjw-default-map": ("sjw", {"LISTEN": 1, "SLOTS": 0}, 100)}
FAST_RATES = ("node", "node-sjw")


@pytest.mark.parametrize("name", [n if n in FAST_RATES else pytest.param(n, marks=SLOW) for n in RATES])
def test_rate(name):
    var, defs, bit = RATES[name]
    bad = battery(var, bit, defs, quick=name in FAST_RATES)
    record("CAN rate %s: BIT %d (%.0f kbit/s at 50 MHz)" % (name, bit, 50e3 / bit), not bad, str(bad or "pass"))
    assert not bad, bad


# E_TX never resynchronises: 29-bit arbitration (33 bits) against a node with a different bit time
@pytest.mark.parametrize("off,win", [(-0.005, "chip"), (0.005, "node")] +
                         [pytest.param(s * 0.008, w, marks=SLOW) for s in (-1, 1) for w in ("chip", "node")])
@pytest.mark.parametrize("var", ["base", "sjw"])
def test_long_arbitration_with_clock_offset(var, off, win):
    mine, theirs = (X | 0x2AAAA, X | 0x2AAAB) if win == "chip" else (X | 0x2AAAB, X | 0x2AAAA)
    c, node = setup(var, nbit=100 * (1 + off))
    node.send_on_sof(2, theirs, [0x22], False, True)
    c.host_in[ETX] += can_host_tx2(mine, [0x33], ext=True)
    run(c, [node], clk([1], 100, True) * 2)
    if win == "chip":
        assert node.frames == [(mine, [0x33], 0, 1)] and tx_events(c) == [1] and not node.errors
    else:
        assert node.sent == [(theirs, [0x22], 0, 1)] and tx_events(c) == [2] and not node.errors


@pytest.mark.slow
@pytest.mark.parametrize("node_wins", [True, False])
def test_node_sof_first(node_wins):
    # the node's SOF lands 0..24 clk before the chip's own SOF would: the chip defers or arbitrates, no error
    nid, mine = (0x100, 0x101) if node_wins else (0x102, 0x101)
    probe, pn = setup()
    probe.host_in[ETX] += can_host_tx2(mine, [0x5A])
    log = []
    run(probe, [pn], 400, log=log)
    ts = next(t for t, _, d in log if d)
    for x in range(0, 25, 4):
        c, node = setup()
        c.host_in[ETX] += can_host_tx2(mine, [0x5A])
        run(c, [node], ts - x - c.cycle)
        node.send(c.cycle, nid, [0xC3])
        run(c, [node], 3 * clk([0, 0], 100))
        assert not node.errors and tx_events(c) in ([2], [1]), (x, node.errors, tx_events(c))
        got = [f[0] for f in node.frames] + [f[0] for f in node.sent]
        assert (mine in got) == (tx_events(c) == [1]), (x, got, tx_events(c))
        if node_wins:
            assert nid in got, (x, got)                            # chip lost, or deferred and sent after it
        else:
            assert tx_events(c) == [1], (x, got, tx_events(c))


FD_RATES = {"fd": ("base", 1, 50), "fd-sjw": ("sjw", 1, 64), "fd-default-map": ("base", 0, 64)}


@pytest.mark.slow
@pytest.mark.parametrize("name", list(FD_RATES))
def test_fd_rate(name):
    var, slots, bit = FD_RATES[name]
    d = dict(V[var], BIT=bit, LISTEN=1, FD=1, SLOTS=slots, **({"SJW": bit * 12 // 100} if var == "sjw" else {}))
    img = image(d)
    bad = []
    for ph, off in ((0, 0.003), (1, -0.003)):
        c, nodes, log = boot(img, ph), [Can2Node(bit * (1 + off), ack=False, flags=False)], []
        run(c, nodes, 13 * bit)
        for ext, ident, n in ((False, 0x123, 0), (True, 0x1ABCDE5, 64), (False, 0x7FF, 16), (True, 5, 20),
                              (False, 0, 8)):
            bits = canfd_frame(ident, payload(n, ident & 255), ext)[0]
            n0 = len(frames_of(rx_stream(c)))
            nodes[0].send_raw(c.cycle + 20, bits)
            run(c, nodes, 20 + len(bits) * bit + 25 * bit)
            got = frames_of(rx_stream(c))[n0:]
            if len(got) != 1 or got[0][1] != 6 or not canfd.decode(got[0][0])["ok"]:
                bad.append((off, ext, n, [g[1] for g in got]))
        if c.eng[ERX].ovr:
            bad.append((off, "ovr"))
    record("CAN rate %s monitor: BIT %d (%.0f kbit/s at 50 MHz)" % (name, bit, 50e3 / bit), not bad,
           str(bad or "pass"))
    assert not bad, bad


# the ACK leaves the pad a few clk after the slot's bit boundary (E_RX raises a flag, E_TX's watcher drives)
@pytest.mark.parametrize("var,bit", [("base", 50), ("base", 100), pytest.param("all", 80, marks=SLOW)])
def test_ack_latency(var, bit):
    seen = []
    for ph in range(4):
        c, node = setup(var, bit=bit, phase=ph)
        log = []
        node.send(c.cycle + 20 + ph, 0x123, [0x55])
        t = node.tx["t0"] + (node.tx["n"] + 1) * bit
        run(c, [node], clk([0], bit), log=log)
        f = runs(log, 2, t - bit)
        assert node.acked and len(f) == 1, f
        seen.append(f[0][0] - t)
    record("CAN %s BIT %d: ACK drive starts clk after the slot's bit boundary" % (var, bit), max(seen) <= 14,
           "%d..%d" % (min(seen), max(seen)))
    assert 6 <= min(seen) and max(seen) <= 14, seen


# ---------------- review: a second receiver, loop delay, late host bytes, own dominant bit, BRS, FD details
def early_ack(c, node, bit, early, bits=None):
    # a second receiver's ACK reaches the wire `early` clk before the sender's ACK slot boundary
    log = []
    node.send(c.cycle + 20, 0x123, [0x55], bits=bits)
    ack = int(node.tx["t0"] + (node.tx["n"] + 1) * node.bit)
    run(c, [node], clk([0], bit) + 1500, log=log, line=lambda t: 0 if ack - early <= t < ack + bit - early else 1)
    return ack, log


@pytest.mark.parametrize("var,bit,early", [("base", 100, 2), ("base", 100, 12), ("base", 50, 5), ("triple", 100, 5),
                                           ("sjw", 100, 5)] +
                         [pytest.param(v, 100, e, marks=SLOW) for v in V for e in (1, 8, 16, 20)])
def test_second_receiver_ack_early(var, bit, early):
    c, node = setup(var, bit=bit)
    ack, log = early_ack(c, node, bit, early)
    assert node.sent and not node.errors and rx_stream(c) == rx_expect(0x123, [0x55]), \
        (node.errors, [hex(v) for v in rx_stream(c)])
    f = runs(log, 2, ack - bit)
    assert len(f) == 1 and 0 <= f[0][0] - ack <= 16 and f[0][1] <= bit + 6, (f, ack)


@pytest.mark.parametrize("var", ["base", pytest.param("triple", marks=SLOW)])
def test_crc_error_flag_beside_an_early_ack(var):
    # this node sees a CRC error while another receiver acknowledges early: the flag still starts at EOF bit 1
    c, node = setup(var, flags=False)
    ack, log = early_ack(c, node, 100, 8, bits=bad_crc_bits(0x123, [0x55]))
    assert rx_stream(c)[-1] == E | EV_CRC
    f = flags_after(log, ack - 100)
    assert len(f) == 1 and 200 <= f[0][0] - ack <= 230, (f, ack)


# measured: the widest TXD -> bus -> RXD delay (clk) at which frames both ways and arbitration still pass
LOOP = [("base", 50, {}, 3), ("base", 67, {}, 9), ("base", 80, {}, 12), ("base", 100, {}, 18),
        ("sjw", 100, {}, 17), ("triple", 100, {}, 15), ("all", 100, {}, 15), ("base", 100, {"SLOTS": 0}, 12),
        ("all", 140, {"SLOTS": 0}, 14)]


@pytest.mark.parametrize("var,bit,defs,d", [pytest.param(*x, marks=() if x[:2] == ("base", 100) and not x[2]
                                                         else SLOW) for x in LOOP])
def test_loop_delay(var, bit, defs, d):
    sjw = {"SJW": bit * 12 // 100} if V[var].get("SJW") else {}
    img = image(dict(V[var], BIT=bit, **sjw, **defs))
    for ph in range(4):
        c = boot(img, ph)
        a, b = Can2Node(bit, sjw=bit // 8), Can2Node(bit, sjw=bit // 8, ack=False)
        run(c, [a, b], 14 * bit, delay=d)
        c.host_in[ETX] += can_host_tx2(0x1ABCDE5, [0x00, 0xFF, 0x3C], ext=True) + can_host_tx2(0x123, [0x55, 0xFF])
        run(c, [a, b], clk([0] * 3, bit, True) + clk([0] * 2, bit), delay=d)
        assert tx_events(c) == [1, 1] and not a.errors, (ph, tx_events(c), a.errors)
        n0 = len(rx_stream(c))
        a.send(c.cycle + 20, 0x0F8, [0xFF] * 4)
        run(c, [a, b], clk([0] * 4, bit), delay=d)
        assert rx_stream(c)[n0:] == rx_expect(0x0F8, [0xFF] * 4) and a.acked and not a.errors
        a.send_on_sof(bit // 20, 0x100, [0x22])
        c.host_in[ETX] += can_host_tx2(0x101, [0x11])
        run(c, [a, b], 3 * clk([0], bit), delay=d)
        assert tx_events(c)[-1] == 2 and not a.errors, (ph, tx_events(c), a.errors)
    record("CAN %s BIT %d %s: loop delay %d clk (%d ns) passes" % (var, bit, defs or "", d, 20 * d), True, "pass")


def late_byte(arrive, phase=0, cut=2, var="base"):
    # the first `cut` bytes of a frame are queued, the rest `arrive` clk after its start of frame; then a second frame
    c, node = setup(var, phase=phase)
    full = can_host_tx2(0x2C3, [0x0F, 0xF0])
    c.host_in[ETX] += full[:cut]
    node.send_on_sof(0, 0x0C3, [0x22])                             # the chip loses at identifier bit 2
    log = []
    while not any(d for _, _, d in log):
        run(c, [node], 1, log=log)
    t0 = next(t for t, _, d in log if d)
    run(c, [node], t0 + arrive - c.cycle)
    c.host_in[ETX] += full[cut:]
    run(c, [node], 2 * clk([0, 0], 100))
    ev1 = tx_events(c)
    assert ev1 in ([2], [3]) and not c.host_in[ETX], (arrive, ev1, c.host_in[ETX])
    node = Can2Node(100)
    run(c, [node], 25 * 100)
    c.host_in[ETX] += can_host_tx2(0x155, [0xA5, 0x5A])
    run(c, [node], clk([0, 0], 100))
    assert node.frames == [(0x155, [0xA5, 0x5A], 0, 0)] and tx_events(c)[len(ev1):] == [1], \
        (arrive, ev1, tx_events(c), node.frames, node.errors)


@pytest.mark.parametrize("arrive", [0, 262, 270, 274, 275, 276, 280, 600])
def test_late_host_byte_keeps_the_stream_aligned(arrive):
    late_byte(arrive)


@pytest.mark.slow
@pytest.mark.parametrize("phase", range(4))
def test_late_host_byte_every_clock(phase):
    for arrive in range(250, 310):
        late_byte(arrive, phase, var="base" if phase % 2 else "all")


@pytest.mark.parametrize("arrive", [150, 400])
def test_late_host_byte_without_another_sender_gives_up_the_frame(arrive):
    c, node = setup()
    full = can_host_tx2(0x2C3, [0x0F, 0xF0])
    c.host_in[ETX] += full[:3]                                     # B1 only: B2 is due 11 bits after the SOF
    run(c, [node], 1000 + arrive)
    c.host_in[ETX] += full[3:] + can_host_tx2(0x111, [7])
    run(c, [node], 3 * clk([0, 0], 100))
    assert tx_events(c) == [3, 1] and node.frames == [(0x111, [7], 0, 0)], (tx_events(c), node.frames)


@pytest.mark.parametrize("var", ["base", "all"])
def test_own_dominant_bit_read_recessive_is_a_bit_error(var):
    c, node = setup(var, flags=False)
    log = []
    c.host_in[ETX] += can_host_tx2(*TXF)
    while not any(d for _, _, d in log):
        run(c, [node], 1, log=log)
    t0 = next(t for t, _, d in log if d)
    run(c, [node], clk(TXF[1], 100), log=log, flip=lambda t: t0 + 55 <= t < t0 + 98)     # the SOF read recessive
    assert tx_events(c)[0] == 3, tx_events(c)
    assert not any(d for t, _, d in log if t > t0 + 4000)          # the pad is released again
    retry_ok(c)


@pytest.mark.parametrize("db", [25, pytest.param(20, marks=SLOW), pytest.param(50, marks=SLOW)])
def test_fd_after_a_bit_rate_switch(db):
    # a data phase really at db clk per bit: one event 7, then the next two classic frames, nothing else
    for seed in range(3):
        c, nodes, log = fd_listen("base", seed)
        data = payload(8 if seed < 2 else 64, seed)
        bits = canfd_frame(0x2A5, data, brs=1)[0] + [1, 1, 1]              # and the intermission
        j = next(i for i, (x, y) in enumerate(zip(bits, canfd_frame(0x2A5, data)[0])) if x != y) + 1
        end = len(bits) - 13                                       # CRC delimiter: nominal rate again
        follow = []
        for fid, d in ((0x321, [0x5A]), (0x456, [1, 2])):
            follow += can_stuff(can_bits(fid, d)) + [1, 0, 1] + [1] * 10
        times = [0]
        for k in range(len(bits) + len(follow)):
            times.append(times[-1] + (db if j <= k < end else 100))
        wave_bits, t0 = bits + follow, c.cycle + 20

        def line(t):
            k = bisect.bisect_right(times, t - t0) - 1
            return wave_bits[k] if 0 <= k < len(wave_bits) else 1
        run(c, nodes, times[-1] + 3000, line=line, log=log)
        got = frames_of(rx_stream(c))
        assert [e for _, e in got] == [7, EV_OK, EV_OK], (db, seed, [e for _, e in got])
        assert got[1][0] == rx_expect(0x321, [0x5A], ev=None) and silent(c, log)


def test_fd_reserved_bit_recessive_not_ok():
    c, nodes, log = fd_listen()
    fd_run(c, nodes, canfd_frame(0x123, [1, 2], res=1)[0], log)
    chunk, ev = frames_of(rx_stream(c))[0]
    f = canfd.decode(chunk)
    assert ev == 6 and f["res"] == 1 and not f["ok"]


def test_fd_build_receives_classic_frames():
    c, nodes, log = fd_listen()
    a = nodes[0] = Can2Node(100, flags=False)
    nodes.append(Can2Node(100, flags=False))
    run(c, nodes, 13 * 100, log=log)
    exp = []
    for ident, data, kw in ((0x123, [1, 2], {}), (0x7FF, [], dict(rtr=True, dlc=4)), (0x000, [0] * 8, {}),
                            (0x1ABCDE5, [], dict(rtr=True, dlc=2, ext=True)),
                            (0x2A5, list(range(8)), dict(dlc=15))):
        a.send(c.cycle + 20, ident, data, **kw)
        run(c, nodes, clk([0] * 8, 100, True), log=log)
        exp += rx_expect(ident, data, int(kw.get("rtr", 0)), kw.get("ext", False), kw.get("dlc"))
    assert rx_stream(c) == exp and silent(c, log), [hex(v) for v in rx_stream(c)]


@pytest.mark.parametrize("var", ["base", "all"])
def test_listen_start_of_frame_in_intermission_bit_3_after_an_error(var):
    c, nodes, log = listen(var)
    nodes[0].flags = nodes[0].ack = nodes[1].flags = nodes[1].ack = False
    f1 = can_stuff(can_bits(0x123, [0x55]))
    f2 = can_stuff(can_bits(0x321, [0x5A]))
    # dominant CRC delimiter, six-bit flag, delimiter, two intermission bits, the next SOF in the third
    wire = f1 + [0] + [0] * 6 + [1] * 8 + [1] * 2 + f2 + [1, 0, 1] + [1] * 10
    nodes[0].send_raw(c.cycle + 20, wire)
    run(c, nodes, (len(wire) + 20) * 100, log=log)
    assert rx_stream(c) == rx_expect(0x123, [0x55], ev=EV_FORM) + rx_expect(0x321, [0x5A]) and silent(c, log), \
        [hex(v) for v in rx_stream(c)]


@pytest.mark.parametrize("var", ["base", "all"])
def test_node_start_of_frame_in_intermission_bit_3_after_an_error(var):
    c, node = setup(var, flags=False, ack=False)
    f1 = can_stuff(can_bits(0x123, [0x55]))
    f2 = can_stuff(can_bits(0x321, [0x5A]))
    # the chip's flag follows the dominant CRC delimiter (bits 1..6), delimiter 8, intermission 2, then the SOF
    wire = f1 + [0] + [1] * 6 + [1] * 8 + [1] * 2 + f2 + [1, 0, 1] + [1] * 10
    node.send_raw(c.cycle + 20, wire)
    run(c, [node], (len(wire) + 20) * 100)
    assert rx_stream(c) == rx_expect(0x123, [0x55], ev=EV_FORM) + rx_expect(0x321, [0x5A]), \
        [hex(v) for v in rx_stream(c)]


def test_sjw_build_refuses_a_bit_time_it_cannot_compare():
    with pytest.raises(Exception, match="outside 0..255|CN"):
        image(dict(BIT=1000, SJW=120))
