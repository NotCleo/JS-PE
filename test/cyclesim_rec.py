# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Records system tests for the Hardcaml simulation (src_hardcaml/sim/lockstep.ml, scripts/hardcaml_sim.sh). Put in front of
# the test modules it writes $JSPE_REC: for every clock from the first reset on, the inputs before the clock edge and the
# pads of the ISS after it. The output pads of the RTL are not recorded. The tests themselves are unchanged.
import os

import cocotb
from cocotb.triggers import RisingEdge

from test_uart import Bench                              # sets sys.path
from jspe_iss import Chip

RST_N, ENA, COMPARE = 1, 2, 4
OUT = open(os.environ["JSPE_REC"], "wb")
OUT.write(b"CLEOREC1")
stepped = []                                             # the ISS chip that took a step since the last clock edge
_init, _step = Bench.__init__, Chip.step


def step(self, *a, **kw):
    assert kw.get("uio_neg") is None and len(a) < 3, "half-clock input: not possible in Cyclesim"
    _step(self, *a, **kw)
    assert not self.erx.en, "Ethernet receiver on: Cyclesim ignores the falling clock edge of its sampler"
    stepped.append(self)


async def record(dut):
    pins = dut.rst_n, dut.ena, dut.ui_in, dut.uio_in
    while True:
        await RisingEdge(dut.clk)                        # the bench changes the inputs after an edge, never at one
        if not all(p.value.is_resolvable for p in pins):
            assert not stepped
            continue
        rst_n, ena, ui, uio = (int(p.value) for p in pins)
        assert len(stepped) <= 1, "the ISS took %d steps in one clock" % len(stepped)
        c = stepped.pop() if stepped else None           # none: the clocks of a reset, which the ISS does not model
        OUT.write(bytes([rst_n * RST_N | ena * ENA | (COMPARE if c else 0), ui, uio] +
                        ([c.uo, c.uio_out, c.uio_oe] if c else [0, 0, 0])))
        OUT.flush()


def init(self, dut, *a, **kw):
    _init(self, dut, *a, **kw)
    cocotb.start_soon(record(dut))


Chip.step, Bench.__init__ = step, init
