# RND2 (docs/spec/rnd_design.md, D283): seeded random regression of every program in the ISS. Payload, rate,
# slot phase and injected errors drawn per seed; expected results from the stimulus, checked by the directed tests'
# models. JSPE_RND_SEEDS seeds per program (default 2); 200 for the sign-off run.
import os
import random
import sys
import zlib
import pytest
from harness import ROOT, prog, boot, simulate, changes
from models import UartSender, uart_decode

sys.path.insert(0, os.path.join(ROOT, "host"))
import extras_layers as xl                                            # noqa: E402
SEEDS = range(int(os.environ.get("JSPE_RND_SEEDS", "2")))
GEN = {}


def gen(f):
    GEN[f.__name__[2:]] = f
    return f


def rev(v, n):
    return int(format(v, "0%db" % n)[::-1], 2)


def maybe(r, p=0.5):
    return r.random() < p


# ---------------- UART
@gen
def g_uart_tx(r):
    if maybe(r, 0.3):
        return uart_tx_faults(r)
    db, par = r.choice((5, 6, 7, 8, 8, 9)), r.choice((0, 1, 2))
    stop = r.choice(("", "STOP2", "STOP15")) if db < 9 else ""
    baud = r.choice((115200, 460800, 921600, 1000000, 2000000, 3000000))
    inv, msb = int(maybe(r, 0.2)), int(maybe(r, 0.2))
    vals = [r.getrandbits(db) for _ in range(r.randint(1, 12))]
    host = [b for v in vals for b in ([v & 0xFF, v >> 8] if db == 9 else [v])]
    defs = dict(BAUD=baud, DBITS=db, PARITY=par, INV=inv, MSB=msb, **({stop: 1} if stop else {}))
    c = boot(prog("uart_tx", **defs), r.randrange(4))
    simulate(c, 25)
    c.host_in[0] += host
    nom = 50e6 / baud
    simulate(c, int(nom * 14 * (len(vals) + 1)) + 200)
    line = [x for x in changes(c, lambda uo, a, b: (uo & 1) ^ inv, 1) if x[0] > 30]
    dec = uart_decode(line, nom, db, par)
    got = [rev(d[1], db) if msb else d[1] for d in dec]
    assert got == vals and all(d[2] and d[3] for d in dec), (defs, vals, dec)
    assert c.eng[0].ovr == 0 and c.eng[0].late == 0


def uart_tx_faults(r):
    from test_faults import uart_loop, fword
    n, par = r.randint(2, 10), r.choice((0, 1))
    data = [r.getrandbits(8) for _ in range(n)]
    faults, want = {}, []
    for k, ch in enumerate(data):
        typ = r.choice((0, 0, 2, 3) + ((1,) if par else ()))
        if typ:
            faults[k] = fword(typ, arg=r.randint(12, 36)) if typ == 3 else fword(typ)   # uart_loop: 40 bits per char
        want += {0: [ch], 1: [ch, 0x102], 2: [ch, 0x101], 3: [0x00, 0x101]}[typ]
    c, rx, dec, fired = uart_loop(data, faults, r.choice((1000000, 1086956, 500000)), r.randrange(4), PARITY=par)
    assert rx == want and fired == [0] * n, (data, faults, rx)


@gen
def g_uart_rx(r):
    db, par = r.choice((5, 7, 8, 8, 9)), r.choice((0, 1, 2))
    baud = r.choice((115200, 460800, 921600, 1000000, 2000000))
    inv, msb = int(maybe(r, 0.2)), int(maybe(r, 0.2))
    vals = [r.getrandbits(db) for _ in range(r.randint(1, 10))]
    bad_stop, bad_par, brk = set(), set(), set()
    for k in range(len(vals)):
        e = r.choice((0, 0, 0, 1, 2, 3))
        if e == 1:
            bad_stop.add(k)
        elif e == 2 and par:
            bad_par.add(k)
        elif e == 3:
            brk.add(k)
    want = []
    for k, v in enumerate(vals):
        if k in brk:
            # odd parity: the all-0 break also fails parity
            want += [0x00] + ([0x00] if db == 9 else []) + ([0x102] if par == 2 else []) + [0x101]
            continue
        want += [v & 0xFF, v >> 8] if db == 9 else [v]
        want += [0x102] if k in bad_par else []
        want += [0x101] if k in bad_stop else []
    nom = 50e6 / baud
    f = r.uniform(0.98, 1.02)
    gap = 0.0 if maybe(r) else r.uniform(0, 3) * nom
    gap = max(gap, nom) if bad_stop else gap           # stop bit 0 then start at once: no start edge
    sent = [rev(v, db) if msb else v for v in vals]
    c = boot(prog("uart_rx", BAUD=baud, DBITS=db, PARITY=par, INV=inv, MSB=msb), r.randrange(4))
    s = UartSender(nom * f, sent, db, par, t0=c.cycle + 20 + r.random() * 5, gap=gap, inv=bool(inv),
                   bad_stop=bad_stop, bad_parity=bad_par, breaks=brk)
    simulate(c, int(s.end) + int(4 * nom) + 200, lambda t, ch: (s.level(t) << 7 | 8, 0))
    got = [v for _, v in c.host_out[1]]
    assert got == want, (baud, db, par, inv, msb, f, [hex(v) for v in vals], sorted(bad_stop), sorted(bad_par),
                         sorted(brk), [hex(v) for v in got])


# ---------------- SPI
@gen
def g_spi_ctrl(r):
    from test_spi import ctrl_fmt_run
    bit, smp = r.choice(((8, 6), (10, 5), (12, 8), (13, 6), (16, 8), (50, 25), (200, 100)))
    xfers = tuple(r.randint(1, 6) for _ in range(r.randint(1, 3)))
    ctrl_fmt_run(r.randrange(4), r.randrange(2), r.randint(1, 16), r.randrange(4), xfers, bit, smp,
                 r.choice((6, 7, 8, 12, 16, 40)), r.getrandbits(32))


def fields(w):
    return w >> 12 & 7, w >> 8 & 15, w & 0xFF


@gen
def g_spi_tgt(r):
    if maybe(r, 0.4):
        return spi_tgt_faults(r)
    from test_spi import tgt_run, TAB
    mode = r.randrange(4)
    T = r.choice((25, 30, 40, 50, 100))
    n = r.randint(1, 3)
    cmds = [r.randrange(8 - n) for _ in range(r.randint(1, 4))]
    c, img, ctrls, got = tgt_run(T, mode, cmds, n, r.randrange(4), r.random(), MODE12=int(mode in (1, 2)))
    for cm, g in zip(cmds, got):
        assert g == [0] + TAB[cm:cm + n], (mode, T, cmds, got)
    assert c.eng[0].ovr == 0


def spi_tgt_faults(r):
    import fault
    from models import SpiController
    from test_first import Seq
    from test_faults import spi_expect, CS_SETUP
    n = r.randint(2, 8)
    camp = dict(fault.campaign(r.getrandbits(16), "spi_tgt", n, r.randint(1, n), pos_max=4))
    c = boot(prog("spi_tgt", FAULTS=1), r.randrange(4))
    for k in range(n):
        cm = r.randrange(3)
        if k in camp:
            c.mem[MAPF()] = camp[k]
        x = SpiController(50, 0, [cm] + [0] * 5, t0=c.cycle + 40, cs_setup=CS_SETUP)

        def inputs(tt, ch, x=x):
            s = Seq([x])
            miso = (ch.uio_out >> 2) & (ch.uio_oe >> 2) & 1
            return 8, (s.sck(tt) if tt >= x.cs_lo else 0) << 3 | s.cs(tt) | s.mosi(tt) << 1 | miso << 2
        t0 = c.cycle
        simulate(c, int(x.cs_hi - t0) + 40, inputs)
        got = x.sample([e for e in changes(c, lambda uo, o, oe: (o >> 2) & (oe >> 2) & 1) if e[0] >= t0])
        want = spi_expect(cm, 5, *[fields(camp[k])[i] for i in (1, 0, 2)]) if k in camp else spi_expect(cm, 5)
        assert got == want, (k, camp, got)
        assert c.mem[MAPF()] == 0


def MAPF():
    from test_faults import MAP
    return MAP["FAULT_W"]


@gen
def g_spi_mon(r):
    from test_spi_mon import start, bus, run, stream, expect, no_drive, E_MOSI, E_MISO, CSH, CSH_SLOW
    mode, slot = r.randrange(4), r.randrange(4)
    T = r.choice((4, 5, 6, 8, 12.5, 25, 50))
    frames = []
    for _ in range(r.randint(1, 5)):
        nb = r.randint(1, 6)
        f = ([r.getrandbits(8) for _ in range(nb)], [r.getrandbits(8) for _ in range(nb)])
        frames.append(f + ((r.randint(1, 8 * nb - 1),) if maybe(r, 0.3) and nb * 8 > 1 else ()))
    cut = any(len(f) > 2 for f in frames)
    c = start(slot, mode >> 1, MODE12=int(mode in (1, 2)))
    xs, ys = bus(T, mode, frames, t0=c.cycle + 40, gap=CSH_SLOW if cut or T < 12.5 else CSH, phase=r.random())
    run(c, xs, ys)
    want = expect(xs, ys)
    assert stream(c, E_MOSI) == want[E_MOSI] and stream(c, E_MISO) == want[E_MISO], (mode, T, frames)
    assert c.eng[E_MOSI].ovr == 0 and c.eng[E_MISO].ovr == 0
    no_drive(c)


# ---------------- I2C
def ctrl_script(r, own, tx):
    # random controller-model script: writes / reads to `own`, writes to other addresses, repeated STARTs;
    # reads take bytes from tx (appended). Returns the script and the expected address/data bytes per transfer.
    script, xfers = [], []
    for _ in range(r.randint(1, 4)):
        kind = r.choice(("w", "w", "r", "x"))
        sr = maybe(r, 0.3) and script and script[-1] != ("P",)
        if script and not sr:
            script.append(("P",))
        script.append(("S",))
        if kind == "x":
            a = r.choice([x for x in range(1, 0x78) if x != own])
            script += [("W", a << 1), ("W", r.getrandbits(8))]
            xfers.append(("x", a << 1, []))
        elif kind == "w":
            d = [r.getrandbits(8) for _ in range(r.randint(1, 5))]
            script += [("W", own << 1)] + [("W", b) for b in d]
            xfers.append(("w", own << 1, d))
        else:
            d = [r.getrandbits(8) for _ in range(r.randint(1, 4))]
            tx += d
            script += [("W", own << 1 | 1)] + [("R", int(k == len(d) - 1)) for k in range(len(d))]
            xfers.append(("r", own << 1 | 1, d))
    return script + [("P",)], xfers


I2C_RATES = ((60, 65, 0), (60, 65, 15), (240, 260, 0), (240, 260, 30))


@gen
def g_i2c_tgt(r):
    if maybe(r, 0.25):
        from test_ei1 import test_ei1_i2c
        return test_ei1_i2c(r.getrandbits(16))
    from test_i2c import tgt_session
    tx = []
    script, xfers = ctrl_script(r, 0x42, tx)
    thigh, tlow, rise = r.choice(I2C_RATES)
    c, m, mon, hist, drv = tgt_session(script, tx, r.randrange(4), thigh, tlow, rise, ncyc=400000)
    want_host, want_acks = [], []
    for kind, a, d in xfers:
        if kind == "x":
            want_acks += [1, 1]
            continue
        want_host += [a] + (d if kind == "w" else [])
        want_acks += [0] + ([0] * len(d) if kind == "w" else [])
    assert m.done() and m.acks == want_acks and m.read == [b for k, a, d in xfers if k == "r" for b in d], \
        (script, m.acks, m.read)
    assert c.host_bytes(0) == want_host and c.eng[0].ovr == 0, (script, c.host_bytes(0))


@gen
def g_i2c_mon(r):
    from test_i2c_mon import session, stream, expect, plain
    tx = []
    script, xfers = ctrl_script(r, 0x42, tx)
    thigh, tlow, rise = r.choice(I2C_RATES)
    st = {}
    if maybe(r, 0.4):
        st[r.choice((("addr", 8, "data"), ("wr", 8, "ack"), ("wr", r.randint(1, 7))))] = r.choice((40, 400, 1500))
    nack = r.randint(1, 6) if maybe(r, 0.25) else None
    c, ctrl, mon, hist = session(script, tx, st, r.randrange(4), thigh, tlow, rise, 600000, nack,
                                 RATE=400000 if thigh < 100 else 100000)
    assert ctrl.done() and plain(stream(c)) == expect(mon) and c.eng[0].ovr == 0, (script, st, nack)


@gen
def g_i2c_ctrl(r):
    from models import I2cTargetModel
    from test_i2c import ctrl_session, START, BYTE, REL, STOP
    own = 0x50
    if maybe(r, 0.1):                                          # stretch past the deadline: event 3, bus released
        t = I2cTargetModel(own, stretch={("wr", r.randint(1, 7)): 3000})
        c, img, mon, hist, words = ctrl_session([(START | BYTE | REL, own << 1), (BYTE | REL, r.getrandbits(8)),
                                                 (STOP, 0)], t, r.randrange(4), ncyc=20000, DEADLINE=2000)
        assert [v & 63 for _, v in c.host_out[0] if v & 0x100] == [3]
        return
    tx, steps, want, rx = [], [], [], []
    nack_after = r.randint(1, 8) if maybe(r, 0.25) else None
    nb, idle = 0, False
    stretch = {}
    if maybe(r, 0.4):
        stretch[r.choice((("wr", r.randint(1, 7)), ("addr", 8)))] = r.choice((3, 40, 400))
    for _ in range(r.randint(1, 4)):
        kind = r.choice(("w", "w", "r", "x"))
        a = own if kind != "x" else r.choice([x for x in range(1, 0x78) if x != own])
        rd = kind == "r"
        steps.append((START | BYTE | REL, a << 1 | rd))
        hit = a == own
        want.append((a << 1 | rd, 0 if hit else 1))
        idle = not hit
        n = r.randint(1, 4)
        for k in range(n):
            last = k == n - 1
            if rd:
                b = r.getrandbits(8)
                if hit:
                    tx.append(b)
                steps.append((BYTE | (REL if last else 0) | (STOP if last else 0), 0xFF))
                want.append((b if hit else 0xFF, 1 if last else 0))
            else:
                b = r.getrandbits(8)
                steps.append((BYTE | REL | (STOP if last else 0), b))
                ack = 1
                if not idle:
                    nb += 1
                    rx.append(b)
                    if nack_after is None or nb < nack_after:
                        ack = 0
                    else:
                        idle = True
                want.append((b, ack))
    t = I2cTargetModel(own, tx=tx, stretch=stretch, nack_after=nack_after)
    rate = r.choice(({}, {"TLOW": 242, "THIGH": 240}, {"THD": 0}))
    rise = r.choice((0, 15)) if not rate.get("TLOW") else r.choice((0, 30))
    c, img, mon, hist, words = ctrl_session(steps, t, r.randrange(4), rise, 400000, **rate)
    assert words == want and t.rx == rx, (steps, nack_after, stretch, words, want)
    assert not [v for _, v in c.host_out[0] if v & 0x100] and c.eng[0].ovr == 0


# ---------------- WS2812, Manchester
@gen
def g_ws2812(r):
    from test_notdesigned import ws_run
    from models import ws2812_decode
    third = r.choice((20, 21, 22, 25))
    data = [r.getrandbits(8) for _ in range(3 * r.randint(1, 10))]
    pause_at = r.randrange(1, len(data)) if maybe(r, 0.3) else None
    c, ch = ws_run(data, r.randrange(4), pause_at, r.randint(100, 4000), THIRD=third)
    got, pulses = ws2812_decode(ch, 1.5 * third)
    assert got == data, (third, data, pause_at)
    assert all(hi in (third, 2 * third) for _, hi, _ in pulses) and ch[-1][1] == 0
    assert c.eng[0].late == 0 and c.eng[0].ovr == 0


@gen
def g_manchester(r):
    from test_notdesigned import mtx_run, mrx_run
    from models import manchester_decode
    if maybe(r, 0.3):
        bit = r.choice((22, 30, 50, 64))
        data = [r.getrandbits(8) for _ in range(r.randint(1, 8))]
        c, ch = mtx_run(data, bit, r.randrange(4))
        t_start = ch[0][0] - (bit / 2 if data[0] >> 7 else 0)
        assert manchester_decode(ch, bit, t_start, 8 * len(data)) == [b >> (7 - i) & 1 for b in data for i in range(8)]
        assert ch[-1][1] == 0
        return
    bit = r.choice((18, 22, 30, 50))
    frames = [[r.choice((0x55, 0xAA))] * r.randint(1, 3) + [0xD5] + [r.getrandbits(8) for _ in range(r.randint(1, 8))]
              for _ in range(r.randint(1, 3))]
    want = [v for f in frames for v in f[f.index(0xD5) + 1:] + [0x104]]
    drop = None
    if maybe(r, 0.3):                                         # frame 0's payload misses a mid-bit edge (CVCHK 1)
        p0 = frames[0].index(0xD5) + 1
        q = frames[0][p0:]
        drop = r.randrange(8 * p0, 8 * len(frames[0]))
        good = (drop - 8 * p0 + 1) // 8
        want = q[:good] + [0x104] + want[len(q) + 1:]
        rest = want[good + 1:]
    c, out = mrx_run(frames, bit, r.randrange(4), r.uniform(-0.02, 0.02), (bit / 4 - 2) / 2 * r.random(),
                     r.randint(3, 8), drop)
    if drop is not None:                                      # header: the frame's rest may relock as a junk frame
        junk = out[good + 1:len(out) - len(rest)]
        assert out[:good + 1] == want[:good + 1] and out[len(out) - len(rest):] == rest and len(out) >= len(want) \
            and (not junk or junk[-1] == 0x104 and len(junk) - junk.count(0x104) <= len(q) - good), \
            (bit, frames, drop, [hex(x) for x in out])
        return
    assert out == want, (bit, frames, drop, [hex(x) for x in out])


# ---------------- CAN
@gen
def g_can(r):
    if maybe(r, 0.2):
        from test_ei1 import test_ei1_can
        return test_ei1_can(r.getrandbits(16))
    from test_can import setup, run, frame_clk, rx_expect, rx_stream, tx_events, ETX, ERX
    from models import can_host_tx
    bit = r.choice((80, 100, 100, 125, 200))
    c, node = setup(bit, r.randrange(4), nbit=bit * r.uniform(0.99, 1.01))
    nodef, rx, txe = [], [], []
    for _ in range(r.randint(1, 3)):
        ident, data = r.getrandbits(11), [r.getrandbits(8) for _ in range(r.randint(0, 8))]
        if maybe(r):
            c.host_in[ETX] += can_host_tx(ident, data)
            nodef.append((ident, data, 0))
            rx += rx_expect(ident, data)
            txe.append(0x101)
        else:
            rtr = maybe(r, 0.2)
            node.send(c.cycle + r.randint(5, 3 * bit), ident, [0] * len(data) if rtr else data, rtr=rtr)
            rx += rx_expect(ident, [0] * len(data) if rtr else data, rtr=int(rtr))
            nodef.append((ident, [] if rtr else data, int(rtr)))      # CanNode logs its own frames too
        run(c, node, frame_clk(data, bit) + 5 * bit)
    assert node.frames == nodef and not node.errors, (bit, node.frames, nodef, node.errors)
    assert rx_stream(c) == rx and tx_events(c) == txe, ([hex(v) for v in rx_stream(c)], [hex(v) for v in rx])
    assert c.eng[ETX].ovr == 0 and c.eng[ERX].ovr == 0


@gen
def g_can2b(r):
    from test_can2b import setup, run, clk, rx_expect, rx_stream, tx_events, check_ovr, bad_crc_bits, V, E, ETX, \
        EV_CRC, EV_OK
    from models import can_host_tx2, can_bits, can_stuff
    var = r.choice(sorted(V))
    bit = r.choice(({"base": 50, "sjw": 64, "triple": 71, "all": 80}[var], 100, 100, 200))   # header minimum BIT
    c, node = setup(var, bit, r.randrange(4), nbit=bit * r.uniform(0.996, 1.004))
    txe, nodef = [], []
    for _ in range(r.randint(1, 3)):
        ext = maybe(r, 0.4)
        ident = r.getrandbits(29 if ext else 11)
        data = [r.getrandbits(8) for _ in range(r.randint(0, 8))]
        rtr = maybe(r, 0.15)
        n0 = len(rx_stream(c))
        if maybe(r):
            c.host_in[ETX] += can_host_tx2(ident, [] if rtr else data, rtr, ext)
            run(c, [node], clk(data, bit, ext) + 5 * bit)
            nodef.append((ident, [] if rtr else data, int(rtr), int(ext)))
            txe.append(1)
            want = rx_expect(ident, [] if rtr else data, int(rtr), ext)
            assert node.frames == nodef and not node.errors, (var, bit, node.frames, node.errors)
        elif not ext and not rtr and data and maybe(r, 0.3):     # CRC error injected by the node: event 2
            node.send(c.cycle + r.randint(5, 3 * bit), ident, data, bits=bad_crc_bits(ident, data))
            run(c, [node], clk(data, bit) + 30 * bit)
            got = rx_stream(c)[n0:]
            assert E | EV_CRC in got and E | EV_OK not in got, (var, bit, [hex(v) for v in got])
            node.errors.clear()
            continue
        else:
            node.send(c.cycle + r.randint(5, 3 * bit), ident, [] if rtr else data, rtr=rtr, ext=ext,
                      **({"dlc": len(data)} if rtr else {}))
            run(c, [node], clk(data, bit, ext) + 5 * bit)
            assert node.acked and not node.errors, (var, bit, node.errors)
            want = rx_expect(ident, [] if rtr else data, int(rtr), ext, dlc=len(data) if rtr else None)
        assert rx_stream(c)[n0:] == want, (var, bit, ext, rtr, [hex(v) for v in rx_stream(c)[n0:]], want)
    assert tx_events(c) == txe
    check_ovr(c)


# ---------------- measurement, CRC
@gen
def g_crc32(r):
    import zlib as z
    from test_crc32 import run
    lens = [r.choice((0, 1, 4, r.randint(1, 300))) for _ in range(r.randint(1, 4))]
    msgs = [bytes(r.getrandbits(8) for _ in range(n)) for n in lens]
    c, got = run(msgs, r.randrange(4))
    assert got == [z.crc32(m) for m in msgs] and c.eng[0].ovr == 0


@gen
def g_autobaud(r):
    from test_measure import run_ab, ab_check
    chars = [r.getrandbits(8) for _ in range(r.randint(1, 4))]
    bit = 50e6 / r.choice((1000000, 921600, 500000, 460800, 230400, 115200, 57600)) * r.uniform(0.98, 1.02)
    if maybe(r, 0.2):                                         # a sync character far too fast first: evt 3, re-measure
        import bisect
        from harness import boot as hboot
        c = hboot(prog("autobaud", ENG=0, RXPIN=0), r.randrange(4), trace=False)
        a = UartSender(r.choice((10, 12, 14)), [0x55], t0=c.cycle + 40.3)     # header: evt 3 for BIT < 15
        b = UartSender(bit, [0x55], t0=a.end + r.uniform(300, 600))
        d = UartSender(bit, chars, t0=b.end + max(0, 140 - 2 * bit) + r.uniform(0, 3) * bit)
        edges = a.edges + b.edges + d.edges
        ts = [e[0] for e in edges]
        simulate(c, int(d.end - c.cycle) + int(2 * bit) + 20,
                 lambda t, ch: (edges[bisect.bisect_right(ts, t) - 1][1] if t >= ts[0] else 1, 0))
        out = [("evt", v & 0xFF) if v & 0x100 else v for _, v in c.host_out[0]]
        assert out[0] == ("evt", 3) and ab_check(out[1:], bit, chars)[0], (bit, chars, out)
        return
    gap = max(0, 140 - 2 * bit) + r.choice((0.0, 400.0, r.uniform(0, 5) * bit))   # header: >= 140 clk after last fall
    out = run_ab(bit, chars, r.randrange(4), gap, t0=40 + r.random())
    ok, mean = ab_check(out, bit, chars)
    assert ok, (bit, chars, out, mean)


@gen
def g_meter(r):
    from test_measure import meter_errs
    ext = r.randrange(2)
    phases = [x for _ in range(r.randint(2, 10)) for x in (r.uniform(10 if ext else 1.5, 4000), r.uniform(22, 4000))]
    e, n, c = meter_errs(phases, r.randrange(4), r.random(), EXT=ext)
    assert n == len(phases) and c.eng[0].ovr == 0 and max(map(abs, e)) <= 1, (ext, phases, e)
    assert abs(sum(e)) <= 1


@gen
def g_freq(r):
    from test_measure import run_freq, in_bound
    gate = r.choice((500, 1000, 2500, 5000))
    period = r.uniform(7, 1000) if maybe(r, 0.85) else r.choice((5, 6))
    res = run_freq(period, period * r.uniform(0.3, 0.7), r.randrange(4), r.random(), gate, 2)
    assert res and all((ev == 0 and in_bound(n, gate / period)) or (period < 7 and ev == 1) for n, ev in res), \
        (period, gate, res)


@gen
def g_nec(r):
    from test_measure import run_nec, nec_bytes
    items, want, framed = [], [], False
    for _ in range(r.randint(1, 4)):
        k = r.random()
        if k < 0.5 or not framed and k < 0.7:
            a, cm = r.getrandbits(8), r.getrandbits(8)
            items.append(("frame", a, cm))
            want += nec_bytes(a, cm)
            framed = True
        elif k < 0.7:
            items.append(("repeat",))
            want.append(("evt", 1))
        elif k < 0.85:                                        # leader too short: ignored
            items.append(r.choice((("lead", 4e-3, 4.5e-3), ("lead", 9e-3, 1.0e-3))))
            framed = False
        else:                                                 # frame broken off: evt 2
            a, cm, nb = r.getrandbits(8), r.getrandbits(8), r.randint(1, 31)
            items.append(("frame", a, cm, nb))
            w = nec_bytes(a, cm)[:2 if nb >= 16 else 0]           # 16-bit words pushed (header)
            if nb == 16:
                w[1] |= 0x80                                      # bit 15 sampled in the idle space: 1 (header)
            want += w + [("evt", 2)]
            framed = False
    got = run_nec(items, r.randrange(4), r.choice((0.0, 0.05, 0.1)), r.uniform(0.85, 1.15), r.getrandbits(16))
    assert got == want, (items, got)


# ---------------- UART monitor, bridges
@gen
def g_uart_mon(r):
    from test_uart_mon import start, run, records, E_A, E_B, EV
    ts = r.choice((0, 1, 1))
    baud = r.choice((115200, 230400, 1000000) if ts == 0 else (57600, 115200, 1000000))
    bit = 50e6 / baud
    slot = r.randrange(4)
    c = start(slot, BAUD=baud, TS=ts)
    lines, want = [], []
    for k in range(2):
        n = r.randint(1, 8)
        ch = [r.getrandbits(8) for _ in range(n)]
        bad = {j for j in range(n) if maybe(r, 0.15)}
        brk = {j for j in range(n) if j not in bad and maybe(r, 0.1)}
        gap = max(0.0, 160 - bit / 2) if ts else 0.0         # TS = 1 rule: next start >= 160 clk after the stop sample
        gap += r.uniform(0, 2) * bit if maybe(r) else 0.0
        if bad:
            gap = max(gap, bit)
        lines.append(UartSender(bit * r.uniform(0.98, 1.02), ch, t0=c.cycle + 40.3 + r.uniform(0, 5 * bit), gap=gap,
                                bad_stop=bad, breaks=brk))
        want.append([(0 if j in brk else v, {1} if j in bad | brk else set()) for j, v in enumerate(ch)])
    run(c, lines[0], lines[1], int(max(s.end for s in lines) - c.cycle) + 800)
    for e, s, w in ((E_A, lines[0], want[0]), (E_B, lines[1], want[1])):
        if ts:
            got = [(b, fl) for _, b, fl in records(c, e)]
        else:
            got = []
            for _, v in c.host_out[e]:
                if v & EV:
                    got[-1][1].add(v & 0x3F)
                else:
                    got.append((v, set()))
        assert got == w, (ts, baud, e, got, w)
        if ts:
            off = [tt - st for (tt, _, _), st in zip(records(c, e), s.starts) if st is not None]
            assert not off or max(off) - min(off) <= 2 + bit * 0.02 * 2 * len(off), off
    assert c.eng[E_A].ovr == 0 and c.eng[E_B].ovr == 0


@gen
def g_bridge_uart_spi(r):
    from test_bridge import us_run, drops
    ubit, sbit = r.choice(((14, 6), (14, 8), (20, 8), (50, 8), (50, 20), (434, 30)))
    data = [r.getrandbits(8) for _ in range(r.randint(1, 40 if ubit < 100 else 8))]
    bad = sorted({k for k in range(len(data)) if maybe(r, 0.1)})
    gap = float(ubit) if bad else (r.uniform(0, 3) * ubit if maybe(r) else 0.0)
    c, s, got, ev, _ = us_run(data, ubit, sbit, r.randrange(4), gap, tuple(bad), r.uniform(0.98, 1.02))
    assert got == data and drops(s, ev, 1) == bad and len(ev) == len(bad), (ubit, sbit, bad, ev)


@gen
def g_bridge_i2c_uart(r):
    from test_bridge import iu_run
    script, want, acks = [], [], []
    for _ in range(r.randint(1, 4)):
        if script and maybe(r, 0.3):
            pass                                              # repeated START: no STOP before it
        elif script:
            script.append(("P",))
        k = r.random()
        if k < 0.7:
            d = [r.getrandbits(8) for _ in range(r.randint(1, 6))]
            script += [("S",), ("W", 0x84)] + [("W", b) for b in d]
            want += d
            acks += [0] * (len(d) + 1)
        elif k < 0.85:
            script += [("S",), ("W", 0x85)]                   # read from the bridge: NACKed
            acks.append(1)
        else:
            a = r.choice([x for x in range(1, 0x78) if x != 0x42])
            script += [("S",), ("W", a << 1), ("W", r.getrandbits(8))]
            acks += [1, 1]
    script.append(("P",))
    ubit = r.choice((50, 100, 434))
    thigh, tlow = r.choice(((60, 65), (240, 260)))
    m, mon, hist, got, dt = iu_run(script, ubit, r.randrange(4), thigh, tlow, 2000000)
    assert got == want and m.acks == acks, (script, got, m.acks)


# ---------------- JTAG
GOTO = ("PDR", "E2DR", "SHDR", "UIR", "PIR", "SIR", "RTI", "UDR", "TLR", "SHIR", "SDR", "CDR")


def jtag_session(r, ops):
    # random host session: scans of IR (user 0xA, IDCODE 0xE, unknown -> BYPASS) and DR, state walks, clocks
    import debug
    j = debug.Jtag().reset()
    for _ in range(ops):
        k = r.random()
        if k < 0.3:
            j.scan(True, r.choice((0xA, 0xE, r.getrandbits(4))), 4)
        elif k < 0.7:
            n = r.randint(1, 40)
            j.scan(False, r.getrandbits(n), n)
        elif k < 0.85:
            j.goto(r.choice(GOTO))
            if j.state in ("SHDR", "SHIR"):
                j.clocks(r.randint(1, 12))
            j.goto("RTI")
        elif k < 0.95:
            j.clocks(r.randint(1, 6))
        else:
            j.reset()
    return j


def jtag_expect(j, ref):
    from test_jtag import tck_bits, model_tdo
    want = model_tdo([ref], tck_bits(j))
    out, pos, k = [0] * j.nscan, [0] * j.nscan, 0
    for h, v, n, t in j.cmds:
        if t is not None:
            for b in want[k:k + n]:
                out[t] |= (b or 0) << pos[t]
                pos[t] += 1
        k += n
    return out


@gen
def g_jtag_ctrl(r):
    from test_jtag import run, tap
    j = jtag_session(r, r.randint(1, 8))
    bit, smp = r.choice(((12, 6), (8, 6), (6, 4), (50, 25), (20, 10)))
    want = jtag_expect(j, tap())
    t = tap()
    c, res, log = run(j, [t], bit, smp, r.randrange(4), delay=r.uniform(0.5, smp - 3.5))
    assert res == want, (bit, smp, j.cmds, res, want)


@gen
def g_jtag_tap(r):
    from test_jtag import tck_bits, model_tdo, emu_run, check_emu, tap
    j = jtag_session(r, r.randint(1, 8))
    bits = tck_bits(j)
    ref = tap()
    want = model_tdo([ref], bits)
    c, drv, got, oe = emu_run(bits, r.choice((36, 40, 50, 64, 100)), r.randrange(4), phase=r.random())
    check_emu(want, got, oe)
    assert c.host_bytes(0) == [u for _, u in ref.updates] and c.eng[0].ovr == 0, (j.cmds, ref.updates)


# ---------------- SWD
@gen
def g_swd_host(r):
    import debug
    from models import SwdTarget
    from test_swd import Port, connect, DPIDR
    waits = {a: r.choice((0, 0, 1, 3, 8)) for a in (0, 4, 8, 0xC)}
    fault = {a for a in (0, 4, 8, 0xC) if maybe(r, 0.15)}
    badp = {a for a in (0, 4, 8, 0xC) if a not in fault and maybe(r, 0.15)}
    left = dict(waits)

    def ack(req):
        ap, rnw, a = req
        if not ap:
            return 1
        if a in fault:
            return 4
        if left[a]:
            left[a] -= 1
            return 2
        left[a] = waits[a]
        return 1
    bit, smp = r.choice(((10, 5), (6, 3), (8, 4), (50, 25), (20, 10)))
    t = SwdTarget(DPIDR, delay=bit - 4.5, ack=ack, bad_parity=lambda q: q[0] == 1 and q[2] in badp and q[1] == 1)
    p = Port(t, bit, smp, r.randrange(4))
    assert connect(p) == (1, DPIDR)
    ap, dp = {}, {4: 0, 8: 0}
    for _ in range(r.randint(1, 10)):
        isap, a = r.randrange(2), r.choice((0, 4, 8, 0xC))
        if not isap and a in (0, 0xC):
            a = 4
        if maybe(r):
            v = r.getrandbits(32)
            got = debug.swd_xfer(p, "w", isap, a, v)
            if isap and a in fault:
                assert got == (4, None)
                continue
            assert got == (1, None), got
            p.raw(debug.swd_raw([0] * 8))
            (ap if isap else dp)[a] = v
        else:
            got = debug.swd_xfer(p, "r", isap, a)
            if isap and a in fault:
                assert got == (4, None)
            elif isap and a in badp:
                assert got[0] == "parity", got
            else:
                assert got == (1, (ap if isap else dp).get(a, 0)), (isap, a, got)
    assert {k: v for k, v in t.ap.items()} == ap and t.errors == [] and p.line.clash == 0 and p.c.eng[0].ovr == 0


@gen
def g_swd_dp(r):
    from test_swd import DpBench, dp_img, dp_scenario, CONNECT, DP_ID
    T, gap = r.choice(((64, 0), (80, 0), (100, 0), (200, 0), (48, 2), (64, 3)))
    sample, slot, lat = r.choice(("rise", "fall")), r.randrange(4), r.choice((50, 150, 300, 1000))
    if maybe(r, 0.3):                                         # every error path (write parity, AP error, ABORT)
        dp_scenario(dp_img(), slot, T, gap, sample, lat)
        return
    ops, want, sel, box, last = list(CONNECT), [(1, DP_ID, True)], 0, {}, 0
    for _ in range(r.randint(1, 12)):
        k = r.random()
        if k < 0.15:
            sel = r.randrange(3) << 24 | r.randrange(2) << 4
            ops.append(("w", 0, 8, sel))
            want.append((1, None, None))
        elif k < 0.25:
            v = r.choice((0, 0x50000000, 0x10000000, 0x40000000))
            ops += [("w", 0, 4, v), ("r", 0, 4)]
            want += [(1, None, None), (1, v | v << 1, True)]
        elif k < 0.6:
            a, v = r.choice((0, 4, 8, 0xC)), r.getrandbits(32)
            ops.append(("w", 1, a, v))
            box[(sel >> 24, sel & 0xF0 | a)] = v
            want.append((1, None, None))
        elif k < 0.9:
            a = r.choice((0, 4, 8, 0xC))
            ops.append(("r", 1, a))
            want.append((1, last, True))                      # posted: the previous AP read
            last = box.get((sel >> 24, sel & 0xF0 | a), 0)
        else:
            ops.append(("r", 0, 0xC))                         # RDBUFF: the last AP read
            want.append((1, last, True))
        if maybe(r, 0.2):
            ops.append(("idle", r.randint(1, 4)))
    ops.append(("r", 1, 0))                                   # an AP access waits until the box served the last write
    want.append((1, last, True))
    b = DpBench(dp_img(), ops, T, slot, sample=sample, gap=gap, lat=lat)
    got = b.run()
    assert len(got) == len(want) and all(w[0] == g[0] and (w[1] is None or tuple(g[:3]) == w)
                                         for g, w in zip(got, want)), (T, gap, sample, lat, ops, got, want)
    assert b.clash == 0 and b.c.eng[0].ovr == 0 and b.boxes[0].ap == box


# ---------------- PS/2
@gen
def g_ps2_dev(r):
    import ps2
    from test_ps2 import DevRun, dev_ok, dev_scenario, items
    half = r.choice((28, 40, 60, 100, 200))
    if maybe(r, 0.3):                                         # PERR, FERR, inhibit abort, RABORT, DROP
        dev_scenario(prog("ps2_dev", HALF=half, IDLE=half), r.randrange(4), r.randrange(4), half, full=True)
        return
    want = [r.getrandbits(8) for _ in range(r.randint(1, 10))]
    rr = DevRun(ps2.Keyboard(), [], half, r.randrange(4))
    rr.link.queue(want)
    rr.run(13 * 2 * half * (len(want) + 2), until=lambda c: len(rr.host.frames) == len(want))
    rr.run(4 * half)
    assert [f[0] for f in rr.host.frames] == want and all(all(f[1:]) for f in rr.host.frames), (half, want)
    assert items(rr.c, 0) == [("ev", ps2.DEV_SENT)] * len(want)
    dev_ok(rr, half)


@gen
def g_ps2_host(r):
    from models import Ps2DeviceModel
    from test_ps2 import HostRun, host_ok, host_scenario, host_defs
    half = r.choice((14, 28, 40, 100, 300))
    if maybe(r, 0.3):                                         # inhibit, frame errors + Resend, timeouts, NACK, cut
        half = max(half, 28)
        host_scenario(prog("ps2_host", **host_defs(half)), r.randrange(4), r.randrange(4), half, full=True)
        return
    data = [r.getrandbits(8) for _ in range(r.randint(1, 10))]
    d = Ps2DeviceModel(half, [(b, {}) for b in data])
    rr = HostRun(d, half, r.randrange(4))
    rr.run(13 * 2 * half * (len(data) + 2), until=lambda c: len(rr.results()) == len(data))
    rr.run(2 * half)
    assert rr.results() == [("byte", b, True) for b in data] and d.sent == data and d.aborts == 0, (half, data)
    host_ok(rr, 0)


# ---------------- MDIO
@gen
def g_mdio_ctrl(r):
    import eth
    from models import MdioPhy
    from test_mdio import Port
    bit, smp = r.choice(((20, 10), (6, 3), (8, 4), (50, 25), (12, 6)))
    a = r.randrange(32)
    sup = maybe(r, 0.3)                                       # preamble suppression on some frames
    phy = MdioPhy(addr=a, delay=bit - 4.5, need_pre=not sup)
    regs, mmd, a45 = list(phy.r), {}, {}
    e = r.randrange(4)
    p = Port([phy], r.randrange(4), e=e, BIT=bit, SMP=smp)
    for _ in range(r.randint(1, 10)):
        k = r.random()
        pre = not (sup and maybe(r))
        if k < 0.1:                                           # nobody at that address: NOPHY, pull-up data
            o = r.choice([x for x in range(32) if x != a])
            assert p.xfer(eth.c22_read(o, r.randrange(32), pre=pre)) == (0xFFFF, False)
        elif k < 0.35:
            reg, v = r.randint(4, 31), r.getrandbits(16)
            assert p.xfer(eth.c22_write(a, reg, v, pre=pre)) is None
            regs[reg] = v
        elif k < 0.55:
            reg = r.randrange(32)
            assert p.xfer(eth.c22_read(a, reg, pre=pre)) == (regs[reg], True), (a, reg)
        elif k < 0.75:
            dev, ad, v = r.randint(1, 31), r.getrandbits(16), r.getrandbits(16)
            p.xfer(eth.c45_addr(a, dev, ad, pre=pre))
            p.xfer(eth.c45_write(a, dev, v, pre=pre))
            mmd[(dev, ad)], a45[dev] = v, ad
        elif mmd:
            dev, ad = r.choice(sorted(mmd))
            p.xfer(eth.c45_addr(a, dev, ad, pre=pre))
            inc = maybe(r)
            assert p.xfer(eth.c45_read(a, dev, inc=inc, pre=pre)) == (mmd[(dev, ad)], True)
            a45[dev] = ad + inc & 0xFFFF
    assert phy.r == regs and phy.mmd == mmd and all(phy.a45[d] == v for d, v in a45.items())
    assert phy.errors == [] and p.line.clash == 0 and p.c.eng[e].ovr == 0


@gen
def g_mdio_phy(r):
    import eth
    from test_mdio import PhyBench, phy_img
    a, c45 = r.randrange(32), r.randrange(2)
    init = eth.PhyRegs()
    regs, mmd, want, ops = list(init.r), {}, [], []
    for _ in range(r.randint(1, 10)):
        k = r.random()
        if k < 0.1:
            o = r.choice([x for x in range(32) if x != a])
            ops.append(("r22", o, r.randrange(32)))
            want.append((False, 0xFFFF))
        elif k < 0.35:
            reg, v = r.choice([x for x in range(4, 32) if x not in eth.PhyRegs.RO]), r.getrandbits(16)
            ops.append(("w22", a, reg, v))
            regs[reg] = v
        elif k < 0.55:
            reg = r.choice((2, 3) + tuple(range(4, 32)))
            ops.append(("r22", a, reg))
            want.append((True, regs[reg]))
        elif k < 0.75:
            dev, ad, v = r.randint(1, 31), r.getrandbits(16), r.getrandbits(16)
            ops += [("a45", a, dev, ad), ("w45", a, dev, v)]
            if c45:
                mmd[(dev, ad)] = v
        elif mmd or not c45:
            dev, ad = r.choice(sorted(mmd)) if mmd else (3, 7)
            ops += [("a45", a, dev, ad), (r.choice(("r45", "ri45")), a, dev)]
            want.append((True, mmd[(dev, ad)]) if c45 else (False, 0xFFFF))
        if maybe(r, 0.15):
            ops.append(("idle", r.randint(1, 40)))
    T = r.choice((20, 22, 24, 26, 40, 100))
    b = PhyBench(phy_img(ADDR=a, C45=c45), ops, T, r.randrange(4), lat=r.randint(20, int(45 * T) - 60),
                 t0=60.0 + r.random())                        # header rule: host refill < 45.5 MDC periods
    res = b.run()
    assert res == want, (a, c45, ops, res, want)
    assert b.regs.r == regs and b.regs.mmd == mmd and b.clash == 0 and b.c.eng[0].ovr == 0


# ---------------- link pulses, SWO Manchester
@gen
def g_lp_tx(r):
    import eth
    from models import flp_word, flp_positions
    from test_lp import tx_pulses, bursts, txn_ok
    tp = r.choice((100, 120, 150, 200, 400))
    pw, nt = r.randint(2, min(9, tp // 20)), r.choice((36, 40, 48, 64))
    words = [r.getrandbits(16) for _ in range(r.randint(1, 5))]
    c = boot(prog("lp_tx", TP=tp, PW=pw, NTICK=nt), r.randrange(4))
    per = tp * nt
    c.host_in[0] += eth.lp_cmd(eth.LP_FLP, words[0])
    for w in words[1:]:
        simulate(c, per)
        c.host_in[0] += eth.lp_cmd(eth.LP_FLP, w)
    simulate(c, 2 * per)
    bs = bursts(tx_pulses(c), 3 * tp)
    got = [flp_word([t for t, _ in b], tp) for b in bs]
    assert all(wd == pw for b in bs for _, wd in b)
    dedup = [g for k, g in enumerate(got) if k == 0 or g != got[k - 1]]
    want = [w for k, w in enumerate(words) if k == 0 or w != words[k - 1]]
    assert dedup == want, (tp, pw, nt, [hex(w) for w in words], [hex(g) for g in got])
    for b in bs:
        assert [t - b[0][0] for t, _ in b] == [p * tp for p in flp_positions(flp_word([t for t, _ in b], tp))]
    assert {b[0][0] - a[0][0] for a, b in zip(bs, bs[1:])} == {per} and txn_ok(c) and c.eng[0].ovr == 0


@gen
def g_lp_rx(r):
    import eth
    from test_lp import rx_run, flp_starts, items
    tp, per = 80, 20480
    starts, want = [], []
    for k in range(r.randint(1, 6)):
        w = r.getrandbits(16)
        full = flp_starts(w, 0, tp, r.choice((0.0, 4.0, 9.0)), r)
        e = r.random()
        if e < 0.7:
            g, ev = full, ("flp", w)
        elif e < 0.8:
            g, ev = full[:r.randint(3, len(full) - 2)], ("bad",)  # truncated
        elif e < 0.9:
            g, ev = [0, 80], ("bad",)                         # two pulses
        else:
            g, ev = sorted(flp_starts(w, 0, tp) + [34 * tp]), ("bad",)   # 17 clock pulses
        starts += [k * per + t for t in g]
        want.append(ev)
    c, _ = rx_run(starts, int(starts[-1]) + 3000, r.randrange(4))
    assert eth.rx_parse(items(c, 0)) == want, want
    assert c.eng[0].ovr == 0


@gen
def g_swo_man(r):
    import debug
    from test_swo import itm_stream, man_run, man_gap
    bit = r.choice((12, 17, 20, 25, 50, 200))
    pol = r.randrange(2)
    pk, by = itm_stream(r, r.randint(1, 12) if bit < 100 else 3)
    jm = (bit / 4 - 2) / 2 * r.random()
    frames, want, i = [], [], 0
    while i < len(by):
        n = len(by[i:i + r.randint(1, 8)])
        gap = max(man_gap(bit) * 1.02 + 2 * jm / bit, 2 if not frames else 0) + r.random() * 3   # idle rule + jitter
        if frames and frames[-1][2]:
            gap = max(gap, 3)
        o = {}
        if maybe(r, 0.15) and n > 1:                          # frame cut inside byte k: bytes before it arrive
            k, j = r.randrange(1, n), r.randint(1, 7)
            o = {"cut": 1 + 8 * k + j}
            want += by[i:i + k] + ([by[i + k] & 0x7F | pol << 7] if j == 7 else [])   # header: bit 7 = idle line
        else:
            want += by[i:i + n]
        frames.append((gap, by[i:i + n], o))
        i += n
    c, got = man_run(bit, frames, pol, r.uniform(-0.02, 0.02), r.randrange(4), jitter=lambda k: r.uniform(-jm, jm))
    assert got == want, (bit, pol, frames, got)
    assert c.eng[1].ovr == 0 and not c.eng[1].trap
    if want == by:
        assert debug.itm_decode(bytes(got)) == pk


# ---------------- Ethernet TX (10BASE-T), MII TX
@gen
def g_eth_tx(r):
    from test_eth_tx import frame as eframe, with_fcs, chip, run_frame, frames, check, TP
    c, img = chip(NTICK=r.choice((3, 5)))
    for _ in range(r.randint(1, 5) * TP):
        c.step()
    fs = [with_fcs(eframe(r.randint(60, 300), r.getrandbits(32))) for _ in range(r.randint(1, 2))]
    for k, f in enumerate(fs):
        run_frame(c, img, f, extra=10 if k < len(fs) - 1 else 200)
    got = frames(c)
    assert len(got) == len(fs), [len(f) for f in fs]
    for g, f in zip(got, fs):
        check(g, f)
    assert not c.eng[0].ovr


@gen
def g_mii_tx(r):
    from test_eth import mii_run, frame as mframe, check
    fs = []
    for _ in range(r.randint(1, 3)):
        pad = maybe(r)
        fs.append(mframe(r.randint(46, 180) if pad else r.randint(60, 180), r.getrandbits(32), pad=pad))
    T = r.choice((16.0, 18.0, 20.0, 25.0, 40.0)) * (1 + r.uniform(-0.0025, 0.0025))
    ipg = 0 if T >= 18 and maybe(r, 0.2) else r.choice((480, 100, 2000))
    res = mii_run(fs, T, r.randrange(4), nw=60, duty=r.uniform(0.35, 0.65), jit=r.choice((0.0, 1.0)),
                  seed=r.getrandbits(16), ipg=ipg, ENGA=2, ENGB=3, ORG=100)
    check(res, fs)


# ---------------- USB low speed
@gen
def g_usb_sniff(r):
    from models import usb_token, usb_data, usb_session, usb_traffic, USB_PID
    from test_usb_sniff import sniff, run, stream, CFG
    c, line, _ = sniff(r.choice(CFG), r.randrange(4))
    line.bit = 32 * (1 + r.uniform(-0.015, 0.015))
    pkts, gaps = [], []
    for p in usb_session(r, r.randint(2, 14)):
        if p != "ka" and maybe(r, 0.1):                       # corrupted: one bit flipped / bad CRC
            if p[0] & 3 == 3 and len(p) > 1:
                p = usb_data([k for k, v in USB_PID.items() if v == p[0]][0], p[1:-2], bad_crc=True)
            else:
                p = list(p)
                k = r.randrange(8 * len(p))
                p[k // 8] ^= 1 << k % 8
            gaps.append(4)
        else:
            gaps.append(r.choice((2, 2, 3, 6, 12)))
        pkts.append(p)
    want = usb_traffic(line, pkts, gaps, c.cycle + 600)
    run(c, line)
    assert stream(c) == want, pkts
    assert c.eng[c.run_sniff].ovr == 0


@gen
def g_usb_hc(r):
    from models import usb_token, usb_data, USB_PID
    from test_usb_hc import Bench, CFG, HS, OK, BAD, TMO, BIT
    defs = r.choice(CFG)
    drift = r.choice((0.0, 0.0, r.uniform(-0.015, 0.015)))
    # usb_decode (the device model's receiver) has no clock recovery: drift only with chip-received packets (IN)
    b = Bench(defs, r.randrange(4), BIT * (1 + drift), r.choice((2.0, 3.0, 4.0, 7.5, 12.0)))
    b.run(300)
    acks = 0
    for _ in range(r.randint(1, 6)):
        a, ep = r.randrange(128), r.randrange(16)
        pay = [r.choice((0, 0xFF, 0x7E, 0x1B, r.getrandbits(8))) for _ in range(r.randint(0, 8))]
        pid = r.choice(("DATA0", "DATA1"))
        k = r.random()
        if k < 0.35 and not drift:
            kind, hs = r.choice(("SETUP", "OUT")), r.choice(("ACK", "NAK", "STALL"))
            tok = usb_token(kind, a, ep)
            assert b.txn(tok, (pid, pay), ("hs", hs)) == [USB_PID[hs], HS]
            assert b.sent(2) == [tok, usb_data(pid, pay)]
        elif k < 0.65 or drift and k < 0.35:
            got = b.txn(usb_token("IN", a, ep), reply=("data", pid, pay))
            assert got == usb_data(pid, pay) + [OK], got
            acks += 1
        elif k < 0.75:
            assert b.txn(usb_token("IN", a, ep), reply=("hs", r.choice(("NAK", "STALL")))) [-1] == HS
        elif k < 0.85:
            assert b.txn(usb_token("IN", a, ep), reply=("data", pid, pay, True)) == usb_data(pid, pay, True) + [BAD]
        else:
            assert b.txn(usb_token("IN", a, ep)) == [TMO]
            b.run(2000)
        assert len(b.dev.acks) == acks


@gen
def g_usb_ls(r):
    from test_usb_enum import enumerate_iss, no_late
    from usb_host import DEV_DESC
    # RP2350 latency < the scaled SET_ADDRESS recovery (1 920 clk); its 3 GPIO SE0 reads span more than an EOP's 64 clk
    c, host, rp = enumerate_iss(r.choice((0, 1, 2)), full=False, corrupt_req=5, lat=r.randint(300, 1600),
                                poll=r.randint(40, 120))
    assert host.result["dev0"] == DEV_DESC and host.result["dev"] == DEV_DESC
    assert rp.resets == 1 and rp.addr == 7 and rp.crc_events == 1 and host.timeouts == 1
    assert host.dups == 0 and not host.clash and rp.notes == []
    no_late(c)


# ---------------- UART options and layers (test_uart_family.py runners)
@gen
def g_uart_frm(r):
    import test_uart_family as f
    bit, par, crc = r.choice((32, 50, 100)), r.choice((0, 1, 2)), int(maybe(r))
    d = dict(BIT=bit, PARITY=par, CRC=crc, STOP2=int(maybe(r, 0.3)), MAB=r.randint(1, 3), LEAD=r.randint(1, 3),
             TAIL=r.randint(0, 2))
    frames = [(r.choice((0, 0, 13, 15, 25)), [r.getrandbits(8) for _ in range(r.randint(0, 6))]) for _ in range(3)]
    frames = [(b, x) if b or x else (13, x) for b, x in frames]
    late = {(r.randrange(3), 0): r.randint(1, 20 * bit)} if maybe(r, 0.3) else {}
    c, tx, de = f.frm_run(frames, r.randrange(4), late=late, **d)
    f.frm_check(frames, tx, de, bit, 8, par, 1 + d["STOP2"], d["MAB"], d["LEAD"], d["TAIL"], bool(crc), not late)


@gen
def g_uart_gap(r):
    import test_uart_family as f
    import uart_layers as ul
    bit = r.choice((50, 100, 434))
    if maybe(r, 0.4):                                         # idle timeout
        n = r.randint(10, 25)
        c = f.boot(prog("uart_gap", BAUD=50000000 // bit, IDLEB=n), r.randrange(4))
        s, want = f.Seg(bit, c.cycle + 40, 0, r.uniform(0.98, 1.02)), []
        for k in range(r.randint(2, 8)):
            gap = r.choice((0, 0.5, n - 2.5, n + 1.5, 2 * n)) if k else 0
            v = r.getrandbits(8)
            s.char(v, gap=gap)
            want += ([("ev", 3)] if k and gap > n else []) + [v]
        assert f.rx_feed(c, s, (n + 4) * bit + 200) == want + [("ev", 3)], (bit, n, want)
        return
    c = f.boot(prog("uart_gap", MODBUS=1, PARITY=1, BAUD=50000000 // bit,
                    C15=bit * 35 // 2, C35=bit * 38), r.randrange(4))
    frames, want = [], []
    for _ in range(r.randint(1, 4)):
        a = f.mb_adu([r.getrandbits(8) for _ in range(r.randint(2, 8))])
        o = {"data": a, "lead": r.uniform(39, 45)}
        err = r.choice((0, 0, 1, 2, 3, 4))
        if err == 1:
            a[r.randrange(len(a))] ^= 1 << r.randrange(8)
        elif err == 2:
            o["bad_par"] = r.randrange(len(a))
        elif err == 3:
            o["gaps"] = {r.randrange(1, len(a)): r.uniform(18.5, 35)}
        elif err == 4:
            o["gaps"] = {r.randrange(1, len(a)): r.uniform(0, 15.5)}
        frames.append(o)
        want.append((err in (0, 4), a[:-2] if err in (0, 4) else a))
    s = f.mb_wire(bit, c.cycle + 40, 1, frames, r.uniform(0.99, 1.01))
    got = ul.modbus_parse(f.rx_feed(c, s, 45 * bit + 200))
    assert got == want, (bit, frames, got)


@gen
def g_uart_brk(r):
    import test_uart_family as f
    bit, brkb = r.choice((40, 100, 200)), r.randint(11, 24)
    c = f.boot(prog("uart_brk", BAUD=50000000 // bit, BRKB=brkb), r.randrange(4))
    s, want = f.Seg(bit, c.cycle + 40, 0, r.uniform(0.98, 1.02)), []
    for _ in range(r.randint(2, 10)):
        k = r.random()
        if k < 0.25:
            long = maybe(r)
            w = r.uniform(brkb + 0.3, 3 * brkb) if long else r.uniform(9.8, brkb - 1.4) if brkb > 11.4 else 40.0
            long = long or brkb <= 11.4
            s.pulse(2, w * bit)
            s.t += 2 * bit
            want += [("ev", 3)] if long else [0x00, ("ev", 1)]
        else:
            v, bad = r.getrandbits(8) | (k < 0.35), 0.25 <= k < 0.35
            s.char(v, gap=r.choice((0, 0, 2)) if not want or want[-1] != ("ev", 1) else 2, bad_stop=bad)
            if bad:
                s.t += 2 * bit
            want += [v] + ([("ev", 1)] if bad else [])
    assert f.rx_feed(c, s, 40 * bit) == want, (bit, brkb, want)


@gen
def g_uart_md(r):
    import test_uart_family as f
    bit, addr, bc = r.choice((47, 50, 100, 434)), r.getrandbits(8), r.randrange(2)
    c = f.boot(prog("uart_md", ADDR=addr, BCAST=bc, BAUD=50000000 // bit), r.randrange(4))
    stream, want, sel = [], [], False
    for _ in range(r.randint(1, 10)):
        a = r.choice((addr, 0, r.getrandbits(8)))
        stream.append(a | 0x100)
        sel = a == addr or bool(bc and a == 0)
        want += [("ev", 4), a] if sel else []
        for _ in range(r.randint(0, 4)):
            d = r.choice((addr, r.getrandbits(8)))
            stream.append(d)
            want += [d] if sel else []
    s = UartSender(bit * r.uniform(0.98, 1.02), stream, dbits=9, t0=c.cycle + 40)
    simulate(c, int(s.end) + 200, lambda t, ch: (8 | s.level(t) << 7, 0))
    assert f.bytes_of(c, 1) == want and c.eng[1].ovr == 0, (addr, bc, stream)


@gen
def g_uart_maj(r):
    import test_uart_family as f
    baud, par = r.choice((115200, 230400, 460800, 500000)), r.randrange(3)
    bit = 50e6 / baud
    delta = max(50000000 // baud // 16, 12)
    vals = [r.getrandbits(8) for _ in range(r.randint(1, 8))]
    s = UartSender(bit * r.uniform(0.99, 1.01), vals, parity=par, t0=200, gap=r.choice((0, 2 * bit)))
    spikes, want = [], []
    for k, v in enumerate(vals):
        hit = maybe(r, 0.3)
        if hit:                                               # one disturbed sample in one data bit
            b, o = r.randrange(8), r.randrange(-1, 2)
            mid = s.starts[k] + (1.5 + b) * (s.starts[1] - s.starts[0] if 0 else bit) + o * delta + 3
            w = min(delta - 7, 8)
            spikes.append((mid - w, mid + w))
        want += [v] + ([("ev", 5)] if hit else [])
    got = f.maj_run(s, r.randrange(4), spikes=spikes, BAUD=baud, PARITY=par)
    if baud in (115200, 230400):                              # DELTA >= 13 clk: +-1 % keeps a hit on its sample
        assert got == want, (baud, par, got, want)
    else:
        assert [x for x in got if x != ("ev", 5)] == vals, (baud, par, got, want)


@gen
def g_uart_hd(r):
    import test_uart_family as f
    import uart_layers as ul
    bit, par = r.choice((50, 100, 434)), r.randrange(3)
    od = int(maybe(r, 0.6))
    c = f.boot(prog("uart_hd", BIT=bit, FRAC=0, PARITY=par, OD=od, INV=1 - od), r.randrange(4))
    simulate(c, 30)
    w = f.Wire1(od, 1 - od)
    got_n = 0
    for _ in range(r.randint(1, 3)):
        tx = [r.getrandbits(8) for _ in range(r.randint(1, 6))]
        brk = r.choice((0, 0, 15))
        w.ed, k0 = [], len(f.wire_changes(c, od, 1 - od))
        c.host_in[0] += ul.frm_hd(tx, brk)
        simulate(c, int(bit * (13 * len(tx) + brk + 8)), w.inputs)
        it = f.line_items(f.wire_changes(c, od, 1 - od)[k0:], bit, 8, par)
        assert [x[2] for x in it if x[0] == "ch"] == tx and len([x for x in it if x[0] == "brk"]) == (brk > 0), it
        rx = [r.getrandbits(8) for _ in range(r.randint(1, 6))]
        s = UartSender(bit * r.uniform(0.98, 1.02), rx, parity=par, t0=c.cycle + 2 * bit)
        w.ed = s.edges
        simulate(c, int(s.end - c.cycle + 3 * bit), w.inputs)
        got = f.bytes_of(c, 0)[got_n:]
        got_n += len(got)
        assert got == [("ev", 6)] + rx, (tx, rx, got)
    assert c.eng[0].ovr == 0


@gen
def g_irda_tx(r):
    import test_uart_family as f
    from harness import changes
    bit = r.choice((32, 50, 434))
    vals = [r.getrandbits(8) for _ in range(r.randint(1, 8))]
    c = f.boot(prog("irda_tx", BAUD=50000000 // bit), r.randrange(4))
    simulate(c, 25)
    c.host_in[0] += vals
    simulate(c, bit * 11 * (len(vals) + 2))
    exact_bit = 50e6 / (50000000 // bit)
    dec = f.sir_decode([x for x in changes(c, lambda uo, a, b: uo & 1, 0) if x[0] > 25], exact_bit,
                       (50000000 // (50000000 // bit) * 3 + 8) // 16)
    assert [d[1] for d in dec] == vals and all(d[2] for d in dec), (bit, vals, dec)


@gen
def g_irda_rx(r):
    import test_uart_family as f
    bit = r.choice((50, 100, 434))
    vals = [r.getrandbits(8) for _ in range(r.randint(1, 10))]
    width = r.uniform(max(4, bit * 0.1), bit * 0.3)
    c = f.boot(prog("irda_rx", BAUD=50000000 // bit), r.randrange(4))
    stop = (r.randrange(len(vals)),) if maybe(r, 0.3) else ()
    ed, end = f.sir_edges(vals, bit * r.uniform(0.98, 1.02), c.cycle + 40, width, r, jitter=bit * 0.06,
                          gap=r.choice((0, 0.3, 3)), stop_pulse=stop)
    want = []
    for k, v in enumerate(vals):
        want += [v] + ([("ev", 1)] if k in stop else [])
    got = f.rx_feed_inv(c, ed, int(end + 3 * bit))
    assert got == want, (bit, width, vals, stop, got)


@gen
def g_lin_resp(r):
    import test_uart_family as f
    import uart_layers as ul
    bit = r.choice((240, 400, 1000))
    ids = r.sample(range(64), 6)
    table = [(i, [r.getrandbits(8) for _ in range(r.randint(1, 8))], maybe(r)) for i in ids[:r.randint(0, 4)]]
    c = f.boot(prog("lin_resp", BAUD=50000000 // bit, RSP=r.randint(1, 3)), r.randrange(4))
    for k, w in enumerate(ul.lin_records(table)):
        c.mem[372 + k] = w
    bus = f.LinBus(bit * r.uniform(0.985, 1.015), c.cycle + 40)
    want, tx = [], []
    for _ in range(r.randint(1, 3)):
        fid = r.choice(ids)
        rec = [t for t in table if t[0] == fid]
        bus.low(r.randint(12, 20), r.choice((1, 2))).byte(0x55, r.choice((0, 2))).byte(ul.lin_pid(fid), r.choice((0, 2)))
        if rec:
            resp = ul.lin_response(fid, rec[0][1], rec[0][2])
            tx += resp
            want.append(("sent",))
            bus.wait(12 * len(resp) + 20)
        else:
            data = [r.getrandbits(8) | 1 for _ in range(r.randint(0, 5))]
            for v in data:
                bus.byte(v, r.choice((0, 0.5, 2)))
            want.append(("frame", ul.lin_pid(fid), data))
            bus.wait(3)
    f.lin_run(c, bus, 20 * bit)
    got = ul.lin_parse(f.bytes_of(c, 1))
    assert got == want, (bit, table, want, got)
    assert [x[2] for x in f.line_items(f.line_of(c), 50e6 / (50000000 // bit)) if x[0] == "ch"] == tx


@gen
def g_iso7816(r):
    import test_uart_family as f
    import uart_layers as ul
    baud, inv = r.choice((115200, 500000, 806451)), r.randrange(2)
    etu = 50e6 / baud
    nretry = r.randint(1, 4)
    c = f.boot(prog("iso7816", BAUD=baud, INVC=inv, NRETRY=nretry, GUARD=r.choice((0, 0, 2))), r.randrange(4))
    simulate(c, 30)
    rx = [(r.getrandbits(8), r.choice((0, 0, 0, 1, nretry))) for _ in range(r.randint(1, 4))]
    card = f.Card(etu, inv, rx, t0=c.cycle + 3 * etu, give_up=nretry + 1, rate=r.uniform(0.99, 1.01))
    f.card_run(c, card, int(etu * 15 * (sum(b + 1 for _, b in rx) + 2)))
    assert f.bytes_of(c, 0) == [v for v, _ in rx] and not card.tx, (baud, rx, f.bytes_of(c, 0))
    tx = [r.getrandbits(8) for _ in range(r.randint(1, 4))]
    card.nak = {k: 1 for k in r.sample(range(8), r.randint(0, 3))}
    exp, k, fail = [], 0, False
    for v in tx:
        tries = 0
        while not fail:
            exp.append(f.iso_bits(v, inv))
            k += 1
            if not card.nak.get(k - 1, 0):
                break
            tries += 1
            fail = tries > nretry
    c.host_in[0] += ul.t0_block(tx)
    got0 = len(f.bytes_of(c, 0))
    f.card_run(c, card, int(etu * 16 * 16), until=lambda ch: len(ch.host_out[0]) > got0)
    assert f.bytes_of(c, 0)[got0:] == [("ev", 7 if fail else 6)], (tx, card.nak)
    assert [b for _, b in card.rx] == exp, (tx, card.nak, card.rx)


# ---------------- I2C options (test_i2c_family.py helpers and reference models)
@gen
def g_i2c_tgt_opt(r):
    import test_i2c_family as f
    il = f.il
    kind = r.choice(("TEN", "GC", "PEC"))
    bus, slot = r.choice((f.FM, f.SM)), r.randrange(4)
    sm = {"TSU": 60} if bus is f.SM else {}
    d = [r.getrandbits(8) for _ in range(r.randint(1, 4))]
    rd = [r.getrandbits(8) for _ in range(r.randint(1, 3))]
    rops = [("R", 0)] * (len(rd) - 1) + [("R", 1)]
    got_rd = [(v, int(k == len(rd) - 1)) for k, v in enumerate(rd)]
    if kind == "TEN":
        a = r.randrange(1024)
        head = [il.ten_first(a), a & 255]
        xfers = [f.W(*head, *d) + [("S",)] + f.W(head[0] | 1) + rops]
        want = [[(b, 0) for b in head + d + [head[0] | 1]] + got_rd]
        host, tx, defs = head + d + [head[0] | 1], rd, dict(TEN=1, ADDR=a)
    elif kind == "GC":
        a = r.randrange(8, 0x78)
        xfers = [f.W(0, *d), f.W(1) + [("S",)] + f.W(a << 1 | 1) + rops]
        want = [[(b, 0) for b in [0] + d], [(1, 1), (a << 1 | 1, 0)] + got_rd]
        host, tx, defs = [0] + d + [a << 1 | 1], rd, dict(GC=1, ADDR=a)
    else:
        a = r.randrange(8, 0x78)
        bad = r.choice((0, 0, 1 << r.randrange(8)))
        msg = [a << 1] + d
        msg2 = [a << 1, d[0], a << 1 | 1] + rd
        xfers = [f.W(*msg, f.smbus_crc8(msg) ^ bad), f.W(a << 1, d[0]) + [("S",)] + f.W(a << 1 | 1) +
                 [("R", 0)] * len(rd) + [("R", 1)]]
        want = [[(b, 0) for b in msg + [f.smbus_crc8(msg) ^ bad]],
                [(b, 0) for b in msg2[:3]] + [(v, 0) for v in rd] + [(f.smbus_crc8(msg2), 1)]]
        host = msg + [f.smbus_crc8(msg) ^ bad, ("ev", 2 if bad else 1), a << 1, d[0], a << 1 | 1]
        tx, defs = il.target_read(rd), dict(PEC=1, ADDR=a)
    c, m, mon, hist, drv = f.um_session(prog("i2c_tgt", **defs, **sm), xfers, bus, tx, slot, ncyc=600000)
    got = [v if v & 0x100 == 0 else ("ev", v & 63) for _, v in c.host_out[0]]
    assert m.results == want and got == host and c.eng[0].ovr == 0, (kind, defs, m.results, want, got)


@gen
def g_i2c_recov(r):
    import test_i2c_family as f
    il = f.il
    if maybe(r):
        n = r.randint(1, 14)
        t = f.Stuck(n)
    else:
        n, t = None, f.abandoned_read(r.getrandbits(8), r.randrange(8))
    c, img, mon, hist, words = f.ctrl_session(il.recover(), t, r.randrange(4), rise=r.choice((0, 15)), RECOV=1)
    want = il.EV_STUCK if n is not None and n > 9 else il.EV_RECOVERED
    assert f.events(c) == [want] and f.released(c), (n, f.events(c))
    assert want == il.EV_STUCK or hist[-1][1:] == (1, 1)


@gen
def g_i2c_mc(r):
    import test_i2c_family as f
    il = f.il
    ta, tb = [r.getrandbits(8) for _ in range(8)], [r.getrandbits(8) for _ in range(8)]
    n = r.randint(1, 4)
    while True:
        kinds = r.choice((("w", "w"), ("w", "w"), ("r", "w"), ("w", "r"), ("r", "r")))
        msgs = []
        for k in kinds:
            a = r.choice((f.TA, f.TB))
            m = n if kinds != ("r", "r") else r.randint(1, 3)
            msgs.append((k, a, [r.choice((0, 0xFF, r.getrandbits(8))) for _ in range(m)] if k == "w" else m))
        if msgs[0] != msgs[1]:
            break
    (k0, a0, d0), (k1, a1, d1) = msgs
    mine = il.write(a0, d0) if k0 == "w" else il.read(a0, d0)
    other = f.op_write(a1, d1) if k1 == "w" else f.op_read(a1, d1)
    rate = r.choice(sorted(f.RATES))
    thigh, tlow = f.RATES[rate]
    skew = r.randint(0, min(24, thigh))
    c = f.mc_chip(slot=r.randrange(4))
    tg = f.TwoTargets(tx_a=list(ta), tx_b=list(tb))
    h = il.McHost([mine])
    m = f.Joiner([other], thigh, tlow, skew)
    bus = f.Bus([(c, [(f.SCL, f.SDA)])], [m, tg], f.R_FM)
    bus.add_host(c, 0, h, start=3000)
    assert bus.run(600000, bus.idle), (msgs, rate, skew, bus.mon.summary())
    both = [f.ops_of(mine), other]
    ok = []
    for order in ((0, 1), (1, 0)):                       # either winner, but both messages intact
        tx = {f.TA: list(ta), f.TB: list(tb)}
        res = [None, None]
        for i in order:
            res[i] = f.expected(both[i], tx[both[i][0][1] >> 1])
        ok.append(([res[i] for i in order], res, (int(order[0] == 1), int(order[0] == 0))))
    seen = f.i2c_transfers(bus.mon)
    assert any(seen == w and [h.results, m.results] == [[res[0]], [res[1]]] and (h.lost, len(m.lost)) == lost
               for w, res, lost in ok), (msgs, rate, skew, seen, h.results, m.results, h.lost, m.lost)
    assert h.errors == [] and f.released(c) and c.eng[0].ovr == 0


@gen
def g_i2c_busw(r):
    import test_i2c_family as f
    us = r.randint(100, 400)
    tto = f.tto_clk(us)
    which = r.randrange(2)                              # 0 = SCL held low, 1 = SDA held low
    long = maybe(r)
    hold = tto + r.randint(100, 4000) if long else r.randint(50, tto - 400)
    c, _ = f.boot_live(prog("i2c_busw", ENG=0, TTO_US=us), r.randrange(4))
    t0 = c.cycle + r.randint(2700, 4000)
    t1 = t0 + hold

    def inputs(t, ch):
        low = t0 <= t < t1
        scl, sda = int(not (low and which == 0)), int(not (low and which == 1))
        return 8, scl << f.SCL | sda << f.SDA
    simulate(c, t1 - c.cycle + 600, inputs)
    got = f.events(c)
    assert got == (([1, 3] if which == 0 else [2]) if long else []) and not c.sig >> 5 & 1, (us, which, hold, got)


@gen
def g_i2c_pec(r):
    import test_i2c_family as f
    il = f.il
    a = r.randrange(8, 0x78)
    cmd, data = r.getrandbits(8), [r.getrandbits(8) for _ in range(r.randint(1, 6))]
    reply = [r.getrandbits(8) for _ in range(r.randint(1, 6))]
    bad = maybe(r, 0.3)
    t = f.SmbusTargetModel(a, regs={cmd: reply}, wlen=len(data), corrupt=bad)
    fm = maybe(r, 0.7)
    d, rise = ({"TLOW": 72, "THIGH": 32}, f.R_FM) if fm else ({}, f.R_SM)
    steps = il.smbus_write(a, [cmd] + data) + il.smbus_read(a, cmd, len(reply))
    c, mon, hist, (words, ev) = f.pec_run(prog("i2c_pec", **d), steps, t, r.randrange(4), rise)
    w = [a << 1, cmd] + data
    rd = [a << 1, cmd, a << 1 | 1] + reply
    want = w + [f.smbus_crc8(w)] + rd + [f.smbus_crc8(rd) ^ int(bad)]
    assert [x for x, n in words] == want and t.pec == [True] and ev == [il.EV_PEC_BAD if bad else il.EV_PEC_GOOD], \
        (words, want, ev)


@gen
def g_i2c_eeprom(r):
    import test_i2c_family as f
    il = f.il
    size, page = r.choice((64, 128, 256)), r.choice((4, 8, 16))
    xfers, want, ref = f.ee_script(size, page, r.getrandbits(16), r.randint(5, 9), 8)
    c = boot(prog("i2c_eeprom", SIZE=size, PAGE=page, TWR_US=100), r.randrange(4), trace=False)
    base = il.eeprom_base(size, page)
    f.ee_load(c, base, f.ee_pattern(size))
    m = f.um(xfers, f.FM)
    f.i2c_run(c, m, 1500000, r.choice((0, 15)), done=m.done)
    assert m.done()
    f.ee_check(m.results, want, 8)
    assert f.ee_dump(c, base, size) == ref.mem and c.eng[0].ovr == 0


@gen
def g_i2c_regs(r):
    import test_i2c_family as f
    il = f.il
    nreg = r.choice((16, 32, 64, 128))
    ro = r.choice((0, nreg // 2, min(nreg, 255)))
    xfers, want, notes, ref = f.reg_script(nreg, ro, r.getrandbits(16), r.randint(5, 10))
    c = boot(prog("i2c_regs", NREG=nreg, RO=ro), r.randrange(4), trace=False)
    base = il.regs_base(nreg)
    for i, w in enumerate(f.reg_pattern(nreg)):
        c.mem[base + i] = w
    m = f.um(xfers, f.FM)
    f.i2c_run(c, m, 1500000, r.choice((0, 15)), done=m.done)
    got = il.parse_notify([v for _, v in c.host_out[0]])
    assert m.done() and m.results == want and got == notes, (m.results, want, got, notes)
    assert [c.mem[base + i] for i in range(nreg)] == ref.mem


# ---------------- SPI options (family 8)
@gen
def g_spi_ctrl_opt(r):
    import test_spi_family as f
    ncs, wl, mode = r.choice((2, 4)), r.choice((8, 8, 5, 12, 16)), r.randrange(4)
    cshi = int(ncs == 2 and maybe(r, 0.3))
    xfers = [(r.randrange(ncs) if not maybe(r, 0.1) else r.randrange(ncs, 256), r.randint(1, 4))
             for _ in range(r.randint(2, 6))]
    c, bd, devs, out, resp, pull = f.ncs_run(ncs, mode, xfers, r.randrange(4), cshi, wl, seed=r.getrandbits(16))
    f.ncs_check(c, bd, devs, xfers, out, resp, pull, mode, wl)


@gen
def g_spi_chain(r):
    import test_spi_family as f
    if maybe(r, 0.25):
        f.chain_joins(r.choice((8, 16)), r.choice((0, 300, 900)), r.randrange(4), r.getrandbits(16))
        return
    f.rnd_chain(r)


@gen
def g_spi_wtgt(r):
    import test_spi_family as f
    if maybe(r, 0.25):
        f.wtgt_joins(r.choice((24, 32)), r.choice((0, 900, 2000)), r.randrange(4), r.getrandbits(16))
        return
    f.rnd_wtgt(r)


@gen
def g_spi_hd(r):
    import test_spi_family as f
    f.rnd_hd(r)


@gen
def g_spi_dsmp(r):
    import test_spi_family as f
    f.rnd_dual(r)


@gen
def g_spi_3wt(r):
    import test_spi_family as f
    if maybe(r, 0.35):
        dw, nreg = r.randint(4, 16), r.choice((8, 16, 32))
        f.ns_run(r.choice((28, 32, 40, 64, 100)), f.ns_script(r.randrange(9999), nreg, r.randint(3, 8)),
                 r.randrange(4), r.random(), dw, nreg, r.choice((40, 60, 200)), r.choice((8, 25, 60)),
                 r.choice((None, 14, 40)), r.getrandbits(16))
        return
    mode, T = r.randrange(4), r.choice((28, 32, 40, 64, 100))
    nreg = r.choice((8, 16, 32))
    res = f.twt_run(T, mode, f.twt_script(r.randrange(9999), nreg, r.randint(3, 8)), r.randrange(4), r.random(),
                    int(maybe(r, 0.2)), r.choice((40, 60, 200)), r.choice((8, 25, 60)),
                    rel=r.choice(("samp", "launch")), nreg=nreg, seed=r.getrandbits(16))
    f.twt_check(res, res[1])


@gen
def g_spi_mw(r):
    import test_spi_family as f
    abits, dw = r.choice(((6, 16), (7, 8), (8, 16), (9, 8)))
    s, exp, mem, ref = f.mw_session(abits, dw, r.getrandbits(16))
    d = f.Eeprom93(abits, dw, mem, delay=1 + 4 * r.random(), twp=r.choice((200, 3000, 20000)))
    c, _, items = f.mw_run(s, d, r.randrange(4), f.mw_items(exp, dw), maxc=900000, ABITS=abits, DW=dw)
    f.mw_replies(items, exp, dw)
    assert d.mem == ref
    f.mw_limits(d)


@gen
def g_spi_mwt(r):
    import test_spi_family as f
    abits, dw = r.choice(((6, 16), (7, 8), (7, 16), (8, 16)))
    f.mwt_run(r.choice((28, 40, 50, 80)), f.mwt_ops(abits, dw, r.getrandbits(16)), r.randrange(4), r.random(),
              abits, dw, int(maybe(r, 0.8)), r.choice((30, 60, 200)), r.choice((None, 10, 100)),
              r.choice((None, 10, 100)), r.getrandbits(16))


@gen
def g_spi_ssi(r):
    import test_spi_family as f
    wl = r.randint(4, 16)
    bit = r.choice((8, 10, 16, 50))
    smp = 6 if bit == 8 else r.randint(bit // 2 + 1, bit - 3)
    f.ssi_run(wl, [r.randint(1, 6) for _ in range(r.randint(1, 5))], r.randrange(4), bit, smp,
              0.5 + (min(3.0, smp - 3.0) - 0.6) * r.random(), seed=r.getrandbits(16))


@gen
def g_spi_ssit(r):
    import test_spi_family as f
    tx, wl = r.randrange(2), r.randint(4, 16)
    T = r.choice(((47, 50, 64, 100) if wl > 8 else (27, 33, 64, 100)) if tx else
                 ((18, 20, 33, 64) if wl > 8 else (10, 14, 33, 64)))
    if wl > 8 and maybe(r, 0.3):
        f.ssit_drain(T, wl, tx, r.randrange(4), r.random(), r.getrandbits(16), host_gap=3 * wl * T * tx)
        return
    groups = [[r.getrandbits(wl) for _ in range(r.randint(1, 4))] for _ in range(r.randint(2, 5))]
    f.ssit_run(T, wl, groups, tx, r.randrange(4), r.random(), r.choice((0.0, 3.0, max(300.0, 3.0 * T))),
               r.choice((0, 0, 3)), r.choice((1.0, 0.7, (T / 2 + 5) / T)), seed=r.getrandbits(16))


@gen
def g_spi_flash(r):
    import test_spi_family as f
    dual, size, mode = int(maybe(r, 0.3)), r.choice((64, 128)), r.randrange(4)
    T = r.choice((32, 40, 64, 120))
    ops = f.fl_random(r, size, dual)
    f.fl_run(T, ops, r.randrange(4), mode, dual, size, r.random(), r.choice((100, 200)), r.choice((None, 8)),
             r.choice((None, 16, 40)), r.getrandbits(16))


# ---------------- extras family (extras_design.md): runners and models of the test_extras_*.py files
@gen
def g_onewire(r):
    import test_extras_wire as f
    from extras_models import OwDevice, rom_code
    od, err = maybe(r), r.choice((None, None, "none", "crc"))
    rom = rom_code(r.randrange(256), r.getrandbits(48))
    d = OwDevice(rom, [r.randrange(256) for _ in range(8)], bad_crc=err == "crc")
    c, bus, io = f.ow([] if err == "none" else [d], r.randrange(4), od=od)
    d.od = bus.od = od
    assert io(xl.ow_reset(od, f.HZ), 1) == [(xl.EV, xl.OW_NONE if err == "none" else xl.OW_PRESENCE)]
    if err != "none":
        assert io(xl.ow_write([0x33]), 1) == [0x33]
        io(xl.ow_crc(), 1)
        assert io(xl.ow_read(8), 8) == rom and io(xl.ow_crc(), 1) == [0]
        assert io(xl.ow_write([0xBE]), 1) == [0xBE]
        io(xl.ow_crc(), 1)
        got = io(xl.ow_read(9), 9)
        assert got == d.scratch and (io(xl.ow_crc(), 1) == [0]) == (err is None)
    f.clean(c, bus)


@gen
def g_onewire_dev(r):
    import test_extras_wire as f
    od, short = maybe(r), maybe(r, 0.2)
    cmd, tx = r.randrange(256), [r.randrange(256) for _ in range(r.randint(1, 6))]
    if short:
        c, m = f.dev_run([("w", cmd), "reset", ("w", tx[0])], [], r.randrange(4), rstl=r.uniform(150.0, 220.0))
        assert m.presence == [False] and (xl.EV, 1) not in f.entries(c, 1)
        return
    c, m = f.dev_run(["reset", ("w", cmd), ("r", len(tx))], [0xFF] + tx, r.randrange(4), od)
    assert m.presence == [True] and [m.got[i] for i in range(1, 1 + len(tx))] == tx
    assert f.entries(c, 1) == [(xl.EV, 1), cmd] + tx
    f.clean(c, e=1)


@gen
def g_dht(r):
    import test_extras_wire as f
    from extras_models import DhtSensor
    data = [r.randrange(256) for _ in range(4)]
    data.append(sum(data) & 255)
    err = r.choice((None, None, None, "silent", "cut"))
    d = DhtSensor(data, tgo=r.uniform(20, 40), resp=r.uniform(75, 85), low=r.uniform(48, 55), th0=r.uniform(22, 30),
                  th1=r.uniform(68, 75), respond=err != "silent", nbits=r.randrange(40) if err == "cut" else 40)
    c, io, got = f.dht_read(d, r.randrange(4), n=1 if err else 6)
    assert got == ([(xl.EV, 2 if err == "silent" else 3)] if err else data + [(xl.EV, 1)]), got
    f.clean(c)


@gen
def g_dht_dev(r):
    import test_extras_wire as f
    if maybe(r, 0.2):
        c, h = f.dev_dht([1, 2, 3, 4, 10], [100], r.randrange(4), start=r.uniform(50.0, 650.0), run_us=2000)
        assert len(h.edges) == 2
        return
    if maybe(r, 0.2):                                                   # a short frame: released and reported
        c, h = f.dev_dht([r.randrange(256) for _ in range(r.randint(1, 4))], [100], r.randrange(4), run_us=11000)
        assert f.entries(c, 1) == [(xl.EV, 1)] and not c.uio_oe & 0x80
        f.clean(c, e=1)
        return
    frames = [[r.randrange(256) for _ in range(5)] for _ in range(2)]
    start = r.uniform(900.0, 9000.0)
    c, h = f.dev_dht(frames[0] + frames[1], [100, 8100 + start], r.randrange(4), start=start)
    for k, fr in enumerate(frames):
        gap, rl, rh, highs, lows, tail = h.decode(k)
        assert 20 <= gap <= 40 and 78 <= rl <= 83 and 78 <= rh <= 83 and 48 <= tail <= 55
        assert all(48 <= x <= 55 for x in lows)
        assert [sum((x > 48) << (7 - i) for i, x in enumerate(highs[j:j + 8])) for j in range(0, 40, 8)] == fr
    f.clean(c, e=1)


@gen
def g_dshot(r):
    import test_extras_pulse as f
    rate = r.choice((150, 300, 600))
    vals = [(r.randrange(2048), r.randrange(2)) for _ in range(r.randint(1, 6))]
    data = [b for v, t in vals for b in xl.dshot_word(v, t)]
    c = f.run_tx(prog("dshot", RATE=rate), data, 400 + 20 * len(vals) * int(50000 / rate), r.randrange(4))
    fr = f.dshot_decode(f.uo_changes(c, 6), rate)
    assert [(x[0], x[1]) for x in fr] == vals and all(x[2] for x in fr)
    f.clean(c)


@gen
def g_apa102(r):
    import test_extras_pulse as f
    n, half = r.randint(0, 40), r.randint(5, 12)
    leds = [(r.randrange(256), r.randrange(256), r.randrange(256), r.randrange(32)) for _ in range(n)]
    late = maybe(r)
    c = f.apa_run(leds, r.randrange(4), half, r.randint(1, 5) if late else 0, r.randint(100, 900) if late else 0)
    got, end = f.apa102_frames(f.apa102_decode(c)[0], n)
    assert got == [(b, bl, g, rd) for rd, g, bl, b in leds] and end == 16 * (n // 32 + 3)
    f.clean(c)


def ir_case(r):
    proto = r.choice(("rc5", "rc6", "sony", "sony", "nec"))
    if proto == "sony":
        bits = r.choice((12, 15, 20))
        return proto, r.randrange(32 if bits != 15 else 256), r.randrange(128), 0, bits
    hi = {"rc5": (32, 128), "rc6": (256, 256), "nec": (256, 256)}[proto]
    return proto, r.randrange(hi[0]), r.randrange(hi[1]), r.randrange(2) if proto != "nec" else 0, 12


@gen
def g_ir_tx(r):
    import test_extras_pulse as f
    proto, a, cmd, tg, bits = r.choice((("sony", r.randrange(32), r.randrange(128), 0, 12),
                                        ("rc5", r.randrange(32), r.randrange(128), r.randrange(2), 12),
                                        ("rc6", r.randrange(256), r.randrange(256), r.randrange(2), 12)))
    host = xl.ir_sony(a, cmd) if proto == "sony" else {"rc5": xl.ir_rc5, "rc6": xl.ir_rc6}[proto](a, cmd, tg)
    ref = f.ir_ref(proto, a, cmd, tg)
    assert [round(x) for x in host] == [round(d) for _, d in ref]
    f.check_carrier(host, ref, r.choice((36000, 38000, 40000)), r.randrange(4), f.IHZ)


@gen
def g_ir_rx(r):
    import test_extras_pulse as f
    cases = [x for x in (ir_case(r) for _ in range(3)) if x[0] != "sony" or x[4] != 20]
    cases = cases or [("rc5", 3, 4, 1, 12)]
    refs = [f.ir_ref(*x) for x in cases]
    cut = maybe(r, 0.25)
    if cut:
        refs[0] = refs[0][:r.randrange(5, len(refs[0]) - 3) | 1]
    stretch = r.uniform(-60.0, 100.0)
    edges, end = f.ir_receiver_edges(refs, 100, r, r.uniform(0.0, 0.08), r.uniform(0.96, 1.04), stretch, 16000.0, us=0.2)
    c = f.rx_run(edges, end, r.randrange(4))
    fr = xl.ir_frames(f.entries(c, 0), hz=f.RHZ, pre=0)
    assert len(fr) == len(cases) and all(x[1] == "ok" for x in fr)
    for k, ((segs, _), ref, case) in enumerate(zip(fr, refs, cases)):
        assert len(segs) == len(ref)
        if not (cut and k == 0):
            f.check_decode(xl.ir_decode(segs, stretch), case)
    f.clean(c)


@gen
def g_pwm(r):
    import test_extras_meas as f
    c = f.boot(prog("pwm"), r.randrange(4), trace=False)
    f.run(c, r.randint(100, 3000))
    duties = [r.randrange(8, 950) for _ in range(r.randint(2, 6))]
    marks = []
    for d in duties:
        c.host_in[0] += xl.pwm_duty(d)
        marks.append((c.cycle, d))
        f.run(c, 5000 + r.randrange(1000))
    p = f.high_pulses(f.uo_changes(c, 6))
    assert all(h in duties and (per is None or per % 1000 == 0 and per <= 2000) for _, h, per in p)
    for k, (t0, d) in enumerate(marks):
        t1 = marks[k + 1][0] if k + 1 < len(marks) else c.cycle
        tail = [x for x in p if t0 + 2100 <= x[0] < t1 - 1100 and x[2] is not None]
        assert tail and all(h == d and per == 1000 for _, h, per in tail), (d, tail[:3])
    f.clean(c)


@gen
def g_ppm(r):
    import test_extras_meas as f
    n = r.randint(4, 8)
    frames = [[r.randint(900, 2100) for _ in range(n)] for _ in range(2)]
    c = f.ppm_meter(frames, 2, r.randrange(4))
    p = f.high_pulses(f.uo_changes(c, 6))
    assert all(abs(h / 5.0 - 300) <= 3.3 for _, h, _ in p)
    got = [(p[k + 1][0] - p[k][0]) / 5.0 for k in range(len(p) - 1)]
    for i, fr in enumerate(frames):
        seg = got[(n + 1) * i:(n + 1) * i + n]
        assert len(seg) == n and all(abs(a - b) <= 8 for a, b in zip(seg, fr)), (seg, fr)
    f.clean(c)
    f.clean(c, e=1)


@gen
def g_quad(r):
    import test_extras_meas as f
    steps = [r.choice((1, 1, -1) if maybe(r) else (-1, -1, 1)) for _ in range(r.randint(20, 150))]
    if maybe(r, 0.2):
        steps[r.randrange(len(steps) - 1)] = 2                          # a missed state: off by a few, then tracking
    gaps = [r.randint(56, 90) for _ in steps]
    c, got, ed = f.quad_run(steps, gaps, [r.randint(200, 1500)], r.randrange(4), r.randrange(4))
    c.host_in[0] += [1]
    f.run(c, 300, lambda t, ch: (0x08 | ed[-1][1][0] << 5 | ed[-1][1][1] << 6, 0xFF))
    end = xl.quad_pos(f.entries(c, 0)[2:4])
    assert abs(end - sum(steps)) <= 4 if 2 in steps else end == sum(steps), (end, sum(steps))
    f.clean(c)


@gen
def g_quad_gen(r):
    import test_extras_meas as f
    cycles, back, step = r.randint(1, 60), maybe(r), r.choice((60, 100, 250))
    c = f.boot(prog("quad_gen", STEP=step), r.randrange(4), trace=False)
    c.host_in[0] += [0, xl.quad_cmd(-cycles if back else cycles)[0]]
    f.run(c, step * 4 * cycles + 1000)
    ev = sorted([(t, 0, v) for t, v in f.uo_changes(c, 6)] + [(t, 1, v) for t, v in f.uo_changes(c, 7)])
    st, n = [0, 0], 0
    for t, i, v in ev:
        k = f.GRAY.index(tuple(st))
        st[i] = v
        n += {1: 1, 3: -1}[(f.GRAY.index(tuple(st)) - k) % 4]
    assert n == (-4 if back else 4) * cycles and len(ev) == 4 * cycles
    assert all(y[0] - x[0] == step for x, y in zip(ev, ev[1:]))
    f.clean(c)


@gen
def g_hcsr04(r):
    import test_extras_meas as f
    if maybe(r, 0.1):
        c, s, out = f.sr04([580.0], r.randrange(4), echo_stuck=True)
        assert out == [[("ev", 3)]] and s.trigs == []
        return
    widths = [None if maybe(r, 0.2) else r.uniform(120.0, 9000.0) for _ in range(r.randint(1, 3))]
    c, s, out = f.sr04(widths, r.randrange(4))
    tol = 5.12 + 4e6 / f.SHZ                                            # one step + a slot at the scaled clock
    for w, o in zip(widths, out):
        assert o == [("ev", 1)] if w is None else abs(xl.sr04_us(o, hz=f.SHZ, pre=1) - w) <= tol, (w, o)
    f.clean(c)


@gen
def g_hcsr04_dev(r):
    import test_extras_meas as f
    ph = r.randrange(4)
    c = f.boot(prog("hcsr04_dev", **f.SD), ph, trace=False)
    w, short = r.uniform(120.0, 8000.0), maybe(r, 0.3)
    c.host_in[1] += xl.sr04_echo(w, hz=f.SHZ, pre=1)
    f.run(c, 200)
    _, p = f.sr04_trigger(c, f.SHZ, r.uniform(1.0, 3.0) if short else r.uniform(9.0, 60.0), w + 2000, ph)
    assert p == [] if short else len(p) == 1 and abs(p[0][1] - w) <= 5.12 + 4e6 / f.SHZ and 450 <= p[0][0] <= 478, (w, p)
    f.clean(c, e=1)


@gen
def g_dali(r):
    import test_extras_bus as f
    frames, replies, want = [], [], []
    for _ in range(r.randint(1, 3)):
        frames.append((r.randrange(256), r.randrange(256)))
        kind = r.choice(("reply", "reply", "none", "violation"))
        b = r.randrange(256)
        if kind == "reply":
            replies.append((b, r.randint(8, 20), r.uniform(0.92, 1.08)))
        elif kind == "none":
            replies.append(None)
        else:
            replies.append(("raw", 12, f.dali_edges(r.getrandbits(16), 16, 0, 1.0)))
        want.append((kind, b if kind == "reply" else None))
    c, s, got = f.dali_master(frames, replies, r.randrange(4))
    assert got == want, (got, want)
    assert [(x[0], x[1]) for x in f.dali_frames(s.seen, f.TE)] == [(a << 8 | d, 16) for a, d in frames]
    f.clean(c)


@gen
def g_dali_gear(r):
    import test_extras_bus as f
    fac = r.uniform(0.92, 1.08)
    frames = [(10 + 80 * k, r.randrange(256), r.randrange(256), fac) for k in range(r.randint(1, 3))]
    k, b = r.randrange(len(frames)), r.randrange(256)
    c, t0, tx = f.gear_run(frames, {k: (r.uniform(0.3, 11.0), b)}, r.randrange(4))
    assert xl.dali_commands(f.entries(c, 1)) == [(a, d) for _, a, d, _ in frames]
    sent = f.dali_frames([x for x in tx if x[0] > t0], f.TE)
    assert [(s[0], s[1]) for s in sent] == [(b, 8)], sent
    d = (sent[0][2] - t0) / f.TE - frames[k][0] - 38 * fac             # after the stop bits of that frame
    assert 7 <= d <= 22, d
    f.clean(c, e=1)


def cec_blocks(r, dest):
    return [r.randrange(15) << 4 | dest] + [r.randrange(256) for _ in range(r.randint(0, 2))]


@gen
def g_cec_init(r):
    import test_extras_bus as f
    if maybe(r, 0.1):
        c = f.cec_send([([0x04, 0x11], False)], f.CecWatch(f.MSC, addr=4), r.randrange(4), stuck=lambda t: True,
                       ms_run=300)
        assert xl.cec_status(f.entries(c, 0)) == ["stuck"]
        return
    dests = [r.choice((4, 4, 15, 5)) for _ in range(r.randint(1, 2))]
    msgs = [(cec_blocks(r, d), maybe(r, 0.3)) for d in dests]
    m = f.CecWatch(f.MSC, addr=4)
    c = f.cec_send(msgs, m, r.randrange(4))
    sent = [b if d != 5 else b[:1] for (b, _), d in zip(msgs, dests)]
    assert [[x[0] for x in y] for y in m.msgs] == sent
    assert xl.cec_status(f.entries(c, 0)) == [s for b, d in zip(sent, dests)
                                              for s in (["ok"] * len(b) if d != 5 else ["nack"])]
    f.clean(c)


@gen
def g_cec_fol(r):
    import test_extras_bus as f
    kw = dict(zip(("start", "low", "period"), r.choice((((3.7, 4.5), (1.5, 0.6), 2.4), ((3.5, 4.3), (1.3, 0.4), 2.05),
                                                       ((3.9, 4.7), (1.7, 0.8), 2.75)))))
    dest = r.choice((4, 4, 15, 5))
    blocks = cec_blocks(r, dest)
    a = f.CecInit(blocks, 3 * f.MSC, f.MSC, **kw)
    cut = maybe(r, 0.25) and len(blocks) > 1
    if cut:
        a.lows = a.lows[:r.randint(12, 10 * len(blocks) - 2)]           # the initiator dies inside a later block
    b2 = [0x04, r.randrange(256)]
    ok = f.CecInit(b2, a.end + 8 * f.MSC, f.MSC, **kw)
    c, ch = f.cec_fol_run([a, ok], r.randrange(4), ok.end / f.MSC + 5)
    got = xl.cec_receive(f.entries(c, 1))
    assert got[-1] == (b2, "ok"), got
    assert got[0][1] == ("broken" if cut else "ok") and got[0][0] == blocks[:len(got[0][0])]
    assert ok.acked(ch) == [True, True]
    if not cut:
        assert got[0][0] == blocks and a.acked(ch) == [dest == 4] * len(blocks)
    f.clean(c, e=1)


@gen
def g_sent_rx(r):
    import test_extras_bus as f
    nib, tick = r.randint(1, 6), r.choice((3.0, 3.0, 4.0))
    fr = [f.sent_frame(r, nib) for _ in range(3)]
    bad = maybe(r, 0.4)
    if bad:
        fr[1] = f.sent_frame(r, nib, crc_xor=r.randint(1, 15))
    factor = r.uniform(0.8, 1.2)
    c = f.sent_rx([(x[2], r.choice((None, 12, 100)), factor) for x in fr], tick, r.randrange(4), jitter=0.1,
                  seed=r.getrandbits(16), NIB=nib)
    got = xl.sent_frames(f.entries(c, 0))
    assert got == [(s, d, "crc" if bad and k == 1 else "ok") for k, (s, d, _) in enumerate(fr)], got
    f.clean(c)


@gen
def g_sent_tx(r):
    import test_extras_bus as f
    nib, tick = r.randint(1, 6), r.choice((3.0, 5.0, 10.0))
    hz = 50000000 if tick < 10.0 else 10000000                      # >= 80 clk per tick
    c = f.boot(prog("sent_tx", TICK_NS=int(tick * 1000), CLK_HZ=hz, NIB=nib), r.randrange(4), trace=False)
    idle = lambda t, ch: (0x08, 0xFF)
    f.run(c, 30, idle)
    start, T = len(f.uo_changes(c, 6)), tick * hz / 1e6
    fr = [f.sent_frame(r, nib) for _ in range(2)]
    cut = r.randint(1, nib) if maybe(r, 0.25) else 0                    # frame 0: bytes from `cut` on come late
    for k, (s, d, _) in enumerate(fr):
        data = xl.sent_bytes(s, d)
        if cut and not k:
            c.host_in[0] += data[:cut]
            data = data[cut:]
            f.run(c, int(330 * T), idle)
        c.host_in[0] += data
        f.run(c, int((56 + 27 * (nib + 2) + 60) * T), idle)
    p = f.sent_pulses(f.uo_changes(c, 6)[start:])
    per = nib + 4
    assert len(p) == 2 * per - 1
    for k, (s, d, n) in enumerate(fr):
        want = [56] + [12 + v for v in n]
        if cut and not k:
            want[-1] = 12 + (n[-1] ^ 1)
            want[cut] = round(p[cut][0] / T)                            # the pulse before the missing byte
            assert want[cut] > 27
        assert [round(x[0] / T) for x in p[per * k:per * k + per - 1]] == want
    assert f.entries(c, 0) == ([("ev", 1)] if cut else [])
    f.clean(c)


@gen
def g_wiegand_tx(r):
    import test_extras_bus as f
    nbits = r.randint(1, 40)
    c = f.boot(prog("wiegand_tx", **f.WD), r.randrange(4), trace=False)
    idle = lambda t, ch: (0x08, 0xFF)
    f.run(c, 30, idle)
    n6, n7 = len(f.uo_changes(c, 6)), len(f.uo_changes(c, 7))
    bits = [r.randrange(2) for _ in range(nbits)]
    c.host_in[0] += xl.wiegand_stream(bits)
    f.run(c, (nbits + 5) * 2000 + 2000, idle)
    p = f.wiegand_pulses(f.uo_changes(c, 6)[n6:], f.uo_changes(c, 7)[n7:])
    assert [x[1] for x in p] == bits and all(49 <= x[2] <= 52 for x in p)
    assert all(abs(b[0] - a[0] - 2000) <= 1 for a, b in zip(p, p[1:])) and f.entries(c, 0) == [("ev", 1)]
    f.clean(c)


@gen
def g_wiegand_rx(r):
    import test_extras_bus as f
    pulse = r.uniform(12.0, 100.0)
    kw = dict(pulse=pulse, spacing=r.uniform(max(64.0, pulse + 60.0), 2500.0))
    frames = [[r.randrange(2) for _ in range(r.randint(1, 48))] for _ in range(r.randint(1, 3))]
    waves, end = f.wg_frames([(x, kw) for x in frames])
    both = maybe(r, 0.3)
    if both:
        t = end + 3000
        glitch = [(t, 0), (t + 100, 1)]
        waves, end = (waves[0] + glitch, waves[1] + glitch), t + 9000
    c = f.wg_rx(waves, r.randrange(4), end + 200)
    assert xl.wiegand_receive(f.entries(c, 0)) == [(x, "ok") for x in frames] + ([([], "both")] if both else [])
    f.clean(c)


@gen
def g_i2s(r):
    import test_extras_bus as f
    duplex = int(maybe(r))
    half, frac = r.randint(16, 40), r.randrange(256)
    s = [r.getrandbits(16) for _ in range(12)]
    adc = [r.getrandbits(16) for _ in range(12)]
    c, w = f.i2s_run(s, adc if duplex else (), r.randrange(4), half, frac, duplex)
    assert [x[1] for x in w.words()[:11]] == s[:11]
    if duplex:
        rx = xl.i2s_unpack(f.entries(c, 0))
        assert rx[:10] == adc[:10] or rx[1:11] == adc[:10], (rx[:4], adc[:4])
    f.clean(c)


PROGS = sorted(GEN)


@pytest.mark.slow
@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", PROGS)
def test_rnd(name, seed):
    GEN[name](random.Random(seed * 1000003 + zlib.crc32(name.encode())))
