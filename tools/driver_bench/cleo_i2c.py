# Host side of the I2C bridge: i2c_tgt.s on the instruction-set simulator, its pins wired-AND with the guest's lines.
# The chip's clock runs only for an edge of the guest and while the chip itself holds a line.
import os
import select
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "sw"), os.path.join(ROOT, "sw", "tests"), os.path.join(ROOT, "host")]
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


class Target:
    def __init__(self, dev, addr=0x48, **defs):
        self.img = prog("i2c_tgt", ADDR=addr, **defs)
        self.c = Chip()
        self.c.boot(self.img, phase=0)
        self.dev, self.addr = dev, addr
        self.gscl = self.gsda = 1                       # guest: 1 = released
        self.buf, self.reading, self.nread = [], False, 0
        self.wave = []                                  # (clk, guest ns or None, bus scl, bus sda, chip scl, chip sda)
        self.ns = None
        self.run(200)

    def low(self, b):
        return self.c.uio_oe >> b & 1 & ~(self.c.uio_out >> b)

    def levels(self):
        return int(self.gscl and not self.low(SCL)), int(self.gsda and not self.low(SDA))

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
                self.flush()
                self.dev.start_read()
                self.reading = True
            self.c.host_in[0].append(self.dev.next())
        elif self.at("idle", 1):
            self.flush()

    def flush(self):
        if self.buf:
            self.dev.write(self.buf[1:])                # after the write address
        self.buf, self.reading = [], False

    def edge(self, line, v, ns):
        if line == "scl":
            self.gscl = v
        else:
            self.gsda = v
        self.ns = ns
        self.run(EDGE)

    def holding(self):
        # seconds to wait for the guest before more clocks run: 0 = SCL stretched, short = SDA held low, None = at rest
        if self.gscl and self.low(SCL):
            return 0
        return 0.002 if self.gscl and self.low(SDA) else None


def serve(sock, tgt, stop, log):
    # one reply per guest edge, with its number, one more whenever the chip changes the bus by itself
    text, sent, n = b"", (1, 1), 0
    while not stop.is_set():
        wait = tgt.holding()
        if not select.select([sock], [], [], 0.2 if wait is None else wait)[0]:
            if wait is not None:
                tgt.run(EDGE)
                if tgt.levels() != sent:
                    tgt.run(EDGE)
                    sent = tgt.levels()
                    sock.sendall(b"L %d %d %d\n" % ((n,) + sent))
            continue
        got = sock.recv(65536)
        if not got:
            return
        text += got
        *full, text = text.split(b"\n")
        for ln in full:
            f = ln.split()
            if f[0] != b"E":
                log("bridge: %s" % ln.decode())
                continue
            tgt.edge(f[2].decode(), int(f[3]), int(f[1]))
            n += 1
            sent = tgt.levels()
            sock.sendall(b"L %d %d %d\n" % ((n,) + sent))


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
