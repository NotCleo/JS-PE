# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# OpenOCD (not written here) is the JTAG / SWD host: its remote_bitbang adapter drives the pads of the RTL
# simulation, RTL == ISS every clock (docs/08_verification.md). `make interop`; OPENOCD=<path> picks the binary.

import os
import re
import shutil
import socket
import subprocess
import sys

import cocotb

from test_uart import Bench, img_of, ROOT                            # noqa: E402 (sets sys.path)
from test_ws2812 import nbench                                       # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "host"))
import debug                                                         # noqa: E402

OPENOCD = os.environ.get("OPENOCD") or shutil.which("openocd")
HALF = 40                                    # clk per TCK / SWCLK level
IDCODE, DPIDR, AP_IDR = 0x1C1E0001, 0x0C001001, 0x24770011
SWD_BOX = 455
OK, WAIT = 1, 2
SLOW = 40_000                                # clk the slow host takes per AP request (0.8 ms at 50 MHz)


class Wires(Bench):
    # pads as OpenOCD drives them: TCK/SWCLK uio[3]; JTAG TMS uio[0], TDI uio[1], TRST uio[4]; SWDIO uio[1]
    swd = False
    tck, tms, tdi, trst = 0, 1, 1, 0
    swdio, drive, clashes = 1, 1, 0              # OpenOCD takes SWDIO as an output until its first `o`

    def level(self):
        c = self.chip
        if c.uio_oe >> 1 & 1:
            return c.uio_out >> 1 & 1
        return self.swdio if self.drive else 1

    def pads(self, t):
        c = self.chip
        uio = (~c.uio_oe | c.uio_out) & 0xFF
        if self.swd:
            if self.drive and c.uio_oe >> 1 & 1 and (c.uio_out >> 1 & 1) != self.swdio:
                self.clashes += 1
            uio = uio & ~0x0A | self.tck << 3 | self.level() << 1
        else:
            uio = uio & ~0x1B | self.tck << 3 | self.tms | self.tdi << 1 | (not self.trst) << 4
        return 0x80 | self.hl.level(c) << 3, uio

    def tdo(self):
        c = self.chip
        return c.uio_out >> 2 & 1 if c.uio_oe >> 2 & 1 else 1


async def openocd(b, commands, after_clock=None):
    # one OpenOCD run; the simulation only advances while OpenOCD moves a pin
    assert OPENOCD, "openocd not found: set OPENOCD=<path>"
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    srv.settimeout(60)
    setup = ["gdb_port disabled", "tcl_port disabled", "telnet_port disabled", "adapter driver remote_bitbang",
             "remote_bitbang host 127.0.0.1", "remote_bitbang port %d" % srv.getsockname()[1]]
    log = os.path.join(ROOT, "test", "sim_build", "openocd_%s.log" % ("swd" if b.swd else "jtag"))
    args = [OPENOCD] + [x for c in setup + commands + ["shutdown"] for x in ("-c", c)]
    with open(log, "w") as f:
        p = subprocess.Popen(args, stdout=f, stderr=subprocess.STDOUT)
    try:
        conn = srv.accept()[0]
        conn.settimeout(60)
        quit_, turn = False, None
        b.acks = []                          # per SWD transaction, as sampled after the host released SWDIO
        while not quit_:
            data = conn.recv(4096)
            if not data:
                break
            for ch in data.decode():
                if ch in "01234567":
                    v = int(ch)
                    b.tck, b.tms, b.tdi = v >> 2, v >> 1 & 1, v & 1
                elif ch in "defg":
                    v = "defg".index(ch)
                    b.tck, b.swdio = v >> 1, v & 1
                elif ch in "Oo":
                    b.drive = int(ch == "O")
                    if ch == "o":
                        turn = []
                    continue
                elif ch in "RcBb":
                    if ch in "Rc":
                        v = b.tdo() if ch == "R" else b.level()
                        conn.sendall(b"%d" % v)
                        if ch == "c" and turn is not None and len(turn) < 4:
                            turn.append(v)
                            if len(turn) == 4:               # turnaround, ACK[0..2]
                                b.acks.append(turn[1] | turn[2] << 1 | turn[3] << 2)
                    continue
                elif ch in "rstu":
                    b.trst = "rstu".index(ch) >> 1
                elif ch == "Q":
                    quit_ = True
                    break
                elif ch not in "Zz":
                    raise AssertionError("unknown remote_bitbang command %r" % ch)
                await b.run(HALF)
                if after_clock is not None:
                    await after_clock()
        conn.close()
        p.wait(timeout=60)
    finally:
        srv.close()
        if p.poll() is None:
            p.kill()
            p.wait()
        with open(log) as f:
            out = f.read()
        cocotb.log.info("openocd:\n%s", out)
    assert p.returncode == 0, "openocd exit %s:\n%s" % (p.returncode, out[-2000:])
    return out


def results(out):
    # lines `= NAME v v ...` printed by the commands below
    return {m[1]: [int(x, 16) for x in m[2].split()] for m in re.finditer(r"^= (\w+) (.*)$", out, re.M)}


def echo(name, expr):
    return 'echo "= %s %s"' % (name, expr)


@cocotb.test()
async def test_openocd_jtag(dut):
    b = await nbench(dut, 901, cls=Wires)
    await b.load(img_of(["jtag_tap"], MEM=1, ULEN=16, UINIT=0x5AA5))
    await b.wrmem(302, [0x600D])                                      # a word the host wrote, read over JTAG
    b.clear()

    def scan(bits, v):
        return "0x[drscan cleo.tap %d 0x%x]" % (bits, v)
    out = await openocd(b, [
        "transport select jtag",
        "jtag newtap cleo tap -irlen 4 -expected-id 0x%08x" % IDCODE,
        "init",
        "proc mwr {a v} {irscan cleo.tap 2; drscan cleo.tap 16 $a; irscan cleo.tap 3; drscan cleo.tap 16 $v}",
        "proc mrd {a} {irscan cleo.tap 2; drscan cleo.tap 16 $a; return 0x[drscan cleo.tap 16 $a]}",
        "irscan cleo.tap 0xe",
        echo("idcode", scan(32, 0)),
        "irscan cleo.tap 0xa",
        echo("user0", scan(16, 0x1234)),
        echo("user1", scan(16, 0x1B1B)),
        "mwr 300 0xbeef",
        "mwr 301 0xcafe",
        echo("mem", "[mrd 300] [mrd 301] [mrd 302]"),
        "irscan cleo.tap 0xf",
        echo("bypass", scan(9, 0xA5)),
    ])
    r = results(out)
    assert "tap/device found: 0x%08x" % IDCODE in out, out[-2000:]     # OpenOCD's own chain scan
    assert r["idcode"] == [IDCODE]
    assert r["user0"] == [0x5AA5] and r["user1"] == [0x1234]
    assert r["mem"] == [0xBEEF, 0xCAFE, 0x600D], r
    assert r["bypass"] == [0xA5 << 1 & 0x1FF]
    await b.run(500)
    assert await b.rdmem(300, 3) == [0xBEEF, 0xCAFE, 0x600D]
    assert b.stream(0) == [0x34, 0x12, 0x1B, 0x1B] and b.chip.eng[0].ovr == 0


class MemAp:
    # ADIv5 MEM-AP registers over a word memory, behind debug.DpBox's AP register file interface
    def __init__(self, mem):
        self.csw, self.tar, self.mem = 0, 0, mem

    def _word(self, a):
        return self.tar & ~3 if a == 0x0C else self.tar & ~0xF | a & 0xC

    def _step(self):
        if self.csw >> 4 & 3:                                         # auto-increment inside a 1 KiB page
            self.tar = self.tar & ~0x3FF | (self.tar + (1 << (self.csw & 7))) & 0x3FF

    def get(self, key, default=0):
        apsel, a = key
        if apsel:
            return 0
        if a in (0x0C, 0x10, 0x14, 0x18, 0x1C):
            v = self.mem.get(self._word(a), 0)
            if a == 0x0C:
                self._step()
            return v
        return {0x00: self.csw | 0x40, 0x04: self.tar, 0xFC: AP_IDR}.get(a, 0)

    def __setitem__(self, key, v):
        apsel, a = key
        if apsel:
            return
        if a == 0x00:
            self.csw = v & ~0xC0
        elif a == 0x04:
            self.tar = v
        elif a in (0x0C, 0x10, 0x14, 0x18, 0x1C):
            self.mem[self._word(a)] = v
            if a == 0x0C:
                self._step()


async def swd_session(dut, seed, late):
    # memory through OpenOCD's mem_ap target; `late` = clk the host takes to answer each AP request
    b = await nbench(dut, seed, cls=Wires)
    b.swd = True
    await b.load(img_of(["swd_dp"]))
    b.clear()
    mem = {0x20000100 + 4 * k: 0x11111111 * (k + 1) for k in range(4)}
    box = debug.DpBox(SWD_BOX)
    box.ap = MemAp(mem)
    served, due = [0], []

    async def serve():
        # the RP2350's part: one box request at a time, SWCLK holding meanwhile (SWD is static)
        s = b.stream(0)
        while served[0] < len(s):
            due.append((b.now + late, s[served[0]]))
            served[0] += 1
        while due and due[0][0] <= b.now:
            req = due.pop(0)[1]
            data = None if req >> 1 & 1 else await b.rdmem(SWD_BOX + 3, 2)
            writes = []
            box.serve(req, lambda a, n: data, lambda a, w: writes.append((a, w)))
            for a, w in writes:
                await b.wrmem(a, w)
    out = await openocd(b, [
        "transport select swd",
        "swd newdap cleo cpu -expected-id 0x%08x" % DPIDR,
        "dap create cleo.dap -chain-position cleo.cpu",
        "target create cleo.mem mem_ap -dap cleo.dap -ap-num 0",
        "init",
        echo("dpidr", "[cleo.dap dpreg 0]"),
        echo("apidr", "[cleo.dap apreg 0 0xfc]"),
        echo("preset", "[read_memory 0x20000100 32 4]"),
        "mww 0x20000000 0xdeadbeef",
        "write_memory 0x20000004 32 {0x12345678 0x1b1b1b1b 0 0xffffffff}",
        echo("back", "[read_memory 0x20000000 32 5]"),
    ], serve)
    r = results(out)
    assert "SWD DPIDR 0x%08x" % DPIDR in out, out[-2000:]
    assert r["dpidr"] == [DPIDR] and r["apidr"] == [AP_IDR], r
    assert r["preset"] == [mem[0x20000100 + 4 * k] for k in range(4)], r
    want = [0xDEADBEEF, 0x12345678, 0x1B1B1B1B, 0, 0xFFFFFFFF]
    assert r["back"] == want and [mem[0x20000000 + 4 * k] for k in range(5)] == want, r
    assert b.clashes == 0, "SWDIO driven from both ends for %d clk" % b.clashes
    assert b.notes() == [] and b.chip.eng[0].ovr == 0
    waits = b.acks.count(WAIT)
    cocotb.log.info("%d box requests served, %d WAIT replies of %d", served[0], waits, len(b.acks))
    assert set(b.acks) <= {OK, WAIT}, sorted(set(b.acks))
    return waits


@cocotb.test()
async def test_openocd_swd(dut):
    assert await swd_session(dut, 902, 0) == 0


@cocotb.test()
async def test_openocd_swd_wait(dut):
    # the slow host: OpenOCD gets WAIT, clocks the data phase, writes ABORT and retries until the answer is there
    assert await swd_session(dut, 904, SLOW) >= 10
