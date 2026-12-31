# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Plan case H6 on the RTL: 100 KB through an echo program at each link rate, no byte lost, throughput = raw link rate within
# 1 %. The image is loaded in lockstep with the ISS; the echo itself runs without it (16 M clocks at 16 clk per bit): a host
# that works by timed edges, not clock by clock. Minutes, so not in the default list: make long-echo. In CI: full.yaml.
import os

import cocotb
from cocotb.triggers import FallingEdge, Timer, ValueChange
from cocotb.utils import get_sim_time

from test_uart import ESC                                            # noqa: E402 (sets sys.path)
from test_ws2812 import nbench                                       # noqa: E402
from jspe_asm import assemble_text                                   # noqa: E402

N = int(os.environ.get("ECHO_BYTES", 100 * 1024))
ECHO = ".engine 0\n.entry l\n.code\n.org 0\nl: @hrx : pull S\n   @htx : push S\n   jmp l\n"


async def echo(dut, seed, rate):
    B = 16 >> rate
    b = await nbench(dut, seed)                                       # fill and load at 4 clk per bit
    await b.load(assemble_text(ECHO))
    if rate != 2:
        b.hl.send(bytes([ESC, 0x72, 0x01, rate, 0]))
        await b.run(10 ** 5, lambda: b.hl.idle() and b.chip.link.rx_state == "idle", "LINK written")
        await b.run(60)
        b.hl.B = B
        await b.sync()
    b.clear()
    await b.op([ESC, 0, ESC, 0])
    await b.run(20 * B)                                               # H_RDY shows stream 0
    data = b.r.randbytes(N)
    raw = data.replace(b"\x1b", b"\x1b\x1b")
    ns, ed, held = 20 * B, [], 0

    async def watch():
        lv = int(dut.uo_out.value) >> 4 & 1
        while True:
            await ValueChange(dut.uo_out)
            v = int(dut.uo_out.value) >> 4 & 1
            if v != lv:
                lv = v
                ed.append((get_sim_time("ns"), v))
    job = cocotb.start_soon(watch())
    hi, lo = b.chip.ff1 & 0xF7 | 8, b.chip.ff1 & 0xF7
    await FallingEdge(dut.clk)
    for x in raw:
        while int(dut.uo_out.value) >> 5 & 1:
            held += 1
            await Timer(20, unit="ns")
        lv, wait = 1, 0
        for v in (0, x & 1, x >> 1 & 1, x >> 2 & 1, x >> 3 & 1, x >> 4 & 1, x >> 5 & 1, x >> 6 & 1, x >> 7, 1):
            if v != lv:
                if wait:
                    await Timer(wait * ns, unit="ns")
                dut.ui_in.value = hi if v else lo
                lv, wait = v, 0
            wait += 1
        await Timer(wait * ns, unit="ns")
    await Timer(60 * ns, unit="ns")
    job.cancel()
    # bytes back from the edge list
    got, first, last, i = bytearray(), None, 0, 0
    while i < len(ed):
        t0, v = ed[i]
        assert v == 0, "H_TX rises at a byte start"
        first, last, x, lv = t0 if first is None else first, t0, 0, 0
        for k in range(1, 10):                                        # sampled in the middle of each bit
            while i + 1 < len(ed) and ed[i + 1][0] <= t0 + (k + 0.5) * ns:
                i += 1
                lv = ed[i][1]
            x |= lv << k
        assert x >> 9 & 1, "stop bit"
        got.append(x >> 1 & 255)
        i += 1
    back = bytes(got)
    if back[:2] == b"\x1b\x00":                                       # SEL 0 in front, once
        back = back[2:]
    assert back == raw, "%d raw bytes sent, %d back" % (len(raw), len(back))
    use = (last - first) / (10 * ns * (len(got) - 1))
    cocotb.log.info("H6: %d bytes (%d on the line) back at %d clk per bit, %.4f of the raw byte time, H_RDY held the host %d clk",
                    len(data), len(raw), B, use, held)
    assert abs(use - 1) <= 0.01, use


@cocotb.test()
async def test_h6_echo_100k_16_clk(dut):
    await echo(dut, 1620, 0)


@cocotb.test()
async def test_h6_echo_100k_8_clk(dut):
    await echo(dut, 1621, 1)


@cocotb.test()
async def test_h6_echo_100k_4_clk(dut):
    await echo(dut, 1622, 2)
