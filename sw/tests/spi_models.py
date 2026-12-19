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


def bits_of(words, wl, lsb=False):
    return [w >> (i if lsb else wl - 1 - i) & 1 for w in words for i in range(wl)]


def words_of(bits, wl, lsb=False):
    return [sum(x << (i if lsb else wl - 1 - i) for i, x in enumerate(bits[k:k + wl]))
            for k in range(0, len(bits) - wl + 1, wl)]


class Master:
    # SPI controller waveform in continuous time: bit list, any mode, period T (clk). cs() is the logical select
    # (0 = selected). cut = CS rises after this many clocks. pause = {bit index: extra clk before that clock}
    def __init__(self, T, mode, bits, t0, cs_setup=None, cs_hold=None, pause=None, cut=None):
        self.T, self.mode, self.cpol, self.cpha = T, mode, mode >> 1, mode & 1
        self.bits = list(bits)
        self.t0 = self.cs_lo = t0
        t = t0 + (T if cs_setup is None else cs_setup) + (T / 2 if self.cpha else 0)
        self.lead = []
        for i in range(len(self.bits) if cut is None else cut):
            t += (pause or {}).get(i, 0)
            self.lead.append(t)
            t += T
        self.trail = [x + T / 2 for x in self.lead]
        last = self.trail[-1] if self.trail else t
        self.cs_hi = last + (T if cs_hold is None else cs_hold)
        self.samp = self.lead if not self.cpha else self.trail

    def sck(self, t):
        k = bisect.bisect_right(self.lead, t) - 1
        return (1 if k >= 0 and t < self.trail[k] else 0) ^ self.cpol

    def cs(self, t):
        return 0 if self.cs_lo <= t < self.cs_hi else 1

    def index(self, t):
        # bit the master holds at t (launched at the edge before its sampling edge)
        if not self.cpha:
            return min(bisect.bisect_right(self.trail, t), len(self.bits) - 1)
        return max(bisect.bisect_right(self.lead, t) - 1, 0)

    def mosi(self, t):
        return self.bits[self.index(t)] if self.bits and t >= self.cs_lo else 0

    def sample(self, changes, init=0):
        # level of a chip line just before each sampling edge
        return [level_at(changes, t - 1e-9, init) for t in self.samp if t < self.cs_hi]


class Masters:
    # frames in time order on SCK uio3, CS uio0, MOSI uio1; active = CS level that selects
    def __init__(self, frames=(), active=0):
        self.f, self.active = list(frames), active

    def add(self, f):
        self.f.append(f)
        return f

    def at(self, t):
        for f in self.f:
            if t < f.cs_hi:
                return f
        return self.f[-1]

    @property
    def end(self):
        return self.f[-1].cs_hi


class MasterDev(Dev):
    # Masters as a Board party; release(t) -> True frees MOSI (half-duplex phases)
    def __init__(self, masters, release=None, sck=3, cs=0, mosi=1):
        super().__init__()
        self.m, self.release, self.pins = masters, release, (sck, cs, mosi)

    def drive(self, t):
        f = self.m.at(t)
        sck, cs, mosi = self.pins
        sel = f.cs_lo <= t < f.cs_hi
        m = 1 << sck | 1 << cs
        v = f.sck(t) << sck | (self.m.active if sel else self.m.active ^ 1) << cs
        if not (self.release and self.release(t, f)):
            m |= 1 << mosi
            v |= (f.mosi(t) if sel else 0) << mosi
        return m, v


class ThreeWireDev(Dev):
    # register device on a shared data line (uio1): first word = R/W (top bit, 1 = read) | register. Read: after
    # `ta` further clocks the device drives reg, reg + 1, ... from the next launch edge until deselect; write: the
    # following words are stored. Any mode, wl-bit words; `delay` = launch edge -> line, clk
    def __init__(self, mode, regs=None, wl=8, lsb=False, ta=0, delay=1.0, cs=0, active=0, sck=3, io=1):
        super().__init__()
        self.cpol, self.cpha, self.wl, self.lsb, self.ta, self.delay = mode >> 1, mode & 1, wl, lsb, ta, delay
        self.pins, self.active = (sck, cs, io), active
        self.reg = dict(regs or {})
        self.frames, self.driving, self.prev = [], [], None

    def step(self, t, lv, oe):
        sp, cp, ip = self.pins
        sck, sel = (lv >> sp & 1) ^ self.cpol, int((lv >> cp & 1) == self.active)
        psck, psel = self.prev if self.prev else (sck, 0)
        self.prev = (sck, sel)
        if sel and not psel:
            self.bits, self.read, self.k = [], None, 0
            self.frames.append([])
        elif psel and not sel:
            self.line(ip).set(t + self.delay, None)
            if self.driving and self.driving[-1][1] is None:
                self.driving[-1][1] = t + self.delay
        if not sel or sck == psck:
            return
        if sck != self.cpha:                                  # sampling edge
            if not self.read:
                self.bits.append(lv >> ip & 1)
                if len(self.bits) == self.wl:
                    w = words_of(self.bits, self.wl, self.lsb)[0]
                    self.bits = []
                    self.frames[-1].append(w)
                    if self.read is None:
                        top = 1 << (self.wl - 1)
                        self.read, self.addr, self.skip = bool(w & top), w & (top - 1), self.ta
                    else:
                        self.reg[self.addr] = w
                        self.addr += 1
        elif self.read:                                       # launch edge
            if self.skip:
                self.skip -= 1
                return
            w = self.reg.get(self.addr + self.k // self.wl, 0)
            b = bits_of([w], self.wl, self.lsb)[self.k % self.wl]
            if self.k == 0:
                self.driving.append([t + self.delay, None])
            self.line(ip).set(t + self.delay, b)
            self.k += 1


class DualDev(Dev):
    # dual SPI flash-style device, modes 0 / 3: command byte on IO0, then per command
    #   3B: 3 address bytes on IO0, 8 dummy clocks, data out on IO1 (bits 7 5 3 1) and IO0 (6 4 2 0)
    #   BB: 3 address bytes + 1 mode byte on both lines (4 clocks each), data out on both lines
    #   A2: 3 address bytes on IO0, data in on both lines
    def __init__(self, mem, mode=0, delay=1.0):
        super().__init__()
        self.cpol, self.cpha, self.delay = mode >> 1, mode & 1, delay
        self.mem = list(mem)
        self.log, self.driving, self.prev = [], [], None

    def step(self, t, lv, oe):
        sck, cs = (lv >> 3 & 1) ^ self.cpol, lv & 1
        psck, pcs = self.prev if self.prev else (sck, 1)
        self.prev = (sck, cs)
        if pcs and not cs:
            self.n, self.cmd, self.bits, self.addr, self.out, self.k = 0, None, [], None, False, 0
            self.log.append(dict(cmd=None, addr=None, mode=None, din=[], clocks=0))
        elif cs and not pcs:
            for b in (1, 2):
                self.line(b).set(t + self.delay, None)
            if self.driving and self.driving[-1][1] is None:
                self.driving[-1][1] = t + self.delay
        if cs or sck == psck:
            return
        r = self.log[-1]
        io0, io1 = lv >> 1 & 1, lv >> 2 & 1
        if sck != self.cpha:                                  # sampling edge
            r["clocks"] += 1
            if self.out:
                return
            if self.cmd is None:
                self.bits.append(io0)
                if len(self.bits) == 8:
                    self.cmd = r["cmd"] = words_of(self.bits, 8)[0]
                    self.bits = []
            elif self.addr is None:
                self.bits += [io1, io0] if self.cmd == 0xBB else [io0]
                if self.cmd == 0xBB and len(self.bits) == 32:
                    v = words_of(self.bits, 8)
                    self.addr, r["mode"] = v[0] << 16 | v[1] << 8 | v[2], v[3]
                    r["addr"], self.bits, self.out = self.addr, [], True
                elif self.cmd != 0xBB and len(self.bits) == 24:
                    self.addr = r["addr"] = words_of(self.bits, 24)[0]
                    self.bits, self.dummy = [], 8 if self.cmd == 0x3B else 0
            elif self.cmd == 0x3B:
                self.dummy -= 1
                self.out = self.dummy == 0
            elif self.cmd == 0xA2:
                self.bits += [io1, io0]
                if len(self.bits) == 8:
                    r["din"].append(words_of(self.bits, 8)[0])
                    self.bits = []
        elif self.out:                                        # launch edge
            byte = self.mem[(self.addr + self.k // 4) % len(self.mem)]
            i = 7 - 2 * (self.k % 4)
            if self.k == 0:
                self.driving.append([t + self.delay, None])
            self.line(2).set(t + self.delay, byte >> i & 1)
            self.line(1).set(t + self.delay, byte >> (i - 1) & 1)
            self.k += 1


def released_while(trace, driving, mask):
    # the chip never drives the lines of `mask` while the device drives them
    for a, b in driving:
        state = 0
        for t, uo, out, oe in trace:
            if t <= a:
                state = oe
                continue
            if b is not None and t >= b:
                break
            assert not oe & mask, "chip drives %02x at %s while the device drives" % (oe & mask, t)
        assert not state & mask, "chip still drives %02x when the device starts at %s" % (state & mask, a)


class SsiSlave(Dev):
    # TI synchronous serial slave: FS latched on falling edges; FS = 1 outside a frame or on a frame's last bit starts
    # a frame with the next clock; data driven on rising edges (uio2), latched on falling edges (uio1). errors: FS = 1
    # inside a frame before its last bit
    def __init__(self, wl, resp=(), delay=1.0, sck=3, fs=0, rxd=1, txd=2, lsb=False):
        super().__init__()
        self.wl, self.resp, self.delay, self.pins = wl, list(resp), delay, (sck, fs, rxd, txd)
        self.lsb = lsb
        self.words, self.errors, self.fsfall, self.frames = [], [], [], []
        self.prev, self.left, self.next, self.bits, self.n = 0, 0, False, [], 0

    def step(self, t, lv, oe):
        sp, fp, rp, tp = self.pins
        sck, fs = lv >> sp & 1, lv >> fp & 1
        p, self.prev = self.prev, sck
        if sck == p:
            return
        if sck:
            if self.next:
                self.next, self.left, self.bits = False, self.wl, []
                w = self.resp[self.n] if self.n < len(self.resp) else 0
                self.cur = bits_of([w], self.wl)[::-1 if self.lsb else 1]
                self.n += 1
                self.frames.append(dict(first=t))
            if self.left:
                self.line(tp).set(t + self.delay, self.cur[self.wl - self.left])
            return
        if fs:
            self.fsfall.append(t)
        if self.left:
            self.bits.append(lv >> rp & 1)
            self.left -= 1
            if not self.left:
                self.words.append(words_of(self.bits[::-1 if self.lsb else 1], self.wl)[0])
                self.frames[-1]["last"] = t
                self.next = bool(fs)
            elif fs:
                self.errors.append((t, "FS inside a frame"))
        elif fs:
            self.next = True


class SsiMaster(Dev):
    # TI synchronous serial master waveform: groups of back-to-back words; clock stopped between groups unless
    # `idle` > 0 clocks run there (FS low). FS, data change on rising edges; the master latches TXD of the slave on
    # falling edges. fsw = FS high time after its rising edge, in periods (a master drops it at the next rising edge)
    def __init__(self, T, wl, groups, t0, gap=200.0, idle=0, fsw=1.0, sck=3, fs=0, txd=1, lsb=False):
        super().__init__()
        self.T, self.wl, self.pins, self.fsw, self.lsb = T, wl, (sck, fs, txd), fsw, lsb
        self.rise, self.fsv, self.data, self.words = [], [], [], []
        t = t0
        for g in groups:
            cycles = [(1, 0)]
            for k, w in enumerate(g):
                b = bits_of([w], wl)[::-1 if lsb else 1]
                for i, x in enumerate(b):
                    cycles.append((int(i == wl - 1 and k < len(g) - 1), x))
            start = len(self.rise)
            for f, d in cycles:
                self.rise.append(t)
                self.fsv.append(f)
                self.data.append(d)
                t += T
            for k in range(len(g)):
                self.words.append([self.rise[start + 1 + k * wl + i] + T / 2 for i in range(wl)])
            for i in range(idle):
                self.rise.append(t + gap / 2 + i * T)
                self.fsv.append(0)
                self.data.append(0)
            t += gap + idle * T
        self.end = t
        self.fsrise = [r for r, f in zip(self.rise, self.fsv) if f]

    def drive(self, t):
        sp, fp, tp = self.pins
        k = bisect.bisect_right(self.rise, t) - 1
        sck = int(k >= 0 and t < self.rise[k] + self.T / 2)
        j = bisect.bisect_right(self.fsrise, t) - 1
        fs = int(j >= 0 and t < self.fsrise[j] + self.fsw * self.T)
        d = self.data[k] if k >= 0 else 0
        return 1 << sp | 1 << fp | 1 << tp, sck << sp | fs << fp | d << tp

    def sample(self, changes):
        # slave TXD at the falling edges of each frame's data clocks -> words
        return [words_of([level_at(changes, t - 1e-9, 1) for t in w][::-1 if self.lsb else 1], self.wl)[0]
                for w in self.words]


class Eeprom93(Dev):
    # 93C46-class Microwire EEPROM: SK uio3, CS uio0 (active high), DI uio1, DO uio2. DI latched on rising SK; READ
    # sends a dummy zero after the A0 edge, then data from the following edges (sequential). WRITE / ERASE / WRAL /
    # ERAL start when CS falls (after EWEN only) and take twp clk; then DO shows busy / ready while CS is high until
    # a start bit. min: shortest SK high / low, CS setup / low time and DI setup / hold seen
    def __init__(self, abits=6, dw=16, mem=None, delay=1.0, twp=2000.0):
        super().__init__()
        self.abits, self.dw, self.delay, self.twp = abits, dw, delay, twp
        self.mem = list(mem) if mem else [(1 << dw) - 1] * (1 << abits)
        self.wen, self.busy_until, self.status, self.pending = False, -1.0, False, None
        self.log, self.errors, self.min = [], [], {}
        self.prev = (0, 0, 0)
        self.tk = self.tkf = self.tcs = self.tcsf = self.tdi = None
        self.state, self.bits = "off", []

    def note(self, k, v):
        self.min[k] = min(v, self.min.get(k, 1e9))

    def step(self, t, lv, oe):
        sk, cs, di = lv >> 3 & 1, lv & 1, lv >> 1 & 1
        psk, pcs, pdi = self.prev
        self.prev = (sk, cs, di)
        if di != pdi:
            if self.tk is not None and cs:
                self.note("dih", t - self.tk)
            self.tdi = t
        if cs and not pcs:
            if self.tcsf is not None:
                self.note("csl", t - self.tcsf)
            if sk:
                self.errors.append((t, "CS rose with SK high"))
            self.tcs, self.tk, self.tkf, self.state, self.bits = t, None, None, "start", []
            if self.status:
                if t < self.busy_until:
                    self.line(2).set(t + self.delay, 0)
                    self.line(2).set(self.busy_until, 1)
                else:
                    self.line(2).set(t + self.delay, 1)
        elif pcs and not cs:
            self.tcsf = t
            if sk:
                self.errors.append((t, "CS fell with SK high"))
            self.line(2).set(t + self.delay, None)
            self.state = "off"
            if self.pending:
                op, a, d = self.pending
                self.pending = None
                if self.wen:
                    for i in (range(len(self.mem)) if a is None else [a]):
                        self.mem[i] = d
                    self.busy_until, self.status = t + self.twp, True
        if sk != psk and cs:
            if sk:
                if self.tcs is not None and self.tk is None:
                    self.note("css", t - self.tcs)
                if self.tkf is not None:
                    self.note("skl", t - self.tkf)
                if self.tdi is not None:
                    self.note("dis", t - self.tdi)
                self.tk = t
                self.clock(t, di)
            else:
                self.note("skh", t - self.tk)
                self.tkf = t

    def clock(self, t, di):
        if t < self.busy_until:
            return
        n, w = self.abits, self.dw
        if self.state == "start":
            if di:
                self.state, self.bits, self.status = "cmd", [], False
                self.line(2).set(t + self.delay, None)
            return
        if self.state == "read":
            if self.k == w:
                self.k, self.addr = 0, (self.addr + 1) % (1 << n)
            self.line(2).set(t + self.delay, self.mem[self.addr] >> (w - 1 - self.k) & 1)
            self.k += 1
            return
        if self.state == "done":
            self.errors.append((t, "clock after the instruction"))
            return
        self.bits.append(di)
        b = self.bits
        if len(b) < 2 + n:
            return
        op, a = b[0] * 2 + b[1], words_of(b[2:2 + n], n)[0]
        sub = a >> (n - 2)
        if op == 2:
            self.state, self.addr, self.k = "read", a, 0
            self.line(2).set(t + self.delay, 0)
            self.log.append(("read", a))
        elif op == 3:
            self.finish(("erase", a, (1 << w) - 1))
        elif op == 1 or sub == 1:
            if len(b) == 2 + n + w:
                d = words_of(b[2 + n:], w)[0]
                self.finish(("write" if op == 1 else "wral", a if op == 1 else None, d))
        elif sub == 2:
            self.finish(("eral", None, (1 << w) - 1))
        else:
            self.wen = sub == 3
            self.log.append(("ewen" if sub == 3 else "ewds",))
            self.state = "done"

    def finish(self, p):
        self.pending, self.state = p, "done"
        self.log.append(p)


class NsDev(Dev):
    # National Microwire frame slave: SK uio3, CS uio0 (active low), DI uio1, DO uio2. 8 control bits latched on
    # rising SK; answer(control) = None: the following bits are written data; else one wait clock, then dw bits driven
    # on falling edges, MSB first, starting with the wait clock's falling edge
    def __init__(self, answer, dw=8, delay=1.0):
        super().__init__()
        self.answer, self.dw, self.delay = answer, dw, delay
        self.frames = []
        self.prev = (0, 1)

    def step(self, t, lv, oe):
        sk, cs, di = lv >> 3 & 1, lv & 1, lv >> 1 & 1
        psk, pcs = self.prev
        self.prev = (sk, cs)
        if pcs and not cs:
            self.frames.append(dict(bits=[], out=None, falls=0))
        elif cs and not pcs:
            self.line(2).set(t + self.delay, None)
        if cs or sk == psk:
            return
        f = self.frames[-1]
        if sk:
            f["bits"].append(di)
            if len(f["bits"]) == 8:
                f["ctl"] = words_of(f["bits"], 8)[0]
                r = self.answer(f["ctl"])
                f["out"] = None if r is None else bits_of(r, self.dw)
        elif f["out"] is not None and len(f["bits"]) >= 9:
            k = len(f["bits"]) - 9
            self.line(2).set(t + self.delay, f["out"][k] if k < len(f["out"]) else None)


class MwMaster(Dev):
    # 93C46-class controller waveform: SK uio3, CS uio0, DI uio1. A frame is one CS-active interval; DI changes with
    # the falling edge, SK high and low T / 2 each; DO is sampled at the falling edge (`.samp`)
    def __init__(self, T, t0, cshi=1):
        super().__init__()
        self.T, self.t, self.cshi = T, t0, cshi
        for b, v in ((3, 0), (0, 1 - cshi), (1, 0)):
            self.line(b).v0 = v

    def frame(self, bits, setup=None, hold=None, gap=None, dwell=0.0):
        T = self.T
        f = dict(lo=self.t, rise=[], samp=[])
        self.line(0).set(self.t, self.cshi)
        t = self.t + (T if setup is None else setup) + dwell
        if bits:
            self.line(1).set(t - T / 2, bits[0])
        for i, b in enumerate(bits):
            self.line(3).set(t, 1)
            self.line(3).set(t + T / 2, 0)
            self.line(1).set(t + T / 2, bits[i + 1] if i + 1 < len(bits) else 0)
            f["rise"].append(t)
            f["samp"].append(t + T / 2)
            t += T
        t += T if hold is None else hold
        f["hi"] = t
        self.line(0).set(t, 1 - self.cshi)
        self.t = t + (T if gap is None else gap)
        return f


class FlashRef:
    # serial-flash behaviour from the command set rules: reply(frame bytes, whole, t_cs_rise) -> expected data bytes
    # (None = line released), applying the frame's effect. `whole` False = CS rose inside a byte or after extra clocks
    def __init__(self, mem, page=16, sect=32, jedec=(0x42, 0x20, 7), tpp=1800.0, tse=4100.0):
        self.mem, self.page, self.sect, self.jedec, self.tpp, self.tse = list(mem), page, sect, jedec, tpp, tse
        self.wel, self.busy_until = False, -1.0

    def status(self, t):
        busy = t < self.busy_until
        if not busy and self.busy_until >= 0 and self.clear:
            self.wel, self.clear = False, False
        return int(busy) | int(self.wel) << 1

    clear = False

    def frame(self, tx, nr, t_cmd, t, bits=None):
        # tx = bytes sent (command, address, dummy, data); nr = bytes read after them; t_cmd = 8th clock, t = CS
        # rise; bits = clocks if not whole
        op, n = tx[0], len(self.mem)
        st = self.status(t_cmd)
        busy = st & 1
        if op == 0x05:
            return [st] * nr
        if busy:
            return [None] * nr
        whole = bits is None or bits == 8 * (len(tx) + nr)
        if op == 0x9F:
            return (list(self.jedec) + [None] * nr)[:nr]
        if op in (0x03, 0x0B, 0x3B):
            return [self.mem[(tx[3] + i) % n] for i in range(nr)]
        if op in (0x06, 0x04):
            if len(tx) == 1 and whole and not nr:
                self.wel = op == 0x06
        elif op == 0x02:
            clocks = 8 * (len(tx) + nr) if bits is None else bits
            data = (list(tx) + [0] * (clocks // 8))[4:clocks // 8]       # the master sends 0 past its bytes
            if self.wel and clocks % 8 == 0 and data:
                buf = {}
                for i, b in enumerate(data):
                    buf[(tx[3] + i) % self.page] = b
                base = tx[3] % n // self.page * self.page
                for k, b in buf.items():
                    self.mem[base + k] &= b
                self.busy_until, self.clear = t + self.tpp, True
        elif op == 0x20 and len(tx) == 4 and whole:
            if self.wel:
                base = tx[3] % n // self.sect * self.sect
                self.mem[base:base + self.sect] = [0xFF] * self.sect
                self.busy_until, self.clear = t + self.tse, True
        return [None] * nr
