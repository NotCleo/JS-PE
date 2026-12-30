# Host side of the I2C bridge: i2c_tgt.s on the instruction-set simulator, its pins wired-AND with the guest's lines.
# The chip's clock runs only for an edge of the guest and while the chip itself holds a line.
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "sw"), os.path.join(ROOT, "sw", "tests"), os.path.join(ROOT, "host")]
import fault                                                                   # noqa: E402
from harness import prog                                                       # noqa: E402
from jspe_iss import Chip                                                      # noqa: E402

SCL, SDA = 6, 5
EDGE = 32               # clk after every edge: i2c_tgt.s needs phases >= 30


class Lm75:
    # the RP2350's part: register map of an LM75 behind i2c_tgt.s
    CONF = (0,)

    def __init__(self):
        self.regs = {1: list(self.CONF), 2: [0x4B, 0], 3: [0x50, 0]}
        self.set(25500)
        self.ptr, self.k = 0, 0
        self.log = []

    def set(self, mdeg):
        # 11-bit format, 0.125 degrees per step
        v = mdeg // 125 << 5 & 0xFFFF
        self.regs[0] = [v >> 8, v & 255]

    def write(self, data):
        if data:
            self.ptr = data[0] & 3
            for k, b in enumerate(data[1:3]):
                if self.ptr and k < len(self.regs[self.ptr]):
                    self.regs[self.ptr][k] = b
        self.log.append(("write", bytes(data).hex()))

    def start_read(self):
        self.k = 0
        self.log.append(("read", self.ptr))

    def next(self):
        r = self.regs[self.ptr]
        self.k += 1
        return r[(self.k - 1) % len(r)]


class Tmp102(Lm75):
    # as above, two-byte registers; bits the part never lets a write change: CONF resolution and alert
    CONF = (0x60, 0xA0)

    def write(self, data):
        super().write(data)
        if self.ptr == 1 and len(data) > 1:
            self.regs[1][0] = self.regs[1][0] & 0x9F | 0x60
            self.set(self.mdeg)

    def set(self, mdeg):
        # 0.0625 degrees per step; extended mode (CONF bit 4, which the kernel driver sets) has 13 bits instead of 12
        self.mdeg = mdeg
        v = mdeg * 16 // 1000 << (3 if self.regs[1][1] & 0x10 else 4) & 0xFFFF
        self.regs[0] = [v >> 8, v & 255]


class Regs:
    # the RP2350's part for parts with a byte pointer that counts up: 24C02, DS1307; inc = False: PCA9554
    # at_stop: a write counts only when its STOP comes (24C02); without: from each ACK on (DS1307, by its data sheet)
    def __init__(self, data, size, inc=True, fixed=(), at_stop=False):
        self.mem = list(data) + [0] * (size - len(data))
        self.at_stop = at_stop
        self.ptr, self.inc, self.fixed, self.log = 0, inc, fixed, []     # fixed: read-only registers

    def write(self, data):
        if data:
            self.ptr = data[0] % len(self.mem)
        for b in data[1:]:
            if self.ptr not in self.fixed:
                self.mem[self.ptr] = b
            self.step()
        self.log.append(("write", bytes(data).hex()))

    def step(self):
        if self.inc:
            self.ptr = (self.ptr + 1) % len(self.mem)

    def start_read(self):
        self.log.append(("read", self.ptr))

    def next(self):
        b = self.mem[self.ptr]
        self.step()
        return b


def crc8(data):
    # SMBus PEC: x^8 + x^2 + x + 1 over every byte of the message
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = (c << 1 ^ 0x107 if c & 0x80 else c << 1) & 0xFF
    return c


class PecReg:
    # one register read with PEC (i2c_tgt.s built with PEC = 1: control byte, then data byte); bad = its PEC is wrong
    def __init__(self, value, bad=False):
        self.value, self.bad, self.k, self.log = value, bad, 0, []

    def write(self, data):
        self.log.append(("write", bytes(data).hex()))

    def start_read(self):
        self.k = 0

    def next(self):
        self.k += 1
        if self.k == 1:
            return [0, self.value]
        return [0, 0x55] if self.bad else [1, 0]        # a wrong byte in the place of the PEC, or the chip's own


class Target:
    EDGE = EDGE

    def __init__(self, dev, addr=0x48, **defs):
        self.img = prog("i2c_tgt", ADDR=addr, **defs)
        self.c = Chip()
        self.c.boot(self.img, phase=0)
        self.dev, self.addr = dev, addr
        self.gscl = self.gsda = 1                       # guest: 1 = released
        self.buf, self.reading, self.nread = [], False, 0
        self.cut = None                                 # data bytes kept when the chip NACKs one of a write
        self.short = 0                                  # the bench holds SDA low (a fault outside the chip)
        # a second controller pulls SDA low: rival = (which START from now on, which bit after it)
        self.rival, self.pulled, self.nbit, self.nstart = None, 0, 0, 0
        self.fw = None
        self.pace = 0.0005
        self.wave = []                                  # (clk, guest ns or None, bus scl, bus sda, chip scl, chip sda)
        self.ns = None
        self.run(200)

    def low(self, b):
        return self.c.uio_oe >> b & 1 & ~(self.c.uio_out >> b)

    def levels(self):
        return (int(self.gscl and not self.low(SCL)),
                int(self.gsda and not self.low(SDA) and not self.short and not self.pulled))

    def run(self, n):
        for _ in range(n):
            scl, sda = self.levels()
            row = (scl, sda, self.low(SCL), self.low(SDA))
            if not self.wave or self.wave[-1][2:] != row:
                self.wave.append((self.c.cycle, self.ns) + row)
            self.c.step(0x08, scl << SCL | sda << SDA)
        self.service()

    def at(self, label, k=0):
        e = self.c.eng[0]
        return e.waiting and e.PC == self.img.label(label) + k

    def service(self):
        # the engine's state (EST, readable over the host link) tells an address byte from data
        self.buf += self.c.host_bytes(0)
        self.c.host_out[0].clear()
        if self.at("rdbyte", 2) and not self.c.host_in[0] and self.c.rx[0].empty():
            if not self.reading:
                self.buf.pop()                          # the read address
                self.flush(stop=False)
                self.dev.start_read()
                self.reading = True
            b = self.dev.next()
            self.c.host_in[0].extend(b if isinstance(b, list) else [b])
        elif self.at("idle", 1):
            self.flush()

    def flush(self, stop=True):
        if self.buf:
            data = self.buf[1:][:self.cut]              # after the write address
            self.dev.write(data if stop or not getattr(self.dev, "at_stop", False) else data[:1])
            self.cut = None
        self.buf, self.reading = [], False

    def arm(self, typ, pos=0, arg=0, keep=None):
        # the fault word of the FAULTS = 1 build, as host/fault.py writes it over the host link
        self.c.mem[fault.FAULT_W] = fault.check(fault.word("i2c_tgt", typ, pos, arg), "i2c_tgt")
        self.cut = keep                                 # bytes the part takes over when a data byte is NACKed

    def disarm(self):
        self.c.mem[fault.FAULT_W] = 0

    def edge(self, line, v, ns):
        if line == "scl":
            self.gscl = v
            if not v and self.rival is not None:        # bits are counted from START, the ACK is bit 8
                self.pulled = int((self.nstart, self.nbit) == self.rival)
                if (self.nstart, self.nbit) > self.rival:
                    self.rival = None
                self.nbit += 1
        else:
            if not v and self.levels() == (1, 1):       # START
                self.nbit = 0
                self.nstart += 1
            self.gsda = v
        self.ns = ns
        self.settle()

    def settle(self):
        # the guest hears of a level only after the chip has been clocked with it for EDGE clk: SCL released on the last
        # clock of a step would otherwise be pulled low again before the chip has seen it high
        while True:
            lv = self.levels()
            self.run(EDGE)
            if self.levels() == lv:
                return lv

    def holding(self):
        # seconds to wait for the guest before EDGE more clocks run; None = at rest. A stretch of 4,080 clk is 85 steps,
        # so `pace` fixes its length in the guest's time, however fast the simulator is
        if self.gscl and self.low(SCL):
            return self.pace
        return 0.002 if self.gscl and self.low(SDA) else None


def bit_rate(wave):
    # SCL rises per second of guest time, over the bits of transfers (gaps over 50 ms are idle time)
    rises, clks, prev = [], [], 1
    for clk, ns, scl, *_ in wave:
        if scl and not prev and ns:
            rises.append(ns)
            clks.append(clk)
        prev = scl
    d = [(b - a) / 1e9 for a, b in zip(rises, rises[1:]) if 0 < b - a < 5e7]
    c = sorted(b - a for a, b in zip(clks, clks[1:]))
    return (len(rises), len(d) / sum(d) if d else 0, c[len(c) // 2] if c else 0)


def text(wave):
    # the bus as one line: S 90A 00A S 91A 19A 80N P, low SCL held by the chip as <n clk>
    out, bits, prev, first = [], [], None, False
    for r in wave:
        clk, scl, sda = r[0], r[2], r[3]
        if prev:
            pclk, pscl, psda, chip = prev
            if chip and not pscl and clk - pclk > 1500:
                out.append("<SCL low %d clk>" % (clk - pclk))
            if scl and pscl and sda != psda:
                if bits[1:]:                            # one bit is the clock pulse of this START or STOP
                    out.append("(%s)" % "".join(map(str, bits)))
                out.append("P" if sda else "S")
                bits, first = [], not sda
            elif pscl and not scl and first:
                first = False
            elif pscl and not scl and out:
                bits.append(psda)
                if len(bits) == 9:
                    out.append("%02X%s" % (int("".join(map(str, bits[:8])), 2), "N" if bits[8] else "A"))
                    bits = []
        prev = (clk, scl, sda, r[4])
    return " ".join(out)
