# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Replays the recorded inputs of a workload on the netlist, from reset through the load over the host link to the end of
# the window; the 24 outputs must equal the ISS on every clock (docs/spec/power_matrix_design.md). REPLAY = recording,
# WINDOW = traffic or load (first command after SYNC to RUN), PERIOD_PS = clock period.
import os, pickle

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge
from cocotb.utils import get_sim_time


@cocotb.test()
async def replay(dut):
    r = pickle.load(open(os.environ["REPLAY"], "rb"))
    a, b = r["win"] if os.environ.get("WINDOW") != "load" else (r["cmds"][0][0], r["t_run"])
    cocotb.start_soon(Clock(dut.clk, int(os.environ.get("PERIOD_PS", "20000")), unit="ps").start())
    dut.ena.value, dut.ui_in.value, dut.uio_in.value, dut.rst_n.value = 1, 8, 0xFF, 0
    await ClockCycles(dut.clk, 10)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 2)                     # rst_n 2-FF sync, as test_uart.Bench
    pads, k, exp, last, n = r["pads"], 0, (0x10, 0, 0), None, 0
    for t in range(b + 1):
        await FallingEdge(dut.clk)
        got = int(dut.uo_out.value), int(dut.uio_out.value), int(dut.uio_oe.value)
        assert got == exp, "clock %d: netlist %s, ISS %s" % (t, got, exp)
        n += 1
        if t in (a, b) and hasattr(dut, "vcd_on"):
            dut.vcd_on.value = int(t == a)
            cocotb.log.info("power window %s at %.1f ns", "start" if t == a else "end", get_sim_time(unit="ns"))
        if k < len(pads) and pads[k][0] == t:
            exp = pads[k][3:]
            if pads[k][1:3] != last:
                last = pads[k][1:3]
                dut.ui_in.value, dut.uio_in.value = last
            k += 1
    cocotb.log.info("replay: %d clocks equal, window %d", n, b - a)
