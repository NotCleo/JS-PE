# OpenOCD against the RTL simulation with one fault per test (cocotb module; run by openocd.sh). The pads, the RP2350's
# part and the RTL == ISS check of every clock are those of test/interop_openocd.py.
import json
import os
import re
import sys

import cocotb

import interop_openocd as I
from interop_openocd import DPIDR, IDCODE, MemAp, Wires, debug, echo, img_of, nbench

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wires                                                                   # noqa: E402

OUT = os.environ["CLEO_OUT"]
RUN = os.environ.get("CLEO_RUN", "1")
FAULT = 4
WAITS = 40                                       # then an OpenOCD that still repeats is ended
MEM = {0x20000100 + 4 * k: 0x11111111 * (k + 1) for k in range(4)}


class Pads(Wires):
    tdo0 = False                                 # TDO shorted to ground
    flip = None                                  # flip the parity bit the host samples in this read (counted from now)
    in_pads, bit, reads = False, 0, 0

    def __init__(self, dut, seed=1):
        super().__init__(dut, seed)
        self.wave = []

    def level(self):
        v = super().level()
        if self.in_pads or self.drive:
            self.bit = self.bit if self.in_pads else 0
            return v
        self.bit += 1                            # turnaround, ACK 0..2, 32 data bits, parity = the 37th sample
        if self.bit == 37:
            self.reads += 1
            if self.reads - 1 == self.flip:
                self.flip = None
                return v ^ 1
        return v

    def pads(self, t):
        if self.drive:
            self.bit = 0
        self.in_pads = True
        r = super().pads(t)
        row = (self.tck, self.level(), int(not self.drive)) if self.swd else (self.tck, self.tms, self.tdi, self.tdo())
        self.in_pads = False
        if not self.wave or self.wave[-1][2:] != row:
            self.wave.append((t, None) + row)
        return r

    def tdo(self):
        return 0 if self.tdo0 else super().tdo()


class StillWaiting(Exception):
    pass


async def session(b, commands, after=None):
    # -> (exit code, log): a failing OpenOCD is a result here, not an error of the test
    code = 0
    try:
        await I.openocd(b, commands, after)
    except StillWaiting:                         # OpenOCD repeats for ever: the bench ends it
        code = None
    except AssertionError as e:
        m = re.match(r"openocd exit (-?\d+)", str(e))
        if not m:
            raise
        code = int(m[1])
    with open(os.path.join(I.ROOT, "test", "sim_build", "openocd_%s.log" % ("swd" if b.swd else "jtag"))) as f:
        return code, f.read()


TRY = 'proc try {name cmd} { if {[catch {uplevel #0 $cmd} r]} {echo "! $name $r"} else {echo "= $name $r"} }'


def said(log, name):
    m = re.search(r"^([=!]) %s ?(.*)$" % name, log, re.M)
    return None if not m else {"error": m[2] if m[1] == "!" else None, "value": m[2] if m[1] == "=" else None}


def lines(log):
    return [x for x in log.splitlines() if re.match(r"Error|Warn|Info : (SWD|JTAG)", x)]


def store(b, name, t0, **r):
    r.update(id=name, run=int(RUN), clk=b.now - t0)
    names = ("swclk", "swdio", "host_released") if b.swd else ("tck", "tms", "tdi", "tdo")
    os.makedirs(OUT + "/waves", exist_ok=True)
    wires.vcd("%s/waves/%s_%s.vcd" % (OUT, name.replace("/", "_"), RUN), names, b.wave)
    with open("%s/ocd_%s_%s.json" % (OUT, name.replace("/", "_"), RUN), "w") as f:
        json.dump(r, f)
    cocotb.log.info("result %s", json.dumps(r))


def private(name):
    # the log file of interop_openocd.py, one folder per test
    I.ROOT = "/tmp/ocd_%s_%s" % (name, RUN)
    os.makedirs(I.ROOT + "/test/sim_build", exist_ok=True)


async def swd(dut, name, defs=None, fail=None, mute=None, flip=None):
    private(name)
    b = await nbench(dut, 911, cls=Pads)
    b.swd = True
    await b.load(img_of(["swd_dp"], **(defs or {})))
    b.clear()
    box = debug.DpBox(I.SWD_BOX)
    box.ap, state = MemAp(dict(MEM)), dict(served=0, drw=0, failed=0, over=False)

    async def serve():
        s = b.stream(0)
        while state["served"] < len(s):
            req = s[state["served"]]
            if req & 3 == 3 and req >> 2 & 3 == 3 and box.select & 0xF0 == 0:   # an AP read of DRW
                state["drw"] += 1
                if state["drw"] == 2 and flip is not None:
                    b.flip = b.reads + flip
            if mute is not None and state["drw"] >= mute and not state["over"]:
                if b.acks.count(I.WAIT) >= WAITS:
                    raise StillWaiting
                return                                                          # the RP2350 never answers this one
            state["served"] += 1
            box.fail = {(0, 0x0C)} if state["drw"] == fail and not state["failed"] else set()
            state["failed"] |= bool(box.fail)
            data = None if req >> 1 & 1 else await b.rdmem(I.SWD_BOX + 3, 2)
            out = []
            box.serve(req, lambda a, n: data, lambda a, w: out.append((a, w)))
            for a, w in out:
                await b.wrmem(a, w)
    t0 = b.now
    cmds = [
        "transport select swd", "swd newdap cleo cpu -expected-id 0x%08x" % DPIDR,
        "dap create cleo.dap -chain-position cleo.cpu",
        "target create cleo.mem mem_ap -dap cleo.dap -ap-num 0", TRY, "init",
        "try first {read_memory 0x20000100 32 4}", "try second {read_memory 0x20000100 32 4}",
        echo("dpidr", "[cleo.dap dpreg 0]")]
    code, log = await session(b, cmds, serve)
    acks, short, first, second = b.acks, [], said(log, "first"), said(log, "second")
    if code is None:                                             # second try: a new OpenOCD, and the target answers again
        state["over"] = True
        first = {"error": "none: still repeating when the bench ended OpenOCD after %d WAIT" % acks.count(I.WAIT), "value": None}
        b.drive, b.swdio = 1, 1                                  # a newly opened adapter drives SWDIO
        code2, log2 = await session(b, cmds, serve)
        second = said(log2, "first")
        assert second, "second session, exit %s:\n%s" % (code2, log2)
    for a in acks:
        n = {1: "OK", 2: "WAIT", 4: "FAULT", 7: "none"}.get(a, str(a))
        if short and short[-1][0] == n:
            short[-1][1] += 1
        else:
            short.append([n, 1])
    store(b, "openocd-swd/" + name, t0, exit=code, first=first, second=second,
          dpidr=said(log, "dpidr"), log=lines(log), wire=" ".join("%s x%d" % (n, c) if c > 1 else n for n, c in short))


async def jtag(dut, name, defs=None, tdo0=False):
    private(name)
    healthy = dict(ULEN=16, UINIT=0x5AA5)
    b = await nbench(dut, 912, cls=Pads)
    await b.load(img_of(["jtag_tap"], **healthy, **(defs or {})))
    b.clear()
    b.tdo0, t0 = tdo0, b.now
    cmds = ["transport select jtag", "jtag newtap cleo tap -irlen 4 -expected-id 0x%08x" % IDCODE, TRY, "init",
            "irscan cleo.tap 0xe", "try first {drscan cleo.tap 32 0}",
            "irscan cleo.tap 0xa", "try user {drscan cleo.tap 16 0x1234}"]
    code, log = await session(b, cmds)
    r = dict(exit=code, first=said(log, "first"), user=said(log, "user"), log=lines(log))
    b.tdo0 = False                                               # second try: a new OpenOCD, the short is gone,
    if defs:                                                     # or the healthy program is in the chip
        t1 = b.now
        await b.load(img_of(["jtag_tap"], **healthy))
        b.clear()
        t0 += b.now - t1                                         # loading is no time of OpenOCD's
    code2, log2 = await session(b, cmds)
    r.update(second=said(log2, "first"), exit2=code2, wire="IDCODE 0x%08X" % (defs or {}).get("IDCODE", IDCODE))
    store(b, "openocd-jtag/" + name, t0, **r)


# the rows: id -> title, who makes the fault, what is on the wire
ROWS = {
    "openocd-swd/good": ("none (for comparison)", "-", "healthy debug port"),
    "openocd-swd/fault": ("ACK FAULT on one AP read", "Cleo", "sticky error after the second memory read, then ACK FAULT"),
    "openocd-swd/parity": ("parity error on one read", "wire", "parity bit of one read inverted at the host"),
    "openocd-swd/wait": ("WAIT for ever", "Cleo", "ACK WAIT to every AP access from the second memory read on"),
    "openocd-swd/dpidr": ("wrong DPIDR", "Cleo", "DPIDR 0x0BADC0D1"),
    "openocd-jtag/good": ("none (for comparison)", "-", "healthy TAP"),
    "openocd-jtag/idcode": ("wrong IDCODE", "Cleo", "IDCODE 0x1BADC0D1"),
    "openocd-jtag/tdo0": ("TDO stuck at 0", "wire", "TDO shorted to ground until the first OpenOCD has ended"),
    "openocd-jtag/irlen": ("wrong IR length", "Cleo", "instruction register of 5 bits, OpenOCD is told 4"),
}


@cocotb.test()
async def swd_good(dut):
    await swd(dut, "good")


@cocotb.test()
async def swd_fault(dut):
    await swd(dut, "fault", fail=2)


@cocotb.test()
async def swd_parity(dut):
    await swd(dut, "parity", flip=1)


@cocotb.test()
async def swd_wait(dut):
    await swd(dut, "wait", mute=2)


@cocotb.test()
async def swd_dpidr(dut):
    await swd(dut, "dpidr", defs={"DPIDR": 0x0BADC0D1})


@cocotb.test()
async def jtag_good(dut):
    await jtag(dut, "good")


@cocotb.test()
async def jtag_idcode(dut):
    await jtag(dut, "idcode", defs={"IDCODE": 0x1BADC0D1})


@cocotb.test()
async def jtag_tdo0(dut):
    await jtag(dut, "tdo0", tdo0=True)


@cocotb.test()
async def jtag_irlen(dut):
    await jtag(dut, "irlen", defs={"IRLEN": 5})
