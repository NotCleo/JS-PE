# I2C options (PROTOCOL_MATRIX 10, items 7.1-7.9; docs/spec/programs/i2c_options_design.md) against reference models.
import os
import sys

import pytest

from harness import ROOT, prog, boot, record
from models import (I2cLine, I2cMonitor, I2cControllerModel, I2cTargetModel, I2cTarget10Model, I2cMultiController,
                    i2c_timing, i2c_violations)
from test_i2c import i2c_run, tgt_session, ctrl_session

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


def low_max(mode):
    # tVD;DAT applies to unstretched low phases only (a controller waiting for its host holds SCL longer)
    return 650 if mode == "Sm" else 160


def timing_ok(hist, mode, rise, stretched=False):
    bad = i2c_violations(i2c_timing(hist, rise=rise, low_max=low_max(mode) if stretched else None), mode)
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
    assert not i2c_violations(i2c_timing(hist, rise=rise, low_max=low_max(mode)), mode)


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
                                           (3, {"GC": 1}, FM), (3, {"TEN": 1, "GC": 1, "ADDR": 0x001}, SM)])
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
    assert not i2c_violations(i2c_timing(hist, rise=rise, low_max=low_max(mode)), mode)


def test_host_step_ranges():
    for bad in (lambda: il.write(128, []), lambda: il.write(1024, [], ten=True), lambda: il.read(1, 0)):
        with pytest.raises(ValueError):
            bad()
