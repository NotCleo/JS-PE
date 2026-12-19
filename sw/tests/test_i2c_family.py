# I2C options (PROTOCOL_MATRIX 10, items 7.1-7.9; docs/spec/programs/i2c_options_design.md) against reference models.
import os
import random
import re
import sys

import pytest

from harness import PROG, ROOT, prog, boot, record, simulate
from jspe_asm import Assembler
from jspe_iss import Chip
from models import (I2cLine, I2cMonitor, I2cControllerModel, I2cTargetModel, I2cTarget10Model, I2cMultiController,
                    SmbusTargetModel, Eeprom24Ref, RegMapRef, smbus_crc8, i2c_timing, i2c_violations, i2c_transfers)
from test_i2c import i2c_run, tgt_session, ctrl_session, low

sys.path.insert(0, os.path.join(ROOT, "host"))
import i2c_layers as il                                                       # noqa: E402

SCL, SDA = 6, 5
R_FM, R_SM = 15, 50                      # pull-up rise, clk (300 ns, 1 us)
FM = dict(thigh=45, tlow=65, rise=R_FM)  # controller model, 400 kHz
SM = dict(thigh=230, tlow=240, rise=R_SM)


def W(*bytes_):
    return [("W", b) for b in bytes_]


def released(c, pads=(SCL, SDA)):
    return not any(c.uio_oe >> p & 1 for p in pads)


def um(xfers, bus, **kw):
    # the UM10204-compliant controller model at the timing of FM / SM
    d = dict(thigh=bus["thigh"], tlow=bus["tlow"])
    d.update(kw)
    return I2cMultiController(xfers, **d)


def um_session(img, xfers, bus, host_tx=(), slot=0, ncyc=300000, **kw):
    c = boot(img, slot)
    c.host_in[0] += list(host_tx)
    m = um(xfers, bus, **kw)
    mon, hist, drv = i2c_run(c, m, ncyc, bus["rise"], done=m.done)
    assert m.done(), "controller model did not finish"
    return c, m, mon, hist, drv


def low_max(mode, rise):
    # tVD;DAT applies to unstretched low phases only (as test/test_i2c.py: TLOW + THD + 12 + rise)
    return (242 if mode == "Sm" else 72) + 12 + 12 + rise


def timing_ok(hist, mode, rise, stretched=False, low=None):
    lm = (low or low_max(mode, rise)) if stretched else None
    bad = i2c_violations(i2c_timing(hist, rise=rise, low_max=lm), mode)
    assert not bad, bad


def clean(c, e=0):
    assert c.eng[e].ovr == 0 and not c.eng[e].trap


# ---------------------------------------------------------------- 7.1 10-bit addressing
TEN_CASES = [(0x2A5, 0, FM), (0x0FF, 1, SM), (0x300, 2, FM), (0x142, 3, dict(thigh=60, tlow=65, rise=0))]


@pytest.mark.parametrize("addr,slot,bus", TEN_CASES)
def test_ten_target_write_then_read(addr, slot, bus):
    first = il.ten_first(addr)
    script = [("S",)] + W(first, addr & 255, 0x11, 0xFE) + [("S",)] + W(first | 1) + [("R", 0), ("R", 1)] + \
             [("S",)] + W(first | 1) + [("R", 1), ("P",)]      # still selected after a second repeated START
    c, m, mon, hist, drv = tgt_session(script, [0xC3, 0x3C, 0x81], slot, ncyc=200000, TEN=1, ADDR=addr, **bus)
    assert m.done() and m.acks == [0, 0, 0, 0, 0, 0] and m.read == [0xC3, 0x3C, 0x81], (m.acks, m.read)
    assert c.host_bytes(0) == [first, addr & 255, 0x11, 0xFE, first | 1, first | 1]
    assert released(c)
    clean(c)


@pytest.mark.parametrize("slot", [0, 2])
def test_ten_target_not_selected(slot):
    # read without selection; other A7..A0 (first byte acknowledged, nothing to the host); selection ends at STOP and
    # at any other first byte; other A9 A8; the 7-bit address 0x42 is not ours
    a, f = 0x2A5, il.ten_first(0x2A5)
    script = [("S",)] + W(f | 1) + [("P",),
              ("S",)] + W(f, 0xA4) + [("S",)] + W(f | 1) + [("P",),
              ("S",)] + W(f, 0xA5) + [("P",),
              ("S",)] + W(f | 1) + [("P",),
              ("S",)] + W(f, 0xA5) + [("S",)] + W(0x84) + [("S",)] + W(f | 1) + [("P",),
              ("S",)] + W(il.ten_first(0x1A5), 0xA5) + [("P",),
              ("S",)] + W(f, 0xA5, 0x77) + [("P",)]
    c, m, mon, hist, drv = tgt_session(script, [0x99], slot, ncyc=200000, TEN=1, ADDR=a, **FM)
    assert m.done() and m.acks == [1,  0, 1, 1,  0, 0,  1,  0, 0, 1, 1,  1, 1,  0, 0, 0], m.acks
    assert c.host_bytes(0) == [f, 0xA5, f, 0xA5, f, 0xA5, 0x77]
    assert released(c)
    clean(c)


@pytest.mark.parametrize("slot,bus", [(0, FM), (1, SM), (2, FM), (3, SM)])
def test_ten_target_timing(slot, bus):
    # UM10204 table 10 on the wired bus (compliant controller model)
    f = il.ten_first(0x2A5)
    xfers = [W(f, 0xA5, 0x5A) + [("S",)] + W(f | 1) + [("R", 0), ("R", 1)]]
    img = prog("i2c_tgt", TEN=1, ADDR=0x2A5, **({"TSU": 60} if bus is SM else {}))
    c, m, mon, hist, drv = um_session(img, xfers, bus, [0xA5, 0x5A], slot)
    assert m.results == [[(f, 0), (0xA5, 0), (0x5A, 0), (f | 1, 0), (0xA5, 0), (0x5A, 1)]], m.results
    timing_ok(hist, "Sm" if bus is SM else "Fm", bus["rise"])


def ctrl_check(steps, tgt, want, slot=0, rise=R_FM, ncyc=300000, **defs):
    c, img, mon, hist, words = ctrl_session(steps, tgt, slot, rise=rise, ncyc=ncyc, **defs)
    assert words == want, (words, want)
    assert il.parse([v for _, v in c.host_out[0]]) == (want, [])
    assert released(c)
    clean(c)
    return c, mon, hist


@pytest.mark.parametrize("slot,mode", [(0, "Fm"), (1, "Sm"), (2, "Fm"), (3, "Sm")])
def test_ten_controller(slot, mode):
    # i2c_ctrl.s unchanged, steps from host/i2c_layers.py, against the 10-bit target model
    a, f = 0x2A5, il.ten_first(0x2A5)
    t = I2cTarget10Model(a, tx=[0x9C, 0x42])
    steps = il.write(a, [0x11, 0x22], ten=True) + il.read(a, 2, ten=True)
    want = [(f, 0), (0xA5, 0), (0x11, 0), (0x22, 0), (f, 0), (0xA5, 0), (f | 1, 0), (0x9C, 0), (0x42, 1)]
    defs, rise = ({"TLOW": 242, "THIGH": 240}, R_SM) if mode == "Sm" else ({}, R_FM)
    c, mon, hist = ctrl_check(steps, t, want, slot, rise, **defs)
    assert t.rx == [0x11, 0x22]
    assert not i2c_violations(i2c_timing(hist, rise=rise, low_max=low_max(mode, rise)), mode)


def test_ten_controller_absent():
    # another A7..A0: the second byte is not acknowledged
    t = I2cTarget10Model(0x2A5)
    ctrl_check(il.write(0x2A6, [], ten=True), t, [(il.ten_first(0x2A5), 0), (0xA6, 1)])


# ---------------------------------------------------------------- 7.2 general call, 7.3 START byte
@pytest.mark.parametrize("slot,defs", [(0, {"GC": 1}), (2, {"GC": 1, "ADDR": 0x11}),
                                       (1, {"GC": 1, "TEN": 1, "ADDR": 0x2A5})])
def test_general_call_accept(slot, defs):
    own = defs.get("ADDR", 0x42)
    ten = bool(defs.get("TEN"))
    head = [il.ten_first(own), own & 255] if ten else [own << 1]
    script = [("S",)] + W(0x00, il.GC_RESET) + [("P",), ("S",)] + W(0x00, il.GC_PROGRAM) + [("S",)] + \
             W(*head + [0x5A]) + [("P",), ("S",)] + W(0x02, 0x33) + [("P",)]    # 0x02 = another address
    c, m, mon, hist, drv = tgt_session(script, (), slot, ncyc=200000, **dict(FM, **defs))
    assert m.done() and m.acks == [0] * (4 + len(head) + 1) + [1, 1], m.acks
    assert c.host_bytes(0) == [0, il.GC_RESET, 0, il.GC_PROGRAM] + head + [0x5A]
    clean(c)


@pytest.mark.parametrize("defs", [{}, {"TEN": 1, "ADDR": 0x2A5}, {"PEC": 1}])
def test_general_call_ignored(defs):
    script = [("S",)] + W(0x00, il.GC_RESET) + [("P",)]
    c, m, mon, hist, drv = tgt_session(script, (), 0, ncyc=100000, **dict(FM, **defs))
    assert m.done() and m.acks == [1, 1] and c.host_bytes(0) == []


@pytest.mark.parametrize("slot,defs,bus", [(0, {}, FM), (1, {"GC": 1}, SM), (2, {"TEN": 1, "ADDR": 0x2A5}, FM),
                                           (3, {"GC": 1}, FM), (3, {"TEN": 1, "GC": 1, "ADDR": 0x001}, SM),
                                           (1, {"FAULTS": 1}, FM)])
def test_start_byte_target(slot, defs, bus):
    # START byte not acknowledged, the dummy clock, repeated START, then the target answers
    ten = bool(defs.get("TEN"))
    own = defs.get("ADDR", 0x42)
    head = [il.ten_first(own), own & 255] if ten else [own << 1]
    script = [("S",)] + W(il.START_BYTE) + [("S",)] + W(*head + [0x5A]) + [("P",)]
    c, m, mon, hist, drv = tgt_session(script, (), slot, ncyc=200000, **dict(bus, **defs))
    assert m.done() and m.acks == [1] + [0] * (len(head) + 1), m.acks
    assert c.host_bytes(0) == head + [0x5A]
    clean(c)


@pytest.mark.parametrize("slot,mode", [(0, "Fm"), (2, "Sm")])
def test_general_call_and_start_byte_controller(slot, mode):
    t = I2cTarget10Model(0x2A5, gc=True)
    steps = il.general_call([il.GC_RESET]) + il.start_byte() + il.write(0x2A5, [0x42], ten=True)
    want = [(0, 0), (il.GC_RESET, 0), (1, 1), (il.ten_first(0x2A5), 0), (0xA5, 0), (0x42, 0)]
    defs, rise = ({"TLOW": 242, "THIGH": 240}, R_SM) if mode == "Sm" else ({}, R_FM)
    c, mon, hist = ctrl_check(steps, t, want, slot, rise, **defs)
    assert t.gcalls == 1 and t.rx == [il.GC_RESET, 0x42]
    assert mon.summary() == ["S", (0, 0), (6, 0), "P", "S", (1, 1), "S", (want[3][0], 0), (0xA5, 0), (0x42, 0), "P"]
    assert not i2c_violations(i2c_timing(hist, rise=rise, low_max=low_max(mode, rise)), mode)


def test_host_step_ranges():
    for bad in (lambda: il.write(128, []), lambda: il.write(1024, [], ten=True), lambda: il.read(1, 0)):
        with pytest.raises(ValueError):
            bad()


@pytest.mark.parametrize("slot,defs", [(0, {"PEC": 1}), (2, {"PEC": 1, "GC": 1})])
def test_start_byte_pec_target(slot, defs):
    # the START byte is not acknowledged and not part of the PEC: write, then a read right after another START byte
    w = [0x84, 0x5A]
    r = [0x85, 0xC7]
    script = [("S",)] + W(il.START_BYTE) + [("S",)] + W(*w + [smbus_crc8(w)]) + [("P",), ("S",)] + \
             W(il.START_BYTE) + [("S",)] + W(0x85) + [("R", 0), ("R", 1), ("P",)]
    c, m, mon, hist, drv = tgt_session(script, il.target_read([0xC7]), slot, ncyc=200000, **dict(FM, **defs))
    assert m.done() and m.acks == [1, 0, 0, 0, 1, 0] and m.read == [0xC7, smbus_crc8(r)], (m.acks, m.read)
    assert c.host_bytes(0) == w + [smbus_crc8(w), 0x85] and events(c) == [il.EV_TGT_GOOD]
    clean(c)


@pytest.mark.parametrize("name,addr", [("i2c_eeprom", 0x50), ("i2c_regs", 0x48)])
def test_start_byte_personalities(name, addr):
    script = [("S",)] + W(il.START_BYTE) + [("S",)] + W(addr << 1, 0) + [("P",)]
    c = boot(prog(name), 1)
    m = I2cControllerModel(script, 45, 65)
    i2c_run(c, m, 100000, 0, done=m.done)
    assert m.done() and m.acks == [1, 0, 0], m.acks
    clean(c)


# ---------------------------------------------------------------- 7.5 bus recovery (i2c_ctrl.s RECOV = 1)
class Stuck:
    # a device holding SDA low until it has seen n SCL falls (changes SDA after a fall, as a target does)
    def __init__(self, n, hold=17):
        self.n, self.hold = n, hold
        self.scl_rel, self.sda_rel = 1, 0
        self.falls, self.prev, self.due = 0, 1, None

    def step(self, t, scl, sda):
        if self.prev and not scl:
            self.falls += 1
            if self.falls == self.n:
                self.due = t + self.hold
        self.prev = scl
        if self.due is not None and t >= self.due:
            self.sda_rel = 1


def events(c, e=0):
    return [v & 63 for _, v in c.host_out[e] if v & 0x100]


def scl_pulses(hist):
    return sum(1 for a, b in zip(hist, hist[1:]) if a[1] and not b[1])


def stops(mon):
    return sum(1 for e in mon.events if e[0] == "P")


@pytest.mark.parametrize("n,slot,mode", [(1, 0, "Fm"), (3, 1, "Fm"), (8, 2, "Sm"), (9, 3, "Fm"), (9, 0, "Sm")])
def test_recover_frees_bus(n, slot, mode):
    defs, rise = ({"TLOW": 242, "THIGH": 240}, R_SM) if mode == "Sm" else ({}, R_FM)
    t = Stuck(n)
    c, img, mon, hist, words = ctrl_session(il.recover(), t, slot, rise=rise, RECOV=1, **defs)
    assert events(c) == [il.EV_RECOVERED] and c.host_bytes(0) == []
    assert scl_pulses(hist) == n + 1 and stops(mon) == 1, (scl_pulses(hist), mon.summary())
    assert released(c) and hist[-1][1:] == (1, 1)
    lim = {"Fm": (65, 30, 30), "Sm": (235, 200, 200)}[mode]                   # tLOW (30 %), tHIGH, tSU;STO
    ch = [h for k, h in enumerate(hist) if k == 0 or h[1] != hist[k - 1][1]]
    lows = [b[0] - a[0] for a, b in zip(ch, ch[1:]) if not a[1]]
    highs = [b[0] - a[0] for a, b in zip(ch[1:], ch[2:]) if a[1]]
    stop_t = [e[1] for e in mon.events if e[0] == "P"][0]
    susto = stop_t - max(b[0] for a, b in zip(ch, ch[1:]) if b[1] and b[0] < stop_t)
    assert min(lows) + rise * 0.3 >= lim[0] and min(highs) >= lim[1] and susto >= lim[2], (lows, highs, susto)
    clean(c)


@pytest.mark.parametrize("n,slot", [(10, 0), (11, 1), (1000, 2)])
def test_recover_reports_stuck(n, slot):
    # at most 9 pulses, then event 5 with both lines released
    t = Stuck(n)
    c, img, mon, hist, words = ctrl_session(il.recover(), t, slot, rise=R_FM, RECOV=1)
    assert events(c) == [il.EV_STUCK] and scl_pulses(hist) == 9 and stops(mon) == 0
    assert released(c)
    clean(c)


def abandoned_read(value, k):
    # a target left in a read after the controller vanished: k bits of `value` clocked out, the next one on SDA
    t = I2cTargetModel(0x50)
    t.state, t.phase, t.cur, t.n = "rd", "data", value, k + 1
    t.sda_rel = value >> (7 - k) & 1
    return t


@pytest.mark.parametrize("value,k,slot", [(0x00, 0, 0), (0x00, 5, 1), (0x2A, 0, 2), (0x55, 0, 3), (0x55, 2, 0),
                                          (0x0F, 0, 1), (0x80, 1, 2), (0x01, 3, 3), (0x7E, 0, 0), (0x24, 1, 1)])
def test_recover_abandoned_read_then_transfer(value, k, slot):
    # every starting point with SDA low is freed, and the next transfer works
    assert not value >> (7 - k) & 1
    t = abandoned_read(value, k)
    steps = il.recover() + il.write(0x50, [0x3C])
    c, img, mon, hist, words = ctrl_session(steps, t, slot, rise=R_FM, RECOV=1)
    assert events(c) == [il.EV_RECOVERED], (events(c), mon.summary())
    assert t.rx == [0x3C] and words == [(0xA0, 0), (0x3C, 0)]
    assert released(c)
    clean(c)


@pytest.mark.slow
def test_recover_every_abandoned_read():
    for value in range(256):
        for k in range(8):
            if value >> (7 - k) & 1:
                continue
            t = abandoned_read(value, k)
            c, img, mon, hist, words = ctrl_session(il.recover() + il.write(0x50, [0x3C]), t, (value + k) % 4,
                                                    rise=R_FM, RECOV=1)
            assert events(c) == [il.EV_RECOVERED] and t.rx == [0x3C], (value, k, events(c))


def test_recover_free_bus_and_scl_stuck():
    t = I2cTargetModel(0x50)                                  # nothing stuck: a STOP only
    c, img, mon, hist, words = ctrl_session(il.recover() + il.write(0x50, [1]), t, 0, rise=R_FM, RECOV=1)
    assert events(c) == [il.EV_RECOVERED] and t.rx == [1]

    class HoldScl:
        scl_rel, sda_rel = 0, 0

        def step(self, t, scl, sda):
            pass
    c, img, mon, hist, words = ctrl_session(il.recover(), HoldScl(), 1, ncyc=20000, RECOV=1, DEADLINE=2000)
    assert events(c) == [il.EV_TIMEOUT] and released(c)


# ---------------------------------------------------------------- 7.4 multi-controller, 7.6 bus busy / stuck
PADS2 = (2, 1)                                  # second controller engine: SCL uio[2], SDA uio[1] on the same bus


def move_pads(txt, scl, sda):
    for a, b in (("uio6, p0", "uio%d, p0" % scl), ("uio5, p1", "uio%d, p1" % sda),
                 ("#14 | (13 << 8)", "#%d | (%d << 8)" % (8 + scl, 8 + sda))):
        assert txt.count(a) == 1, a
        txt = txt.replace(a, b)
    return txt


def mc_img(mc=None, mc1=None, busw=None):
    # one chip: i2c_mc.s on E0 (and E1 on other pads) with i2c_busw.s on E3
    srcs, defs = [], {}
    for name, prog_, d, pads in (("i2c_mc.s", "i2c_mc", mc or {}, None),
                                 ("i2c_mc1.s", "i2c_mc", None if mc1 is None else dict(dict(ENG=1, ORG=224), **mc1),
                                  PADS2),
                                 ("i2c_busw.s", "i2c_busw", busw or {}, None)):
        if d is None:
            continue
        txt = open(os.path.join(PROG, prog_ + ".s")).read()
        srcs.append((name, move_pads(txt, *pads) if pads else txt))
        defs.update({"%s:%s" % (name, k): str(v) for k, v in d.items()})
    return Assembler(srcs, defs).run()


class Bus:
    # several chips and models on one SCL / SDA pair: wired-AND with a pull-up rise time
    def __init__(self, chips, models=(), rise=0):
        self.chips, self.models = chips, list(models)       # chips: [(chip, [(scl pad, sda pad), ...])]
        self.ls, self.ld = I2cLine(rise), I2cLine(rise)
        self.mon, self.hist, self.hosts = I2cMonitor(), [], []

    def add_host(self, chip, e, host, start=0):
        self.hosts.append([chip, e, host, start, 0])

    def step(self):
        t = self.chips[0][0].cycle
        for h in self.hosts:
            c, e, host, start, pos = h
            if t >= start:
                new = [v for _, v in c.host_out[e][pos:]]
                h[4] = pos + len(new)
                c.host_in[e] += list(host.feed(new))
        pulls = [False, False]
        for c, pairs in self.chips:
            for pair in pairs:
                for k, pad in enumerate(pair):
                    assert not (c.uio_oe & c.uio_out) >> pad & 1, "open-drain pad driven high"
                    pulls[k] |= bool(low(c, pad))
        scl = self.ls.update(t, pulls[0] or any(not m.scl_rel for m in self.models))
        sda = self.ld.update(t, pulls[1] or any(not m.sda_rel for m in self.models))
        for c, pairs in self.chips:
            uio = 0
            for s, d in pairs:
                uio |= scl << s | sda << d
            c.step(0x08, uio)
        for m in self.models:
            m.step(t, scl, sda)
        self.mon.step(t, scl, sda)
        if not self.hist or self.hist[-1][1:] != (scl, sda):
            self.hist.append((t, scl, sda))

    def run(self, n, done=None, tail=2500):
        end = None
        for _ in range(n):
            self.step()
            t = self.chips[0][0].cycle
            if done and end is None and done():
                end = t + tail
            if end is not None and t >= end:
                return True
        return done is None

    def idle(self):
        return all(h[2].done() for h in self.hosts) and all(m.done() for m in self.models if hasattr(m, "done"))


def mc_chip(defs=None, busw=None, slot=0):
    return boot(mc_img(defs or {}, busw=busw or {}), slot)


TA, TB = 0x50, 0x68                              # the two target addresses


class TwoTargets:
    # two target models on one bus
    def __init__(self, tx_a=(), tx_b=(), **kw):
        self.a, self.b = I2cTargetModel(TA, tx_a, **kw), I2cTargetModel(TB, tx_b, **kw)
        self.scl_rel = self.sda_rel = 1

    def step(self, t, scl, sda):
        self.a.step(t, scl, sda)
        self.b.step(t, scl, sda)
        self.scl_rel, self.sda_rel = self.a.scl_rel & self.b.scl_rel, self.a.sda_rel & self.b.sda_rel


@pytest.mark.parametrize("slot,mode", [(0, "Fm"), (1, "Sm"), (2, "Fm"), (3, "Sm"), (1, "Fm"), (3, "Fm")])
def test_mc_alone(slot, mode):
    # no other controller: write, repeated START, read, STOP; two transactions; UM10204 on the bus
    defs, rise = ({"TLOW": 242, "THIGH": 240}, R_SM) if mode == "Sm" else ({}, R_FM)
    c = mc_chip(defs, slot=slot)
    tg = TwoTargets(tx_a=[0x9C, 0x42])
    h = il.McHost([il.read(TA, 2, wdata=[0x11, 0x22]), il.write(TB, [0xFF, 0x00, 0x5A])])
    bus = Bus([(c, [(SCL, SDA)])], [tg], rise)
    bus.add_host(c, 0, h)
    assert bus.run(400000, bus.idle), "not finished"
    assert h.results == [[(TA << 1, 0), (0x11, 0), (0x22, 0), (TA << 1 | 1, 0), (0x9C, 0), (0x42, 1)],
                         [(TB << 1, 0), (0xFF, 0), (0x00, 0), (0x5A, 0)]], h.results
    assert tg.a.rx == [0x11, 0x22] and tg.b.rx == [0xFF, 0x00, 0x5A] and h.lost == 0 and h.errors == []
    assert i2c_transfers(bus.mon) == [h.results[0][:3] + ["Sr"] + h.results[0][3:], h.results[1]]
    timing_ok(bus.hist, mode, rise, stretched=True)
    assert released(c) and c.eng[0].ovr == 0 and c.eng[3].ovr == 0


def test_mc_ten_bit_general_call_start_byte():
    c = mc_chip()
    tg = I2cTarget10Model(0x2A5, tx=[0x77], gc=True)
    h = il.McHost([il.general_call([il.GC_RESET]), il.start_byte() + il.read(0x2A5, 1, ten=True)])
    bus = Bus([(c, [(SCL, SDA)])], [tg], R_FM)
    bus.add_host(c, 0, h)
    assert bus.run(400000, bus.idle)
    assert h.errors == [] and h.lost == 0 and tg.gcalls == 1
    assert h.results[1] == [(1, 1), (0xF4, 0), (0xA5, 0), (0xF5, 0), (0x77, 1)], h.results


# (Cleo transaction, other controller's ops, winner)
def op_write(a, data):
    return [("W", a << 1)] + [("W", d) for d in data]


def op_read(a, n):
    return [("W", a << 1 | 1)] + [("R", int(k == n - 1)) for k in range(n)]


ARB = {
    "addr-lose": (il.write(TB, [0x12]), op_write(TA, [0x34]), "other"),
    "addr-win": (il.write(TA, [0x12]), op_write(TB, [0x34]), "cleo"),
    "data-lose": (il.write(TA, [0x12, 0xF0]), op_write(TA, [0x12, 0x70]), "other"),
    "data-win": (il.write(TA, [0x12, 0x00, 0xAA]), op_write(TA, [0x12, 0x01, 0xAA]), "cleo"),
    "rw-lose": (il.read(TA, 1), op_write(TA, [0x01]), "other"),
    "rw-win": (il.write(TA, [0x01]), op_read(TA, 1), "cleo"),
    "nack-lose": (il.read(TA, 1), op_read(TA, 2), "other"),
    "ack-win": (il.read(TA, 2), op_read(TA, 1), "cleo"),
}
RATES = {"fm": (45, 65), "fm+": (14, 32), "sm": (230, 240), "slowlow": (35, 200), "longhigh": (200, 70)}
TX_A = [0xC3, 0x3C, 0x5A, 0xA5, 0x81, 0x18]


def alone_start(mine, slot, rise, defs):
    c = mc_chip(defs, slot=slot)
    h = il.McHost([mine])
    bus = Bus([(c, [(SCL, SDA)])], [TwoTargets(tx_a=list(TX_A))], rise)
    bus.add_host(c, 0, h, start=3000)
    while not any(e[0] == "S" for e in bus.mon.events):
        bus.step()
    return [e[1] for e in bus.mon.events if e[0] == "S"][0]


def expected(ops, tx):
    # bus bytes of one transaction ops = [("W", byte) | ("R", ack)] against a target feeding tx
    out = []
    for k, v in ops:
        out.append((v, 0) if k == "W" else (tx.pop(0), v))
    return out


def ops_of(steps):
    out, rd = [], 0
    for f, d in steps:
        if f & il.START:
            if out:
                out.append(("S",))
            rd = d & 1
            out.append(("W", d))
        else:
            out.append(("R", f >> 2 & 1) if rd else ("W", d))
    return out


def arb_check(case, c, h, m, tg, bus):
    mine, other, winner = ARB[case]
    assert bus.run(600000, bus.idle), (case, h.results, h.errors, m.results, bus.mon.summary())
    first, second = (ops_of(mine), other) if winner == "cleo" else (other, ops_of(mine))
    tx = list(TX_A)
    want = [expected(first, tx), expected(second, tx)]
    assert i2c_transfers(bus.mon) == want, (case, i2c_transfers(bus.mon), want)      # the winner's bytes are untouched
    mw, ow = (want[0], want[1]) if winner == "cleo" else (want[1], want[0])
    assert h.results == [mw] and m.results == [ow], (case, h.results, m.results)
    assert (h.lost, len(m.lost)) == ((0, 1) if winner == "cleo" else (1, 0)), (case, h.lost, m.lost)
    assert h.errors == [] and released(c) and m.sda_rel == 1 and m.scl_rel == 1
    assert c.eng[0].ovr == 0 and c.eng[3].ovr == 0


class Joiner(I2cMultiController):
    # starts only by joining the other controller's first START; after that it behaves normally (retry)
    def __init__(self, xfers, thigh, tlow, skew):
        self.armed = True
        super().__init__(xfers, thigh, tlow, join=skew)

    def step(self, t, scl, sda):
        if self.armed:
            self.start = 0
            if self.busy:
                self.armed = False
            else:
                self.start = 10 ** 9
        super().step(t, scl, sda)


class Early(I2cMultiController):
    # its first START at clock t0 on a free bus
    def __init__(self, xfers, thigh, tlow, t0):
        super().__init__(xfers, thigh, tlow, start=t0 - 1, tbuf=1)
        self.later = tlow

    def _lose(self, *a):
        self.tbuf = self.later
        return super()._lose(*a)


def arb_session(case, rate, skew, slot=0, rise=R_FM, defs=None):
    mine, other, winner = ARB[case]
    thigh, tlow = RATES[rate]
    c = mc_chip(defs, slot=slot)
    tg = TwoTargets(tx_a=list(TX_A))
    h = il.McHost([mine])
    if skew >= 0:
        m = Joiner([other], thigh, tlow, skew)
    else:
        m = Early([other], thigh, tlow, alone_start(mine, slot, rise, defs) + skew)
    bus = Bus([(c, [(SCL, SDA)])], [m, tg], rise)
    bus.add_host(c, 0, h, start=3000)
    arb_check(case, c, h, m, tg, bus)
    return bus


@pytest.mark.parametrize("case", sorted(ARB))
@pytest.mark.parametrize("rate,skew,slot", [("fm", 0, 0), ("fm", 14, 1), ("fm+", 4, 2), ("sm", 20, 3)])
def test_mc_arbitration(case, rate, skew, slot):
    arb_session(case, rate, skew, slot)


@pytest.mark.parametrize("rate", sorted(RATES))
def test_mc_arbitration_other_rates_and_skews(rate):
    # the other controller starting up to 24 clk after Cleo (within tHD;STA)
    for k, skew in enumerate((0, 3, 7, 12, 18, 24)):
        case = ("addr-lose", "data-win", "data-lose", "nack-lose", "rw-win", "ack-win")[k]
        arb_session(case, rate, skew, k % 4)


@pytest.mark.parametrize("mode", ["Fm", "Sm"])
def test_mc_arbitration_timing(mode):
    defs, rise, rate = ({"TLOW": 242, "THIGH": 240}, R_SM, "sm") if mode == "Sm" else ({}, R_FM, "fm")
    for slot, case in enumerate(("addr-lose", "data-win", "nack-lose", "rw-win")):
        bus = arb_session(case, rate, 5, slot, rise, defs)
        timing_ok(bus.hist, mode, rise, stretched=True)


@pytest.mark.parametrize("case,lead", [("addr-win", 1), ("addr-win", 6), ("addr-lose", 3), ("data-win", 9),
                                       ("data-lose", 2)])
def test_mc_other_controller_starts_first(case, lead):
    # the other START up to `lead` clk before Cleo's own would be: Cleo either joins (arbitration) or sees the bus
    # busy; either way both messages arrive intact
    mine, other, winner = ARB[case]
    c = mc_chip()
    tg = TwoTargets(tx_a=list(TX_A))
    h = il.McHost([mine])
    m = Early([other], 45, 65, alone_start(mine, 0, R_FM, None) - lead)
    bus = Bus([(c, [(SCL, SDA)])], [m, tg], R_FM)
    bus.add_host(c, 0, h, start=3000)
    assert bus.run(600000, bus.idle), (h.results, m.results, bus.mon.summary())
    tr = i2c_transfers(bus.mon)
    a, b = expected(ops_of(mine), list(TX_A)), expected(other, list(TX_A))
    assert sorted(tr) == sorted([a, b]) and h.results == [a] and m.results == [b] and h.errors == [], tr


@pytest.mark.parametrize("slot,offset", [(0, 40), (1, 90), (2, 200), (3, 700), (0, 1500), (1, 2600)])
def test_mc_waits_for_busy_bus(slot, offset):
    # a command that arrives while another transfer runs: no START until its STOP plus tBUF
    c = mc_chip(slot=slot)
    tg = TwoTargets()
    m = Early([op_write(TB, [1, 2, 3, 4])], 45, 65, 3100)
    h = il.McHost([il.write(TA, [0x55])])
    bus = Bus([(c, [(SCL, SDA)])], [m, tg], R_FM)
    bus.add_host(c, 0, h, start=3100 + offset)
    assert bus.run(400000, bus.idle), bus.mon.summary()
    assert i2c_transfers(bus.mon) == [expected(op_write(TB, [1, 2, 3, 4]), []), expected(op_write(TA, [0x55]), [])]
    assert h.lost == 0 and m.lost == [] and tg.b.rx == [1, 2, 3, 4] and tg.a.rx == [0x55]
    q = i2c_timing(bus.hist, rise=R_FM)
    assert min(q["tBUF"]) >= 65, q["tBUF"]


@pytest.mark.parametrize("when", [3500, 3777, 4200])
def test_mc_loaded_during_a_transfer(when):
    # the watcher starts as busy: a chip started in the middle of another transfer waits for its STOP
    tg = TwoTargets()
    other = [("W", TB << 1)] + [("W", 0xFF)] * 12                   # SDA high for long stretches
    m = Early([other], 45, 65, 100)
    lead = Bus([(boot(prog("i2c_mc", ENG=0), 0), [(SCL, SDA)])], [m, tg], R_FM)
    c = lead.chips[0][0]
    lead.run(when)
    img = mc_img()
    c.boot(img, run=False)
    lead.run(10)                                # Chip.boot clocks with the pads read low: let the live lines in
    c.start(sorted(img.engines))
    h = il.McHost([il.write(TA, [0x55])])
    lead.add_host(c, 0, h)
    c.host_out[0].clear()
    assert lead.run(400000, lead.idle), lead.mon.summary()
    assert i2c_transfers(lead.mon) == [expected(other, []), expected(op_write(TA, [0x55]), [])]
    assert h.errors == [] and h.lost == 0


SLOWC = {"TLOW": 242, "THIGH": 240}


@pytest.mark.parametrize("da,db,skew,slots,lost", [
    ({}, {}, 0, (0, 0), (1, 0)), ({}, {}, 7, (1, 2), (1, 0)), ({}, SLOWC, -170, (2, 0), (1, 0)),
    (SLOWC, {}, 173, (0, 3), (1, 0)), ({"TLOW": 120, "THIGH": 40}, {"TLOW": 72, "THIGH": 100}, 51, (3, 1), (1, 0)),
    ({}, SLOWC, 0, (2, 0), (0, 0)), ({}, {"THD": 20}, 150, (0, 1), (0, 0)), ({}, {}, 1000, (2, 2), (0, 0))])
def test_mc_two_chips(da, db, skew, slots, lost):
    # two Cleo chips, host commands `skew` clk apart (the free-bus wait is TLOW: the offset lines the STARTs up),
    # different timing constants and slot phases
    a, b = mc_chip(da, slot=slots[0]), mc_chip(db, slot=slots[1])
    tg = TwoTargets()
    ha, hb = il.McHost([il.write(TA, [0x5A, 0xA1])]), il.McHost([il.write(TA, [0x5A, 0xA0])])
    bus = Bus([(a, [(SCL, SDA)]), (b, [(SCL, SDA)])], [tg], R_FM)
    bus.add_host(a, 0, ha, start=3500)
    bus.add_host(b, 0, hb, start=3500 + skew)
    assert bus.run(900000, bus.idle), (ha.results, hb.results, ha.errors, hb.errors, bus.mon.summary())
    wa, wb = [(TA << 1, 0), (0x5A, 0), (0xA1, 0)], [(TA << 1, 0), (0x5A, 0), (0xA0, 0)]
    assert ha.results == [wa] and hb.results == [wb] and not ha.errors and not hb.errors
    assert sorted(i2c_transfers(bus.mon)) == sorted([wa, wb]) and sorted(tg.a.rx) == [0x5A, 0x5A, 0xA0, 0xA1]
    assert (ha.lost, hb.lost) == lost, (ha.lost, hb.lost)
    if lost == (1, 0):
        assert i2c_transfers(bus.mon)[0] == wb                       # the 0 bit wins, its bytes untouched
    assert released(a) and released(b)


@pytest.mark.parametrize("slot,mode", [(0, "Fm"), (2, "Sm")])
def test_mc_two_engines_one_watcher(slot, mode):
    # E0 and E1 controllers on separate pads of one bus, one i2c_busw.s on E3
    defs, rise = ({"TLOW": 242, "THIGH": 240}, R_SM) if mode == "Sm" else ({}, R_FM)
    c = boot(mc_img(defs, mc1=defs), slot)
    tg = TwoTargets(tx_a=[0x33, 0x44])
    h0 = il.McHost([il.write(TB, [1]), il.read(TA, 1)])
    h1 = il.McHost([il.write(TA, [2]), il.read(TA, 1)])
    bus = Bus([(c, [(SCL, SDA), PADS2])], [tg], rise)
    bus.add_host(c, 0, h0, start=3000)
    bus.add_host(c, 1, h1, start=3000)
    assert bus.run(900000, bus.idle), (h0.results, h1.results, h0.errors, h1.errors, bus.mon.summary())
    assert not h0.errors and not h1.errors and h0.lost >= 1
    assert tg.a.rx == [2] and tg.b.rx == [1]
    got = sorted([h0.results[1][1][0], h1.results[1][1][0]])
    assert got in ([0x33, 0x33], [0x33, 0x44]), got              # both reads at once share one byte
    timing_ok(bus.hist, mode, rise, stretched=True)
    assert released(c, (SCL, SDA) + PADS2) and not any(g.ovr for g in c.eng)


def test_mc_loses_at_repeated_start_and_stop():
    # the cases UM10204 calls undefined are noticed: the other controller still sends 0 bits where Cleo wants a
    # repeated START or a STOP; the other message is untouched
    for mine, other in ((il.read(TA, 1, wdata=[0x11]), op_write(TA, [0x11, 0x00, 0x22])),
                        (il.write(TA, [0x11]), op_write(TA, [0x11, 0x00, 0x22])),
                        (il.write(TA, [0x11]), op_write(TA, [0x11, 0x7F]))):
        for slot in (0, 2):
            c = mc_chip(slot=slot)
            tg = TwoTargets(tx_a=list(TX_A))
            h = il.McHost([mine])
            m = Joiner([other], 45, 65, 3)
            bus = Bus([(c, [(SCL, SDA)])], [m, tg], R_FM)
            bus.add_host(c, 0, h, start=3000)
            assert bus.run(600000, bus.idle), (h.results, m.results, bus.mon.summary())
            assert h.lost == 1 and m.lost == [] and m.results == [expected(other, [])], (h.lost, m.lost, m.results)
            assert i2c_transfers(bus.mon)[0] == expected(other, []) and h.errors == []
            assert released(c)


def raw_chip(img, steps, tgt, slot=0, rise=R_FM, start=3000, n=100000, done=None):
    c = boot(img, slot)
    bus = Bus([(c, [(SCL, SDA)])], [tgt], rise)
    for _ in range(start):
        bus.step()
    c.host_in[0] += list(il.flat(steps))
    bus.run(n, done and (lambda: done(c)))
    return c, bus


def ev_at(c, e, code):
    return [cy for cy, v in c.host_out[e] if v == 0x100 | code]


@pytest.mark.parametrize("slot", [0, 3])
def test_mc_stretch_and_deadline(slot):
    t = I2cTargetModel(TA, stretch={("wr", 3): 700, ("addr", 8): 400})
    c, bus = raw_chip(mc_img(), il.mc(il.write(TA, [0x3C])), t, slot, n=20000)
    assert t.rx == [0x3C] and il.parse([v for _, v in c.host_out[0]]) == ([(TA << 1, 0), (0x3C, 0)], [il.EV_DONE])
    t = I2cTargetModel(TA, stretch={("wr", 2): 6000})                      # past the 2000 clk deadline
    c, bus = raw_chip(mc_img({"DEADLINE": 2000}), il.mc(il.write(TA, [0x3C])), t, slot, n=20000)
    assert il.parse([v for _, v in c.host_out[0]])[1] == [il.EV_TIMEOUT] and released(c)
    # the controller is usable again once the bus is free: no STOP was sent, i2c_busw.s frees it after TTO (200 us here)
    t = I2cTargetModel(TA, stretch={("wr", 2): 6000})
    c, bus = raw_chip(mc_img({"DEADLINE": 2000}, busw={"TTO_US": 200}), il.mc(il.write(TA, [0x3C])), t, slot, n=20000)
    assert events(c) == [il.EV_TIMEOUT]
    bus.run(tto_clk(200) + 2000)
    assert not c.sig >> 4 & 1
    c.host_out[0].clear()
    c.host_in[0] += list(il.flat(il.mc(il.write(TA, [0xA6]))))
    bus.run(20000)
    assert il.parse([v for _, v in c.host_out[0]]) == ([(TA << 1, 0), (0xA6, 0)], [il.EV_DONE]) and t.rx == [0xA6]
    assert released(c)


@pytest.mark.parametrize("slot", [0, 1, 2, 3])
def test_busw_first_free_decision(slot):
    # loaded on an idle bus: busy until both lines were high for IDLE (50 us), not at once
    c, uio = boot_live(prog("i2c_busw", ENG=0), slot)
    t0 = c.cycle
    while c.sig >> 4 & 1:
        c.step(8, uio)
        assert c.cycle < t0 + 4000
    assert 2500 <= c.cycle - t0 <= 2500 + 256 + 40, c.cycle - t0
    for lines in ((0, 1), (1, 0)):                     # a line low at the first decision: still busy
        c, uio = boot_live(prog("i2c_busw", ENG=0, TTO_US=200), slot, lines)
        simulate(c, 4000, lambda t, ch: (8, uio))
        assert c.sig >> 4 & 1


def tto_clk(us):
    return (us * 50 // 256) * 256                              # (TTO + 1) steps of 256 clk


@pytest.mark.parametrize("slot", [0, 1, 2, 3])
def test_busw_clock_low_timeout(slot):
    # SMB = 1: the controller has no deadline of its own; the watcher ends a stretch longer than TTO (scaled to 300 us
    # here), releases its flag when SCL rises, and the next transaction runs
    us = 300
    t = I2cTargetModel(TA, stretch={("wr", 2): 60000})
    img = mc_img({"SMB": 1}, busw={"TTO_US": us})
    c, bus = raw_chip(img, il.mc(il.write(TA, [0x3C])), t, slot, n=40000)
    falls = [b[0] for a, b in zip(bus.hist, bus.hist[1:]) if a[1] and not b[1]]
    det = ev_at(c, 3, 1)[0] - falls[-1]
    assert tto_clk(us) - 256 <= det <= tto_clk(us) + 60, det
    assert il.parse([v for _, v in c.host_out[0]])[1] == [il.EV_TIMEOUT] and 0 < ev_at(c, 0, 3)[0] - ev_at(c, 3, 1)[0] < 80
    assert released(c) and c.sig >> 5 & 1 and c.sig >> 4 & 1               # stuck and busy
    bus.run(40000)                                                         # the target releases SCL
    assert events(c, 3) == [1, 3] and not c.sig >> 5 & 1 and not c.sig >> 4 & 1
    t.state = "idle"
    c.host_out[0].clear()
    c.host_in[0] += list(il.flat(il.mc(il.write(TA, [0x7B]))))
    bus.run(30000)
    assert il.parse([v for _, v in c.host_out[0]]) == ([(TA << 1, 0), (0x7B, 0)], [il.EV_DONE]) and t.rx[-1] == 0x7B
    assert not c.eng[3].ovr and not c.eng[0].ovr


@pytest.mark.parametrize("slot", [0, 2])
def test_busw_stretch_below_timeout(slot):
    t = I2cTargetModel(TA, stretch={("wr", 2): tto_clk(300) - 700})
    c, bus = raw_chip(mc_img({"SMB": 1}, busw={"TTO_US": 300}), il.mc(il.write(TA, [0x3C])), t, slot, n=40000)
    assert t.rx == [0x3C] and events(c, 3) == [] and events(c, 0) == [il.EV_DONE]


@pytest.mark.parametrize("slot", [1, 3])
def test_busw_sda_stuck(slot):
    # SDA held low on an idle bus: event 2, a controller waiting for the bus gives up (event 3); event 3 when SDA rises
    us = 200

    class Pull:
        scl_rel, sda_rel = 1, 1

        def step(self, t, scl, sda):
            pass
    dev = Pull()
    c = boot(mc_img(busw={"TTO_US": us}), slot)
    bus = Bus([(c, [(SCL, SDA)])], [dev], R_FM)
    bus.run(4000)
    assert not c.sig >> 4 & 1
    dev.sda_rel = 0
    t0 = c.cycle
    bus.run(200)
    c.host_in[0] += list(il.flat(il.mc(il.write(TA, [1]))))
    bus.run(20000)
    det = ev_at(c, 3, 2)[0] - t0
    assert tto_clk(us) - 256 <= det <= tto_clk(us) + 60, det
    assert events(c, 3) == [2] and events(c, 0) == [il.EV_TIMEOUT] and c.sig >> 4 & 1 and c.sig >> 5 & 1
    assert released(c)
    c.host_in[0] += list(il.flat(il.mc(il.write(TA, [1]))))      # still stuck: refused at once
    bus.run(2000)
    assert events(c, 0) == [il.EV_TIMEOUT] * 2
    dev.sda_rel = 1                                              # a rise with SCL high is a STOP: no event 3
    bus.run(4000)
    assert not c.sig >> 4 & 1 and not c.sig >> 5 & 1 and events(c, 3) == [2]


def test_busw_sda_released_during_a_clock():
    # SDA released while SCL is low (as in a bus clear): event 3, flags cleared; free once both lines stay high
    class Pull:
        scl_rel, sda_rel = 1, 1

        def step(self, t, scl, sda):
            pass
    dev = Pull()
    c = boot(mc_img(busw={"TTO_US": 200}), 0)
    bus = Bus([(c, [(SCL, SDA)])], [dev], R_FM)
    bus.run(4000)
    dev.sda_rel = 0
    bus.run(tto_clk(200) + 600)
    assert events(c, 3) == [2]
    dev.scl_rel = 0
    bus.run(200)
    dev.sda_rel = 1
    bus.run(200)
    assert events(c, 3) == [2, 3] and not c.sig >> 5 & 1
    dev.scl_rel = 1
    bus.run(tto_clk(200) + 600)
    assert not c.sig >> 4 & 1


def test_busw_idle_without_stop():
    # a controller that vanished with both lines high: free again after TTO
    c = boot(mc_img(busw={"TTO_US": 200}), 0)
    m = I2cControllerModel([("S",)], 45, 65)
    bus = Bus([(c, [(SCL, SDA)])], [m], R_FM)
    bus.run(3000)
    bus.run(600)
    m.ops = [("sda", 1), ("wait", 20), ("scl", 1)]
    bus.run(200)
    assert c.sig >> 4 & 1 and bus.hist[-1][1:] == (1, 1)
    bus.run(tto_clk(200) + 600)
    assert not c.sig >> 4 & 1 and events(c, 3) == []


@pytest.mark.slow
@pytest.mark.parametrize("what", ["scl", "sda"])
def test_busw_smbus_timeout_default(what):
    # default build: SMBus tTIMEOUT, detection between 25 and 35 ms
    class Hold:
        scl_rel, sda_rel = 1, 1

        def step(self, t, scl, sda):
            pass
    dev = Hold()
    c = boot(mc_img(), 0, trace=False)
    bus = Bus([(c, [(SCL, SDA)])], [dev])
    bus.run(4000)
    if what == "sda":
        dev.sda_rel = 0
    else:
        dev.scl_rel = 0
    t0 = c.cycle
    code = 2 if what == "sda" else 1
    for _ in range(1800000):
        bus.step()
        if c.host_out[3]:
            break
    ms = (ev_at(c, 3, code)[0] - t0) / 50000
    record("i2c_busw %s stuck low detected (SMBus tTIMEOUT 25..35 ms)" % what.upper(), 25 < ms < 35, "%.3f ms" % ms)
    assert 29.9 < ms < 30.1, ms


# ---------------------------------------------------------------- 7.7 SMBus PEC
def pec_bytes(msg):
    return smbus_crc8(msg)


def test_crc8_reference():
    # SMBus PEC check value (CRC-8/SMBUS of "123456789" = 0xF4); host copy agrees
    d = list(b"123456789")
    assert smbus_crc8(d) == 0xF4 and il.crc8(d) == 0xF4
    assert smbus_crc8(d + [0xF4]) == 0


def pec_run(img, steps, tgt, slot=0, rise=R_SM, n=900000):
    c = boot(img, slot)
    c.host_in[0] += list(il.flat(steps))
    mon, hist, drv = i2c_run(c, tgt, n, rise,
                             done=lambda: not c.host_in[0] and c.rx[0].empty() and c.eng[0].waiting and
                             c.eng[0].PC == img.label("next") + 1, tail=300)
    assert released(c) or not steps[-1][0] & il.STOP
    return c, mon, hist, il.parse_pec([v for _, v in c.host_out[0]])


PEC_CFG = [(0, {}, R_SM, "Sm"), (1, {"TLOW": 72, "THIGH": 32}, R_FM, "Fm"), (2, {}, R_SM, "Sm"),
           (3, {"TLOW": 72, "THIGH": 32}, R_FM, "Fm"), (0, {"TLOW": 72, "THIGH": 32}, R_FM, "Fm"),
           (2, {"TLOW": 72, "THIGH": 32}, R_FM, "Fm")]


@pytest.mark.parametrize("slot,defs,rise,mode", PEC_CFG)
def test_pec_controller_write_and_read(slot, defs, rise, mode):
    # two messages: the LFSR starts again after each STOP
    t = SmbusTargetModel(0x5A, regs={0x07: [0x34, 0x3A], 0x20: [0xFF] * 5})
    steps = il.smbus_write(0x5A, [0x07, 0xBE, 0xEF]) + il.smbus_read(0x5A, 0x07, 2) + il.smbus_read(0x5A, 0x20, 5)
    c, mon, hist, (words, ev) = pec_run(prog("i2c_pec", **defs), steps, t, slot, rise)
    w = [0xB4, 0x07, 0xBE, 0xEF]
    r1 = [0xB4, 0x07, 0xB5, 0x34, 0x3A]
    r2 = [0xB4, 0x20, 0xB5] + [0xFF] * 5
    assert t.pec == [True] and ev == [il.EV_PEC_GOOD] * 2, (t.pec, ev)
    want = w + [smbus_crc8(w)] + r1 + [smbus_crc8(r1)] + r2 + [smbus_crc8(r2)]
    assert [b for b, a in words] == want, (words, want)
    nacks = [i for i, (b, a) in enumerate(words) if a]
    assert nacks == [5 + len(r1), len(words) - 1], nacks            # only the two final read NACKs
    assert mon.summary()[:3] == ["S", (0xB4, 0), (0x07, 0)]
    timing_ok(hist, mode, rise, stretched=True)
    clean(c)


@pytest.mark.parametrize("slot", [0, 2])
def test_pec_controller_bad_pec(slot):
    t = SmbusTargetModel(0x5A, regs={0x07: [0x34, 0x3A]}, corrupt=True)
    c, mon, hist, (words, ev) = pec_run(prog("i2c_pec", TLOW=72, THIGH=32), il.smbus_read(0x5A, 7, 2), t, slot, R_FM)
    assert ev == [il.EV_PEC_BAD] and [b for b, a in words][-3:-1] == [0x34, 0x3A]
    # a write whose PEC the target rejects (here: it expects one data byte less) is NACKed on the bus
    t = SmbusTargetModel(0x5A, wlen=1)
    c, mon, hist, (words, ev) = pec_run(prog("i2c_pec", TLOW=72, THIGH=32), il.smbus_write(0x5A, [7, 1, 2]), t, slot,
                                        R_FM)
    assert t.pec == [False] and words[3] == (2, 1) and ev == []


def test_pec_controller_timeout_clears_the_lfsr():
    t = SmbusTargetModel(0x5A, regs={1: [2]}, stretch={("wr", 3): 6000})
    img = prog("i2c_pec", TLOW=72, THIGH=32, DEADLINE=2000)
    steps = il.smbus_write(0x5A, [1])[:2]
    c, mon, hist, (words, ev) = pec_run(img, steps, t, 0, R_FM, n=15000)
    assert ev == [il.EV_TIMEOUT]
    t2 = SmbusTargetModel(0x5A, regs={1: [2]})
    c.host_in[0] += list(il.flat(il.smbus_read(0x5A, 1, 1)))
    c.host_out[0].clear()
    i2c_run(c, t2, 40000, R_FM)
    assert il.parse_pec([v for _, v in c.host_out[0]])[1] == [il.EV_PEC_GOOD]


def tgt_pec_script(cmd, data, read=None, bad=0):
    a = 0x84
    if read is None:
        msg = [a, cmd] + data
        return [("S",)] + W(*msg + [smbus_crc8(msg) ^ bad]) + [("P",)], msg + [smbus_crc8(msg) ^ bad]
    n = len(read)
    return [("S",)] + W(a, cmd) + [("S",)] + W(a | 1) + [("R", 0)] * n + [("R", 1), ("P",)], [a, cmd, a | 1]


@pytest.mark.parametrize("slot,bus", [(0, FM), (1, SM), (2, FM), (3, FM)])
def test_pec_target(slot, bus):
    # write good, write bad, read (the target appends the PEC), write to another address, quick command
    s1, h1 = tgt_pec_script(0x01, [0x22, 0x33])
    s2, h2 = tgt_pec_script(0x02, [0x44], bad=0x10)
    s3, h3 = tgt_pec_script(0x03, [], read=[0xCA, 0xFE])
    other = [("S",)] + W(0x86, 1, 2) + [("P",)]
    quick = [("S",)] + W(0x84) + [("P",)]
    s4, h4 = tgt_pec_script(0x05, [])
    script = s1 + s2 + s3 + other + quick + s4
    defs = {"PEC": 1}
    if bus is SM:
        defs["TSU"] = 60
    c, m, mon, hist, drv = tgt_session(script, il.target_read([0xCA, 0xFE]), slot, ncyc=600000, **dict(bus, **defs))
    pec = smbus_crc8([0x84, 0x03, 0x85, 0xCA, 0xFE])
    assert m.done() and m.read == [0xCA, 0xFE, pec], (m.read, pec)
    items = [v if v & 0x100 == 0 else ("ev", v & 63) for _, v in c.host_out[0]]
    assert items == h1 + [("ev", 1)] + h2 + [("ev", 2)] + h3 + [0x84] + h4 + [("ev", 1)], items
    assert released(c)
    clean(c)


@pytest.mark.parametrize("slot,mode", [(0, "Fm"), (3, "Sm")])
def test_pec_target_timing(slot, mode):
    bus = FM if mode == "Fm" else SM
    msg = [0x84, 0x03, 0x85, 0xA5]
    img = prog("i2c_tgt", PEC=1, **({"TSU": 60} if mode == "Sm" else {}))
    c, m, mon, hist, drv = um_session(img, [W(0x84, 3) + [("S",)] + W(0x85) + [("R", 0), ("R", 1)]], bus,
                                      il.target_read([0xA5]), slot)
    assert [b for b, a in m.results[0]] == msg + [smbus_crc8(msg)], m.results
    timing_ok(hist, mode, bus["rise"], stretched=True)


@pytest.mark.slow
@pytest.mark.parametrize("slots,rise,defs", [((0, 1), R_SM, {}), ((2, 0), R_FM, {"TLOW": 72, "THIGH": 32})])
def test_pec_two_chips(slots, rise, defs):
    # Cleo controller with PEC <-> Cleo target with PEC (one shared LFSR each): write checked, read checked
    a = boot(prog("i2c_pec", **defs), slots[0])
    b = boot(prog("i2c_tgt", PEC=1, **({} if defs else {"TSU": 60})), slots[1])
    bus = Bus([(a, [(SCL, SDA)]), (b, [(SCL, SDA)])], [], rise)
    bus.run(200)
    b.host_in[0] += list(il.target_read([0x11, 0x22, 0x33]))
    a.host_in[0] += list(il.flat(il.smbus_write(0x42, [9, 8, 7]) + il.smbus_read(0x42, 4, 3)))
    bus.run(250000)
    words, ev = il.parse_pec([v for _, v in a.host_out[0]])
    assert ev == [il.EV_PEC_GOOD] and [x for x, n in words][-4:-1] == [0x11, 0x22, 0x33], (words, ev)
    items = [v if v & 0x100 == 0 else ("ev", v & 63) for _, v in b.host_out[0]]
    w = [0x84, 9, 8, 7]
    assert items == w + [smbus_crc8(w), ("ev", 1), 0x84, 4, 0x85], items
    assert released(a) and released(b) and not a.eng[0].ovr and not b.eng[0].ovr


@pytest.mark.slow
@pytest.mark.parametrize("slot", [1, 2])
def test_pec_smbus_timeouts(slot):
    # SMBT = 1: a 3 ms stretch (past the 1 ms default) passes; past TTO (scaled to 4 ms) the watcher ends it
    for stretch, good in ((150000, True), (260000, False)):
        txt = [("i2c_pec.s", {"TLOW": 72, "THIGH": 32, "SMBT": 1}), ("i2c_busw.s", {"TTO_US": 4000})]
        img = Assembler([(n, open(os.path.join(PROG, n)).read()) for n, d in txt],
                        {"%s:%s" % (n, k): str(v) for n, d in txt for k, v in d.items()}).run()
        t = SmbusTargetModel(0x5A, regs={1: [2]}, stretch={("wr", 3): stretch})
        c = boot(img, slot, trace=False)
        bus = Bus([(c, [(SCL, SDA)])], [t], R_FM)
        bus.run(3000)
        c.host_in[0] += list(il.flat(il.smbus_read(0x5A, 1, 1)))
        bus.run(stretch + 25000)
        words, ev = il.parse_pec([v for _, v in c.host_out[0]])
        if good:
            assert ev == [il.EV_PEC_GOOD] and events(c, 3) == [], (words, ev)
        else:
            assert ev[0] == il.EV_TIMEOUT and events(c, 3)[:1] == [1], (words, ev, events(c, 3))


# ---------------------------------------------------------------- 7.8 EEPROM personality
DEV = 0xA0                                                  # 0x50 write


def ee_img(**defs):
    d = dict(TWR_US=100)
    d.update(defs)
    return prog("i2c_eeprom", **d)


def ee_load(c, base, data):
    for i, w in enumerate(il.eeprom_words(data, len(data))):
        c.mem[base + i] = w


def ee_dump(c, base, n):
    return [c.mem[base + i] for i in range(n)]


def ee_pattern(n, seed=0):
    return [(7 * i + 13 + seed) & 255 for i in range(n)]


def ee_script(size, page, seed, nops, polls):
    # random operations; returns controller transactions and, per transaction, the expected reply (None = a poll)
    rnd = random.Random(seed)
    ref = Eeprom24Ref(ee_pattern(size), page)
    xfers, want = [], []

    def add(ops, res):
        xfers.append(ops)
        want.append(res)

    def acked(*bytes_):
        return [(b, 0) for b in bytes_]

    def data_read(n):
        d = ref.read(n)
        return [(x, 0) for x in d[:-1]] + [(d[-1], 1)]

    kinds = ["write", "random", "current", "setptr", "discard"]
    for k in range(nops):
        kind = kinds[k] if k < len(kinds) else rnd.choice(kinds)
        word = rnd.choice([rnd.randrange(size), size - 1, page - 2])
        n = rnd.randint(1, 5)
        if kind == "write":
            n = rnd.choice([1, page, page + 3, rnd.randint(1, page)])
            d = [rnd.randrange(256) for _ in range(n)]
            ref.write(word, d)
            add(W(DEV, word, *d), acked(DEV, word, *d))
            for _ in range(polls):
                add(W(DEV), None)
        elif kind == "random":
            add(W(DEV, word) + [("S",)] + W(DEV | 1) + [("R", 0)] * (n - 1) + [("R", 1)], None)
            ref.ptr = word % size
            want[-1] = acked(DEV, word, DEV | 1) + data_read(n)
        elif kind == "current":
            add(W(DEV | 1) + [("R", 0)] * (n - 1) + [("R", 1)], None)
            want[-1] = acked(DEV | 1) + data_read(n)
        elif kind == "setptr":
            ref.ptr = word % size
            add(W(DEV, word), acked(DEV, word))
        else:
            d = [rnd.randrange(256) for _ in range(rnd.randint(1, page))]
            ref.discard(word, len(d))
            add(W(DEV, word, *d) + [("S",)] + W(DEV | 1) + [("R", 1)], None)
            want[-1] = acked(DEV, word, *d) + acked(DEV | 1) + data_read(1)
    return xfers, want, ref


def ee_check(results, want, polls):
    assert len(results) == len(want)
    run = []
    for got, w in zip(results, want):
        if w is None:
            assert [b for b, a in got] == [DEV]
            run.append(got[0][1])
            if len(run) == polls:
                # busy first, then ready for good
                assert run[0] == 1 and run[-1] == 0 and run == sorted(run, reverse=True), run
                run = []
        else:
            assert got == w, (got, w)


EE_CFG = [(0, {}, FM, "Fm"), (1, {"SIZE": 128, "PAGE": 16}, FM, "Fm"), pytest.param(2, {"TSU": 60}, SM, "Sm", marks=pytest.mark.slow),
          (3, {"SIZE": 64, "PAGE": 4}, FM, "Fm")]


@pytest.mark.parametrize("slot,defs,bus,mode", EE_CFG)
def test_eeprom_random_operations(slot, defs, bus, mode):
    size, page = defs.get("SIZE", 256), defs.get("PAGE", 8)
    img = ee_img(**defs)
    polls = 8 if bus is FM else 4
    xfers, want, ref = ee_script(size, page, 100 + slot, 11, polls)
    c = boot(img, slot, trace=False)
    base = il.eeprom_base(size, page)
    ee_load(c, base, ee_pattern(size))
    guard = [c.mem[base - 1]]
    m = um(xfers, bus)
    mon, hist, drv = i2c_run(c, m, 1500000, bus["rise"], done=m.done)
    assert m.done()
    ee_check(m.results, want, polls)
    assert ee_dump(c, base, size) == ref.mem and [c.mem[base - 1]] == guard
    writes = sum(1 for x in xfers if x[0] == ("W", DEV) and len(x) > 2 and ("S",) not in x)
    assert events(c, 0) == [il.EV_EE_WRITTEN] * writes and [v for _, v in c.host_out[0] if not v & 0x100] == []
    # a low phase longer than the controller's own is stretched by us (tVD;DAT then does not apply, tSU;DAT does)
    timing_ok(hist, mode, bus["rise"], stretched=True, low=bus["tlow"] + bus["rise"] + 2)
    assert released(c)
    clean(c)


def low_phases(hist):
    out, fall = [], None
    for (_, a, _), (t, b, _) in zip(hist, hist[1:]):
        if a and not b:
            fall = t
        elif b and not a and fall is not None:
            out.append(t - fall)
    return out


@pytest.mark.parametrize("slot", [0, 1, 2, 3])
def test_eeprom_max_rate_stretch(slot):
    # 400 kHz, no pull-up rise (the fastest edges): data correct; SCL low incl. the stretch at a written byte <= 94 clk
    xfers = [W(DEV, 6, 1, 2, 3, 4), W(DEV, 6) + [("S",)] + W(DEV | 1) + [("R", 0), ("R", 0), ("R", 1)]]
    c = boot(ee_img(), slot)
    base = il.eeprom_base()
    ee_load(c, base, ee_pattern(256))
    m = um(xfers[:1] + [W(DEV)] * 8 + xfers[1:], dict(thigh=45, tlow=65, rise=0))
    mon, hist, drv = i2c_run(c, m, 100000, 0, done=m.done)
    assert m.done() and [b for b, a in m.results[-1]][-3:] == [1, 2, ee_pattern(256)[8]], m.results[-1]
    assert ee_dump(c, base, 10)[6:8] == [1, 2] and ee_dump(c, base, 4) == [3, 4] + ee_pattern(256)[2:4]
    worst = max(low_phases(hist))
    record("i2c_eeprom 400 kHz SCL low incl. stretch, slot %d" % slot, worst <= 94, "%d clk" % worst)
    assert worst <= 94, worst
    timing_ok(hist, "Fm", 0, stretched=True, low=67)


def test_eeprom_write_cycle_time():
    # TWR_US sets the busy time after STOP (here 400 us)
    c = boot(ee_img(TWR_US=400), 0, trace=False)
    m = um([W(DEV, 0, 9)] + [W(DEV)] * 30, FM)
    mon, hist, drv = i2c_run(c, m, 200000, R_FM, done=m.done)
    busy = [r[0][1] for r in m.results[1:]]
    stop = next(b[0] for a, b in zip(hist, hist[1:]) if b[1] and not a[2] and b[2])
    ready = c.host_out[0][0][0]
    assert busy[0] == 1 and busy[-1] == 0
    assert 20000 - 256 <= ready - stop <= 20000 + 1500, ready - stop


@pytest.mark.slow
def test_eeprom_default_write_cycle():
    c = boot(prog("i2c_eeprom"), 0, trace=False)
    m = um([W(DEV, 3, 0x5A)], FM)
    bus = Bus([(c, [(SCL, SDA)])], [m], R_FM)
    bus.run(400000, lambda: c.host_out[0])
    stop = [b[0] for a, b in zip(bus.hist, bus.hist[1:]) if b[1] and not a[2] and b[2]][-1]
    ms = (c.host_out[0][0][0] - stop) / 50000
    record("i2c_eeprom write cycle (TWR_US 5000)", 4.9 < ms < 5.2, "%.3f ms" % ms)
    assert 4.9 < ms < 5.2, ms


@pytest.mark.parametrize("slot", [0, 2])
def test_eeprom_ignores_other_devices(slot):
    c = boot(ee_img(ADDR=0x57), slot)
    base = il.eeprom_base()
    ee_load(c, base, ee_pattern(256))
    m = um([W(0xA0, 1, 2), W(0xA1) + [("R", 1)], W(0xAE, 1, 2), W(0x00, 6)], FM)
    mon, hist, drv = i2c_run(c, m, 60000, R_FM, done=m.done)
    assert [r[0][1] for r in m.results] == [1, 1, 0, 1], m.results
    assert ee_dump(c, base, 3) == [ee_pattern(256)[0], 2, ee_pattern(256)[2]]


@pytest.mark.parametrize("slots", [(0, 2), (1, 0)])
def test_eeprom_with_cleo_controller(slots):
    # two chips: i2c_ctrl.s driven by the host layer (page-split writes, ACK polling, sequential read)
    a = boot(prog("i2c_ctrl", TLOW=72, THIGH=32), slots[0], trace=False)
    b = boot(ee_img(), slots[1], trace=False)
    bus = Bus([(a, [(SCL, SDA)]), (b, [(SCL, SDA)])], [], R_FM)
    bus.run(200)
    data = ee_pattern(19, 5)

    def txn(steps):
        a.host_out[0].clear()
        a.host_in[0] += list(il.flat(steps))
        n = sum(1 for f, _ in steps if f & il.BYTE)
        assert bus.run(100000, lambda: len(a.host_out[0]) >= 2 * n), a.host_out[0]
        bus.run(200)
        return il.parse([v for _, v in a.host_out[0]])[0]

    for steps in il.eeprom_writes(0x50, 0x1D, data):
        assert all(n == 0 for _, n in txn(steps))
        tries = 0
        while txn(il.eeprom_poll(0x50))[0][1]:
            tries += 1
            assert tries < 40
        assert tries >= 1
    got = txn(il.eeprom_read(0x50, 0x1D, 19))
    assert [x for x, _ in got[3:]] == data, got
    assert ee_dump(b, il.eeprom_base() + 0x1D, 19) == data


def test_eeprom_host_layer():
    img = ee_img()
    assert img.label("idle") is not None
    mem = open(os.path.join(PROG, "cleo_mem.inc")).read()
    assert int(re.search(r"\.equ MEM_DATA,\s+(\d+)", mem).group(1)) == il.MEM_DATA
    w = il.eeprom_writes(0x50, 6, list(range(12)))
    assert [len(t) - 1 for t in w] == [3, 9, 3]                 # address word + 2, 8, 2 data bytes


# ---------------------------------------------------------------- 7.9 register-map sensor personality
RDEV = 0x90                                                 # 0x48 write


def reg_pattern(n, seed=0):
    return [(11 * i + 5 + seed) & 255 for i in range(n)]


def reg_script(nreg, ro, seed, nops):
    rnd = random.Random(seed)
    ref = RegMapRef(reg_pattern(nreg), ro)
    xfers, want, notes = [], [], []

    def data_read(n):
        d = ref.read(n)
        return [(x, 0) for x in d[:-1]] + [(d[-1], 1)]

    kinds = ["write", "random", "current", "setptr", "write"]
    for k in range(nops):
        kind = kinds[k] if k < len(kinds) else rnd.choice(kinds)
        reg = rnd.choice([rnd.randrange(nreg), nreg - 1, max(ro - 1, 0), nreg + 3])
        n = rnd.randint(1, 5)
        if kind == "write":
            d = [rnd.randrange(256) for _ in range(n)]
            notes += ref.write(reg & 255, d)
            xfers.append(W(RDEV, reg & 255, *d))
            want.append([(b, 0) for b in [RDEV, reg & 255] + d])
        elif kind == "random":
            xfers.append(W(RDEV, reg & 255) + [("S",)] + W(RDEV | 1) + [("R", 0)] * (n - 1) + [("R", 1)])
            ref.ptr = (reg & 255) % nreg
            want.append([(RDEV, 0), (reg & 255, 0), (RDEV | 1, 0)] + data_read(n))
        elif kind == "current":
            xfers.append(W(RDEV | 1) + [("R", 0)] * (n - 1) + [("R", 1)])
            want.append([(RDEV | 1, 0)] + data_read(n))
        else:
            ref.ptr = (reg & 255) % nreg
            xfers.append(W(RDEV, reg & 255))
            want.append([(RDEV, 0), (reg & 255, 0)])
    return xfers, want, notes, ref


REG_CFG = [(0, {}, FM, "Fm"), (1, {"NREG": 16, "RO": 0}, FM, "Fm"), (2, {"TSU": 60, "NREG": 128, "RO": 128}, SM, "Sm"),
           (3, {"NOTIFY": 0, "NREG": 32, "RO": 8}, FM, "Fm")]


@pytest.mark.parametrize("slot,defs,bus,mode", REG_CFG)
def test_regs_random_operations(slot, defs, bus, mode):
    nreg, ro = defs.get("NREG", 64), defs.get("RO", 32)
    img = prog("i2c_regs", **defs)
    xfers, want, notes, ref = reg_script(nreg, ro, 200 + slot, 12)
    c = boot(img, slot, trace=False)
    base = il.regs_base(nreg)
    for i, w in enumerate(il.regs_words(reg_pattern(nreg))):
        c.mem[base + i] = w
    below = c.mem[base - 1]
    m = um(xfers, bus)
    mon, hist, drv = i2c_run(c, m, 1500000, bus["rise"], done=m.done)
    assert m.done() and m.results == want, (m.results, want)
    assert [c.mem[base + i] for i in range(nreg)] == ref.mem and c.mem[base - 1] == below
    got = il.parse_notify([v for _, v in c.host_out[0]])
    assert got == (notes if defs.get("NOTIFY", 1) else []), (got, notes)
    if ro < nreg:
        assert notes
    timing_ok(hist, mode, bus["rise"], stretched=True, low=bus["tlow"] + bus["rise"] + 2)
    assert released(c)
    clean(c)


@pytest.mark.parametrize("slot", [0, 1, 2, 3])
def test_regs_max_rate_stretch(slot):
    # 400 kHz, ideal edges: data correct; SCL low incl. the stretch at a written byte <= 87 clk
    xfers = [W(RDEV, 40, 1, 2, 3, 4), W(RDEV, 40) + [("S",)] + W(RDEV | 1) + [("R", 0)] * 3 + [("R", 1)]]
    c = boot(prog("i2c_regs"), slot)
    m = um(xfers, dict(thigh=45, tlow=65, rise=0))
    mon, hist, drv = i2c_run(c, m, 100000, 0, done=m.done)
    assert m.done() and [b for b, a in m.results[1]][3:] == [1, 2, 3, 4], m.results
    worst = max(low_phases(hist))
    record("i2c_regs 400 kHz SCL low incl. stretch, slot %d" % slot, worst <= 87, "%d clk" % worst)
    assert worst <= 87, worst
    timing_ok(hist, "Fm", 0, stretched=True, low=67)


@pytest.mark.parametrize("slot", [0, 2])
def test_regs_host_updates_while_running(slot):
    # the host rewrites a reading between and during burst reads: every byte on the bus is an old or a new value of its
    # register, and reads after the update see the new one
    c = boot(prog("i2c_regs"), slot, trace=False)
    base = il.regs_base()
    xfers = [W(RDEV, 4) + [("S",)] + W(RDEV | 1) + [("R", 0), ("R", 1)]] * 8
    m = um(xfers, FM)
    old, new = il.be16(0x12FF), il.be16(0x1300)
    for i in range(2):
        c.mem[base + 4 + i] = old[i]
    seen = []
    bus = Bus([(c, [(SCL, SDA)])], [m], R_FM)
    flip = False
    while not m.done():
        bus.step()
        if not flip and len(m.results) == 3 and bus.hist[-1][1] == 0 and c.cycle % 97 == 0:
            for i in range(2):
                c.mem[base + 4 + i] = new[i]
            flip = True
        assert c.cycle < 200000
    values = [tuple(b for b, a in r[3:]) for r in m.results]
    assert flip and values[:3] == [tuple(old)] * 3 and values[-3:] == [tuple(new)] * 3
    assert all(v[i] in (old[i], new[i]) for v in values for i in range(2)), values


@pytest.mark.parametrize("slot", [1, 3])
def test_regs_full_host_fifo_stretches(slot):
    # NOTIFY pairs are never lost: with a host that does not read, SCL is held until it does
    c = boot(prog("i2c_regs"), slot, trace=False)
    c.tx_block[0] = True                                       # the host does not read
    data = list(range(1, 13))
    m = um([W(RDEV, 40, *data)], FM)
    bus = Bus([(c, [(SCL, SDA)])], [m], R_FM)
    bus.run(40000)
    held = not m.done() and bus.hist[-1][1] == 0
    c.tx_block[0] = False
    bus.run(60000, m.done)
    bus.run(200)
    assert held and m.done() and m.results == [[(b, 0) for b in [RDEV, 40] + data]]
    assert il.parse_notify([v for _, v in c.host_out[0]]) == [(40 + i, d) for i, d in enumerate(data)]
    clean(c)


@pytest.mark.parametrize("slots", [(0, 2), (3, 1)])
def test_regs_with_cleo_controller(slots):
    a = boot(prog("i2c_ctrl", TLOW=72, THIGH=32), slots[0], trace=False)
    b = boot(prog("i2c_regs"), slots[1], trace=False)
    base = il.regs_base()
    vals = reg_pattern(64, 3)
    for i, w in enumerate(il.regs_words(vals)):
        b.mem[base + i] = w
    bus = Bus([(a, [(SCL, SDA)]), (b, [(SCL, SDA)])], [], R_FM)
    bus.run(200)
    steps = il.reg_write(0x48, 33, [0xAA, 0x55]) + il.reg_read(0x48, 0, 4) + il.reg_read(0x48, 32, 4)
    a.host_in[0] += list(il.flat(steps))
    n = sum(1 for f, _ in steps if f & il.BYTE)
    assert bus.run(200000, lambda: len(a.host_out[0]) >= 2 * n)
    bus.run(300)
    got = il.parse([v for _, v in a.host_out[0]])[0]
    assert all(k == 0 for b_, k in got[:7]), got
    vals[33:35] = [0xAA, 0x55]
    reads = [x for x, _ in got]
    assert reads[7:11] == vals[0:4] and reads[14:18] == vals[32:36], (reads, vals[:4], vals[32:36])
    assert il.parse_notify([v for _, v in b.host_out[0]]) == [(33, 0xAA), (34, 0x55)]


# ---------------------------------------------------------------- published maximum rates, all slot phases
@pytest.mark.parametrize("slot", [0, 1, 2, 3])
@pytest.mark.parametrize("build", ["ten", "gc", "pec"])
def test_target_options_at_400khz(build, slot):
    f = il.ten_first(0x2A5)
    if build == "ten":
        defs, tx = {"TEN": 1, "ADDR": 0x2A5}, [0x96, 0x69]
        xfers = [W(f, 0xA5, 0x5A, 0xC3) + [("S",)] + W(f | 1) + [("R", 0), ("R", 1)]]
        want = [(f, 0), (0xA5, 0), (0x5A, 0), (0xC3, 0), (f | 1, 0), (0x96, 0), (0x69, 1)]
    elif build == "gc":
        defs, tx = {"GC": 1}, [0x96, 0x69]
        xfers = [W(0x00, 0x06) + [("S",)] + W(0x85) + [("R", 0), ("R", 1)]]
        want = [(0, 0), (6, 0), (0x85, 0), (0x96, 0), (0x69, 1)]
    else:
        defs, tx = {"PEC": 1}, il.target_read([0x96])
        pec = smbus_crc8([0x84, 1, 0x85, 0x96])
        xfers = [W(0x84, 1) + [("S",)] + W(0x85) + [("R", 0), ("R", 1)]]
        want = [(0x84, 0), (1, 0), (0x85, 0), (0x96, 0), (pec, 1)]
    for rise in (0, R_FM):
        c, m, mon, hist, drv = um_session(prog("i2c_tgt", **defs), xfers, dict(thigh=45, tlow=65, rise=rise), tx, slot)
        assert m.results == [want], (m.results, want)
        timing_ok(hist, "Fm", rise, stretched=True, low=67 + rise)
        clean(c)


def scl_periods(hist):
    rises = [t for (_, a, _), (t, b, _) in zip(hist, hist[1:]) if b and not a]
    return [y - x for x, y in zip(rises, rises[1:])]


@pytest.mark.parametrize("slot", [0, 1, 2, 3])
@pytest.mark.parametrize("name", ["i2c_pec", "i2c_mc", "i2c_ctrl"])
def test_controllers_fm_clock_period(name, slot):
    # 400 kHz constants, ideal edges: data correct and the measured SCL period (the header's clk/bit)
    data = [0x5A, 0xC3, 0x01]
    t = SmbusTargetModel(0x5A, wlen=2) if name == "i2c_pec" else I2cTargetModel(0x5A)
    if name == "i2c_mc":
        c = mc_chip(slot=slot)
        steps = il.mc(il.write(0x5A, data))
    else:
        c = boot(prog(name, TLOW=72, THIGH=32, **({} if name == "i2c_pec" else {"RECOV": 1})), slot)
        steps = il.smbus_write(0x5A, data) if name == "i2c_pec" else il.write(0x5A, data)
    bus = Bus([(c, [(SCL, SDA)])], [t], 0)
    bus.run(3000)
    c.host_in[0] += list(il.flat(steps))
    bus.run(12000)
    assert t.rx[:3] == data and (name != "i2c_pec" or t.pec == [True]), (t.rx, getattr(t, "pec", None))
    bits = [p for p in scl_periods(bus.hist) if p < 260]
    record("%s TLOW 72 THIGH 32 SCL period, slot %d" % (name, slot), min(bits) >= 125, "%d..%d clk" % (min(bits), max(bits)))
    assert 125 <= min(bits) and sorted(bits)[len(bits) // 2] <= 150, sorted(bits)
    assert not i2c_violations(i2c_timing(bus.hist, rise=0, low_max=low_max("Fm", 0)), "Fm")


# ---------------------------------------------------------------- T6 stress for the family builds (test_sweep)
def stress_script(build, r):
    f = il.ten_first(0x2A5)
    x = r.getrandbits(8)
    if build == "TEN":
        return [("S",)] + W(f, 0xA5, x) + [("S",)] + W(f | 1) + [("R", 0), ("R", 0), ("R", 1), ("P",), ("S",)] + \
               W(f, 0x11) + [("S",)] + W(f | 1) + [("P",), ("S",)] + W(0, 6) + [("P",)]
    own = 0x84
    return [("S",)] + W(0, 6) + [("P",), ("S",)] + W(1) + [("S",)] + W(own | 1) + [("R", 0), ("R", 0), ("R", 1),
           ("P",), ("S",)] + W(own, x, x ^ 0x5A) + [("S",)] + W(own | 1) + [("R", 0), ("R", 1), ("P",), ("S",)] + \
           W(0x86, 1) + [("P",), ("S",)] + W(own, 3) + [("P",), ("S",)] + W(own, x, smbus_crc8([own, x])) + [("P",)]


def boot_live(img, ph, lines=(1, 1), pre=20):
    # Chip.boot clocks with every pad low: load first, let the real line levels in, then start at slot phase ph
    c = Chip()
    for e in c.eng:
        e.trace = True
    c.boot(img, run=False)
    uio = lines[0] << SCL | lines[1] << SDA
    simulate(c, pre, lambda t, ch: (8, uio))
    while c.slot != ph:
        c.step(8, uio)
    c.start(sorted(img.engines))
    return c, uio


class Flaky:
    # a bus model that also raises and drops GSTK (flag 5) at random, as i2c_busw.s would
    def __init__(self, t, c, r):
        self.t, self.c, self.r = t, c, r

    def __getattr__(self, a):
        return getattr(self.t, a)

    def step(self, t, scl, sda):
        if self.r.random() < (0.01 if self.c.sig >> 5 & 1 else 0.0003):
            self.c.sig ^= 1 << 5
        self.t.step(t, scl, sda)


def i2c_stress(name, img, ph, r):
    if name == "i2c_busw":
        c = boot_live(img, ph)[0]
    else:
        c = boot(img, ph)
    e = sorted(img.engines)[0]
    if name == "i2c_tgt":
        c.host_in[e] += [r.choice((0, 0, 1, r.getrandbits(8))) for _ in range(30)]
        th = r.choice((3, 8, 60))
        build = "TEN" if "TEN" in img.defs else "other"
        script = stress_script(build, r) * 2
        i2c_run(c, I2cControllerModel(script, th, th + 2), 40000, r.choice((0, 3)))
        return c
    if name == "i2c_ctrl":                                       # RECOV: stuck targets and plain transfers
        t = Stuck(r.choice((1, 3, 9, 12)), r.choice((2, 20)))
        c.host_in[e] += list(il.flat(il.recover() + il.write(0x50, [1], stop=True)))
        i2c_run(c, t, 20000, r.choice((0, 15)))
        t2 = I2cTargetModel(0x50, tx=[0x9C, 0x42], stretch={("wr", 1): r.choice((3, 3000))})
        c.host_in[e] += list(il.flat(il.recover() + il.write(0x50, [2]) + il.read(0x50, 2)))
        i2c_run(c, t2, 40000, r.choice((0, 15)))
        return c
    if name == "i2c_pec":
        t = SmbusTargetModel(0x5A, regs={1: [2, 3]}, corrupt=r.random() < 0.5,
                             stretch={("wr", r.randrange(6)): r.choice((3, 60000))})
        c.host_in[e] += list(il.flat((il.smbus_write(0x5A, [7, r.getrandbits(8)]) + il.smbus_read(0x5A, 1, 2)) * 3))
        i2c_run(c, Flaky(t, c, r) if "SMBT" in img.defs else t, 90000, r.choice((0, 15)))
        return c
    if name == "i2c_mc":
        bus = Bus([(c, [(SCL, SDA)])], [TwoTargets(tx_a=[r.getrandbits(8) for _ in range(40)]),
                  I2cMultiController([op_write(TB, [1, 2]), op_write(TA, [3])] * 6, r.choice((20, 45)), 65,
                                     join=r.choice((None, 3, 20)))], r.choice((0, 15)))
        for k in range(50000):
            if not c.host_in[e]:
                steps = r.choice((il.write(TA, [r.getrandbits(8)]), il.read(TA, 2, wdata=[1]), il.write(TB, [0])))
                c.host_in[e] += list(il.flat(il.mc(steps)))
            if r.random() < 0.0015:                              # GBUSY / GSTK as another engine would drive them
                c.sig ^= 1 << 4
            if c.sig >> 5 & 1:
                if r.random() < 0.01:
                    c.sig &= ~(1 << 5)
            elif r.random() < 0.0002:
                c.sig |= 1 << 5
            bus.step()
        return c
    if name == "i2c_busw":
        ed, t = [], c.cycle + 800                              # quiet start: the first free decision is reached
        lv = [1, 1]
        while t < c.cycle + 30000:
            k = r.randrange(2)
            lv[k] ^= 1
            ed.append((t, lv[0], lv[1]))
            t += r.choice((1, 2, 5, 20, 60, 300, 1100, 2500))
        cur = [(1, 1)]

        def inputs(t, ch):
            while ed and ed[0][0] <= t:
                cur[0] = ed.pop(0)[1:]
            return 8, cur[0][0] << SCL | cur[0][1] << SDA
        simulate(c, 31000, inputs)
        return c
    size = img.defs.get("SIZE", 256)
    if name == "i2c_eeprom":
        xfers = ee_script(size, 8, r.randrange(1000), 8, 3)[0]
    else:
        xfers = reg_script(img.defs.get("NREG", 64), img.defs.get("RO", 32), r.randrange(1000), 10)[0]
    th = r.choice((8, 45))
    m = I2cMultiController(xfers, th, th + 20)
    i2c_run(c, m, 90000, r.choice((0, 3)), done=m.done)
    return c


# ---------------------------------------------------------------- late host: no event may be dropped
def drip(c, bus, period, n, e=0, first=0, tail=3000):
    # a host that reads nothing for `first` clk, then one item from the engine's FIFO every `period` clk (n items)
    c.tx_block[e] = True
    bus.run(first)
    for _ in range(n):
        bus.run(period)
        got = len(c.host_out[e])
        c.tx_block[e] = False
        for _ in range(8):
            bus.step()
            if len(c.host_out[e]) > got:
                break
        c.tx_block[e] = True
    c.tx_block[e] = False
    bus.run(tail)


def stretch_later(t, nbytes, clk):
    # the model stretches once, in the written byte that follows `nbytes` received ones
    orig = t.received

    def received(b):
        ok = orig(b)
        if len(t.rx) == nbytes:
            t.stretch[("wr", 3)] = clk
        return ok
    t.received = received
    return t


def items_of(c, e=0):
    return [v if v & 0x100 == 0 else ("ev", v & 63) for _, v in c.host_out[e]]


@pytest.mark.parametrize("slot,period", [(0, 700), (2, 1500)])
def test_mc_done_and_lost_with_a_late_host(slot, period):
    # replies fill the FIFO before the event: STOP sent, arbitration lost (byte 2) and the retry all arrive
    for data, other in (([1], None), ([1, 0xF0], op_write(0x5A, [1, 0x70]))):
        c = mc_chip(slot=slot)
        t = I2cTargetModel(0x5A)
        h = il.McHost([il.write(0x5A, data), il.write(0x5A, [0x33])])
        models = [t] + ([Joiner([other], 45, 65, 3)] if other else [])
        c.tx_block[0] = True
        bus = Bus([(c, [(SCL, SDA)])], models, R_FM)
        bus.add_host(c, 0, h, start=3000)
        drip(c, bus, period, 10, first=20000, tail=20000)
        assert h.done() and h.errors == [] and h.lost == (1 if other else 0), (h.errors, h.lost, items_of(c))
        assert [len(r) for r in h.results] == [1 + len(data), 2] and released(c)
        clean(c)


@pytest.mark.parametrize("slot", [1, 3])
def test_mc_timeout_with_a_late_host(slot):
    # four reply bytes fill the FIFO, then the deadline passes
    c = mc_chip({"DEADLINE": 2000}, slot=slot)
    t = stretch_later(I2cTargetModel(0x5A), 1, 6000)
    c.tx_block[0] = True
    bus = Bus([(c, [(SCL, SDA)])], [t], R_FM)
    bus.run(3000)
    c.host_in[0] += list(il.flat(il.mc(il.write(0x5A, [1, 2, 3]))))
    bus.run(30000)
    assert released(c)
    drip(c, bus, 500, 6)
    assert items_of(c)[4:] == [("ev", il.EV_TIMEOUT)], items_of(c)
    clean(c)


@pytest.mark.parametrize("slot,gap", [(0, 20000), (3, 40000)])
def test_mc_stuck_between_flags_and_data(slot, gap):
    # the host is late between the two bytes of a step: one event, the step pairs stay aligned
    c = boot(mc_img(busw={"TTO_US": 200}), slot)
    t = I2cTargetModel(0x5A)
    bus = Bus([(c, [(SCL, SDA)])], [t], R_FM)
    bus.run(3000)
    steps = il.mc(il.write(0x5A, [0x61, 0x62]))
    c.host_in[0] += list(il.flat(steps[:1])) + [steps[1][0]]
    bus.run(gap)
    c.host_in[0] += [steps[1][1]] + list(il.flat(steps[2:]))
    bus.run(30000)
    assert events(c) == [il.EV_TIMEOUT] and released(c) and not c.host_in[0], events(c)
    c.host_out[0].clear()
    c.host_in[0] += list(il.flat(il.mc(il.write(0x5A, [0x77]))))
    bus.run(60000)
    assert il.parse([v for _, v in c.host_out[0]]) == ([(0xB4, 0), (0x77, 0)], [il.EV_DONE]) and t.rx[-1] == 0x77
    clean(c)


def test_mc_host_retries_are_per_transaction():
    h = il.McHost([il.write(1, [1])] * 3, retries=2)
    h.feed([])
    for _ in range(3):
        h.feed([0x100 | il.EV_ARBITRATION])
        h.feed([0x100 | il.EV_ARBITRATION])
        h.feed([0, 0, 0, 0, 0x100 | il.EV_DONE])
    assert h.done() and len(h.results) == 3 and h.errors == [] and h.lost == 6
    h = il.McHost([il.write(1, [1])], retries=2)
    h.feed([])
    for _ in range(3):
        h.feed([0x100 | il.EV_ARBITRATION])
    assert h.done() and h.errors == [il.EV_ARBITRATION] and h.lost == 2


@pytest.mark.parametrize("thigh", [30, 60])
def test_reference_controller_notices_a_lost_stop(thigh):
    # the model itself: its STOP against another controller's 0 bit is a loss, the other message stays whole
    a = I2cMultiController([op_write(TA, [0x11])], 45, 65)
    b = I2cMultiController([op_write(TA, [0x11, 0x00, 0x22])], thigh, 65, join=3)
    t = I2cTargetModel(TA)
    ls, ld, mon = I2cLine(R_FM), I2cLine(R_FM), I2cMonitor()
    for n in range(60000):
        scl = ls.update(n, not (a.scl_rel and b.scl_rel and t.scl_rel))
        sda = ld.update(n, not (a.sda_rel and b.sda_rel and t.sda_rel))
        for m in (a, b, t, mon):
            m.step(n, scl, sda)
    assert a.done() and b.done() and a.lost == [(0, 2, "P")] and b.lost == [], (a.lost, b.lost)
    assert i2c_transfers(mon) == [expected(op_write(TA, [0x11, 0x00, 0x22]), []),
                                  expected(op_write(TA, [0x11]), [])]


@pytest.mark.parametrize("slot,period", [(0, 700), (1, 1500), (2, 2500)])
def test_pec_verdict_with_a_late_host(slot, period):
    c = boot(prog("i2c_pec", TLOW=72, THIGH=32), slot)
    t = SmbusTargetModel(0x5A, regs={7: [1, 2]})
    c.tx_block[0] = True
    bus = Bus([(c, [(SCL, SDA)])], [t], R_FM)
    bus.run(3000)
    c.host_in[0] += list(il.flat(il.smbus_read(0x5A, 7, 2) + il.smbus_read(0x5A, 7, 2)))
    drip(c, bus, period, 12, first=20000, tail=15000)
    words, ev = il.parse_pec([v for _, v in c.host_out[0]])
    assert ev == [il.EV_PEC_GOOD] * 2 and len(words) == 12, (words, ev)
    clean(c)


def test_pec_timeout_with_a_late_host():
    c = boot(prog("i2c_pec", TLOW=72, THIGH=32, DEADLINE=2000), 2)
    t = stretch_later(SmbusTargetModel(0x5A, regs={1: [2]}), 1, 6000)
    c.tx_block[0] = True
    bus = Bus([(c, [(SCL, SDA)])], [t], R_FM)
    bus.run(3000)
    c.host_in[0] += list(il.flat(il.smbus_write(0x5A, [1, 2, 3])[:3]))
    bus.run(30000)
    assert released(c)
    drip(c, bus, 500, 8)
    assert items_of(c)[4:] == [("ev", il.EV_TIMEOUT)], items_of(c)
    clean(c)


@pytest.mark.parametrize("slot,period", [(0, 700), (1, 1500), (3, 2500)])
def test_pec_target_verdict_with_a_late_host(slot, period):
    msg = [0x84, 1, 2]
    good, bad = msg + [smbus_crc8(msg)], msg + [smbus_crc8(msg) ^ 1]
    c = boot(prog("i2c_tgt", PEC=1), slot)
    m = I2cMultiController([W(*good), W(*bad)], 45, 65, start=3000, tbuf=30000)
    c.tx_block[0] = True
    bus = Bus([(c, [(SCL, SDA)])], [m], R_FM)
    drip(c, bus, period, 5, first=45000)                    # both verdicts find the FIFO full
    c.tx_block[0] = True
    bus.run(100000, lambda: len(m.results) == 2)
    drip(c, bus, period, 5)
    assert items_of(c) == good + [("ev", 1)] + bad + [("ev", 2)], items_of(c)
    clean(c)


@pytest.mark.parametrize("slot", [0, 2])
def test_pec_target_busy_while_the_verdict_waits(slot):
    # FIFO full at STOP: the next message is not acknowledged, the verdict is kept, the one after is served
    msg = [0x84, 1, 2]
    good = msg + [smbus_crc8(msg)]
    c = boot(prog("i2c_tgt", PEC=1), slot)
    c.tx_block[0] = True
    m = I2cMultiController([W(*good), W(*good)], 45, 65, start=3000)
    bus = Bus([(c, [(SCL, SDA)])], [m], R_FM)
    bus.run(60000, m.done)
    assert [a for _, a in m.results[0]] == [0] * 4 and [a for _, a in m.results[1]] == [1] * 4, m.results
    c.tx_block[0] = False
    bus.run(200)
    m2 = I2cMultiController([W(*good)], 45, 65, start=c.cycle + 100)
    bus.models = [m2]
    bus.run(60000, m2.done)
    assert [a for _, a in m2.results[0]] == [0] * 4 and items_of(c) == (good + [("ev", 1)]) * 2, items_of(c)
    clean(c)


@pytest.mark.parametrize("slot,rise", [(s, r) for s in range(4) for r in (0, R_FM)])
def test_pec_target_back_to_back_at_tbuf(slot, rise):
    # tBUF 65 clk (1.3 us) between messages: every one is acknowledged and gets its verdict
    msg = [0x84, 7]
    good = msg + [smbus_crc8(msg)]
    r = [0x84, 3, 0x85, 0x5C]
    xfers = [W(*good)] * 3 + [W(0x84, 3) + [("S",)] + W(0x85) + [("R", 0), ("R", 1)], W(*good)]
    c, m, mon, hist, drv = um_session(prog("i2c_tgt", PEC=1), xfers, dict(thigh=45, tlow=65, rise=rise),
                                      il.target_read([0x5C]), slot)
    assert all(a == 0 for res in m.results[:3] + m.results[4:] for _, a in res), m.results
    assert [b for b, _ in m.results[3]] == r + [smbus_crc8(r)], m.results[3]
    assert items_of(c) == (good + [("ev", 1)]) * 3 + [0x84, 3, 0x85] + good + [("ev", 1)], items_of(c)
    timing_ok(hist, "Fm", rise, stretched=True, low=67 + rise)
    clean(c)


def pec_xfer(c, ops):
    m = I2cMultiController([ops], 45, 65, start=c.cycle + 100)
    bus = Bus([(c, [(SCL, SDA)])], [m], R_FM)
    bus.run(60000, m.done)
    assert m.done()
    return m.results[0]


def abandon(c, ops):
    # a controller that stops in the middle of a message and releases the bus without STOP
    m = I2cControllerModel([("S",)] + ops, 45, 65)
    i2c_run(c, m, 20000, R_FM, done=m.done)


@pytest.mark.parametrize("slot,defs", [(0, {}), (1, {"GC": 1}), (3, {})])
def test_pec_target_after_an_abandoned_message(slot, defs):
    msg = [0x84, 1, 2]
    good = msg + [smbus_crc8(msg)]
    c = boot(prog("i2c_tgt", PEC=1, **defs), slot)
    abandon(c, W(0x84, 9))
    pec_xfer(c, W(*good))
    assert items_of(c) == [0x84, 9] + good + [("ev", 1)], items_of(c)
    abandon(c, W(0x84, 9, 8))
    c.host_in[0] += list(il.target_read([0x42]))
    got = pec_xfer(c, W(0x84, 3) + [("S",)] + W(0x85) + [("R", 0), ("R", 1)])
    assert [b for b, _ in got][-2:] == [0x42, smbus_crc8([0x84, 3, 0x85, 0x42])], got
    # an abandoned message to us, then one to another device: the CRC starts again with ours
    abandon(c, W(0x84, 9))
    pec_xfer(c, W(0x20, 1))
    c.host_in[0] += list(il.target_read([0x17]))
    got = pec_xfer(c, W(0x85) + [("R", 0), ("R", 1)])
    assert [b for b, _ in got] == [0x85, 0x17, smbus_crc8([0x85, 0x17])], got
    # the one case left (headers): abandoned, then directly a read; wrong PEC once, the next message is right
    abandon(c, W(0x84, 9))
    c.host_in[0] += list(il.target_read([0x17]))
    got = pec_xfer(c, W(0x85) + [("R", 0), ("R", 1)])
    assert [b for b, _ in got][2] != smbus_crc8([0x85, 0x17])
    c.host_out[0].clear()
    pec_xfer(c, W(*good))
    assert items_of(c) == good + [("ev", 1)]
    clean(c)


class Hold:
    scl_rel = sda_rel = 1

    def step(self, t, scl, sda):
        pass


def smbt_img(tto=200):
    txt = [("i2c_pec.s", {"TLOW": 72, "THIGH": 32, "SMBT": 1}), ("i2c_busw.s", {"TTO_US": tto})]
    return Assembler([(n, open(os.path.join(PROG, n)).read()) for n, d in txt],
                     {"%s:%s" % (n, k): str(v) for n, d in txt for k, v in d.items()}).run()


@pytest.mark.parametrize("slot", [0, 3])
def test_pec_smbt_steps_on_a_stuck_bus(slot):
    # SMBT = 1: every step sent while the bus is still stuck is answered with event 3, nothing stays driven
    d = Hold()
    c = boot(smbt_img(), slot)
    bus = Bus([(c, [(SCL, SDA)])], [d], R_FM)
    bus.run(4000)
    d.scl_rel = 0
    bus.run(100)
    steps = il.smbus_write(0x5A, [1])
    for k in (1, 2):
        c.host_in[0] += list(il.flat(steps))
        bus.run(30000)
        assert events(c) == [il.EV_TIMEOUT] * 3 * k and not c.host_in[0] and released(c), (k, events(c))
    t = SmbusTargetModel(0x5A, regs={1: [2]})
    bus.models = [t]
    bus.run(3000)
    c.host_out[0].clear()
    c.host_in[0] += list(il.flat(il.smbus_read(0x5A, 1, 1)))
    bus.run(30000)
    assert il.parse_pec([v for _, v in c.host_out[0]])[1] == [il.EV_PEC_GOOD], items_of(c)
    clean(c)


@pytest.mark.parametrize("slot", [1, 2])
def test_pec_smbt_stuck_between_flags_and_data(slot):
    c = boot(smbt_img(), slot)
    t = SmbusTargetModel(0x5A, regs={1: [2]})
    bus = Bus([(c, [(SCL, SDA)])], [t], R_FM)
    bus.run(3000)
    steps = il.smbus_write(0x5A, [1, 2])
    c.host_in[0] += list(il.flat(steps[:1])) + [steps[1][0]]
    bus.run(30000)
    c.host_in[0] += [steps[1][1]]
    bus.run(10000)
    assert events(c) == [il.EV_TIMEOUT] and released(c) and not c.host_in[0], items_of(c)
    c.host_out[0].clear()
    c.host_in[0] += list(il.flat(il.stop() + il.smbus_read(0x5A, 1, 1)))      # STOP: the target ends the old message
    bus.run(30000)
    assert il.parse_pec([v for _, v in c.host_out[0]])[1] == [il.EV_PEC_GOOD], items_of(c)
    clean(c)


def test_parse_pec_drops_half_a_reply_at_a_timeout():
    t = 0x100 | il.EV_TIMEOUT
    assert il.parse_pec([0xB4, 0, 0x01, t, 0xB4, 0, t]) == ([(0xB4, 0), (0xB4, 0)], [il.EV_TIMEOUT] * 2)


@pytest.mark.parametrize("slot", [0, 2])
def test_recover_report_with_a_late_host(slot):
    c = boot(prog("i2c_ctrl", RECOV=1, TLOW=72, THIGH=32, DEADLINE=2000), slot)
    t = I2cTargetModel(0x50)
    c.tx_block[0] = True
    bus = Bus([(c, [(SCL, SDA)])], [t], R_FM)
    bus.run(200)
    c.host_in[0] += list(il.flat(il.write(0x50, [1]) + il.recover()))
    bus.run(30000)
    drip(c, bus, 700, 6)
    assert items_of(c)[4:] == [("ev", il.EV_RECOVERED)], items_of(c)
    clean(c)


# ---------------------------------------------------------------- two 10-bit targets; personalities in one image
def two_ten():
    srcs, defs = [], {}
    for name, d, pads in (("a.s", dict(TEN=1, ADDR=0x2A5), None), ("b.s", dict(TEN=1, ADDR=0x2A6, ENG=1, ORG=224),
                                                                    PADS2)):
        txt = open(os.path.join(PROG, "i2c_tgt.s")).read()
        srcs.append((name, move_pads(txt, *pads) if pads else txt))
        defs.update({"%s:%s" % (name, k): str(v) for k, v in d.items()})
    return Assembler(srcs, defs).run()


@pytest.mark.parametrize("slot", [0, 3])
def test_two_ten_targets_on_one_bus(slot):
    f = il.ten_first(0x2A5)
    c = boot(two_ten(), slot)
    m = I2cMultiController([W(f, 0xA5) + [("S",)] + W(f | 1) + [("R", 1)]], 45, 65)
    bus = Bus([(c, [(SCL, SDA), PADS2])], [m], R_FM)
    bus.run(200)
    c.host_in[0] += [0xFF]
    c.host_in[1] += [0x00]
    bus.run(60000, m.done)
    assert m.results == [[(f, 0), (0xA5, 0), (f | 1, 0), (0xFF, 1)]], m.results
    assert c.host_bytes(0) == [f, 0xA5, f | 1] and c.host_bytes(1) == [] and not c.rx[1].empty()


def test_two_ten_targets_on_two_buses():
    # traffic on B's bus does not end A's selection
    f = il.ten_first(0x2A5)
    c = boot(two_ten(), 1)
    m = I2cMultiController([W(f, 0xA5, *[0x20] * 6) + [("S",)] + W(f | 1) + [("R", 1)]], 45, 65)
    m2 = I2cMultiController([W(0x30, 1)], 45, 65, start=2600)
    ls = [I2cLine(R_FM) for _ in range(4)]
    c.host_in[0] += [0x5A]
    for _ in range(60000):
        t = c.cycle
        lv = [ls[i].update(t, low(c, pad) or not getattr(mm, attr))
              for i, (pad, mm, attr) in enumerate(((SCL, m, "scl_rel"), (SDA, m, "sda_rel"), (PADS2[0], m2, "scl_rel"),
                                                   (PADS2[1], m2, "sda_rel")))]
        c.step(8, lv[0] << SCL | lv[1] << SDA | lv[2] << PADS2[0] | lv[3] << PADS2[1])
        m.step(t, lv[0], lv[1])
        m2.step(t, lv[2], lv[3])
        if m.done() and m2.done():
            break
    assert m.results[0][-2:] == [(f | 1, 0), (0x5A, 1)], m.results


def pair_img(eeprom, regs):
    srcs, defs = [], {}
    for name, d, pads in (("i2c_eeprom", eeprom, None), ("i2c_regs", regs, PADS2)):
        txt = open(os.path.join(PROG, name + ".s")).read()
        srcs.append((name + ".s", move_pads(txt, *pads) if pads else txt))
        defs.update({"%s.s:%s" % (name, k): str(v) for k, v in d.items()})
    return Assembler(srcs, defs).run()


def test_eeprom_and_register_map_in_one_image():
    # the -D set of MEMMAP.md; with the defaults the two data regions collide
    with pytest.raises(Exception, match="reserved"):
        pair_img({}, {"ENG": 1, "ORG": 104})
    img = pair_img({"SIZE": 128, "TWR_US": 100}, {"ENG": 1, "ORG": 104, "TOP": 286})
    lo = {n: min(a for a, v in img.reserved.items() if v[0].endswith(n + ".s")) for n in ("i2c_eeprom", "i2c_regs")}
    assert lo == {"i2c_eeprom": il.eeprom_base(128), "i2c_regs": il.regs_base(64, 286)}, lo
    assert max(img.words) < min(lo.values())
    c = boot(img, 0)
    c.mem[il.eeprom_base(128) + 3] = 0x3E
    c.mem[il.regs_base(64, 286) + 3] = 0x6C
    ma = I2cMultiController([W(DEV, 3) + [("S",)] + W(DEV | 1) + [("R", 1)]], 45, 65, start=3000)
    mb = I2cMultiController([W(0x90, 3) + [("S",)] + W(0x91) + [("R", 1)]], 45, 65, start=3000)
    ba = Bus([(c, [(SCL, SDA)])], [ma], R_FM)
    ls = [I2cLine(R_FM) for _ in range(4)]
    for _ in range(60000):
        t = c.cycle
        lv = [ls[i].update(t, low(c, pad) or not getattr(mm, attr))
              for i, (pad, mm, attr) in enumerate(((SCL, ma, "scl_rel"), (SDA, ma, "sda_rel"),
                                                   (PADS2[0], mb, "scl_rel"), (PADS2[1], mb, "sda_rel")))]
        c.step(8, lv[0] << SCL | lv[1] << SDA | lv[2] << PADS2[0] | lv[3] << PADS2[1])
        ma.step(t, lv[0], lv[1])
        mb.step(t, lv[2], lv[3])
        if ma.done() and mb.done():
            break
    assert ma.results[0][-1] == (0x3E, 1) and mb.results[0][-1] == (0x6C, 1), (ma.results, mb.results)
