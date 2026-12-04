# Reference models for the SPI options (spi_options_design.md), written from the protocol rules: Motorola SPI,
# daisy chain, 3-wire, dual output / input, Microwire (93C46 class and National frame), TI SSI, serial flash.
# Online devices answer from the chip's pad history; waveform masters drive the chip in continuous time.
import bisect

from models import level_at


class Line:
    # a level over time, changes appended in time order; None = released
    def __init__(self, v=None):
        self.t, self.v, self.v0 = [], [], v

    def set(self, t, v):
        while self.t and self.t[-1] >= t:
            self.t.pop()
            self.v.pop()
        self.t.append(t)
        self.v.append(v)

    def at(self, t):
        k = bisect.bisect_right(self.t, t) - 1
        return self.v0 if k < 0 else self.v[k]


class Dev:
    # an external party on uio: lines[bit] = what it drives; step(t, lv) sees every pad change of the chip
    def __init__(self):
        self.lines = {}
        self.seen = 0

    def line(self, bit):
        return self.lines.setdefault(bit, Line())

    def drive(self, t):
        m = v = 0
        for b, ln in self.lines.items():
            x = ln.at(t)
            if x is not None:
                m |= 1 << b
                v |= x << b
        return m, v

    def step(self, t, lv, oe):
        pass


class Board:
    # uio wiring: chip drive over external drive over the pulls; records contention (both drive, levels differ)
    def __init__(self, devs, pull=0xFF, ui=0x08):
        self.devs, self.pull, self.ui = list(devs), pull, ui
        self.fights = []

    def ext(self, t):
        m = v = 0
        for d in self.devs:
            dm, dv = d.drive(t)
            if dm & m & (dv ^ v):
                self.fights.append((t, "devices"))
            m |= dm
            v |= dv
        return m, v

    def level(self, t, out, oe):
        m, v = self.ext(t)
        x = self.pull & ~m & 0xFF | v & m
        return x & ~oe & 0xFF | out & oe

    def update(self, trace):
        for d in self.devs:
            while d.seen < len(trace):
                t, uo, out, oe = trace[d.seen]
                d.seen += 1
                d.step(t, self.level(t, out, oe), oe)

    def inputs(self, t, chip):
        self.update(chip.pad_trace)
        m, v = self.ext(t)
        if m & chip.uio_oe & (v ^ chip.uio_out):
            self.fights.append((t, m & chip.uio_oe & (v ^ chip.uio_out)))
        return self.ui, self.level(t, chip.uio_out, chip.uio_oe)


class SpiDev(Dev):
    # SPI target on SCK uio3, MOSI uio1, MISO uio2 with its own CS pin and polarity. Response words are consumed
    # across CS windows, each window starting on a word boundary; MISO changes `delay` clk after the launch edge
    def __init__(self, mode, resp=(), wl=8, lsb=False, cs=0, active=0, delay=1.0, sck=3, mosi=1, miso=2):
        super().__init__()
        self.cpol, self.cpha, self.wl, self.lsb, self.active, self.delay = mode >> 1, mode & 1, wl, lsb, active, delay
        self.pins = (sck, cs, mosi, miso)
        self.resp = list(resp)
        self.windows = []                    # dict(lo, hi, bits, edges)
        self.prev = None
        self.k = 0                           # response bit index

    def bit(self, k):
        w, i = k // self.wl, k % self.wl
        if w >= len(self.resp):
            return 0
        return self.resp[w] >> (i if self.lsb else self.wl - 1 - i) & 1

    def step(self, t, lv, oe):
        sp, cp, mp, op = self.pins
        sck, sel = (lv >> sp & 1) ^ self.cpol, int((lv >> cp & 1) == self.active)
        psck, psel = self.prev if self.prev else (sck, 0)
        self.prev = (sck, sel)
        if sel and not psel:
            self.windows.append(dict(lo=t, hi=None, bits=[], edges=[]))
            self.k = -(-self.k // self.wl) * self.wl
            if not self.cpha:
                self.line(op).set(t + self.delay, self.bit(self.k))
                self.k += 1
            self.n = 0
        elif psel and not sel:
            self.windows[-1]["hi"] = t
            self.line(op).set(t + self.delay, None)
            if not self.cpha:
                self.k -= 1                  # the bit launched for a clock that did not come
        if not sel or sck == psck:
            return
        w = self.windows[-1]
        w["edges"].append(t)
        if sck == self.cpha:                 # launch edge
            self.line(op).set(t + self.delay, self.bit(self.k))
            self.k += 1
        else:
            w["bits"].append(lv >> mp & 1)

    def words(self, w):
        b, n = self.windows[w]["bits"], self.wl
        assert len(b) % n == 0, "window %d: %d bits" % (w, len(b))
        return [sum(x << (i if self.lsb else n - 1 - i) for i, x in enumerate(b[k:k + n])) for k in range(0, len(b), n)]


class ChainDev(Dev):
    # n shift registers of wl bits in series: first DIN = chip MOSI, last DOUT = chip MISO. CS fall loads each
    # register with its status word, rising edges shift, outputs change on falling edges (mode 0 / 3), CS rise latches
    def __init__(self, n, wl=8, status=(), mode=0, delay=1.0):
        super().__init__()
        self.n, self.wl, self.cpol, self.cpha, self.delay = n, wl, mode >> 1, mode & 1, delay
        self.status = list(status) or [0] * n        # per device, device 0 next to MOSI
        self.latched = []
        self.prev = None

    def step(self, t, lv, oe):
        sck, cs, mosi = (lv >> 3 & 1) ^ self.cpol, lv & 1, lv >> 1 & 1
        psck, pcs = self.prev if self.prev else (sck, 1)
        self.prev = (sck, cs)
        if pcs and not cs:
            self.reg = [[s >> (self.wl - 1 - i) & 1 for i in range(self.wl)] for s in self.status]
            self.out = [r[0] for r in self.reg]
            if not self.cpha:
                self.line(2).set(t + self.delay, self.out[-1])
        elif cs and not pcs:
            self.latched.append([sum(b << (self.wl - 1 - i) for i, b in enumerate(r)) for r in self.reg])
            self.line(2).set(t + self.delay, None)
        if cs or sck == psck:
            return
        launch = sck == self.cpha
        if launch:
            self.out = [r[0] for r in self.reg]
            self.line(2).set(t + self.delay, self.out[-1])
        else:
            ins = [mosi] + self.out[:-1]
            self.reg = [r[1:] + [b] for r, b in zip(self.reg, ins)]
