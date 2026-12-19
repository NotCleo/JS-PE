# 11.1 UPDI: uart_hd.s presets (STOP2, BRKU) as programmer and as target emulator, host/f11_layers.py.
import os
import re
import sys
import pytest
from harness import ROOT, PROG, prog, simulate, assemble
from f11_models import UpdiDevice
from test_uart_family import boot, bytes_of

sys.path.insert(0, os.path.join(ROOT, "host"))
import f11_layers as fl                                              # noqa: E402


def xfer(c, dev, rec, want, e=0, limit=400):
    # queue one record, run until `want` stream entries more
    n = len(bytes_of(c, e))
    c.host_in[e] += rec
    ok = simulate(c, int(limit * dev.bit), dev.inputs, until=lambda ch: len(bytes_of(ch, e)) >= n + want)
    simulate(c, int(2 * dev.bit), dev.inputs)
    got = bytes_of(c, e)[n:]
    assert ok and len(got) == want, (rec, got, dev.rx, dev.bad)
    return got


def programmer(baud, slot, **kw):
    c = boot(prog("uart_hd", **fl.updi_defs(baud)), slot)
    simulate(c, 30)
    return c, UpdiDevice(50e6 / baud, **kw)


@pytest.mark.parametrize("baud,slot,guard,rate", [(225000, 0, 2.0, 1.0), (225000, 1, 16.0, 1.015),
                                                  (900000, 2, 2.0, 0.985), (115200, 3, 128.0, 1.0)])
def test_programmer(baud, slot, guard, rate):
    c, d = programmer(baud, slot, guard=guard, rate=rate, mem={0x1100: 0x1E, 0x1101: 0x93, 0x1102: 0x21})
    done, ack = ("ev", 6), fl.UPDI_ACK
    assert xfer(c, d, fl.updi_break(baud), 1) == [done]
    assert len(d.breaks) == 1 and d.breaks[0] >= 11.99
    assert xfer(c, d, fl.updi_ldcs(0), 2) == [done, 0x30]
    assert xfer(c, d, fl.updi_stcs(3, 0x08), 1) == [done] and d.cs[3] == 0x08
    assert xfer(c, d, fl.updi_key("nvmprog"), 1) == [done] and d.keys == [b"NVMProg "]
    assert xfer(c, d, fl.updi_sts(0x3F00), 2) == [done, ack]
    assert xfer(c, d, fl.updi_frame([0xA5]), 2) == [done, ack] and d.mem[0x3F00] == 0xA5
    assert xfer(c, d, fl.updi_lds(0x1100), 2) == [done, 0x1E]
    assert xfer(c, d, fl.updi_set_ptr(0x1100), 2) == [done, ack]
    assert xfer(c, d, fl.updi_repeat(3), 1) == [done]
    assert xfer(c, d, fl.updi_ld_inc(), 4) == [done, 0x1E, 0x93, 0x21]
    assert xfer(c, d, fl.updi_set_ptr(0x3000), 2) == [done, ack]
    assert xfer(c, d, fl.updi_repeat(4), 1) == [done]
    assert xfer(c, d, fl.updi_st_inc(1), 2) == [done, ack]
    for v in (2, 3, 4):
        assert xfer(c, d, fl.updi_frame([v]), 2) == [done, ack]
    assert [d.mem[0x3000 + k] for k in range(4)] == [1, 2, 3, 4]
    assert bytes(xfer(c, d, fl.updi_sib(), 17)[1:]) == b"tinyAVR P:0D:0-3"
    assert not d.bad and c.eng[0].ovr == 0 and not c.eng[0].trap


@pytest.mark.parametrize("baud,count", [(225000, 3), (900000, 2)])
def test_break_length(baud, count):
    u = fl.updi_brku(baud)
    c, d = programmer(baud, 1)
    assert xfer(c, d, fl.updi_frame((), count), 1) == [("ev", 6)]
    assert abs(d.breaks[0] - count * u) < 0.1, (d.breaks, count, u)
    long = fl.updi_break(baud, long=True)[0]
    assert long <= 255 and long * u / baud >= 24.6e-3 and fl.updi_break(baud)[0] * u >= 12


def test_one_stop_bit_is_rejected_by_the_target():
    # negative: without STOP2 the next start bit lands where the target expects the second stop bit
    c = boot(prog("uart_hd", BAUD=225000, PARITY=1), 0)
    simulate(c, 30)
    d = UpdiDevice(50e6 / 225000)
    c.host_in[0] += fl.updi_ldcs(0)
    simulate(c, int(40 * d.bit), d.inputs)
    assert d.bad and d.rx[:2] != [0x55, 0x80]


def test_collision_and_silent_target():
    c, d = programmer(225000, 2)
    d.mute = True
    assert xfer(c, d, fl.updi_ldcs(0), 1) == [("ev", 6)]             # no reply: the host times out
    d.edges, t0 = [], c.cycle
    d.edges = [(t0 + 5 * d.bit, 0), (t0 + 8 * d.bit, 1)]             # something else pulls the wire in SYNCH
    c.host_in[0] += fl.updi_ldcs(0)
    simulate(c, int(40 * d.bit), d.inputs)
    assert bytes_of(c, 0)[-1] == ("ev", 5) and not c.uio_oe >> 4 & 1


def pair(baud):
    names = ("uart_hd", "uart_hd2")
    src = open(os.path.join(PROG, "uart_hd.s")).read()
    defs = {"%s.s:%s" % (names[0], k): str(v) for k, v in fl.updi_defs(baud).items()}
    defs.update({"%s.s:%s" % (names[1], k): str(v) for k, v in fl.updi_defs(baud, pin2=True).items()})
    defs.update({"uart_hd2.s:ENG": "1", "uart_hd2.s:ORG": "96"})
    from jspe_asm import Assembler
    return Assembler([(names[0] + ".s", src), (names[1] + ".s", src)], defs).run()


@pytest.mark.parametrize("baud,slot", [(225000, 1), (900000, 3)])
def test_programmer_against_the_emulator(baud, slot):
    c = boot(pair(baud), slot)
    simulate(c, 40)
    tgt = fl.UpdiTarget(mem={0x1100: 0x1E})
    seen = [0]

    def wire(t, ch):
        low = any(ch.uio_oe >> p & 1 and not ch.uio_out >> p & 1 for p in (4, 7))
        new = bytes_of(ch, 1)[seen[0]:]
        if new:
            seen[0] += len(new)
            for rec in tgt.feed([x for x in new if x != ("ev", 6)]):
                ch.host_in[1] += rec
        return 8, 0x6F if low else 0xFF
    bit = 50e6 / baud
    got = []

    def go(rec, want):
        n = len(bytes_of(c, 0))
        c.host_in[0] += rec
        assert simulate(c, int(500 * bit), wire, until=lambda ch: len(bytes_of(ch, 0)) >= n + want), bytes_of(c, 0)[n:]
        simulate(c, int(3 * bit), wire)
        got.append(bytes_of(c, 0)[n:])
        return got[-1]
    go(fl.updi_break(baud), 1)
    assert go(fl.updi_ldcs(0), 2) == [("ev", 6), 0x30]
    assert go(fl.updi_sts(0x3F00), 2) == [("ev", 6), 0x40]
    assert go(fl.updi_frame([0x5A]), 2) == [("ev", 6), 0x40]
    assert go(fl.updi_lds(0x3F00), 2) == [("ev", 6), 0x5A]
    go(fl.updi_key("chiperase"), 1)
    go(fl.updi_repeat(2), 1)
    assert tgt.mem[0x3F00] == 0x5A and tgt.keys == [b"NVMErase"] and not tgt.errors
    assert not any(e.ovr or e.trap for e in c.eng)


def test_uart_hd_header_preset_matches_the_host():
    with open(os.path.join(ROOT, "docs", "spec", "programs", "uart_hd.s")) as f:
        head = f.read().split(".equ")[0]
    got = re.findall(r"([\d.]+) kbaud: BRKU=(\d+)", head)
    assert [g[0] for g in got] == ["225", "115.2"], got
    for k, u in got:
        assert int(u) == fl.updi_brku({"225": 225000, "115.2": 115200}[k])
