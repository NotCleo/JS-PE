# SpaceWire burst transmitter and bit receiver on the ISS against the ECSS-E-ST-50-12C bit patterns (f12_design.md).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, assemble, ROOT, PROG
from f12_models import spw_wire, ds_decode, DsLine
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f12_layers as fl                                               # noqa: E402

FBUF = 200
PKT = ["FCT", "FCT", 0xFE, 0x00, 0xFF, 0x5C, 0xA3, "EOP", ("TIME", 0x2A), 1, "EEP"]


def chars(seed, n):
    r = random.Random(seed)
    return [r.randrange(256) for _ in range(n)] + ["EOP"]


def arm(c, data, eng=0):
    for k in range(0, len(data), 2):
        c.mem[FBUF + k // 2] = data[k] | (data[k + 1] << 8 if k + 1 < len(data) else 0)
    c.feed.arm(FBUF, len(data), eng=eng, sidx=7)


def test_spw_words():
    assert len(prog("spw_tx").words) == 8 and len(prog("spw_rx").words) == 4


def test_spw_host_matches_standard():
    assert spw_wire(["NULL"]) == [0, 1, 1, 1, 0, 1, 0, 0]                    # first Null, figure 5-17
    for ch in (PKT, chars(1, 30), ["EOP", "EOP", 0, "ESC"]):
        assert fl.spw_bits(["NULL"] + ch) == spw_wire(["NULL"] + ch)


def test_spw_parity_example_of_the_standard():
    # figure 5-15: data character 0x5C followed by a Null
    bits = spw_wire([0x5C, "NULL"])
    assert bits == [int(x) for x in "100011101001110100"], bits


@pytest.mark.parametrize("bit,ph,ch", [(5, 0, PKT), (5, 3, chars(2, 40)), (2, 1, chars(3, 60)), (3, 2, PKT),
                                       (25, 0, chars(4, 5))])
def test_spw_tx(bit, ph, ch):
    c = boot(prog("spw_tx", BIT=bit), ph, trace=False)
    data = fl.spw_burst(ch)
    arm(c, data)
    simulate(c, bit * 8 * len(data) + 600)
    bits, times = ds_decode(c)
    want = [data[k // 8] >> (k % 8) & 1 for k in range(1, 8 * len(data))] + [0]
    assert bits == want
    ref = spw_wire(["NULL"] * 4 + ch + ["NULL"] * 2)
    assert bits[:len(ref)] == ref
    gaps = {b - a for a, b in zip(times, times[1:])}
    assert gaps <= {bit - 1, bit, bit + 1}, gaps
    assert len(times) > 2 and times[-1] - times[0] <= bit * len(bits) + 1
    assert not c.uo >> 6 & 3 and stream(c) == [("ev", 1)]
    clean(c)


def test_spw_tx_two_bursts_and_starved_feed():
    c = boot(prog("spw_tx"), 1, trace=False)
    a, b = fl.spw_burst([0x11, "EOP"]), fl.spw_burst([0x22, 0x33, "EOP"])
    arm(c, a)
    simulate(c, 40 * len(a) + 400)
    n = len(ds_decode(c)[0])
    arm(c, b)
    simulate(c, 40 * len(b) + 400)
    bits = ds_decode(c)[0]
    assert n == 8 * len(a) and len(bits) == 8 * (len(a) + len(b))
    assert fl.spw_parse(pack(bits)) == [0x11, "EOP", 0x22, 0x33, "EOP"]  # as one stream: no boundary event
    assert stream(c) == [("ev", 1)] * 2 and not c.uo >> 6 & 3
    c.host_in[0] += fl.spw_burst([0x44])[:3]                             # a host stream that stops early
    simulate(c, 600)
    assert len(ds_decode(c)[0]) == len(bits) + 24 and stream(c)[-1] == ("ev", 1) and not c.uo >> 6 & 3
    clean(c)


def pack(bits):
    return [sum(b << i for i, b in enumerate(bits[k:k + 8])) for k in range(0, len(bits) - 7, 8)]


def received(data):
    # what spw_rx.s returns for one spw_tx.s burst: bit 0 is not sent, one 0 follows
    return pack([b >> i & 1 for b in data for i in range(8)][1:] + [0])


def test_spw_bursts_as_one_stream():
    # every padding length (the characters end 0, 2, 4, 6 bits past a byte boundary): no character appears or is lost
    sets = [[1], [1, 2], [1, 2, "FCT"], [1, 2, 3],
            [0x2E, 0x2E, 0x2E, 0x2E, "EOP"], [("TIME", 5), "EEP"], [], [0xFF] * 7]
    for a in sets:
        for b in sets:
            got = fl.spw_parse(received(fl.spw_burst(a)) + received(fl.spw_burst(b)) + received(fl.spw_burst([9])))
            assert got == a + b + [9], (a, b, got)
    assert len({len(fl.spw_bits(a)) % 8 for a in sets}) == 4
    bad = received(fl.spw_burst([1, 2, 3, "EOP"]))
    bad[5] ^= 0x10                                                      # a data bit of the second character
    got = fl.spw_parse(bad + received(fl.spw_burst([7, "EOP"])))
    assert got[-3:] == [("error", "parity"), 7, "EOP"] and 2 not in got, got


@pytest.mark.parametrize("bit,ph", [(2.0, 0), (3.0, 1), (4.0, 2), (5.0, 3), (5.37, 0), (50.0, 1)])
def test_spw_rx(bit, ph):
    c = boot(prog("spw_rx"), ph, trace=False)
    ch = chars(int(bit * 10), 24)
    bits = spw_wire(["NULL"] * 3 + ch + ["NULL"] * 3)
    line = DsLine(bits, bit, c.cycle + 100.4)
    simulate(c, int(line.end - c.cycle + 100), line.inputs)
    got = [b for _, b in c.host_out[1]]
    assert got == pack(bits) and fl.spw_parse(got) == ch, fl.spw_parse(got)
    clean(c)


def test_spw_rx_parity_error_and_overrun():
    ch = [1, 2, 3, "EOP"]
    bits = spw_wire(["NULL"] * 2 + ch + ["NULL"] * 2)
    bits[16 + 14] ^= 1                                                    # a data bit of the second character
    c = boot(prog("spw_rx"), 0, trace=False)
    line = DsLine(bits, 5.0, c.cycle + 100)
    simulate(c, int(line.end - c.cycle + 100), line.inputs)
    got = fl.spw_parse([b for _, b in c.host_out[1]])
    assert got == [1, ("error", "parity")], got                          # the corrupted 2 is not returned
    c = boot(prog("spw_rx"), 0, trace=False)
    c.tx_block[1] = True                                                  # the host does not read
    line = DsLine(spw_wire(["NULL"] * 20), 5.0, c.cycle + 100)
    simulate(c, int(line.end - c.cycle + 100), line.inputs)
    assert c.eng[1].ovr


@pytest.mark.parametrize("bit,ph", [(5, 0), (4, 2), (10, 1)])
def test_spw_loopback(bit, ph):
    img = assemble([os.path.join(PROG, n + ".s") for n in ("spw_tx", "spw_rx")], {"spw_tx.s:BIT": str(bit)})
    c = boot(img, ph, trace=False)
    data = fl.spw_burst(PKT)
    arm(c, data)
    simulate(c, bit * 8 * len(data) + 600,
             lambda t, ch: (0x08 | (ch.uo >> 6 & 1) << 6 | (ch.uo >> 7 & 1) << 5, 0xFF))
    assert fl.spw_parse([b for _, b in c.host_out[1]]) == PKT
