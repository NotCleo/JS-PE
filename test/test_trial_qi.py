# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# qi (pool row 4: Qi receiver backchannel) on the RTL: the same kinds of traffic as sw/tests/test_trial_qi.py, fewer cases; the Bench compares
# every pad with the ISS on every clock, so a passing test is lockstep. BIT = 400: the bit time scaled by 62.5
# (25000 clk at 50 MHz), all ratios unchanged. GATES=yes runs the same traffic.
import random

import cocotb

from test_extras import img, start, expect, clean                    # noqa: E402 (sets sys.path)
from trial_qi_model import packet_bits, Signal, decode               # noqa: E402
import trial_layers as tl                                            # noqa: E402
import sigrok_hook as sg                                             # noqa: E402

BIT = 400
SS, IDENT, CONF = tl.qi_signal_strength(0xB4), tl.qi_identification(0x0042, 0x1B2CFF3D), tl.qi_configuration(0, 10, count=1)
PK = [p[1:-1] for p in (SS, IDENT, CONF)]
TEXT = ["Signal Strength: 180", "Checksum OK",
        "Identification: Version = 1.2, Manufacturer = 0042, Device = 1b2cff3d", "Checksum OK",
        "Configuration: Power Class = 0, Maximum Power = 10, Prop = 0,Count = 1, Window Size = 8, Window Offset = 2",
        "Checksum OK"]
ANN = "qi=bytes-errors:bytes-start:bytes-info:bytes-data:packets-data:packets-checksum-ok:packets-checksum-err"


def sg_text(packets, texts, wrong=None):
    # annotations in the decoder's order: the fields of every byte, the packet line and its checksum verdict;
    # wrong = (packet, byte, mask): data bits inverted on the line
    out = []
    for k, p in enumerate(packets):
        x = 0
        for v in p:
            x ^= v
        for i, v in enumerate(p + [x]):
            bad = wrong is not None and wrong[:2] == (k, i)
            out += ["Start bit", "%02x" % (v ^ wrong[2] if bad else v), "Parity error" if bad else "Parity bit", "Stop bit"]
        out += texts[2 * k:2 * k + 2]
    return out


def sigrok_case(pad, packets, texts, t0, label, wrong=None):
    # `qi` has a fixed 2 kbit/s: sigrok is told that time runs 62.5 times slower
    sg.case("Qi", "qi:qi=@%s" % pad, ANN, sg_text(packets, texts, wrong), t0, parse="text", label=label,
            scale=62.5)


@cocotb.test()
async def test_qi_sender_to_receiver(dut):
    # Signal Strength, Identification, Configuration; the sender pad drives the receiver input
    ed, lv = [], [0]

    def wire(t, c):
        v = c.uo >> 6 & 1
        if v != lv[0]:
            lv[0] = v
            ed.append(t)
        return 0xC0 | v << 5, 0xFF
    b = await start(dut, 1004, img(("qi", {"BIT": BIT})), wire, idle=0xC0)
    b.send(0, SS + IDENT + CONF)
    got = await expect(b, 1, 3 + 9 + 7 + 3, limit=400 * 400)
    await b.run(2 * BIT)
    assert tl.qi_packets(got) == (PK, 0), got
    assert decode(ed, BIT, tol=0.001) == PK
    sigrok_case("uo6", PK, TEXT, b.t_sg, "sender: Signal Strength, Identification, Configuration")
    clean(b)


@cocotb.test()
async def test_qi_receiver(dut):
    # an independent sender 3 % fast with jitter, opposite idle level; the second packet has a parity error
    b = await start(dut, 1104, img(("qi", {"BIT": BIT})), idle=0xE0)
    r, t = random.Random(4), b.now + 500.4
    s = Signal(1)
    for k, p in enumerate(PK):
        bits = packet_bits(p, 12 + k)
        if k == 1:
            bits[13 + 11 * 3 + 4] ^= 1
        s.add(bits, BIT * 0.97, t, r, jitter=8)
        t = s.end + 14 * BIT
    b.wire = lambda t, c: (0xC0 | s.level(t - 1e-6) << 5, 0xFF)
    await b.run(int(s.end - b.now) + 2 * BIT)
    got = await expect(b, 1, 3 + 1 + 3 + 7 + 1)
    assert tl.qi_packets(got) == ([PK[0], PK[2]], 1) and [x[1] for x in got if isinstance(x, tuple)] == [0, 1, 0], got
    text = TEXT[:2] + [TEXT[2].replace("0042", "004a"), "Checksum error"] + TEXT[4:]
    sigrok_case("ui5", PK, text, b.t_sg, "receiver input, one wrong bit in the second packet", wrong=(1, 3, 0x08))
    clean(b)


@cocotb.test()
async def test_qi_damaged_signal(dut):
    # no last edge in all cuts: a preamble alone, a packet cut inside a byte, one cut between bytes; then a good packet
    b = await start(dut, 1204, img(("qi", {"BIT": BIT})), idle=0xC0)
    s = Signal(0).add([1] * 6, BIT, b.now + 500.4, close=False)
    for n in (11 + 11 * 2 + 5, 11 + 11 * 3):
        s.add(packet_bits(PK[2])[:n], BIT, s.end + 14 * BIT, close=False)
    s.add(packet_bits(PK[0]), BIT, s.end + 14 * BIT)
    b.wire = lambda t, c: (0xC0 | s.level(t - 1e-6) << 5, 0xFF)
    await b.run(int(s.end - b.now) + 2 * BIT)
    got = await expect(b, 1, 3 + 4 + 4)
    assert tl.qi_packets(got) == ([PK[0]], 2) and [x[1] for x in got if isinstance(x, tuple)] == [2, 3, 0], got
    clean(b)
