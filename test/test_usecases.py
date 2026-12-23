# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# The two use cases of the competition organisers on the RTL, pads == ISS every clock (Bench); ISS twins and variants in
# sw/tests/test_usecases.py. A1: the chip is an I2C sensor and stretches SCL on one chosen read only. A2: UART, SPI, then
# I2C controller, each program loaded over the host link without a reset, each talking to its own device model.

import os

import cocotb

from test_uart import Bench, ESC, ROOT, img_of                       # noqa: E402 (sets sys.path)
from test_ws2812 import nbench                                       # noqa: E402
from test_scenario import run_scenario                               # noqa: E402
import usecase_models as U                                           # noqa: E402


@cocotb.test()
async def test_a1_sensor_stretches_one_read(dut):
    # the scenario's own verdict checks the four values read, the stretch of read 3 and none on the others
    b, r = await run_scenario(dut, os.path.join(ROOT, "scenarios", "i2c_sensor_stretch.yaml"))
    low = r.partners["driver"].low
    extra = [x - min(low) for x in low]
    assert [k for k, x in enumerate(extra, 1) if x] == [3] and 3850 <= extra[2] <= 3950, extra
    cocotb.log.info("A1: extra SCL low per read %s clk", extra)


class SystemBench(Bench):
    def __init__(self, dut, seed):
        super().__init__(dut, seed)
        self.dev = None

    def pads(self, t):
        c = self.chip
        ui, uio = 0x80 | self.hl.level(c) << 3, (~c.uio_oe | c.uio_out) & 0xFF
        return self.dev.pins(c, ui, uio) if self.dev else (ui, uio)


@cocotb.test()
async def test_a2_controller_reload(dut):
    b = await nbench(dut, 212, cls=SystemBench)
    b.dev = U.Devices(50)
    for n, name in enumerate(("uart", "spi", "i2c")):
        files, defs, eng, out, back = U.JOBS[name]
        before = b.dev.seen()
        if n:
            await b.op([ESC, U.STOP_ALL])
            for reg, v in U.PARK:
                await b.op([ESC, 0x72, reg, v & 0xFF, v >> 8])
        await b.load(img_of(files, **defs))
        await b.run(50)
        b.clear()
        b.send(eng if name != "uart" else 0, out)
        await b.run(10 ** 5, lambda: len(b.rx_data(eng)) >= len(back), "%s answer" % name)
        await b.run(1500)
        assert b.stream(eng) == back and b.notes() == [] and not any(e.ovr for e in b.chip.eng), b.stream(eng)
        U.check_alone(name, before, b.dev.seen())
        cocotb.log.info("A2: %s program loaded without reset, its device answered %s", name, [hex(x) for x in back])
