# Scenario runs without a ready test: the helpers and partner models of sw/tests at the scenario's own build and the
# real clock (docs/spec/cycles_design.md 1). pytest cases, test_<scenario id with _>; recorded by scn_rec.py.
import os, random, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ("sw/tests", "host", "scripts"):
    sys.path.insert(0, os.path.join(ROOT, d))
from harness import prog, boot, simulate, changes                                  # noqa: E402
from models import UartSender, uart_decode                                         # noqa: E402
import extras_layers as xl                                                          # noqa: E402
import scn_load                                                                     # noqa: E402

ROWS = {r["id"]: r for r in scn_load.rows()}
HZ = 50000000
RND = random.Random(1)


def img(sid):
    return scn_load.image(ROWS[sid])


def opts(sid):
    return {k: int(v) for k, v in (x.split("=") for x in ROWS[sid]["options"].split() if ":" not in x)}


def real(mp, mod, **kv):
    for k, v in kv.items():
        mp.setattr(mod, k, v)


# ---- UART
TXS = ["8n1-1m", "8n1-115200", "8n1-921600", "8n1-4m5", "mark", "stop1.5", "5bit", "6bit", "7bit", "9bit", "even", "odd", "space", "stop2", "inv", "msb"]
RXS = ["8n1-1m", "8n1-115200", "8n1-921600", "8n1-3m", "even", "mark", "stop2", "5bit", "6bit", "7bit", "9bit", "odd", "space", "inv", "msb"]


@pytest.mark.parametrize("k", TXS)
def test_uart_tx(k):
    d = opts("uart-tx-" + k)
    n, par, bit = d.get("DBITS", 8), d.get("PARITY", 0), HZ / d.get("BAUD", 1000000)
    vals = [v & ((1 << n) - 1) for v in (0x155, 0x0A3, 0x000, 0x1FF)]
    c = boot(img("uart-tx-" + k), 0)
    simulate(c, 200)
    for v in vals:
        c.host_in[0] += [v & 255, v >> 8] if n == 9 else [v]
    simulate(c, int(bit * 14 * 5))
    inv = d.get("INV", 0)
    ch = [(t, v ^ inv) for t, v in changes(c, lambda uo, a, b: uo & 1, 1 ^ inv) if t > 150]
    got = [x[1] & ((1 << n) - 1) for x in uart_decode(ch, bit, n + (par > 2), par if par < 3 else 0)]
    assert got[:4] == ([int("{:08b}".format(v)[::-1], 2) for v in vals] if d.get("MSB") else vals), got


@pytest.mark.parametrize("k", RXS)
def test_uart_rx(k):
    d = opts("uart-rx-" + k)
    n, par, bit = d.get("DBITS", 8), d.get("PARITY", 0), HZ / d.get("BAUD", 1000000)
    vals = [v & ((1 << n) - 1) for v in (0x155, 0x0A3, 0x000, 0x1FF)]
    send = vals
    if par > 2:                                       # mark or space parity = one more data bit
        send, n, par = [v | (4 - par) << n for v in vals], n + 1, 0
    c = boot(img("uart-rx-" + k), 0)
    s = UartSender(bit, send, dbits=n, parity=par, gap=bit if k == "stop2" else 0, t0=c.cycle + 200)
    inv = d.get("INV", 0)
    simulate(c, int(s.end - c.cycle + 3 * bit) + 200, lambda t, ch: ((s.level(t) ^ inv) << 7 | 8, 0))
    out = [v for _, v in c.host_out[1]]
    want = sum(([v & 255, v >> 8] for v in vals), []) if d.get("DBITS") == 9 else vals
    if d.get("MSB"):
        want = [int("{:08b}".format(v)[::-1], 2) for v in vals]
    assert out == want, out


@pytest.mark.parametrize("baud", [9600, 115200, 1000000])
def test_autobaud(baud):
    c = boot(img("autobaud-%d" % baud), 0, trace=False)
    e = next(iter(img("autobaud-%d" % baud).engines))
    s = UartSender(HZ / baud, [0x55], t0=c.cycle + 200)
    w = UartSender(HZ / baud, [0xA3, 0x3C], t0=s.end + 400)
    simulate(c, int(w.end - c.cycle + 2 * HZ / baud), lambda t, ch: ((s.level(t) & w.level(t)) << 7 | 8, 0))
    assert [v for _, v in c.host_out[e]][4:] == [0xA3, 0x3C], c.host_out[e]


def test_midi():
    c = boot(img("midi"), 0, trace=False)
    simulate(c, 200, lambda t, ch: (0x88, 0))
    c.host_in[0] += [0x90, 0x3C, 0x40]
    simulate(c, 1600 * 32 + 200, lambda t, ch: ((ch.uo & 1) << 7 | 8, 0))
    assert [v for _, v in c.host_out[1]] == [0x90, 0x3C, 0x40]


# ---- SPI
@pytest.mark.parametrize("k", ["5m", "1m"])
def test_spi_ctrl(monkeypatch, k):
    import test_spi
    d = opts("spi-ctrl-" + k)
    out, back = [0xA5, 0x3C, 0x00], [0x5A, 0xC3, 0x81]
    monkeypatch.setattr(test_spi, "simulate", lambda c, n, f: simulate(c, 2000 + 30 * d["BIT"], f))
    assert test_spi.ctrl_run(0, out, back, 0, **d)[0].host_bytes(0) == back


@pytest.mark.parametrize("k,mode,ta", [("mode1", 1, 0), ("mode2", 2, 0), ("ta2", 0, 2)])
def test_spi_hd(k, mode, ta):
    import test_spi_family as f
    f.hd_run(mode, f.hd_script(3, 8), 0, 8, ta)


# ---- measurement, pulses
def test_dman_rx_one1():
    import test_f12_dman as f
    c = f.rx([[0x55, 0xA3], [0x00, 0xFF]], 50, one=1, gap=4)
    assert f.fl.dman_parse(f.stream(c, 1)) == [bytes([0x55, 0xA3]), bytes([0x00, 0xFF])]


def test_freq():
    import test_measure as f
    assert f.run_freq(500, 250, gate=50000, windows=2)


def test_servo():
    from extras_models import high_pulses, uo_changes
    c = boot(img("servo"), 0, trace=False)
    simulate(c, 100)
    c.host_in[0] += xl.servo_us(1500)
    simulate(c, 3100000)
    p = high_pulses(uo_changes(c, 6))
    assert p and abs(p[-1][1] / 50.0 - 1500) <= 1


def test_ppm():
    from extras_models import high_pulses, uo_changes
    c = boot(img("ppm"), 0, trace=False)
    c.host_in[0] += xl.ppm_frame([1000, 1500, 2000, 1234, 1500, 1876, 1000, 2000]) + xl.ppm_frame([1500, 1500])
    simulate(c, 1400000)
    assert len(high_pulses(uo_changes(c, 6))) >= 11


@pytest.mark.parametrize("khz", [36, 40])
def test_ir_tx(khz):
    import test_extras_pulse as f
    c, d = f.ir_send([xl.ir_nec(0x59, 0x16)[:9]], khz * 1000, 0, HZ)
    assert len(d.marks) == 5


def test_hcsr04_dev():
    import test_extras_meas as f
    c = boot(img("hcsr04-dev"), 0, trace=False)
    f.run(c, 100, lambda t, ch: (8, 0xFF))
    c.host_in[1] += xl.sr04_echo(1160.0)
    _, p = f.sr04_trigger(c, HZ, 10.0, 2200.0, 0)
    assert len(p) == 1 and abs(p[0][1] - 1160) <= 5.2


def test_onewire_dev(monkeypatch):
    import test_extras_wire as f
    real(monkeypatch, f, HZ=HZ)
    c, m = f.dev_run(["reset", ("w", 0x33), ("r", 2)], [0xFF, 0x28, 0x3C], 0)
    assert m.presence == [True] and [m.got[i] for i in (1, 2)] == [0x28, 0x3C]


def test_dht22_dev():
    import test_extras_wire as f
    c, h = f.dev_dht(xl.dht_frame(55.5, -1.2), [100], 0, HZ, start=1100.0)
    assert 20 <= h.decode(0)[0] <= 40


# ---- one-wire vehicle, building and audio buses, at the real clock
@pytest.mark.parametrize("k", ["dali", "gear"])
def test_dali(monkeypatch, k):
    import test_extras_bus as f
    real(monkeypatch, f, DHZ=HZ, DD={}, TE=HZ * 416.667e-6)
    if k == "dali":
        assert f.dali_master([(0x03, 0xA0)], [(0x5A, 10, 1.0)])[2] == [("reply", 0x5A)]
    else:
        f.gear_run([(4, 0x03, 0xA0, 1.0)], {0: (8, 0x5A)})


def test_cec_init(monkeypatch):
    import test_extras_bus as f
    real(monkeypatch, f, CHZ=HZ, CD={}, MSC=HZ / 1000.0)
    m = f.CecWatch(HZ / 1000.0, addr=4)
    f.cec_send([([0x04, 0x36], False)], m, ms_run=72)
    assert [[b[0] for b in x] for x in m.msgs] == [[0x04, 0x36]]


def test_cec_fol(monkeypatch):
    import test_extras_bus as f
    real(monkeypatch, f, CHZ=HZ, CD={}, MSC=HZ / 1000.0)
    a = f.CecInit([0x04, 0x36], 3 * f.MSC, f.MSC)
    c, ch = f.cec_fol_run([a], 0, a.end / f.MSC + 5)
    assert xl.cec_receive(f.entries(c, 1)) == [([0x04, 0x36], "ok")]


@pytest.mark.parametrize("k", ["tx", "rx"])
def test_wiegand(monkeypatch, k):
    import test_extras_bus as f
    if k == "tx":
        c = boot(img("wiegand-tx"), 0, trace=False)
        f.run(c, 100, lambda t, ch: (0x08, 0xFF))
        c.host_in[0] += xl.wiegand_stream(xl.wiegand_26(7, 4660))
        f.run(c, 31 * 100000 + 300000, lambda t, ch: (0x08, 0xFF))
        assert f.entries(c, 0) == [("ev", 1)]
        return
    real(monkeypatch, f, WD={})
    a, b, end = f.wiegand_edges(xl.wiegand_26(7, 4660), 500.4, us=50.0, pulse=50.0, spacing=2000.0)
    c = f.wg_rx((a, b), 0, int(end) + 400000)
    assert xl.wiegand_receive(f.entries(c, 0)) == [(xl.wiegand_26(7, 4660), "ok")]


def test_sent_tx_90us():
    import test_extras_bus as f
    c = boot(img("sent-tx-90us"), 0, trace=False)
    f.run(c, 100, lambda t, ch: (0x08, 0xFF))
    s, d, n = f.sent_frame(random.Random(1), 6)
    c.host_in[0] += xl.sent_bytes(s, d)
    f.run(c, 300 * 4500, lambda t, ch: (0x08, 0xFF))
    assert len(f.sent_pulses(f.uo_changes(c, 6))) >= 9


@pytest.mark.parametrize("k", ["tx", "rx"])
def test_psi5_189k(k):
    import test_f12_psi5 as f
    getattr(f, "test_psi5_" + k)(189000, 10, False, 0, *([1.0] if k == "rx" else []))


def test_i2s_duplex():
    import test_extras_bus as f
    s, adc = [0x1234, 0xA55A, 0x0001, 0xFFFE] * 2, [0x4321, 0x5AA5, 0x8000, 0x7FFF] * 2
    f.i2s_run(s, adc, 0, 16, 71, 1)


def test_irig_rx():
    import test_f12_irig as f
    e = 500000
    c, line = f.rx([0.8 * e, 0.8 * e, 0.2 * e, 0.5 * e, 0.2 * e, 0.5 * e], e, 0, 1.0, 10000)
    assert f.stream(c, 1) is not None


@pytest.mark.parametrize("fps,ntsc", [(24, 0), (25, 0), (30, 0), (30, 1)])
def test_ltc_tx(fps, ntsc):
    import test_f12_ltc as f
    c = boot(img("ltc-tx-%d%s" % (fps, "df" if ntsc else "")), 0, trace=False)
    c.host_in[0] += f.tx_frames(f.times(random.Random(1), 2, fps), fps)
    simulate(c, int(2.02 * HZ / fps * (1.001 if ntsc else 1)) + 3000)
    assert f.stream(c)[-1:] == [("ev", f.fl.LTC_FRAME)]


@pytest.mark.parametrize("fps,ntsc", [(25, 0), (30, 0), (30, 1)])
def test_ltc_rx(fps, ntsc):
    import test_f12_ltc as f
    ts = f.times(random.Random(1), 2, fps)
    c = boot(img("ltc-rx-%d%s" % (fps, "df" if ntsc else "")), 0, trace=False)
    bit = HZ / 80.0 / fps * (1.001 if ntsc else 1)
    line = f.BmcLine([b for t in ts for b in f.bits_of(t, fps)], bit, t0=c.cycle + 1000)
    simulate(c, int(line.end - c.cycle + 2 * bit), line.inputs)
    assert f.frames(c, fps)


def test_lp_rx():
    import test_lp as f
    i = img("eth-lp-rx")
    tp = HZ // 16000
    c = boot(i, 0, trace=False)
    line = f.PulseLine([c.cycle + 200 + p * tp for p in f.flp_positions(0x0061)], 5)
    simulate(c, 34 * tp + 20000, lambda t, ch: (8, line.level(t) << 2))
    assert c.host_out[next(iter(i.engines))]


def test_uart_tx_300():
    c = boot(img("uart-tx-8n1-300"), 0)
    simulate(c, 200)
    c.host_in[0] += [0x55, 0xA3]
    simulate(c, int(HZ / 300 * 20.5))
    assert [x[1] for x in uart_decode(changes(c, lambda uo, a, b: uo & 1, 1), HZ / 300.0)][:2] == [0x55, 0xA3]


def loop(uo, ui):
    return lambda t, ch: (8 | (ch.uo >> uo & 1) << ui, 0xFF)


def family(mp, sid):
    import test_uart_family as f
    mp.setattr(f, "prog", lambda *a, **k: img(sid))
    return f


def test_uart_mon_ts0():
    d = img("uart-mon-ts0")
    c = boot(d, 0, trace=False)
    a = UartSender(HZ / 115200, [0x55, 0xA3], t0=c.cycle + 200)
    b = UartSender(HZ / 115200, [0x3C, 0x0F], t0=c.cycle + 2400)
    simulate(c, int(b.end - c.cycle + 1000), lambda t, ch: (8 | a.level(t) << 7 | b.level(t) << 6, 0xFF))
    assert [sorted(v for _, v in c.host_out[e]) for e in d.engines] == [[0x55, 0xA3], [0x0F, 0x3C]]


def test_rs485(monkeypatch):
    family(monkeypatch, "rs485-tx").frm_run([(0, [0x55, 0xA3, 0x00]), (0, [0xFF])], 0, BAUD=1000000, LEAD=2, TAIL=1)


def test_lin_ctrl(monkeypatch):
    family(monkeypatch, "lin-ctrl").frm_run([(13, [0x55, 0xC1, 0x12, 0x34, 0xF7])], 0, BAUD=19200)


def segs(sid, bit, parity, groups, e=1, brk=None, tail=100000):
    # characters in groups; each group after `gap` bits of idle
    import test_uart_family as f
    c = boot(img(sid), 0, trace=False)
    s = f.Seg(bit, c.cycle + 200, parity)
    for gap, vals in groups:
        for k, v in enumerate(vals):
            s.char(v, gap=gap if not k else 0)
    if brk:
        s.ed += [(s.t + 2 * bit, 0), (s.t + (2 + brk) * bit, 1)]
        s.t += (4 + brk) * bit
        s.char(0x5A)
    return f.rx_feed(c, s, tail, e)


def test_uart_gap_modbus():
    # what a listener on the bus sees: the request for 2 registers and the answer, each with its CRC
    import test_uart_family as f
    import uart_layers as ul
    q, a = [1, 3, 0, 0, 0, 2], [1, 3, 4, 0x12, 0x34, 0xAB, 0xCD]
    q, a = (x + [f.ref_crc16(x) & 255, f.ref_crc16(x) >> 8] for x in (q, a))
    got = segs("uart-gap-modbus", 50, 0, [(0, q), (2000, a)])
    assert ul.modbus_parse(got) == [(True, q[:-2]), (True, a[:-2])], got


@pytest.mark.parametrize("sid,par", [("uart-brk", 0), ("uart-brk-even", 1)])
def test_uart_brk(sid, par):
    got = segs(sid, 200, par, [(0, [0x55, 0xA3])], brk=22, tail=3000)
    assert got[:2] == [0x55, 0xA3] and got[-1] == 0x5A and len(got) >= 4, got


@pytest.mark.parametrize("sid,par", [("uart-maj-500k", 0), ("uart-maj-even", 1)])
def test_uart_maj(sid, par):
    assert segs(sid, 100, par, [(0, [0x55, 0xA3, 0x00, 0xFF])], tail=600) == [0x55, 0xA3, 0x00, 0xFF]


def test_iso_inverse(monkeypatch):
    f = family(monkeypatch, "iso7816-inverse")
    c = boot(img("iso7816-inverse"), 0)
    simulate(c, 30, lambda t, ch: (8, 0xFF))
    card = f.Card(100.0, 1, [(0x3F, 0), (0xA5, 1), (0x13, 0)], t0=c.cycle + 300)
    f.card_run(c, card, 100 * 14 * 6)
    assert f.bytes_of(c, 0) == [0x3F, 0xA5, 0x13]


def test_iso_direct(monkeypatch):
    f = family(monkeypatch, "iso7816-direct")
    c = boot(img("iso7816-direct"), 0)
    simulate(c, 30, lambda t, ch: (8, 0xFF))
    card = f.Card(100.0, 0, [(0x3B, 0), (0xA5, 1), (0x13, 0)], t0=c.cycle + 300)
    f.card_run(c, card, 100 * 14 * 6)
    assert f.bytes_of(c, 0) == [0x3B, 0xA5, 0x13]


def test_modbus_rtu(monkeypatch):
    # two polls; the CRC the chip appends is compared with ref_crc16
    f = family(monkeypatch, "modbus-rtu")
    fr = [(0, [1, 3, 0, 0, 0, 10])] * 2
    c, tx, de = f.frm_run(fr, 0, BAUD=1000000, CRC=1, PARITY=1, GAP=1751)
    f.frm_check(fr, tx, de, 50, 8, 1, crc=True)


def test_profibus():
    # master: SD2 request; the slave station answers 11 bit times after the request (transceiver: RXD idle while DE is on)
    import f11_layers as fl
    import f11_models as fm
    import test_uart_family as f
    bit = HZ / 1500000.0
    c, st = boot(img("profibus"), 0, trace=False), {"on": 0, "s": None, "n": 0}
    simulate(c, 200, lambda t, ch: (0x88, 0xFF))
    req, rsp = fl.pb_sd2(8, 2, 0x7D, [1, 2, 3, 4]), fl.pb_sd2(2, 8, 0x08, [9, 8, 7])

    def line(t, ch):
        de = ch.uo >> 1 & 1
        if st["on"] and not de:
            st["s"] = f.Seg(bit, ch.cycle + 11 * bit, parity=1)
            for v in rsp:
                st["s"].char(v)
            st["n"] += 1
        st["on"] = de
        return 8 | (st["s"].level(t) if st["s"] else 1) << 7, 0xFF
    for _ in range(2):
        c.host_in[0] += fl.pb_send(req)
        simulate(c, 16000, line)
    rx, got = fl.PbRx(), []
    for x in f.bytes_of(c, 1):
        got += rx.feed([x])
    want = ("SD2", 2, 8, 0x08, [9, 8, 7])
    assert st["n"] == 2 and [g[1] for g in got] == [want] * 2, got
    tx = f.line_of(c, 0, 0, 10)
    assert [o[2] for o in fm.pb_line(f.line_items(tx, bit, 8, 1), bit)] == [req] * 2


def test_dmx512():
    c = boot(img("dmx512"), 0, trace=False)
    simulate(c, 200, loop(0, 7))
    data = [0] + list(range(1, 25))
    for _ in range(2):
        c.host_in[0] += [25, len(data), 0] + data
    simulate(c, 160000, loop(0, 7))
    got = [v for _, v in c.host_out[1] if v < 256]
    assert bytes(data) in bytes(got) and any(v & 256 for _, v in c.host_out[1]), got


def test_sdi12():
    c = boot(img("sdi12-1200"), 0, trace=False)
    f = lambda t, ch: (8, 0xFF & ~(16 if not (ch.uio_oe >> 4 & 1 and ch.uio_out >> 4 & 1) else 0))
    simulate(c, 200, f)
    import uart_layers as sl
    c.host_in[0] += list(sl.sdi_command("0I!"))
    simulate(c, int(HZ / 1200 * 60), f)


def test_fault_uart_tx():
    import test_faults as f
    c = boot(img("fault-uart-tx"), 0, trace=False)
    simulate(c, 200)
    for w, v in ((None, 0x41), (f.fword(2), 0x42), (None, 0x43), (f.fword(3, arg=20), 0x44), (None, 0x45)):
        if w:
            c.mem[f.MAP["FAULT_W"]] = w
        c.host_in[0].append(v)
        simulate(c, 1500)
    assert c.mem[f.MAP["FAULT_W"]] == 0


def test_i2c_tgt_ten(monkeypatch):
    import test_i2c as f, i2c_layers as il
    i = img("i2c-tgt-ten")
    monkeypatch.setattr(f, "prog", lambda *a, **k: i)
    a = 0x42
    t = il.ten_first(a)
    sc = [("S",), ("W", t), ("W", a), ("W", 0x11), ("S",), ("W", t | 1), ("R", 0), ("R", 1), ("P",)]
    c, m, mon, hist, drv = f.tgt_session(sc, [0xC3, 0x3C], 0, 60, 65, ncyc=60000)
    assert m.read == [0xC3, 0x3C] and not any(m.acks), m.acks


def test_swd_dp_mdrop():
    import test_swd as f
    f.dp_scenario(img("swd-dp-mdrop"), 0)


def test_swo_man_pol(monkeypatch):
    import test_swo as f
    monkeypatch.setattr(f, "prog", lambda *a, **k: img("swo-man-pol"))
    c, got = f.man_run(50, [(2.0, [0x55, 0xA3, 0x0F], {}), (6.0, [0x01], {})], 1)
    assert got == [0x55, 0xA3, 0x0F, 0x01]


@pytest.mark.parametrize("inv", [0, 1])
def test_em4100(inv):
    import trial_layers as tl
    i = img("em4100-inv" if inv else "em4100")
    c = boot(i, 0, trace=False)
    c.host_in[0] += tl.em_frame(0x0102030405)
    simulate(c, 64 * i.symbol("BIT") * 2 + 40000, loop(6, 5))
    assert tl.em_ids([("ev", v & 63) if v & 256 else v for _, v in c.host_out[1]])[0]


# ---- several engines
def test_multi_uart_echo():
    c = boot(img("multi-uart-echo"), 0, trace=False)
    s = UartSender(50.0, [0x55, 0xA3, 0x00], t0=c.cycle + 300)
    n = [0]

    def f(t, ch):
        while n[0] < len(ch.host_out[1]):
            ch.host_in[0].append(ch.host_out[1][n[0]][1])
            n[0] += 1
        return 8 | s.level(t) << 1, 0xFF
    simulate(c, 3000, f)
    assert n[0] == 3


def test_multi_uart_spi():
    c = boot(img("multi-uart-spi"), 0, trace=False)
    f = lambda t, ch: (8 | (ch.uo & 1) << 7, (ch.uio_out >> 1 & 1) << 2 | 0xFB)
    simulate(c, 200, f)
    d = [0x55, 0xA3, 0x00, 0xFF]
    c.host_in[0] += d
    c.host_in[2] += [4] + d + [2, 0x12, 0x34]
    simulate(c, 2500, f)
    assert [v for _, v in c.host_out[1]] == d and [v for _, v in c.host_out[2]] == d + [0x12, 0x34]


def test_multi_uart_mon():
    i = img("multi-uart-mon")
    c = boot(i, 0, trace=False)
    f = lambda t, ch: (8 | (ch.uo & 1) * 0xC1, 0xFF)
    simulate(c, 200, f)
    d = [0x55, 0xA3, 0x00, 0xFF]
    c.host_in[0] += d
    simulate(c, 3000, f)
    assert [v for _, v in c.host_out[1]] == d


def square(bits, t0, bit, idle=1):
    return lambda t: idle if t < t0 or t >= t0 + bit * len(bits) else bits[int((t - t0) / bit)]


def test_multi_c2_full():
    # I2C write to the target, UART loop and an SPI transfer at the same time
    c = boot(img("multi-c2-full"), 0, trace=False)
    t0 = c.cycle + 300
    scl, sda = [], []                                   # quarter bits of 31 clk
    for v in (0x84, 0x11):
        for k in range(9):
            scl += [0, 0, 1, 1]
            sda += [1 if k == 8 else v >> (7 - k) & 1] * 4
    i2c = (square([1] + scl + [0, 0, 1, 1], t0, 31), square([0] + sda + [0, 0, 0, 1], t0, 31))
    out = [0xA5, 0x3C]
    sck = square(([0, 1] * 16) + [0], t0 + 150, 25, 0)
    mosi = square([v >> (7 - k) & 1 for v in out for k in range(8)], t0 + 150, 50, 0)
    cs = square([0], t0, 1200, 1)

    def f(t, ch):
        low = lambda b: ch.uio_oe >> b & 1 and not ch.uio_out >> b & 1
        w = cs(t) | mosi(t) << 1 | sck(t) << 3 | 0x90
        w |= (0 if low(6) else i2c[0](t)) << 6 | (0 if low(5) else i2c[1](t)) << 5 | (ch.uio_out & 4)
        return 8 | (ch.uo & 1) << 7, w
    c.host_in[1] += [0x55, 0xA3, 0x00, 0xFF, 0x0F]
    simulate(c, 4000, f)
    assert [v for _, v in c.host_out[2]] == [0x55, 0xA3, 0x00, 0xFF, 0x0F] and c.host_out[0], c.host_out


def test_multi_i2c_pair():
    import i2c_layers as il
    c = boot(img("multi-i2c-pair"), 0, trace=False)

    def f(t, ch):
        lo = ch.uio_oe & ~ch.uio_out
        a, b = not (lo >> 6 | lo >> 2) & 1, not (lo >> 5 | lo >> 1) & 1
        return 8, 0x99 | a << 6 | a << 2 | b << 5 | b << 1
    simulate(c, 200, f)
    c.host_in[1] += [0xC3, 0x3C]
    c.host_in[0] += [x for st in il.write(0x42, [0x11, 0x22]) + il.read(0x42, 2) for x in st]
    simulate(c, 14000, f)
    v = [x for _, x in c.host_out[0]]                   # per step: 9 bits (data, ACK), low byte first
    assert [(a | b << 8) >> 1 for a, b in zip(v[::2], v[1::2])][-2:] == [0xC3, 0x3C], c.host_out


def test_multi_meter_freq():
    c = boot(img("multi-meter-freq"), 0, trace=False)
    simulate(c, 160000, lambda t, ch: (8 | (int(t) // 250 & 1), 0xFF))
    assert len(c.host_out[1]) >= 8 and c.host_out[0]


def drive(ch):
    return (ch.uio_out & ch.uio_oe | ~ch.uio_oe) & 0xFF


def test_multi_jtag_pair():
    import debug
    c = boot(img("multi-jtag-pair"), 0, trace=False)
    j = debug.Jtag().reset()
    j.scan(False, 0, 32)
    c.host_in[0] += list(j.data())
    simulate(c, 1000 + len(j.cmds) * 500, lambda t, ch: (8, drive(ch)))
    assert j.result(bytes(v for _, v in c.host_out[0]))[0] not in (0, 0xFFFFFFFF)


def test_multi_swd_pair(monkeypatch):
    import test_swd as f, debug

    def pair(t, ch):
        a, b = ch.uio_oe >> 1 & 1, ch.uio_oe >> 4 & 1
        v = ch.uio_out >> 1 & 1 if a else ch.uio_out >> 4 & 1 if b else 1
        return 8, 0xE5 | (ch.uio_out & 8) | v << 1 | v << 4
    p = f.Port(None, img=img("multi-swd-pair"))
    p.inputs = pair
    p.raw(debug.swd_line_reset())
    assert debug.swd_xfer(p, "r", 0, 0)


def test_multi_ps2_pair():
    import test_ps2 as f
    c = boot(img("multi-ps2-pair"), 0, trace=False)
    b = f.Bus([], (f.PADS, f.PADS2))
    simulate(c, 3000, b.inputs)
    c.host_in[1] += [0x1C]
    simulate(c, 120000, b.inputs)
    assert (0x1C in [v for _, v in c.host_out[0]]), c.host_out


def test_multi_lp_crc():
    import eth
    c = boot(img("multi-lp-crc"), 0, trace=False)
    c.host_in[0] += eth.Autoneg().start()
    c.host_in[2] += [64, 0] + list(range(64))
    simulate(c, 1000000, lambda t, ch: (8, 0xFB | (ch.uio_out & ch.uio_oe & 1) << 2))
    assert c.host_out[1] and len(c.host_out[2]) == 4


# ---- scenarios that share one image: one run each, with the scenario's own traffic
def _tgt(mode):
    import test_spi as f
    f.tgt_run(50, mode, [0, 1, 6], 2, 0, **({"MODE12": 1} if mode in (1, 2) else {}))


def _i2c_tgt(hi, lo):
    import test_i2c as f
    sc = [("S",), ("W", 0x84), ("W", 0x11), ("S",), ("W", 0x85), ("R", 0), ("R", 1), ("P",)]
    c, m, *_ = f.tgt_session(sc, [0xA5, 0x3C], 0, hi, lo, ncyc=60000)
    assert m.read == [0xA5, 0x3C]


def _mdio(c45):
    import test_mdio as f
    p = f.Port([f.MdioPhy(addr=5)], 0)
    if c45:
        p.xfer(f.eth.c45_addr(5, 1, 7))
        p.xfer(f.eth.c45_write(5, 1, 0xA55A))
        assert p.xfer(f.eth.c45_read(5, 1)) == (0xA55A, True)
    else:
        p.xfer(f.eth.c22_write(5, 4, 0x01E1))
        assert p.xfer(f.eth.c22_read(5, 4)) == (0x01E1, True)


def _ir(name, *a):
    import test_extras_pulse as f
    edges, end = f.ir_receiver_edges([f.ir_ref(name, *a)], 100, gap=16000.0)
    c = f.rx_run(edges, end, 1, hz=xl.HZ, pre=2)
    assert len(xl.ir_frames(f.entries(c, 0))) == 1


def _arp():
    import test_eth_arp as f
    f.test_arp_roundtrip_iss()


def _manch(i, inv):
    c = boot(i, 0, trace=False)
    f = lambda t, ch: (((ch.uo >> 3 & 1) << 4) | 8, 0)
    simulate(c, 125, f)
    c.host_in[0] += [0x55, 0x55, 0xD5, 0xC3, 0x3C]
    simulate(c, 3600, f)
    assert [v for _, v in c.host_out[1]] == [0xC3, 0x3C, 0x104]


def _t(mod, fn, *a):
    getattr(__import__(mod), "test_" + fn)(*a)


SHARED = dict(
    [("spi-tgt-mode%d" % k, lambda k=k: _tgt(k)) for k in range(4)]
    + [("spi-mon-mode%d" % k, lambda k=k: _t("test_spi_mon", "modes_both_lines", k, 0)) for k in range(4)]
    + [("i2c-tgt-400k", lambda: _i2c_tgt(60, 65)), ("i2c-tgt-100k", lambda: _i2c_tgt(240, 260)),
       ("i2c-ctrl-400k", lambda: _t("test_i2c", "ctrl_write_read", 0, {})),
       ("i2c-ctrl-10bit", lambda: _t("test_i2c_family", "ten_controller", 0, "Fm")),
       ("i2c-ctrl-stretch", lambda: _t("test_i2c", "ctrl_stretch")),
       ("mdio-ctrl-c22", lambda: _mdio(0)), ("mdio-ctrl-c45", lambda: _mdio(1)),
       ("usb-dev-in", lambda: _t("test_usb_tx", "usb_tx_in_data_then_ack", 2, 0, "DATA0", [0x12, 1, 0x10, 1, 0, 0, 0, 8])),
       ("usb-dev-out", lambda: _t("test_usb", "usb_rx_setup_out", 2, "OUT", "DATA1", 0)),
       ("usb-dev-setup", lambda: _t("test_usb", "usb_rx_setup_out", 2, "SETUP", "DATA0", 0)),
       ("usb-host-in", lambda: _t("test_usb_hc", "hc_in_data_acked", [0x12, 1, 0x10, 1, 0, 0, 0, 8], 0.0)),
       ("usb-host-out", lambda: _t("test_usb_hc", "hc_setup_out_handshakes", __import__("test_usb_hc").CFG[0], 0)),
       ("usb-host-setup", lambda: _t("test_usb_hc", "hc_setup_out_handshakes", __import__("test_usb_hc").CFG[0], 1)),
       ("can-2a-500k", lambda: _t("test_can2b", "chip_tx", "base", 0)),
       ("can-2b-500k", lambda: _t("test_can2b", "chip_tx", "base", 1)),
       ("arp-udp-tx", _arp), ("manch-802.3", lambda: _manch(img("manch-802.3"), 0)),
       ("manch-inv", lambda: _manch(img("manch-inv"), 1)), ("manch-cvchk", lambda: _t("test_notdesigned", "manchester_rx_errors", 1)),
       ("ir-rx-nec", lambda: _ir("nec", 0x59, 0x16)), ("ir-rx-rc5", lambda: _ir("rc5", 17, 0x0C)),
       ("ir-rx-rc6", lambda: _ir("rc6", 9, 0x42)), ("ir-rx-sony", lambda: _ir("sony", 1, 0x15)),
       ("onewire-std", lambda: _t("test_extras_wire", "onewire_read_rom_at_50mhz", False)),
       ("onewire-od", lambda: _t("test_extras_wire", "onewire_read_rom_at_50mhz", True))])


@pytest.mark.parametrize("sid", list(SHARED))
def test_shared(sid):
    SHARED[sid]()


def test_updi():
    import test_f11_updi as f
    f.test_programmer(225000, 0, 2.0, 1.0)


def test_microwire_nsm():
    import test_spi_family as f
    f.test_mw_controller_national(16, 0, 50, 25)


def test_ssi_enc():
    import test_f11_encoder as f
    f.test_ssi_read(13, 25, 1, False)


def test_eth_nlp():
    c = boot(img("eth-nlp"), 0, trace=False)          # no host command: normal link pulses, 16 ms apart
    up, v = [], 0
    for _ in range(2500000):
        c.step(0x08, 0)
        w = c.uio_out & c.uio_oe & 1
        if w and not v:
            up.append(c.cycle)
        v = w
    assert len(up) >= 3 and {b - a for a, b in zip(up, up[1:])} == {800000}, up
