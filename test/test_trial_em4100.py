# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# em4100 (pool row 5: EM4100 RFID) on the RTL: the same kinds of traffic as sw/tests/test_trial_em4100.py, fewer cases; the Bench compares every
# pad with the ISS on every clock, so a passing test is lockstep. BIT = 400: the bit time scaled by 64 (25600 clk at
# 50 MHz), all ratios unchanged. GATES=yes runs the same traffic.
import random

import cocotb

from test_extras import img, start, expect, clean                    # noqa: E402 (sets sys.path)
from trial_em4100_model import TagSignal, frame_bits, decode, parse  # noqa: E402
import trial_layers as tl                                            # noqa: E402
import sigrok_hook as sg                                             # noqa: E402

BIT, SCALE = 400, 64
ANN = ("em4100=header:version-customer:data:rowparity-ok:rowparity-err:colparity-ok:colparity-err:stopbit:tag")


def sg_text(bits):
    # every annotation of one 64-bit frame, parity errors included
    out, good, val = ["Header"], True, 0
    rows = [bits[9 + 5 * k:14 + 5 * k] for k in range(11)]
    for k, r in enumerate(rows[:10]):
        x = int("".join(map(str, r[:4])), 2)
        ok = sum(r) % 2 == 0
        good, val = good and ok, val << 4 | x
        out += ["%s: %X" % ("Version/customer" if k < 2 else "Data", x), "Row parity: " + ("OK" if ok else "ERROR")]
    col = [sum(r[c] for r in rows) % 2 == 0 for c in range(4)]
    out += ["Stop bit"] + ["Column parity %d: %s" % (c + 1, "OK" if v else "ERROR") for c, v in enumerate(col)]
    return out + (["Tag: %010X" % val] if good and all(col) else [])


def sigrok_case(pad, frames, t0, label):
    exp = [x for f in frames for x in sg_text(f)]
    sg.case("EM4100", "em4100:data=@%s:polarity=active-low:datarate=64:coilfreq=125000" % pad, ANN, exp, t0,
            parse="text", label=label, scale=SCALE)


@cocotb.test()
async def test_em4100_tag_to_reader(dut):
    # the tag pad drives the reader input; two whole frames
    ident, ed, lv = 0x1B34C0FF7E, [], [0]

    def wire(t, c):
        v = c.uo >> 6 & 1
        if v != lv[0]:
            lv[0] = v
            ed.append((t, v))
        return 0xC0 | v << 5, 0xFF
    b = await start(dut, 1005, img(("em4100", {"BIT": BIT})), wire, idle=0xC0)
    b.send(0, tl.em_frame(ident))
    await b.run(5000, lambda: len(ed) > 0, "first edge")
    await b.run(128 * BIT)                                            # the first edge is mid-bit: ends half a bit on
    assert parse([v for _, v in decode(ed, BIT)]) == [ident] * 2
    await b.run(400)
    sigrok_case("uo6", [frame_bits(ident)] * 2, b.t_sg, "tag, 2 frames")
    assert tl.em_ids(await expect(b, 1, 6)) == ([ident], 0)
    clean(b)


@cocotb.test()
async def test_em4100_reader(dut):
    # a tag 1.5 % slow with jitter and duty-cycle error; the second of three frames has a wrong data bit
    ident = 0x8A1B2C3D4E
    b = await start(dut, 1105, img(("em4100", {"BIT": BIT})), idle=0xC0)
    f = frame_bits(ident)
    g = list(f)
    g[31] ^= 1
    s = TagSignal([1, 0] + f + g + f + [1], BIT * 1.015, b.now + 100.4, random.Random(5), jitter=12, skew=25)
    b.wire = lambda t, c: (0xC0 | s.level(t - 1e-6) << 5, 0xFF)
    await b.run(int(s.end - b.now) + 600)
    got = await expect(b, 1, 13)
    assert tl.em_ids(got) == ([ident] * 2, 1) and got[-1] == ("ev", 0), got
    sigrok_case("ui5", [f, g, f], b.t_sg, "reader input, parity errors in the second of 3 frames")
    clean(b)


@cocotb.test()
async def test_em4100_inverted_new_id_and_tag_removed(dut):
    # INV = 1 at both ends; a new ID during the second frame; then the line stops inside a frame
    ids, cut, lv = [0x1B34C0FF7E, 0x8000000001], [None], [1]

    def wire(t, c):
        if cut[0] is None:
            lv[0] = c.uo >> 6 & 1
        return 0xC0 | lv[0] << 5, 0xFF
    b = await start(dut, 1205, img(("em4100", {"BIT": BIT, "INV": 1})), wire, idle=0xE0)
    b.send(0, tl.em_frame(ids[0]))
    await b.run(80 * BIT)                                             # the reader needs the end of frame 1 as its start
    b.send(0, tl.em_frame(ids[1]))
    await expect(b, 1, 12)
    await b.run(20 * BIT)
    cut[0] = b.now
    got = await expect(b, 1, 14)                                      # the cut frame's first byte, then event 2
    assert tl.em_ids(got) == (ids, 1) and got[12:] == [0x80, ("ev", 2)], got
    clean(b)
