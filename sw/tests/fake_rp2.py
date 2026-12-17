# Fake MicroPython rp2 / machine / uctypes / time for running host/jspe.py's PIO link in CPython: asm_pio emits
# RP2040-datasheet opcodes, StateMachine runs them on sw/pio_emu.py, DMA fills the ring, World clocks it with the ISS.
# I-34: machine.UART (8N1, CTS on H_RDY), machine.PWM and ttboard DemoBoard for jspe.py's UART path and
# host/scenario_board.py. install_board(pl011=True): clk_peri and the PL011 divider as on the RP2350 (D465). PIO pin ranges follow
# gpio_base as in MicroPython (rp2_pio.c) and pico-sdk (pio_sm_set_config).
import os
import sys
import types
from fractions import Fraction
from pio_emu import SM

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "host"))

CONST = dict(pins=0, x=1, y=2, null=3, pindirs=4, pc=5, isr=6, osr=7, gpio=0, pin=6, irq=2, not_x=1, x_dec=2,
             not_y=3, y_dec=4, x_not_y=5, not_osre=7, block=0x21, noblock=0x01, iffull=0x40, ifempty=0x40)


class _Ins:
    def __init__(self, a, w):
        self.a, self.i = a, len(a.words)
        a.words.append(w)

    def __getitem__(self, d):
        assert 0 <= d < 32
        self.a.words[self.i] |= d << 8
        return self

    def side(self, v):
        self.a.sides[self.i] = v
        return self


class _Asm:
    def __init__(self):
        self.labels, self.words, self.wrap_target, self.wrap = {}, [], 0, None
        self.sides = {}                           # instruction -> one-bit side-set value

    def ns(self):
        a = self

        def e(w):
            return _Ins(a, w)

        def label(n):
            a.labels[n] = len(a.words)

        def jmp(cond, lab=None):
            if lab is None:
                cond, lab = 0, cond
            return e(cond << 5 | a.labels.get(lab, 0))

        def wait(pol, src, idx):
            return e(0x2000 | pol << 7 | {0: 0, 6: 1, 2: 2}[src] << 5 | idx)

        def push(v=0, v2=0):
            v |= v2
            return e(0x8000 | ((v | 0x20) if not v & 1 else v) & 0x60)

        def pull(v=0, v2=0):
            v |= v2
            return e(0x8080 | ((v | 0x20) if not v & 1 else v) & 0x60)

        def wrap_target():
            a.wrap_target = len(a.words)

        def wrap():
            a.wrap = len(a.words) - 1

        return dict(CONST, label=label, jmp=jmp, wait=wait, push=push, pull=pull, wrap=wrap,
                    wrap_target=wrap_target, nop=lambda: e(0xA042),
                    in_=lambda s, n: e(0x4000 | s << 5 | n & 31), out=lambda d, n: e(0x6000 | d << 5 | n & 31),
                    mov=lambda d, s: e(0xA000 | d << 5 | s), set=lambda d, v: e(0xE000 | d << 5 | v))


class Prog:
    def __init__(self, words, kw, wt, wr, sides):
        self.words, self.kw, self.wrap_target, self.wrap = words, kw, wt, wr
        self.side_n = int("sideset_init" in kw)                       # one side-set pin at most
        self.side_opt = bool(self.side_n) and len(sides) < len(words)  # rp2.py: optional unless on every instruction
        for i, v in sides.items():
            assert self.side_n and words[i] >> 8 & 31 < 1 << (4 - self.side_opt)
            words[i] |= (2 | v) << 11 if self.side_opt else v << 12


def asm_pio(**kw):
    def dec(f):
        g, saved = f.__globals__, dict(f.__globals__)
        try:
            a = _Asm()
            for _ in range(2):                    # pass 1 resolves forward labels
                a.words = []
                g.update(a.ns())
                f()
        finally:
            g.clear()
            g.update(saved)
        return Prog(a.words, kw, a.wrap_target, a.wrap, a.sides)
    return dec


def assemble1(text):
    a = _Asm()
    eval(text, a.ns())
    return a.words[0]


class PIO:
    OUT_LOW, OUT_HIGH, IN_LOW, IN_HIGH, SHIFT_LEFT, SHIFT_RIGHT = 2, 3, 0, 1, 0, 1
    bases = {}

    def __init__(self, n):
        self.n = n

    def gpio_base(self, b=None):
        if b is not None:
            if int(b) not in (0, 16):
                raise ValueError("invalid GPIO base")
            if int(b) != PIO.bases.get(self.n, 0) and any(i // 4 == self.n for i in World.cur.sms):
                raise OSError(22)                 # programs are loaded (pio_set_gpio_base)
            PIO.bases[self.n] = int(b)
        return PIO.bases.get(self.n, 0)


class StateMachine:
    def __init__(self, sid, prog=None, freq=-1, **kw):
        self.sid = sid
        if prog is not None:
            self.init(prog, freq, **kw)

    def init(self, prog, freq=-1, in_base=None, out_base=None, set_base=None, jmp_pin=None, sideset_base=None, **_):
        w = World.cur
        k = prog.kw
        lo = PIO.bases.get(self.sid // 4, 0)
        for nm, b in (("out", out_base), ("set", set_base), ("sideset", sideset_base)):
            if b is not None and not lo <= int(b) < lo + 32:
                raise ValueError("%s_base not within gpio_base range" % nm)
        for nm, b in (("in_base", in_base), ("jmp_pin", jmp_pin)):      # no exception on the RP2350: the pins stay GPIO0
            assert b is None or lo <= int(b) < lo + 32, "%s GPIO%d needs PIO.gpio_base" % (nm, b)
        in_base, out_base, set_base, jmp_pin, sideset_base = (
            int(b or 0) for b in (in_base, out_base, set_base, jmp_pin, sideset_base))
        assert w.sys_hz % freq == 0, (w.sys_hz, freq)
        lv = {}
        for key, base in (("set_init", set_base), ("out_init", out_base), ("sideset_init", sideset_base)):
            if key in k:
                lv[int(base)] = 1 if k[key] == PIO.OUT_HIGH else 0
        self.sm = SM(prog.words, div=w.sys_hz // freq, in_base=int(in_base), out_base=int(out_base),
                     set_base=int(set_base), jmp_pin=int(jmp_pin),
                     in_shift_right=k.get("in_shiftdir", 0) == 1, out_shift_right=k.get("out_shiftdir", 0) == 1,
                     wrap_target=prog.wrap_target, wrap=prog.wrap, levels=lv, autopull=k.get("autopull", False),
                     pull_thresh=k.get("pull_thresh", 32), sideset_count=prog.side_n, sideset_opt=prog.side_opt,
                     sideset_base=sideset_base)
        self.on = False
        w.sms[self.sid] = self

    def active(self, v=None):
        if v is not None:
            self.on = bool(v)
        return self.on

    def put(self, v, shift=0):
        w = World.cur
        for x in (v if hasattr(v, "__len__") else [v]):
            n = 0
            while len(self.sm.txf) >= 4:
                w.step()
                n += 1
                if n > w.put_limit:
                    raise TimeoutError("sm.put blocked")
            self.sm.put(x << shift)

    def get(self):
        w = World.cur
        while not self.sm.rxf:
            w.step()
        return self.sm.rxf.popleft()

    def tx_fifo(self):
        World.cur.run(8)                          # polling takes time
        return len(self.sm.txf)

    def rx_fifo(self):
        World.cur.run(8)
        return len(self.sm.rxf)

    def exec(self, text):
        self.sm.exec_now(assemble1(text))


class DMA:
    n = 0

    def __init__(self):
        self.channel = DMA.n
        DMA.n += 1
        self._count = 0
        World.cur.dmas.append(self)

    def pack_ctrl(self, **kw):
        return kw

    def config(self, read, write, count, ctrl, trigger=False):
        self.read, self.write_addr, self.ctrl = read, write, ctrl
        self.mode, self.reload = count >> 28, count & 0x0FFFFFFF   # RP2350 TRANS_COUNT: 0 = normal, 1 = TRIGGER_SELF
        assert self.mode in (0, 1)
        self._count = self.reload
        k = ctrl["treq_sel"]
        self.sid = (k // 8) * 4 + k % 4
        assert k % 8 >= 4 and read == 0x50200000 + 0x100000 * (k // 8) + 0x20 + 4 * (k % 4) + 3

    @property
    def count(self):
        World.cur.run(World.cur.poll_cycles)     # a Python poll takes time
        return self.mode << 28 | self._count

    def service(self, w):
        s = w.sms.get(self.sid)
        if not s or not s.sm.rxf or not self._count:
            return
        R = 1 << self.ctrl["ring_size"]
        buf, base = w.mem_at(self.write_addr)
        buf[self.write_addr - base] = s.sm.rxf.popleft() >> 24 & 0xFF
        self.write_addr = (self.write_addr & ~(R - 1)) | ((self.write_addr + 1) & (R - 1))
        self._count -= 1
        if self._count == 0 and self.mode == 1:              # CHAIN_TO = own channel does not restart it
            self._count = self.reload


class _Mem32:
    # machine.mem32: UARTx CTSEN (write) and PIO SMx_INSTR (base 0x50200000 + 0x100000 x pio, 0x0D8 + 0x18 x sm) = word at the SM's PC
    def __init__(self, w):
        self.w = w

    def __getitem__(self, a):
        pio, off = divmod(a - 0x50200000, 0x100000)
        k, r = divmod(off - 0x0D8, 0x18)
        assert 0 <= pio < 3 and 0 <= k < 4 and r == 0, hex(a)
        s = self.w.sms[4 * pio + k].sm
        return s.prog[s.pc]

    def __setitem__(self, a, v):
        # UARTCR.CTSEN through the atomic set / clear aliases
        uid, off = divmod(a - 0x40070000, 0x8000)
        assert uid in (0, 1) and off in (0x2030, 0x3030) and v == 1 << 15, hex(a)
        (self.w.uart if uid else self.w.uart0).flow = UART.CTS if off == 0x2030 else 0


class World:
    # chip ISS at clk = sys / 2; GPIO20 -> ui_in[3]; uo_out[4] -> GPIO37, uo_out[5] -> GPIO38 (+ pad delay, 2-FF sync)
    cur = None

    def __init__(self, chip, sys_hz=96_000_000, pad=0, ui=lambda c: 0x80, ratio=2, poll_cycles=96, put_limit=2_000_000):
        World.cur = self
        DMA.n = 0
        PIO.bases = {}
        self.pl011, self.peri_hz = False, 48_000_000         # clk_peri, used when pl011 is set
        self.chip, self.sys_hz, self.pad, self.ui = chip, sys_hz, pad, ui
        self.poll_cycles, self.put_limit, self.ratio = poll_cycles, put_limit, ratio      # sys = ratio x clk
        self.sms, self.dmas, self.bufs = {}, [], []
        self.cycle = 0
        self.hist = [(1, 0)] * (pad + 3)
        self.on_clk = None
        self.ext = {}                                       # GPIO -> level seen by the state machines
        self.uart0 = None                                    # UART0 = partner on ui_in / uo_out (PINS.md 3.1)
        self.uart, self.pins, self.hold = None, None, False   # fake UART; pins(c, ui, uio) -> (ui, uio); chip in reset
        self.time = types.SimpleNamespace(ticks_ms=lambda: self.cycle * 1000 // self.sys_hz,
                                          ticks_diff=lambda a, b: a - b, sleep_us=self.sleep_us,
                                          sleep_ms=lambda ms: self.sleep_us(1000 * ms))

    def freq(self, f=None, peri=48_000_000):
        # machine.freq(f) leaves clk_peri at 48 MHz, machine.freq(f, f) puts it on the system PLL (modmachine.c)
        if f is None:
            return self.sys_hz
        assert f == self.sys_hz, "the clk PWM is set for another system clock"
        if peri not in (48_000_000, f):
            raise ValueError("peripheral freq must be 48_000_000 or the same as the MCU freq")
        self.peri_hz = peri

    def sleep_us(self, us):
        self.run(us * self.sys_hz // 1_000_000)

    def addressof(self, buf):
        a = 0x20000000 + 0x123 + sum(len(b) + 0x40 for b in self.bufs)
        self.bufs.append(buf)
        return a

    def mem_at(self, addr):
        a = 0x20000000 + 0x123
        for b in self.bufs:
            if a <= addr < a + len(b):
                return b, a
            a += len(b) + 0x40
        raise AssertionError("DMA write outside known buffers")

    def tx_level(self):
        if self.uart:
            return self.uart.line
        s = self.sms.get(0)
        return s.sm.levels.get(20, 1) if s else 1

    def step(self):
        c = self.chip
        self.hist.append(((c.uo >> 4) & 1, (c.uo >> 5) & 1))
        self.hist.pop(0)
        h_tx, h_rdy = self.hist[0]                  # pad delay + 2-cycle input synchronizer
        lv = {37: h_tx, 38: h_rdy, **self.ext}
        if self.uart:
            self.uart.step(h_tx, h_rdy)
        if self.uart0:
            self.uart0.step(c.uo >> (self.uart0.rx - 33) & 1, 0)
        for s in list(self.sms.values()):
            if s.on:
                s.sm.step(lambda g: lv.get(g, 1))
        for d in self.dmas:
            d.service(self)
        if self.cycle % self.ratio == self.ratio - 1 and not self.hold:
            ui = self.ui(c) & ~8 | self.tx_level() << 3
            if self.uart0:
                n = self.uart0.tx - 17
                ui = ui & ~(1 << n) | self.uart0.line << n
            uio = (~c.uio_oe | c.uio_out) & 0xFF
            if self.pins:
                ui, uio = self.pins(c, ui, uio)
            c.step(ui, uio)
            if self.on_clk:
                self.on_clk(c)
        self.cycle += 1

    def run(self, n):
        for _ in range(n):
            self.step()


def install(chip, **kw):
    # fake modules into sys.modules, a fresh World; returns (world, jspe) with jspe.time on the world clock
    w = World(chip, **kw)
    rp2 = types.ModuleType("rp2")
    rp2.asm_pio, rp2.PIO, rp2.StateMachine, rp2.DMA = asm_pio, PIO, StateMachine, DMA
    machine = types.ModuleType("machine")
    machine.Pin = type("Pin", (int,), {})
    machine.freq = w.freq
    machine.mem32 = _Mem32(w)
    uct = types.ModuleType("uctypes")
    uct.addressof = w.addressof
    sys.modules.update(rp2=rp2, machine=machine, uctypes=uct)
    import jspe
    jspe._progs = None
    jspe.time = w.time
    return w, jspe


def pl011_bit(peri_hz, baud):
    # seconds per bit of uart_set_baudrate (pico-sdk uart.c): 16 x (ibrd + fbrd / 64) clk_peri cycles, divider >= 1
    d = 8 * peri_hz // baud + 1
    n = 64 if d < 128 else 64 * (d >> 7) + ((d & 127) >> 1)
    return Fraction(n, 4 * peri_hz)


class UART:
    # RP2350 PL011 on the link pins: 8N1, sys_hz / baudrate cycles per bit; with flow=CTS a byte starts only while
    # H_RDY (CTS) is low. corrupt(i, byte) -> byte alters the i-th byte on the wire (tests).
    CTS = 2

    def __init__(self, uid, **kw):
        w = World.cur
        self.w, self.tx, self.rx = w, int(kw.get("tx", 20)), int(kw.get("rx", 37))
        for p, odd in ((self.tx, 0), (self.rx, 1)):          # IS_VALID_TX / RX (machine_uart.c, RP2350)
            if p % 2 != odd or (p + 4 >> 3 & 1) != uid:
                raise ValueError("bad TX or RX pin")
        if uid:
            w.uart = self
        else:
            w.uart0 = self
        self.q, self.rxb = bytearray(), bytearray()
        self.line, self.bits, self.t, self.n = 1, None, 0, 0
        self.rs, self.rt, self.rv = 0, 0, 0                  # receiver: 0 idle, 1 in frame, 2 wait for idle
        self.flow, self.div, self.rxbuf, self.txbuf = 0, 32, 256, 32
        self.corrupt, self.opened = None, False
        self.init(**kw)

    def init(self, baudrate=None, flow=None, rxbuf=None, **_):
        if baudrate:
            if self.w.pl011:
                d = pl011_bit(self.w.peri_hz, baudrate) * self.w.sys_hz
                self.div = int(d) if d.denominator == 1 else d
            else:
                assert self.w.sys_hz % baudrate == 0, (self.w.sys_hz, baudrate)
                self.div = self.w.sys_hz // baudrate
        if flow is not None:
            self.flow = flow
        if rxbuf:
            self.rxbuf = rxbuf
        if self.opened:                                      # uart_init resets the PL011: bytes that arrive meanwhile are lost
            n = len(self.rxb)
            self.w.run(960)                                  # 10 us for the Python call, assumed
            del self.rxb[n:]
            self.rs = 0
        self.opened = True

    def step(self, h_tx, h_rdy):
        if self.bits is None and self.q and not (self.flow & UART.CTS and h_rdy):
            b = self.q.pop(0)
            if self.corrupt:
                b = self.corrupt(self.n, b)
            self.n += 1
            self.bits, self.t = [0] + [b >> j & 1 for j in range(8)] + [1], 0
        if self.bits is not None:
            self.line = self.bits[int(self.t // self.div)]
            self.t += 1
            if self.t >= 10 * self.div:
                self.bits = None
        d = self.div
        if self.rs == 0 and h_tx == 0:
            self.rs, self.rt, self.rv = 1, 0, 0
        elif self.rs == 1:
            self.rt += 1
            k = int(self.rt // d)
            mid = self.rt == int((2 * k + 1) * d // 2)
            if mid and 1 <= k <= 8:
                self.rv |= h_tx << (k - 1)
            elif mid and k == 9:
                if h_tx and len(self.rxb) < self.rxbuf:
                    self.rxb.append(self.rv)
                self.rs = 0 if h_tx else 2                   # framing error / break: drop, wait for idle
        elif self.rs == 2 and h_tx:
            self.rs = 0

    def _run_until(self, done):
        n = 0
        while not done():
            self.w.step()
            n += 1
            if n > self.w.put_limit:
                raise TimeoutError("uart blocked")

    def write(self, b):
        self.q += bytes(b)
        self._run_until(lambda: len(self.q) <= self.txbuf)
        return len(b)

    def flush(self):
        self._run_until(lambda: not self.q and self.bits is None)

    def txdone(self):
        self.w.run(8)
        return not self.q and self.bits is None

    def any(self):
        self.w.run(self.w.poll_cycles)
        return len(self.rxb)

    def read(self, n=-1):
        n = len(self.rxb) if n is None or n < 0 else n
        d = bytes(self.rxb[:n])
        del self.rxb[:n]
        return d


class Pin(int):
    IN, OUT, OPEN_DRAIN, PULL_UP = 0, 1, 2, 1
    calls = []                                          # (pin, args, kwargs) and ("reset", on), in order; mode and pull are not modelled

    def __new__(cls, n, *a, **k):
        cls.calls.append((int(n), a, k))
        return int.__new__(cls, n)


class PWM:
    # square wave on an RP-driven pin of the board (raw_pin = _Raw)
    def __init__(self, raw, freq, duty_u16):
        w = World.cur
        self.raw, self.per = raw, w.sys_hz // freq
        self.hi = self.per * duty_u16 // 65535
        self.t0 = w.cycle
        raw.pwm = self

    def level(self, cycle):
        return int((cycle - self.t0) % self.per < self.hi)

    def deinit(self):
        self.raw.pwm = None


class _Raw:
    def __init__(self):
        self.v, self.pwm = 0, None

    def value(self, v=None):
        if v is not None:
            self.v = int(v)
        return self.v


class _TTPin:
    def __init__(self, board, name):
        self.board, self.name, self.mode, self.pull, self.raw_pin = board, name, Pin.IN, "down", _Raw()

    def driven(self):
        return self.mode == Pin.OUT

    def level(self, cycle):
        return self.raw_pin.pwm.level(cycle) if self.raw_pin.pwm else self.raw_pin.v

    def __call__(self):
        return self.level(World.cur.cycle) if self.driven() else 0   # released, no pull: reads low here


class DemoBoard:
    # ttboard.demoboard.DemoBoard (tt-micropython-firmware @15ba5ce): only what host/coldstart.py calls
    inst = None

    def __init__(self, w):
        self.w, self.mode = w, 0
        self.clk_hz = None
        self.pins = types.SimpleNamespace(project_clk_driven_by_RP2=lambda on: None)
        for nm in ["ui_in%d" % n for n in range(8)] + ["uio%d" % n for n in range(8)] + \
                  ["uo_out%d" % n for n in range(8)]:
            setattr(self.pins, nm, _TTPin(self, nm))
        self.uio_oe_pico = types.SimpleNamespace(value=0)
        self.shuttle = types.SimpleNamespace(tt_um_notcleo_jspe=types.SimpleNamespace(enable=lambda: None))
        self.resets = 0

    @classmethod
    def get(cls):
        return cls.inst

    def reset_project(self, on):
        Pin.calls.append(("reset", on))
        if self.w.hold and not on:
            self.w.chip.reset()
            self.resets += 1
        self.w.hold = bool(on)

    def clock_project_PWM(self, hz):
        assert hz * self.w.ratio == self.w.sys_hz, (hz, self.w.sys_hz)
        self.clk_hz = hz

    def rp_levels(self, ui, uio):
        # RP-driven ui / uio pins (other than ui_in3 = UART TX) override the defaults
        for n in range(8):
            p = getattr(self.pins, "ui_in%d" % n)
            if n != 3 and p.driven():
                ui = ui & ~(1 << n) | p.level(self.w.cycle) << n
            q = getattr(self.pins, "uio%d" % n)
            if q.driven():
                uio = uio & ~(1 << n) | q.level(self.w.cycle) << n
        return ui, uio


def install_board(chip, clk_hz, pl011=False, ratio=2, **kw):
    # install() plus machine.UART / PWM / Pin and ttboard for host/jspe.py's UART path and host/scenario_board.py;
    # returns (world, board, modules) with every host module's time on the world clock
    w, jspe = install(chip, sys_hz=ratio * clk_hz, ratio=ratio, **kw)
    w.pl011 = pl011
    w.hold = True                                       # power-up: the board holds the project in reset
    machine = sys.modules["machine"]
    machine.UART, machine.PWM, machine.Pin = UART, PWM, Pin
    b = DemoBoard(w)
    DemoBoard.inst = b
    tb = types.ModuleType("ttboard")
    tb.demoboard = types.ModuleType("ttboard.demoboard")
    tb.demoboard.DemoBoard = DemoBoard
    tb.mode = types.ModuleType("ttboard.mode")
    tb.mode.RPMode = types.SimpleNamespace(ASIC_MANUAL_INPUTS=1)
    sys.modules.update({"ttboard": tb, "ttboard.demoboard": tb.demoboard, "ttboard.mode": tb.mode})
    w.time.ticks_us = lambda: w.cycle * 1_000_000 // w.sys_hz
    mods = {"jspe": jspe}
    for name in ("coldstart", "monitor", "measure", "scenario_board"):
        sys.modules.pop(name, None)
        m = __import__(name)
        m.time = w.time
        mods[name] = m
    return w, b, mods

