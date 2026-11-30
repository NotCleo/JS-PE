# can2b.s (D268) on the ISS against models.Can2Node (ISO 11898-1 rules, independent of the program).
import pytest
from harness import prog, boot, record
from models import Can2Node, can_bits, can_stuff, can_host_tx2

ETX, ERX = 0, 1
SLOW = pytest.mark.slow
EV_OK, EV_CRC, EV_STUFF, EV_FORM, EV_OVLD = range(1, 6)
E = 0x100                                                          # event flag in a stream item
# build variants: (name, defines)
V = {"base": {}, "sjw": {"SJW": 12}, "triple": {"TRIPLE": 1}, "all": {"SJW": 12, "TRIPLE": 1}}


def chip_dom(c):
    return (c.uio_oe >> 4 & 1) and not (c.uio_out >> 4 & 1)


def run(c, nodes, n, glitch=None, log=None, line=None):
    # wired AND of the chip, every node and line(t); glitch(t): dominant pulse at the chip input only
    for _ in range(n):
        t = c.cycle
        bus = 0 if chip_dom(c) or any(x.drive(t) == 0 for x in nodes) or (line and line(t) == 0) else 1
        for x in nodes:
            x.observe(t, bus)
        if log is not None:
            log.append((t, bus, chip_dom(c)))
        c.step(0x08, (0 if glitch and glitch(t) else bus) << 4)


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
ARBC = [(i, d, v) for i in range(len(ARB)) for d, v in ((0, "base"), (6, "all"))] + \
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
@pytest.mark.parametrize("pos", [0, 2, 3, 4, 8])                   # CRC delim, ACK delim, EOF 1, 2, 6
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
@pytest.mark.parametrize("dbit,ev", [(2, EV_FORM), (5, EV_FORM), (7, EV_FORM), (8, EV_OVLD)])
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
@pytest.mark.parametrize("pos", [0, 2, 3, 6, 8, 9])                # CRC delim, ACK delim, EOF 1, 4, 6, 7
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
