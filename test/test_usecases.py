# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# The two use cases of the competition organisers on the RTL, pads == ISS every clock (Bench); ISS twins and variants in
# sw/tests/test_usecases.py. A1: the chip is an I2C sensor and stretches SCL on one chosen read only. A2: UART, SPI, then
# I2C controller, each program loaded by host/jspe.py without a reset, each talking to its own device model.

import os
import sys
import tempfile
import types

import cocotb
from cocotb.task import bridge, resume

from test_uart import Bench, ESC, ROOT, img_of                       # noqa: E402 (sets sys.path)
from test_ws2812 import nbench                                       # noqa: E402
from test_scenario import run_scenario                               # noqa: E402
import usecase_models as U                                           # noqa: E402

sys.path.append(os.path.join(ROOT, "host"))
import jspe                                                          # noqa: E402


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


class BenchPort:
    # port of host/jspe.py's Link (the methods of UartPort) on the bench's host line: the loader itself runs unchanged in
    # a thread; every poll advances the simulation, so its time is the simulated time
    def __init__(self, b):
        self.b, self.n = b, len(b.hl.got)
        self.step = resume(b.run)
        jspe.time = types.SimpleNamespace(ticks_ms=lambda: b.now // 50000, ticks_diff=lambda x, y: x - y)

    def cmd(self, d):
        self.b.hl.send(bytes(d))

    def data(self, d):
        for x in d:
            self.b.hl.send(bytes([ESC, ESC]) if x == ESC else bytes([x]), is_data=True)

    def flow(self, on):                                 # H_RDY is only honoured for data (is_data)
        pass

    def txdone(self):
        self.step(40)
        return self.b.hl.idle()

    def read(self):
        self.step(40)
        n, self.n = self.n, len(self.b.hl.got)
        return bytes(self.b.hl.got[n:])


@cocotb.test()
async def test_a2_controller_reload(dut):
    # UART, SPI, I2C, UART again: plain Link.load() each time. The UART line shows no break and no old pad stays on
    b = await nbench(dut, 212, cls=SystemBench)
    b.dev = U.Devices(50)
    b.parse()
    jspe.UartPort = lambda *a: BenchPort(b)
    k = jspe.Link(None, 50_000_000, B=4)
    pads = {"uart": {0}, "spi": {0, 8, 9, 11}, "i2c": {0, 13, 14}}      # uo_out[0] stays at its idle level
    for name in ("uart", "spi", "i2c", "uart"):
        files, defs, eng, out, back = U.JOBS[name]
        before = b.dev.seen()
        path = os.path.join(tempfile.mkdtemp(), name + ".bin")
        with open(path, "wb") as f:
            f.write(img_of(files, **defs).bin_bytes())

        def session():
            k.load(path)
            k.send(eng if name != "uart" else 0, bytes(out))
            got = b""
            while len(got) < len(back) and b.now < t0 + 10 ** 5:
                got += k.recv(eng)
            return got
        t0 = b.now
        got = await bridge(session)()
        await b.run(1500)
        assert list(got) == back and k.notes == [] and not any(e.ovr for e in b.chip.eng), (name, got, k.notes)
        U.check_alone(name, before, b.dev.seen())
        assert {j for j in range(16) if b.chip.pad[j] >> 6 & 1} == pads[name] and b.chip.uo & 1, name
        cocotb.log.info("A2: %s program loaded without reset, its device answered %s", name, [hex(x) for x in back])
