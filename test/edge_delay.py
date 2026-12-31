# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Metastability at the input pins (D645). JSPE_EDGE_DELAY=<seed>: every edge of every input pin reaches the chip 0 or 1 clk
# late, drawn per edge. An edge too close to the sampling clock edge can settle either way in the first synchronizer flop: it
# is seen in this clock or in the next. RTL and ISS get the same choice, so the lockstep comparison still holds.
# A pulse of one clock can disappear, as on silicon. Unset: no change.

import atexit
import os
import random

SEED = os.environ.get("JSPE_EDGE_DELAY", "")
SLACK = 1 if SEED else 0             # clk a test adds to a bound it states exactly, or takes from a partner at its limit


class EdgeDelay:
    def __init__(self, seed, ui, uio):
        self.r, self.raw = random.Random("%s/%s" % (SEED, seed)), ui | uio << 8
        self.edges = self.late = 0
        atexit.register(lambda: print("EDGE_DELAY: %d of %d input edges one clk late" % (self.late, self.edges), flush=True))

    def __call__(self, ui, uio):
        # levels for the next sampling edge -> the levels the first flop settles to
        raw = ui | uio << 8
        chg = raw ^ self.raw
        self.raw = raw
        if not chg:
            return ui, uio
        hold = chg & self.r.getrandbits(16)
        self.edges += bin(chg).count("1")
        self.late += bin(hold).count("1")
        v = raw ^ hold
        return v & 0xFF, v >> 8


def make(seed, ui, uio):
    return EdgeDelay(seed, ui, uio) if SEED else lambda a, b: (a, b)
