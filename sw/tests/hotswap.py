# Hot-swap demo (docs/11_demo_hotswap.md, design: docs/spec/hotswap_design.md): programs are loaded, started, stopped and
# replaced by host/jspe.py while other engines run. Shared by sw/tests/test_hotswap.py (simulator), test/test_hotswap.py
# (RTL) and scripts/diagrams/hotswap.py (timeline).
import os
import random
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path += [os.path.join(ROOT, "sw"), HERE, os.path.join(ROOT, "host")]      # appended: names clash with test/ (D542)
import jspe                                                                                              # noqa: E402
from jspe_asm import assemble                                                                            # noqa: E402
from jspe_iss import Chip, HostLink                                                                      # noqa: E402
from models import I2cControllerModel, I2cLine, I2cMonitor, RegMapRef, i2c_timing, i2c_violations        # noqa: E402
from spi_models import Master, bits_of, words_of                                                         # noqa: E402
from trial_joybus_model import Console                                                                   # noqa: E402
from usecase_models import UartDevice                                                                    # noqa: E402

ESC, CLK, BAUD = 0x1B, 50_000_000, 115200
PROG = os.path.join(ROOT, "docs", "spec", "programs")
# name -> (program, engine, options). joybus takes the engine and the words of spi
PROGS = {"uart": ("uart_tx", 0, dict(ORG=0, BAUD=BAUD)), "spi": ("spi_tgt", 1, dict(ORG=8)),
         "i2c": ("i2c_regs", 2, dict(ORG=104, NREG=16, RO=8)), "joybus": ("joybus_dev", 1, dict(ORG=8))}
TOGETHER = [("uart", "spi", "i2c"), ("uart", "joybus", "i2c")]                # sets that run at the same time
REGS = [0x19, 0x80, 0x4B, 0x00, 0x50, 0x00, 0xA5, 0x5A, 1, 2, 3, 4, 5, 6, 7, 8]     # first values of the I2C registers
REGS_AT = 406                                                                 # i2c_regs.s MBASE with NREG = 16
REPORTS = [[0xA0, 0x01, 0x50, 0xB0], [0x00, 0xFF, 0x80, 0x7F]]                # buttons and stick
CHAR = 10 * CLK // BAUD
FILL = [(k * 40503 ^ k << 7) & 0xFFFF for k in range(1, 513)]                    # memory before the first load


def image(*names):
    files, defs = [], {}
    for n in names:
        p, e, d = PROGS[n]
        files.append(os.path.join(PROG, p + ".s"))
        defs.update({"%s.s:%s" % (p, k): str(v) for k, v in dict(d, ENG=e).items()})
    return assemble(files, defs)


def write_images(folder):
    out = {}
    for n in PROGS:
        out[n] = os.path.join(folder, n + ".bin")
        with open(out[n], "wb") as f:
            f.write(image(n).bin_bytes())
    return out


# ---------------- partners: one per program, on its own pins. begin: clock in which its engine started; drive(t, c): levels
# the chip samples at the next clock edge; tally(): (good, bad) exchanges so far
class UartPartner:
    pads = 0x000001                                       # uo_out | uio_out << 8 | uio_oe << 16

    def __init__(self, t, rig):
        self.d, self.rig, self.go = UartDevice(CLK / BAUD), rig, True

    def drive(self, t, c):
        self.d.step(t, c.uo & 1)
        return 0, 0

    def quiet(self):
        return self.d.t0 is None

    def tally(self):
        n = len(self.d.rx)
        bad = sum(a != b for a, b in zip(self.d.rx, self.rig.text)) + max(0, n - len(self.rig.text)) + self.d.errs
        return n - bad, bad


class SpiPartner:
    # controller, mode 0, 1 MHz: register number, then 1 to 8 bytes back, without a pause longer than 4 us
    pads = 0x040400
    TAB = [0xA5, 0x5A, 1, 2, 3, 4, 5, 6]

    def __init__(self, t, rig):
        self.r, self.go, self.f = random.Random(3), True, None
        self.next, self.good, self.bad, self.miso = t + 60, 0, 0, [(t, 1)]

    def drive(self, t, c):
        v = (c.uio_out | ~c.uio_oe) >> 2 & 1              # released: pulled up
        if v != self.miso[-1][1]:
            self.miso.append((t, v))
        if self.f and t >= self.f.cs_hi:
            got = words_of(self.f.sample(self.miso, 1), 8)
            ok = got == self.want
            self.good, self.bad, self.f, self.miso = self.good + ok, self.bad + (not ok), None, self.miso[-1:]
            self.next = t + self.r.randint(25, 200)
        if not self.f and self.go and t >= self.next:
            a = self.r.randrange(8)
            n = self.r.randint(1, 8 - a)
            self.want = [0] + self.TAB[a:a + n]
            self.f = Master(50, 0, bits_of([a] + [0] * n, 8), t + 1 + self.r.random())
        x, f = t + 1 - 1e-6, self.f
        lv = f.sck(x) << 3 | f.cs(x) | f.mosi(x) << 1 if f else 1
        return 0x0B00, lv << 8

    def quiet(self):
        return self.f is None

    def tally(self):
        return self.good, self.bad


class I2cController(I2cControllerModel):
    # a full low phase of SCL before a repeated START as well (UM10204 tLOW)
    def expand(self):
        first = self.script[0][0]
        ops = super().expand()
        return ops[:1] + [("wait", self.tlow - self.tsu)] + ops[1:] if first == "S" else ops


class I2cPartner:
    # controller at 400 kHz with a 300 ns pull-up: writes and reads registers, one transaction after another
    pads = 0x606000

    def __init__(self, t, rig):
        self.r, self.go, self.rig = random.Random(4), True, rig
        self.scl, self.sda, self.mon = I2cLine(15), I2cLine(15), I2cMonitor()
        self.m = I2cController([], thigh=45, tlow=65, tsu=20)
        self.ref, self.want, self.told, self.n, self.next = RegMapRef(REGS, 8), [], [], 0, t + 200
        self.hist = [(t, 1, 1)]

    def more(self):
        reg, k = self.r.randrange(16), self.r.randint(1, 4)
        s = [("S",), ("W", 0x90), ("W", reg)]
        if self.r.random() < 0.5:
            d = [self.r.getrandbits(8) for _ in range(k)]
            s += [("W", x) for x in d]
            self.told += [x for p in self.ref.write(reg, d) for x in p]
        else:
            s += [("S",), ("W", 0x91)] + [("R", 0)] * (k - 1) + [("R", 1)]
            self.ref.ptr = reg
            self.want += self.ref.read(k)
        self.m.script += s + [("P",)]
        self.n += 1

    def drive(self, t, c):
        low = c.uio_oe & ~c.uio_out
        scl = self.scl.update(t, low >> 6 & 1 or not self.m.scl_rel)
        sda = self.sda.update(t, low >> 5 & 1 or not self.m.sda_rel)
        if self.m.done() and self.go and t >= self.next:
            self.more()
        self.m.step(t, scl, sda)
        self.mon.step(t, scl, sda)
        if self.hist[-1][1:] != (scl, sda):
            self.hist.append((t, scl, sda))
        return 0x6000, scl << 14 | sda << 13

    def quiet(self):
        return self.m.done()

    def tally(self):
        # a transaction counts when its STOP is out: nothing not acknowledged, right data so far, bus timing in limits
        n = sum(e[0] == "P" for e in self.mon.events)
        got = self.m.read
        bad = sum(a != b for a, b in zip(got, self.want)) + sum(self.m.acks)
        bad += len(i2c_violations(i2c_timing(self.hist, low_max=100, rise=15), "Fm")) if n else 0
        host = list(self.rig.k.rx.get(2, b""))
        bad += host != self.told[:len(host)]
        return n, bad


class JoybusPartner:
    # console: identify, then the state of the pad, again and again, 40 us after the end of the reply
    pads = 0x808000

    def __init__(self, t, rig):
        self.con, self.go = Console(CLK // 1_000_000), True
        self.next, self.sent, self.n = t + 6000, [], 0

    def drive(self, t, c):
        v = self.con.step(t + 1, c.uio_oe >> 7 & 1 and not c.uio_out >> 7 & 1)
        if not v:
            self.next = max(self.next, t + 40 * 50)
        elif self.go and t >= self.next:
            cmd = 0x01 if self.n % 3 else 0x00
            self.sent.append((cmd, self.con.send(t + 5, [cmd])))
            self.n, self.next = self.n + 1, self.sent[-1][1] + 60 * 50
        self.t = t
        return 0x8000, v << 15

    def quiet(self):
        return self.t >= self.next

    def tally(self):
        ends = [x[1] for x in self.sent] + [float("inf")]
        done = self.sent if self.quiet() else self.sent[:-1]
        good, k = 0, 0
        for i, (cmd, t) in enumerate(done):
            r = self.con.reply(t, ends[i + 1])
            if cmd and r != REPORTS[k] and k + 1 < len(REPORTS):
                k += 1                                    # the host's second report; never back to the first
            good += r == (REPORTS[k] if cmd else [0x05, 0x00, 0x02])
        return good, len(done) - good + self.con.contention


PARTNERS = {"uart": UartPartner, "spi": SpiPartner, "i2c": I2cPartner, "joybus": JoybusPartner}


# ---------------- host line that notes when each byte starts, and the operations in that record (HOSTIF 3)
class LoggedLink(HostLink):
    def __init__(self, B=16):
        super().__init__(B)
        self.log = []

    def level(self, chip):
        free, head = self.bits is None, self.q[0][0] if self.q else None
        v = super().level(chip)
        if free and self.bits is not None:
            self.log.append((chip.cycle, head))
        return v


def for_engine(log, e, t0, t1):
    # what the host sent to engine e alone from clock t0 to t1: [(clock, bytes)] of data, RUN and STOP
    out, k, sel = [], 0, None
    while k < len(log):
        t, b = log[k]
        n, mine = 1, sel == e
        if b == ESC:
            c = log[k + 1][1]
            n = {0x60: 4, 0x71: 5, 0x72: 5, 0x73: 3}.get(c & 0xFC if c >> 4 == 6 else c, 2)
            if c == 0x70:
                n = 5 + 2 * (log[k + 4][1] + 1)
            sel = c if c < 4 else sel
            mine = sel == e if c == ESC else c >> 4 in (2, 3) and bool(c >> e & 1)
        if mine and t0 <= t < t1:
            out.append((t, bytes(x[1] for x in log[k:k + n])))
        k += n
    return out


# ---------------- the bench around the chip, without its clock: inputs() once per clock before chip.step
class Rig:
    def __init__(self, chip, hl):
        self.c, self.hl, self.k = chip, hl, None
        self.text = bytearray()                           # characters given to the UART so far
        self.coming, self.on, self.was, self.t0 = {}, {}, [0] * 4, {}
        self.trace, self.length = {}, {}                  # name -> [(clock from the start, pads)], clocks recorded
        self.replay, self.marks, self.steps = [], [], []
        self.last_call = {}                               # name -> clock in which its partner was told to finish

    def inputs(self, t):
        c = self.c
        for e in range(4):
            r = int(c.eng[e].run)
            if r != self.was[e]:
                self.was[e] = r
                if r and e in self.coming:
                    n = self.coming.pop(e)
                    self.t0[n], self.trace[n], self.on[n] = t, [], PARTNERS[n](t, self)
                self.marks.append(("start" if r else "stop", e, t, t))
        while self.replay and self.replay[0][0] <= t:
            self.hl.send(self.replay.pop(0)[1])
        ui, uio = 0xFF, (~c.uio_oe | c.uio_out) & 0xFF
        lv = ui | uio << 8
        pads = c.uo | c.uio_out << 8 | c.uio_oe << 16
        for n, p in self.on.items():
            if n not in self.length:
                tr, v = self.trace[n], pads & p.pads
                if not tr or tr[-1][1] != v:
                    tr.append((t - self.t0[n], v))
            m, v = p.drive(t, c)
            lv = lv & ~m | v
        return lv & 0xF7 | self.hl.level(c) << 3, lv >> 8

    def close(self, n):
        self.length[n] = self.c.cycle - self.t0[n]

    def done_step(self, text):
        self.steps.append((text, self.c.cycle, [n for n, (_, e, _) in PROGS.items() if self.c.eng[e].run and n in self.on
                                                and n not in self.length], {n: p.tally() for n, p in self.on.items()}))


class Port:
    # port of host/jspe.py's Link on the simulated host line; step(n) runs n clocks
    def __init__(self, rig, step):
        self.rig, self.step, self.n = rig, step, len(rig.hl.got)
        jspe.time = types.SimpleNamespace(ticks_ms=lambda: rig.c.cycle // 50000, ticks_diff=lambda a, b: a - b)

    def cmd(self, d):
        self.rig.hl.send(bytes(d))

    cmd_noflow = cmd

    def data(self, d):
        assert ESC not in d                               # keeps the record of the line simple
        self.rig.hl.send(bytes(d), is_data=True)

    def flow(self, on):                                   # H_RDY holds back data bytes only
        pass

    def txdone(self):
        self.step(8)
        return self.rig.hl.idle()

    def read(self):
        self.step(8)
        n, self.n = self.n, len(self.rig.hl.got)
        return bytes(self.rig.hl.got[n:])


def link(rig, step):
    saved = jspe.UartPort
    jspe.UartPort = lambda *a: Port(rig, step)
    try:
        rig.k = jspe.Link(None, CLK, B=rig.hl.B)
    finally:
        jspe.UartPort = saved
    return rig.k


# ---------------- the demo itself
def hot(rig, step, files, plant=None):
    k = link(rig, step)
    chars = iter((b"Cleo keeps talking while its neighbours change. " * 9))

    def say(n):
        s = bytes(next(chars) for _ in range(n))
        rig.text += s
        k.send(0, s)
        k.sent(2)                                         # returns when the last ones wait in the chip's FIFO

    def load(n):
        t = rig.c.cycle
        k.load(files[n], keep=True, run=False)
        rig.marks.append(("load", PROGS[n][1], t, rig.c.cycle))
        rig.coming[PROGS[n][1]] = n

    def quiet(n, limit=20000):
        rig.on[n].go, rig.last_call[n] = False, rig.c.cycle
        for _ in range(limit // 40):
            if rig.on[n].quiet():
                return
            step(40)

    load("uart")
    k.start(0)
    say(7)
    rig.done_step("load UART on engine 0, start it")

    load("spi")
    k.start(1)
    say(7)
    rig.done_step("load SPI on engine 1, start it")

    load("i2c")
    k.wrmem(REGS_AT, REGS)
    while k.rdreg(0x08) >> 14 & 1:                        # EST0: characters left in the FIFO
        pass
    step(2 * CHAR)                                        # the last one is out: the line is idle
    k.stop(0)
    k.start(2)
    k.sent()
    step(12000)
    rig.done_step("load I2C on engine 2, stop UART, start I2C")

    k.start(0)
    say(7)
    rig.done_step("start UART again")

    quiet("spi")
    k.stop(1)
    k.sent()
    step(8)
    rig.close("spi")
    load("joybus")
    k.start(1)
    k.send(1, bytes(REPORTS[0]))
    say(7)
    if plant:
        rig.planted = rig.c.cycle
        plant(k)
    k.send(1, bytes(REPORTS[1]))
    say(9)
    step(5 * CHAR)
    for n in ("i2c", "joybus"):
        quiet(n)
    step(400)
    k.poll()
    rig.done_step("stop SPI, load Joybus in its place, start it")
    for n in ("uart", "i2c", "joybus"):
        rig.close(n)
    return rig


def alone(rig, step, files, name, seen):
    # the same program as the only one of the chip; seen: the Rig of the hot-swap run
    e = PROGS[name][1]
    k = link(rig, step)
    k.load(files[name], run=False)
    if name == "i2c":
        k.wrmem(REGS_AT, REGS)
    k.op(e)
    k.sent()
    rig.text = seen.text
    t1 = seen.t0[name] + seen.length[name]
    first = max(t for t, b in for_engine(seen.hl.log, e, 0, seen.t0[name]) if b[1] >> 4 == 3)
    todo = for_engine(seen.hl.log, e, first, t1)
    # sent from here: at the next clock with the same slot phase, everything else at the same distance from it
    at = rig.c.cycle + 8
    at += (first - at) % 4
    rig.coming[e] = name
    rig.replay = [(t - first + at, b) for t, b in todo]
    if name in seen.last_call:
        step(at + seen.last_call[name] - first - rig.c.cycle)
        rig.on[name].go = False
    step(at + t1 - first - rig.c.cycle)
    rig.close(name)
    k.poll()
    return rig


def differ(name, a, b):
    # first clock from the start in which the pads differ, or None
    x, y, n = a.trace[name], b.trace[name], min(a.length[name], b.length[name])
    assert a.length[name] == b.length[name] and x[0][0] == y[0][0] == 0
    for p, q in zip(x + [(n, None)], y + [(n, None)]):
        if p != q:
            return min(p[0], q[0])
    return None


def same_bytes(name, a, b):
    # the engine's bytes and events to the host; only spi shares its engine, and it sends none
    e = PROGS[name][1]
    if name == "spi":
        assert not b.k.rx.get(e) and not b.k.events
        return
    x, y = ([bytes(r.k.rx.get(e, b"")), [v for v in r.k.events if v[0] == e]] for r in (a, b))
    assert x == y, (name, x, y)


def good(rig):
    # every partner content after every step, no notice from the chip, slot map untouched
    for text, _, _, tally in rig.steps:
        assert all(bad == 0 and ok for ok, bad in tally.values()), (text, tally)
    assert rig.k.notes == [] and not any(e.ovr or e.trap for e in rig.c.eng) and rig.c.slotmap == 0xE4, rig.k.notes


def table(rig):
    return ["step %d: %s | to clock %d | running: %s | %s" % (
        i, text, t, ", ".join(run), ", ".join("%s %d good %d bad" % ((n,) + v) for n, v in tally.items()))
        for i, (text, t, run, tally) in enumerate(rig.steps, 1)]


# mistakes of a host, made while UART, I2C and Joybus run: name -> what it does, and the program that must show it
FAULTS = {"memory": lambda k: k.wrmem(PROGS["i2c"][2]["ORG"] + 6, [0]),            # one word of the running I2C program
          "pad": lambda k: k.wrreg(0x18 + 5, 0)}                                  # SDA pad of the I2C program off


# ---------------- on the simulator alone
def iss(run, *a, **kw):
    c = Chip(direct=False)
    c.mem = list(FILL)
    rig = Rig(c, LoggedLink(16))

    def step(n):
        for _ in range(n):
            c.step(*rig.inputs(c.cycle))
            rig.hl.sample(c)
    step(50)
    rig.hl.send(bytes([ESC, 0x72, 0x01, 2, 0]))           # 4 clk per bit
    while not rig.hl.idle():
        step(8)
    step(60)
    rig.hl.B = 4
    return run(rig, step, *a, **kw)
