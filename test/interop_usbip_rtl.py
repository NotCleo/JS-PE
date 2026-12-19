# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# The USB/IP export of test/interop_usbip.py with the RTL simulation behind it, RTL == ISS every clock:
# `usbip list`, then the kernel's enumeration requests. `make interop-usbip-rtl`.

import os
import shutil
import sys
import threading

import cocotb
from cocotb.task import bridge, resume

from test_uart import ROOT                                           # noqa: E402 (sets sys.path)
from test_usb_ls import UBench                                       # noqa: E402
from test_ws2812 import PROG, nbench                                 # noqa: E402
from jspe_asm import Assembler                                       # noqa: E402
from usb_host import UsbHost                                         # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import usbip_cleo as U                                               # noqa: E402
from interop_usbip import usbip_list, enumerate_device               # noqa: E402


class RtlBus:
    # usbip_cleo's bus: run() is called from the server thread and clocks the simulation until the job is done
    def __init__(self, b, img):
        self.b = b
        self.host = b.host = UsbHost(full=None)
        self.host.line = U.Line(self.host.bit)
        self.rp = b.rp = U.firmware(img, b.hl.send, lambda: len(b.hl.q), False)

    def run(self, job):
        out = []

        def wrap():
            out.append((yield from job))
        h = self.host
        h.gen, h.done, h.wake = wrap(), False, 0
        resume(self.clock)()
        assert not h.clash, "host and chip drove the bus together"
        return out[0]

    async def clock(self):
        await self.b.run(3_000_000, lambda: self.host.done, "USB transfer")


@cocotb.test()
async def test_usbip_enumerate_rtl(dut):
    b = await nbench(dut, 903, cls=UBench)
    img = Assembler([(PROG + "/usb_ls.s", open(PROG + "/usb_ls.s").read())], {}).run()
    img.clk = None                                     # cycle-level: built for 48 MHz
    await b.load(img)
    b.hl.got, b.pi, b.items = [], 0, []
    bus = RtlBus(b, img)

    def session():
        dev = U.Device(bus)
        srv = U.listen(0)
        port, errors = srv.getsockname()[1], []
        have_tool = shutil.which("usbip") is not None

        def client():
            try:
                if have_tool:
                    cocotb.log.info("%s", usbip_list(port))
                enumerate_device(port)
            except BaseException as e:                 # reported by the test thread below
                errors.append(e)
        t = threading.Thread(target=client, daemon=True)
        t.start()
        U.run(srv, dev, cocotb.log.info, connections=1 + have_tool)
        t.join(60)
        srv.close()
        assert not errors and not t.is_alive(), errors

    await bridge(session)()
    assert bus.rp.notes == [] and set(bus.rp.ops) == {0x70} and bus.rp.configured
    cocotb.log.info("enumerated over USB/IP at cycle %d", b.now)
