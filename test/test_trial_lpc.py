# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# lpc (pool row 13: Low Pin Count bus) on the RTL: the same kinds of traffic as sw/tests/test_trial_lpc.py, fewer cases (no slow host); the Bench compares every
# pad with the ISS on every clock, so a passing test is lockstep. The bus is read twice: by the peripheral model and by
# the reference decoder sw/tests/trial_lpc_ref.py. sigrok's `lpc` gets the same pads: the expected lines are those of
# the specification, which it cannot produce (lpc_design.md). GATES=yes runs the same traffic.
import cocotb

from test_extras import img, start, expect, clean                    # noqa: E402 (sets sys.path)
from trial_lpc_model import Peripheral                               # noqa: E402
from trial_lpc_ref import decode                                     # noqa: E402
import trial_layers as tl                                            # noqa: E402
import sigrok_hook as sg                                             # noqa: E402

PD = "lpc:lframe=@uio5:lclk=@uio4:lad0=@uio0:lad1=@uio1:lad2=@uio2:lad3=@uio3"
ANN = "lpc=warnings:start:cycle-type:addr:tar1:sync:data:tar2"


def sg_text(kind, addr, data, sync):
    # the fields of one cycle in the order of the LPC specification, in the decoder's words
    tar = ["TAR, cycle 0: 1111", "TAR, cycle 1: 1111"]
    syncs = ["SYNC, cycle %d: %s" % (k, format(s, "04b")) for k, s in enumerate(sync)]
    head = ["Start of cycle for a target", "Cycle type: I/O " + {"r": "read", "w": "write"}[kind], "Address: 0x%04x" % addr]
    d = ["DATA: 0x%02x" % data]
    return head + (d + tar + syncs + tar if kind == "w" else tar + syncs + d + tar)


async def bench(dut, seed, p):
    b, log = await start(dut, seed, img(("lpc", {})), idle=0xE0), []

    def wire(t, c):
        ck, fr = c.uio_out >> 4 & 1, c.uio_out >> 5 & 1
        lad = p.step(t, ck, fr, c.uio_oe & 15, c.uio_out & 15)
        if not log or log[-1][1:] != (ck, fr, lad):
            log.append((t, ck, fr, lad))
        return 0xE0, 0xC0 | fr << 5 | ck << 4 | lad
    b.wire = wire
    return b, log


@cocotb.test()
async def test_lpc_write_and_read(dut):
    # one I/O write and one I/O read of the same register, with short and long wait states
    waits = {"w": [5, 5, 0], "r": [6, 6, 6, 0]}
    p = Peripheral(syncs=lambda k, a: waits[k])
    b, log = await bench(dut, 1013, p)
    t_sg = sg.now()
    b.send(0, tl.lpc_write(0x037A, 0xC5) + tl.lpc_read(0x037A))
    got = await expect(b, 0, 3)
    await b.run(200)
    assert tl.lpc_results(got, "wr") == [("ok", None), ("ok", 0xC5)], got
    assert p.cycles == [("w", 0x037A, 0xC5, "done"), ("r", 0x037A, 0xC5, "done")] and not p.viol, p.viol
    assert set(p.periods[2:]) == {64}
    assert decode(log) == ["I/O write 0x037a data 0xc5 sync 550", "I/O read 0x037a sync 6660 data 0xc5"]
    sg.case("LPC", PD, ANN, sg_text("w", 0x037A, 0xC5, waits["w"]) + sg_text("r", 0x037A, 0xC5, waits["r"]), t_sg,
            parse="text", label="I/O write and read with wait states")
    clean(b)


@cocotb.test()
async def test_lpc_error_and_no_device(dut):
    # SYNC 1010, an address nobody answers (aborted by the host), then a good read without wait states
    p = Peripheral(syncs=lambda k, a: [5, 10] if a == 0x037F else [0], tval=0.3)
    p.regs = {0x037F: 0x3C, 0x0379: 0xA7}
    b, log = await bench(dut, 1113, p)
    t_sg = sg.now()
    b.send(0, tl.lpc_read(0x037F) + tl.lpc_write(0x0200, 0x11) + tl.lpc_read(0x0379))
    got = await expect(b, 0, 6)
    await b.run(200)
    assert tl.lpc_results(got, "rwr") == [("error", 0x3C), ("none", None), ("ok", 0xA7)], got
    assert p.aborts == 1 and not p.viol, p.viol
    assert decode(log) == ["I/O read 0x037f sync 5a data 0x3c", "I/O write 0x0200 data 0x11 no end", "abort",
                           "I/O read 0x0379 sync 0 data 0xa7"]
    sg.case("LPC", PD, ANN, sg_text("r", 0x037F, 0x3C, [5, 10]), t_sg, parse="text", contains=True,
            label="I/O read with SYNC error")
    clean(b)


@cocotb.test()
async def test_lpc_wait_limit(dut):
    # a peripheral that never ends its wait: aborted at the 262nd wait clock, the next read is right
    p = Peripheral(syncs=lambda k, a: [6] * 1000 if a == 0x0378 else [6, 0])
    p.regs = {0x0379: 0x42}
    b, log = await bench(dut, 1213, p)
    b.send(0, tl.lpc_read(0x0378) + tl.lpc_read(0x0379))
    got = await expect(b, 0, 3)
    await b.run(200)
    assert tl.lpc_results(got, "rr") == [("long", None), ("ok", 0x42)], got
    assert p.aborts == 1 and not p.viol, p.viol
    assert decode(log) == ["I/O read 0x0378 no end", "abort", "I/O read 0x0379 sync 60 data 0x42"]
    clean(b)
