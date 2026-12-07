# 11.7 Profibus-DP UART layer: uart_frm.s / uart_gap.s presets (host/f11_layers.py) against the line rules.
import os
import random
import sys
import pytest
from harness import ROOT, prog, simulate
from f11_models import pb_line
from test_uart_family import Seg, assemble_two, boot, bytes_of, frm_run, line_items, line_of

sys.path.insert(0, os.path.join(ROOT, "host"))
import f11_layers as fl                                              # noqa: E402


def test_host_vectors():
    assert fl.pb_sd1(5, 2, 0x49) == [0x10, 5, 2, 0x49, 0x50, 0x16]
    assert fl.pb_sd2(0x88, 0x82, 0x6D, [0x3E, 0x3C]) == [0x68, 5, 5, 0x68, 0x88, 0x82, 0x6D, 0x3E, 0x3C, 0xF1, 0x16]
    assert len(fl.pb_sd3(1, 2, 3, range(8))) == 14 and fl.pb_token(3, 2) == [0xDC, 3, 2]
    for bad in (lambda: fl.pb_sd2(1, 2, 3, []), lambda: fl.pb_sd2(1, 2, 3, [0] * 247),
                lambda: fl.pb_sd3(1, 2, 3, [0] * 7)):
        with pytest.raises(ValueError):
            bad()


def telegrams(r, big=False):
    n = 246 if big else r.randint(1, 12)
    return [fl.pb_sd1(5, 2, 0x49), fl.pb_sd2(8, 2, 0x7D, [r.getrandbits(8) for _ in range(n)]),
            fl.pb_token(3, 2), fl.pb_sd3(9, 2, 0x5D, [r.getrandbits(8) for _ in range(8)]), [fl.PB_SC]]


@pytest.mark.parametrize("baud,slot,big", [(1500000, 0, True), (1500000, 3, False), (500000, 1, False),
                                           (187500, 2, False)])
def test_master_tx(baud, slot, big):
    # SYN time inside every request, no gap in a telegram, DE around it
    tgs = telegrams(random.Random(baud + slot), big)
    bit = 50e6 / baud
    c, tx, de = frm_run([(0, t) for t in tgs], slot, **fl.pb_tx_defs(baud))
    got = pb_line(line_items(tx, bit, 8, 1), bit)
    assert [g[2] for g in got] == tgs
    assert all(g[0] is None or g[0] >= 33 for g in got), [g[0] for g in got]
    for k, g in enumerate(got):
        assert 33 * bit <= g[1] - de[2 * k][0] <= 35 * bit
        end = g[1] + 11 * bit * len(tgs[k])
        assert -2 <= de[2 * k + 1][0] - end <= 12, de[2 * k + 1][0] - end


def test_master_tx_late_host_breaks_the_telegram():
    # the rule needs a host that keeps up: one late byte is a gap the line checker rejects
    tg = fl.pb_sd1(5, 2, 0x49)
    c, tx, de = frm_run([(0, tg)], 0, late={(0, 3): 3000}, **fl.pb_tx_defs(1500000))
    with pytest.raises(AssertionError, match="gap inside"):
        pb_line(line_items(tx, 50e6 / 1500000, 8, 1), 50e6 / 1500000)


def rx_run(baud, slot, rate, items, tail=40):
    # items: (telegram, idle before it in bit times, {index: kwargs for Seg.char})
    bit = 50e6 / baud
    c = boot(prog("uart_gap", **fl.pb_rx_defs(baud)), slot)
    simulate(c, 40)
    s = Seg(bit, c.cycle + 100, parity=1, rate=rate)
    for tg, idle, kw in items:
        for k, v in enumerate(tg):
            a = dict(kw.get(k, {}))
            s.char(v, gap=idle if k == 0 else a.pop("gap", 0), **a)
    simulate(c, int(s.t - c.cycle + tail * bit), lambda t, ch: (8 | s.level(t) << 7, 0xFF))
    assert c.eng[1].ovr == 0 and not c.eng[1].trap
    return fl.PbRx().feed(bytes_of(c, 1))


@pytest.mark.parametrize("baud,slot,rate", [(1500000, 0, 0.985), (1500000, 1, 1.015), (500000, 2, 1.0),
                                            (187500, 3, 1.01)])
def test_rx_delimiting(baud, slot, rate):
    r = random.Random(slot)
    tgs = telegrams(r)
    idle = [0, 33, 11, 36, 15]                       # SYN before 2 and 4; 3 and 5 are quick replies
    got = rx_run(baud, slot, rate, [(t, i, {}) for t, i in zip(tgs, idle)])
    assert [g[0] for g in got] == [True, True, False, True, False], got
    assert [g[1][0] for g in got] == ["SD1", "SD2", "SD4", "SD3", "SC"], got
    assert got[0][1] == ("SD1", 5, 2, 0x49, []) and got[1][1][4] == tgs[1][7:-2] and got[2][1] == ("SD4", 3, 2)


@pytest.mark.parametrize("baud,slot", [(1500000, 2), (500000, 0)])
def test_rx_errors(baud, slot):
    sd2 = fl.pb_sd2(8, 2, 0x7D, [1, 2, 3])
    bad_fcs = sd2[:-2] + [sd2[-2] ^ 1, 0x16]
    bad_ed = sd2[:-1] + [0x17]
    good = fl.pb_sd1(5, 2, 0x49)
    items = [(bad_fcs, 0, {}), (bad_ed, 40, {}), (sd2, 40, {3: {"bad_par": True}}), (sd2, 40, {9: {"bad_par": True}}),
             (sd2, 40, {5: {"bad_stop": True}}), (sd2, 40, {6: {"gap": 5}}), (sd2[:7], 40, {}), ([0x42, 1, 2], 40, {}),
             (good, 40, {})]
    got = rx_run(baud, slot, 1.0, items)
    assert [g[1][1] if g[1][0] == "error" else g[1][0] for g in got] == [
        "FCS", "ED", "parity", "parity", "framing", "gap", "short", "start delimiter", "SD1"], got
    assert got[-1][0]


@pytest.mark.parametrize("last", [{"bad_par": True}, {"bad_stop": True}])
@pytest.mark.parametrize("tg", [fl.pb_token(3, 2), [fl.PB_SC]])
def test_rx_error_on_the_last_character_in_a_later_feed(tg, last):
    # the host reads the stream one item at a time: no good telegram first and the error after it
    bit = 50e6 / 1500000
    c = boot(prog("uart_gap", **fl.pb_rx_defs(1500000)), 0)
    simulate(c, 40)
    s = Seg(bit, c.cycle + 100, parity=1)
    for k, v in enumerate(tg):
        s.char(v, **(last if k == len(tg) - 1 else {}))
    for k, v in enumerate(tg):
        s.char(v, gap=40 if k == 0 else 0)
    simulate(c, int(s.t - c.cycle + 40 * bit), lambda t, ch: (8 | s.level(t) << 7, 0xFF))
    rx, got = fl.PbRx(), []
    for x in bytes_of(c, 1):
        got += rx.feed([x])
    why = "parity" if "bad_par" in last else "framing"
    assert [g[1][0] if g[1][0] != "error" else g[1][1] for g in got] == [why, "SD4" if len(tg) == 3 else "SC"], got


@pytest.mark.parametrize("baud,slot", [(1500000, 1), (500000, 3), (187500, 0)])
def test_responder_station_delay(baud, slot):
    # the host answers the moment the telegram is complete: T_SDR >= 11 bit by LEAD, and close to it
    bit = 50e6 / baud
    tx_d, rx_d = fl.pb_tx_defs(baud, master=False), fl.pb_rx_defs(baud)
    c = boot(assemble_two("uart_frm", "uart_gap", tx_d, rx_d), slot)
    simulate(c, 40)
    s = Seg(bit, c.cycle + 100, parity=1)
    req = fl.pb_sd2(8, 2, 0x7D, [1, 2, 3, 4])
    for v in req:
        s.char(v)
    rsp = fl.pb_sd2(2, 8, 0x08, [9, 8, 7])
    rx, st = fl.PbRx(), {"n": 0, "got": []}

    def f(t, ch):
        new = bytes_of(ch, 1)[st["n"]:]
        if new:
            st["n"] += len(new)
            for syn, tg in rx.feed(new):
                st["got"].append((tg, ch.cycle))
                ch.host_in[0] += fl.pb_send(rsp)
        return 8 | s.level(t) << 7, 0xFF
    simulate(c, int(s.t - c.cycle + 60 * bit + 11 * bit * len(rsp)), f)
    assert st["got"][0][0][:4] == ("SD2", 8, 2, 0x7D)
    out = pb_line(line_items(line_of(c), bit, 8, 1), bit)
    assert [o[2] for o in out] == [rsp]
    tsdr = (out[0][1] - s.ends[-1]) / bit
    known = (st["got"][0][1] - s.ends[-1]) / bit
    assert 11 <= tsdr <= 13 and -1.6 <= known <= -1.0, (tsdr, known)
    assert tsdr < fl.PB_MAX_TSDR[baud]


@pytest.mark.parametrize("baud", sorted(fl.PB_MAX_TSDR))
def test_every_standard_baud_assembles(baud):
    # the words of the matrix row, and the receive thresholds within 2 % of the bit times asked for
    rx = fl.pb_rx_defs(baud)
    assert len(prog("uart_gap", **rx).words) == 51 and len(prog("uart_frm", **fl.pb_tx_defs(baud)).words) == 34
    assert assemble_two("uart_frm", "uart_gap", fl.pb_tx_defs(baud), rx).words
    assert abs(rx["C35"] / (30 * 50e6 / baud) - 1) < 0.02
