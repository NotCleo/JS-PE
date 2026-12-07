# 11.2 SWIM host swim.s against a SWIM target model on the wire.
import os
import sys
import pytest
from harness import ROOT, prog, simulate
from f11_models import SwimDevice
from test_uart_family import boot, bytes_of

sys.path.insert(0, os.path.join(ROOT, "host"))
import f11_layers as fl                                              # noqa: E402

ENT = {"TOUS": 1300}


def start(slot=0, dev=None, **defs):
    c = boot(prog("swim", **defs), slot)
    simulate(c, 30)
    return c, dev


def xfer(c, d, rec, limit=60000, e=0):
    # run until the record's closing event (4 = parity retry is not closing)
    n = len(bytes_of(c, e))
    c.host_in[e] += rec

    def done(ch):
        return any(isinstance(x, tuple) and x[1] != 4 for x in bytes_of(ch, e)[n:])
    assert simulate(c, limit, d.inputs, until=done), (rec, bytes_of(c, e)[n:], d.violations, d.cmds)
    simulate(c, 600, d.inputs)
    assert not c.eng[0].trap and not c.eng[0].ovr and not c.host_in[0]
    return bytes_of(c, e)[n:]


def test_entry_sequence_and_sync():
    d = SwimDevice()
    c, _ = start(1, d, **ENT)
    got = xfer(c, d, fl.SWIM_ENTRY, limit=400000)
    assert d.entered and got[-1] == ("ev", 1) and abs(fl.swim_sync_clocks(got) - 800) <= 8, (got, d.lows)
    lows = [x[1] for x in d.lows]
    assert lows[0] >= 16 and all(abs(x - 500) < 1 for x in lows[1:5]) and all(abs(x - 250) < 1 for x in lows[5:])
    highs = [(b[0] - a[0]) / 50 - a[1] for a, b in zip(d.lows, d.lows[1:])]
    assert all(abs(x - 500) < 1 for x in highs[:4]) and all(abs(x - 250) < 1 for x in highs[4:]), highs
    assert not c.uio_oe >> 4 & 1


def test_entry_without_target():
    d = SwimDevice()
    d.mute = True
    c, _ = start(0, d, **ENT)
    assert xfer(c, d, fl.SWIM_ENTRY, limit=400000) == [("ev", 3)]


@pytest.mark.parametrize("hs,slot,rate,ack_delay,gap", [(0, 0, 1.0, 0.0, 0.5), (0, 1, 1.05, 2.0, 4.0),
                                                        (0, 2, 0.95, 20.0, 40.0), (0, 3, 1.0, 1.0, 0.0),
                                                        (1, 0, 1.0, 0.5, 1.0), (1, 2, 0.95, 2.0, 2.0),
                                                        (1, 3, 1.05, 4.0, 6.0)])
def test_srst_wotf_rotf(hs, slot, rate, ack_delay, gap):
    d = SwimDevice(hs=bool(hs), entered=True, rate=rate, ack_delay=ack_delay, gap=gap)
    c, _ = start(slot, d, HS=hs)
    assert xfer(c, d, fl.swim_srst()) == [("ev", 1)] and d.resets == 1
    data = [0x00, 0xFF, 0x55, 0xA3, 0x1B, 0x80, 0x01]
    assert xfer(c, d, fl.swim_wotf(0x00F123, data)) == [("ev", 1)]
    assert [d.mem[0x00F123 + k] for k in range(7)] == data
    assert xfer(c, d, fl.swim_rotf(0x00F123, 7)) == data + [("ev", 1)]
    assert d.cmds == [0, 2, 1] and not d.violations, d.violations
    sw = 6.25
    ones = [n * d.sw / sw for b, n, _ in d.widths if b]
    zeros = [n * d.sw / sw for b, n, _ in d.widths if not b]
    assert all(1.9 <= x <= 2.1 for x in ones), set(ones)
    assert all(abs(x - (8 if hs else 20)) <= 0.2 for x in zeros), set(zeros)
    f = [w[2] for w in d.widths]
    per = [b - a for a, b in zip(f, f[1:]) if b - a < 1.5 * (10 if hs else 22) * sw]
    assert per and all(abs(x - (10 if hs else 22) * sw) <= (8 if hs else 3) for x in per), sorted(set(per))


def comm_reset(c, d):
    # both ends may be low during it (open drain); nothing else may be wrong, and nothing after it
    n, k = len(d.violations), d.comm_resets
    got = xfer(c, d, fl.SWIM_RESET)
    assert got[-1] == ("ev", 1) and abs(fl.swim_sync_clocks(got) - 800) <= 8 and d.comm_resets == k + 1, got
    assert all(v[0] == "both drive" for v in d.violations[n:]), d.violations[n:]
    del d.violations[n:]


def test_comm_reset_without_target():
    d = SwimDevice(entered=True)
    c, _ = start(0, d)
    d.mute = True
    assert xfer(c, d, fl.SWIM_RESET) == [("ev", 3)] and not c.uio_oe >> 4 & 1


@pytest.mark.parametrize("hs,slot", [(0, 1), (1, 1)])
def test_nack_resend_and_limit(hs, slot):
    d = SwimDevice(hs=bool(hs), entered=True)
    c, _ = start(slot, d, HS=hs)
    d.nack = 3
    assert xfer(c, d, fl.swim_wotf(0x10, [7, 8])) == [("ev", 1)] and [d.mem[0x10], d.mem[0x11]] == [7, 8]
    d.nack = 5                                                        # NRETRY = 4: the fifth NACK gives up
    assert xfer(c, d, fl.swim_wotf(0x20, [1, 2, 3])) == [("ev", 2)] and 0x20 not in d.mem
    assert not d.violations, d.violations
    d.nack = 0
    comm_reset(c, d)                                                  # the target still waits for frame 1
    assert xfer(c, d, fl.swim_srst()) == [("ev", 1)] and d.resets == 1


@pytest.mark.parametrize("hs,slot", [(0, 2), (1, 0)])
def test_reply_parity_error(hs, slot):
    d = SwimDevice(hs=bool(hs), entered=True, mem={0: 0x12, 1: 0x34, 2: 0x56})
    c, _ = start(slot, d, HS=hs)
    d.badpar = 2
    assert xfer(c, d, fl.swim_rotf(0, 3)) == [("ev", 4), ("ev", 4), 0x12, 0x34, 0x56, ("ev", 1)]
    assert not d.violations, d.violations
    d.badpar = 5
    assert xfer(c, d, fl.swim_rotf(0, 3)) == [("ev", 4)] * 5 + [("ev", 2)]
    d.badpar = 0                                                      # the target is still resending byte 0
    comm_reset(c, d)
    assert xfer(c, d, fl.swim_srst()) == [("ev", 1)] and d.resets == 1
    assert xfer(c, d, fl.swim_rotf(0, 3)) == [0x12, 0x34, 0x56, ("ev", 1)]


def test_silent_target_and_slow_host():
    d = SwimDevice(entered=True)
    c, _ = start(0, d)
    d.mute = True
    assert xfer(c, d, fl.swim_wotf(0, [1, 2, 3]), limit=80000) == [("ev", 3)] and not c.host_in[0]
    d.mute = False
    comm_reset(c, d)
    rec = fl.swim_wotf(0x30, [9, 10])
    c.host_in[0] += rec[:3]
    simulate(c, 20000, d.inputs)
    assert xfer(c, d, rec[3:]) == [("ev", 1)] and d.mem[0x30] == 9 and not d.violations


def test_reply_without_header():
    d = SwimDevice(entered=True, mem={0: 0x42})
    c, _ = start(1, d)
    d.badhdr = 1
    assert xfer(c, d, fl.swim_rotf(0, 1)) == [("ev", 5)]


def test_host_records():
    assert fl.SWIM_ENTRY == [0, 8] and fl.SWIM_RESET == [0, 0]
    assert fl.swim_srst() == [1, 0, 0] and fl.swim_rotf(0x012345, 2) == [5, 1, 2, 1, 0x23, 0x45, 2]
    assert fl.swim_wotf(0x7F80, [1]) == [6, 2, 1, 0, 0x7F, 0x80, 1, 0]
    for bad in (lambda: fl.swim_rotf(0, 0), lambda: fl.swim_wotf(0, [0] * 251)):
        with pytest.raises(ValueError):
            bad()
