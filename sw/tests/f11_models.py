# Reference models of family 11 (docs/spec/programs/f11_design.md), written from the protocol timing rules,
# independent of the chip programs and of host/f11_layers.py. Times in clk (50 MHz: 50 clk = 1 us).

US = 50.0


# ---------------- HX711
class Hx711:
    # 24-bit ADC: DOUT high until a conversion is ready; bit shifted out T2 after each SCK rise; 25 / 26 / 27 clocks
    # pick the next channel / gain; SCK high > 60 us powers down, the fall resets to channel A gain 128
    GAIN = {25: ("A", 128), 26: ("B", 32), 27: ("A", 64)}

    def __init__(self, values, sck=6, dout=6, us=US, t2=0.1, conv=100.0, settle=300.0, present=True, stuck=False):
        self.values, self.sck_bit, self.dout_bit = list(values), sck, dout
        self.us, self.t2, self.conv, self.settle = us, t2, conv, settle
        self.present, self.stuck = present, stuck
        self.sck, self.t_rise, self.t_fall = 0, None, None
        self.dout, self.pend, self.n, self.v = 1, None, 0, None
        self.ready_at = None
        self.gain = ("A", 128)
        self.reads, self.highs, self.lows, self.downs, self.log = [], [], [], 0, []
        self.down = False

    def frame_done(self):
        if self.n:
            assert self.n in (25, 26, 27), "clocks in frame: %d" % self.n
            self.gain = self.GAIN[self.n]
            self.reads.append((self.values.pop(0), self.n))
            self.n = 0

    def step(self, t, sck):
        if self.ready_at is None:
            self.ready_at = t + self.conv * self.us
        if sck != self.sck:
            self.sck = sck
            if sck:
                if self.t_fall is not None and not self.down:
                    self.lows.append((t - self.t_fall) / self.us)
                self.t_rise = t
                if self.n == 0 and self.dout == 0 and self.values:
                    self.v = self.values[0]
                    self.n = 1
                elif self.n:
                    self.n += 1
                if self.n:
                    bit = (self.v & 0xFFFFFF) >> (24 - self.n) & 1 if self.n <= 24 else 1
                    self.pend = (t + self.t2 * self.us, bit)
                    if self.n == 25:
                        self.ready_at = t + self.conv * self.us
            else:
                if self.down:
                    self.down, self.n, self.gain = False, 0, ("A", 128)
                    self.ready_at, self.dout, self.pend = t + self.settle * self.us, 1, None
                elif self.t_rise is not None:
                    self.highs.append((t - self.t_rise) / self.us)
                self.t_fall = t
        if self.sck and not self.down and t - self.t_rise > 60 * self.us:
            self.down, self.dout, self.pend = True, 1, None
            self.downs += 1
            self.n -= 1 if self.n else 0                   # that last rise was the power-down, not a clock
            if self.n >= 25:
                self.frame_done()
            self.n = 0
        if self.pend and t >= self.pend[0]:
            self.dout, self.pend = self.pend[1], None
        if not self.sck and self.n >= 25 and t >= self.ready_at:    # next conversion done: the clock count is final
            self.frame_done()
        if not self.down and not self.sck and self.n == 0 and self.values and t >= self.ready_at and self.present:
            self.dout = 0
        return 0 if self.stuck else self.dout

    def inputs(self, t, c):
        v = self.step(t, c.uo >> self.sck_bit & 1)
        return 0x08 | v << self.dout_bit, 0xFF


class HxMaster:
    # reads when DOUT is low: nclk pulses of hi / lo us, DOUT sampled just before the fall; "down" holds SCK high
    def __init__(self, ops, sck=5, dout=7, us=US, hi=1.0, lo=1.0, hold=80.0, gap=80.0, t0=0.0):
        self.ops, self.sck_bit, self.dout_bit = list(ops), sck, dout
        self.us, self.hi, self.lo, self.hold, self.gap = us, hi, lo, hold, gap
        self.sck, self.next, self.state, self.k = 0, t0, "idle", 0
        self.word, self.results = 0, []

    def step(self, t, dout):
        if t < self.next:
            return self.sck
        if self.state == "idle":
            if not self.ops:
                return self.sck
            op = self.ops[0]
            if op == "down":
                self.sck, self.state, self.next = 1, "down", t + self.hold * self.us
            elif dout == 0:
                self.state, self.k, self.word, self.next = "low", 0, 0, t + self.lo * self.us
        elif self.state == "low":
            self.sck, self.state, self.next = 1, "high", t + self.hi * self.us
        elif self.state == "high":
            self.k += 1
            if self.k <= 24:
                self.word = self.word << 1 | dout
            elif self.k == 25:
                assert dout == 1, "DOUT low at clock 25"
            self.sck, self.state, self.next = 0, "low", t + self.lo * self.us
            if self.k == self.ops[0]:
                self.results.append(self.word)
                self.ops.pop(0)
                self.state, self.next = "idle", t + self.gap * self.us
        elif self.state == "down":
            self.sck, self.state, self.next = 0, "idle", t + self.gap * self.us
            self.ops.pop(0)
            self.results.append("down")
        return self.sck

    def inputs(self, t, c):
        v = self.step(t, c.uo >> self.dout_bit & 1)
        return 0x08 | v << self.sck_bit, 0xFF


# ---------------- TM1637 (two-wire, LSB first, ACK from the chip)
class Tm1637:
    # start: DIO falls while CLK high; stop: DIO rises while CLK high; bits sampled at the CLK rise; ACK driven from
    # the 8th fall to the 9th fall; command 0x42 then returns the key byte, changing at the falls
    def __init__(self, key=0xFF, us=US, resp=0.2, rise=0.0, nack_at=None, present=True, stuck=False):
        self.key, self.us, self.resp, self.rise = key, us, resp, rise
        self.nack_at, self.present, self.stuck = nack_at, present, stuck
        self.clk, self.dio, self.released = 1, 1, -1e12
        self.t_clk, self.t_dio = None, None
        self.frames, self.cur, self.k, self.byte = [], None, 0, 0
        self.pull, self.pend, self.reading, self.rbit = False, None, False, 0
        self.ram, self.addr, self.auto, self.display = [0] * 6, 0, True, None
        self.highs, self.lows, self.setups, self.holds = [], [], [], []
        self.nbytes = 0

    def want(self, t, low, after=None):
        self.pend = (t + (self.resp if after is None else after) * self.us, low)

    def command(self):
        f = self.cur
        if not f:
            return
        c = f[0]
        if c & 0xC0 == 0x40 and c != 0x42:
            self.auto = not c & 4
        elif c & 0xC0 == 0xC0:
            a = c & 7
            for b in f[1:]:
                self.ram[a % 6] = b
                a += self.auto
        elif c & 0xC0 == 0x80:
            self.display = (c >> 3 & 1, c & 7)

    def step(self, t, clk, drive_low):
        if self.pend and t >= self.pend[0]:
            self.pull, self.pend = self.pend[1], None
        raw = 0 if drive_low or self.pull or self.stuck else 1
        if raw == 0:
            self.released = None
            dio = 0
        else:
            if self.released is None:
                self.released = t
            dio = int(t - self.released >= self.rise * self.us)
        clk_edge, dio_edge = clk != self.clk, dio != self.dio
        if clk_edge:
            if self.t_clk is not None and self.cur is not None:
                (self.highs if self.clk else self.lows).append((t - self.t_clk) / self.us)
            if clk:
                if self.cur is not None:
                    if self.t_dio is not None:
                        self.setups.append((t - self.t_dio) / self.us)
                    self.k += 1
                    if self.k <= 8 and not self.reading:
                        self.byte |= dio << (self.k - 1)
            elif self.cur is not None:
                if self.k == 8 and not self.reading:
                    self.cur.append(self.byte)
                    self.nbytes += 1
                    if self.present and self.nbytes != self.nack_at:
                        self.want(t, True)
                elif self.k == 9:
                    self.k, self.byte = 0, 0
                    self.want(t, False)
                    if self.reading:
                        self.reading = False
                    elif self.cur == [0x42] and self.present:
                        self.reading = True
                        self.want(t, not self.key & 1)
                elif self.reading and self.k >= 1:
                    self.want(t, self.k < 8 and not self.key >> self.k & 1)
            self.clk, self.t_clk = clk, t
        if dio_edge:
            if clk and not clk_edge and not self.pull and not self.pend:
                if dio == 0:                                         # START
                    self.cur, self.k, self.byte, self.nbytes, self.reading = [], 0, 0, 0, False
                else:                                                # STOP
                    if self.cur is not None:
                        assert self.k == 1, "STOP inside a byte"      # the stop itself has one CLK rise
                        self.frames.append(self.cur)
                        self.command()
                    self.cur, self.pull = None, False
            elif not clk:
                if self.t_clk is not None:
                    self.holds.append((t - self.t_clk) / self.us)
            self.dio, self.t_dio = dio, t
        return dio

    def inputs(self, t, c):
        low = bool(c.uio_oe >> 4 & 1 and not c.uio_out >> 4 & 1)
        v = self.step(t, c.uo >> 6 & 1, low)
        return 0x08, 0xFF if v else 0xEF


# ---------------- MAX7219 (16-bit words, LOAD, daisy chain)
class Max7219:
    # DIN sampled at the CLK rise; the LOAD rise latches the last 16 bits of every device. Device 0 is wired to DIN
    def __init__(self, n=1, clk=3, load=0, din=1, ns=20.0):
        self.n, self.clk_bit, self.load_bit, self.din_bit, self.ns = n, clk, load, din, ns
        self.sr, self.clk, self.load, self.din = 0, 0, 1, 0
        self.regs = [dict() for _ in range(n)]
        self.latches, self.bits = [], 0
        self.t = {"rise": None, "fall": None, "load_up": None, "load_dn": None, "din": None}
        self.min = {}

    def meas(self, name, t, ref):
        if self.t[ref] is not None:
            self.min[name] = min(self.min.get(name, 1e9), (t - self.t[ref]) * self.ns)

    def step(self, t, clk, load, din):
        if din != self.din:
            self.din, self.t["din"] = din, t
        if load != self.load:
            if load:
                self.meas("csh", t, "rise")
                for d in range(self.n):
                    w = self.sr >> (16 * d) & 0xFFFF
                    self.regs[d][w >> 8 & 15] = w & 255
                self.latches.append(self.bits)
                self.bits, self.t["load_up"] = 0, t
            else:
                self.meas("csw", t, "load_up")
                self.t["load_dn"] = t
            self.load = load
        if clk != self.clk:
            if clk:
                self.meas("period", t, "rise")
                self.meas("cl", t, "fall")
                self.meas("ds", t, "din")
                self.meas("css", t, "load_dn")
                self.meas("ldck", t, "load_up")
                self.sr = (self.sr << 1 | din) & ((1 << (16 * self.n)) - 1)
                self.bits += 1
                self.t["rise"] = t
            else:
                self.meas("ch", t, "rise")
                self.t["fall"] = t
            self.clk = clk

    def feed(self, chip, t0=0.0):
        for t, uo, o, oe in chip.pad_trace:
            if t >= t0:
                self.step(t, o >> self.clk_bit & 1, o >> self.load_bit & 1 if oe >> self.load_bit & 1 else 1,
                          o >> self.din_bit & 1)


MAX7219_MIN = {"period": 100, "ch": 50, "cl": 50, "ds": 25, "css": 25, "csh": 0, "csw": 50, "ldck": 50}


# ---------------- step / direction driver input
def stepdir_pulses(chip, step=6, dirb=7, t0=0.0):
    # pad trace -> [(rise, fall, dir at rise)], [(time, new dir)]
    pulses, dirs, ps, pd, up = [], [], 0, 0, None
    for t, uo, o, e in chip.pad_trace:
        s, d = uo >> step & 1, uo >> dirb & 1
        if d != pd:
            if t >= t0:
                dirs.append((t, d))
            pd = d
        if s != ps:
            if s:
                up = (t, d)
            elif up and up[0] >= t0:
                pulses.append((up[0], t, up[1]))
            ps = s
    return pulses, dirs


# ---------------- S/PDIF (IEC 60958): biphase mark receiver
SPDIF_PRE = {(3, 1, 1, 3): "B", (3, 3, 1, 1): "M", (3, 2, 1, 2): "W"}


def spdif_decode(edges, ui):
    # edge times -> [(preamble, 28 data bits as an int, slot 4 = bit 0)], jitter in UI peak to peak, mean UI in clk
    n = [int(round((b - a) / ui)) for a, b in zip(edges, edges[1:])]
    assert all(1 <= x <= 3 for x in n), "run lengths %s" % sorted(set(n))
    idx, k = [0], 0
    for x in n:
        k += x
        idx.append(k)
    tail = 64 - k % 64
    if tail != 64:                                    # the last cell has no closing transition
        n.append(tail)
    out, i = [], 0
    while i < len(n):
        pre = SPDIF_PRE[tuple(n[i:i + 4])]
        i += 4
        word, bits = 0, 0
        while bits < 28:
            if n[i] == 1:
                assert i + 1 >= len(n) or n[i + 1] == 1, "biphase violation"
                word |= 1 << bits
                i += 2
            else:
                i += 1                                 # 2 UI, or the open last cell
            bits += 1
        out.append((pre, word))
    m = len(edges)
    mx, my = sum(idx) / m, sum(edges) / m
    slope = sum((x - mx) * (y - my) for x, y in zip(idx, edges)) / sum((x - mx) ** 2 for x in idx)
    res = [y - my - slope * (x - mx) for x, y in zip(idx, edges)]
    return out, (max(res) - min(res)) / slope, slope


def spdif_check(frames, status=None):
    # preamble order (B every 192 frames), even parity; -> [(left, right)] 24-bit, the C bits of the left channel
    audio, cbits = [], []
    assert len(frames) % 2 == 0
    for f in range(len(frames) // 2):
        (pa, a), (pb, b) = frames[2 * f], frames[2 * f + 1]
        assert (pa, pb) == ("B" if f % 192 == 0 else "M", "W"), (f, pa, pb)
        assert bin(a).count("1") % 2 == 0 and bin(b).count("1") % 2 == 0, "parity"
        audio.append((a & 0xFFFFFF, b & 0xFFFFFF))
        cbits.append(a >> 26 & 1)
    return audio, cbits


# ---------------- SSI and BiSS-C (reference encoder and reference master)
def poly_crc(bits, poly=(1, 0, 0, 0, 0, 1, 1)):
    # remainder of bits * x^6 by x^6 + x + 1, by long division
    r = list(bits) + [0] * (len(poly) - 1)
    for i in range(len(bits)):
        if r[i]:
            for k, p in enumerate(poly):
                r[i + k] ^= p
    return r[len(bits):]


def int_bits(v, n):
    return [v >> i & 1 for i in range(n - 1, -1, -1)]


class SsiSlave:
    # SSI: the first falling edge latches, each rising edge puts the next bit; after the last bit SLO is low until tm
    # after the last clock edge. BiSS-C: ACK from the 2nd rising edge for ack clocks, start, CDS, data, nE, nW,
    # inverted CRC-6, then the same timeout. td = clock to data delay (cable and driver included)
    def __init__(self, bits, biss=False, ma=6, slo=6, us=US, td=0.1, tm=20.0, ack=3, present=True, forced=None,
                 never_start=False):
        self.frame, self.biss, self.ma_bit, self.slo_bit = list(bits), biss, ma, slo
        self.us, self.td, self.tm, self.ack = us, td, tm, ack
        self.present, self.forced, self.never_start = present, forced, never_start
        self.ma, self.slo, self.active, self.n, self.last = 1, 1, False, 0, 0.0
        self.pend, self.seq = [], []
        self.frames, self.edges, self.low_t, self.high_t = 0, [], [], []

    def step(self, t, ma):
        if ma != self.ma:
            if self.active:
                (self.high_t if self.ma else self.low_t).append((t - self.last) / self.us)
            self.ma, self.last = ma, t
            if not ma and not self.active and self.slo and self.present:
                self.active, self.n, self.frames = True, 0, self.frames + 1
                if not self.biss:
                    self.seq = list(self.frame)
                else:
                    tail = [] if self.never_start else [1] + self.frame
                    self.seq = [1] + [0] * (self.ack if not self.never_start else 10000) + tail
            elif ma and self.active:
                bit = self.seq[self.n] if self.n < len(self.seq) else 0
                self.n += 1
                self.pend.append((t + self.td * self.us, bit))
        while self.pend and t >= self.pend[0][0]:
            self.slo = self.pend.pop(0)[1]
        if self.active and self.ma and t - self.last > self.tm * self.us:
            self.active, self.slo, self.pend = False, 1, []
        return self.slo if self.forced is None else self.forced

    def inputs(self, t, c):
        v = self.step(t, c.uo >> self.ma_bit & 1)
        return 0x08 | v << self.slo_bit, 0xFF


class SsiMaster:
    # reference master: half = MA half period in clk; SLO sampled just before each rising edge
    def __init__(self, reads, biss=False, ma=5, slo=7, half=25, t0=0.0, gap=2000.0):
        self.reads, self.biss, self.ma_bit, self.slo_bit = list(reads), biss, ma, slo
        self.half, self.next, self.gap = half, t0, gap
        self.ma, self.state, self.got, self.results, self.after = 1, "idle", [], [], []
        self.phase = ""

    def step(self, t, slo):
        if t < self.next or not self.reads and self.state == "idle":
            return self.ma
        self.next = t + self.half
        if self.state == "idle":
            assert slo == 1, "SLO low before a read"
            self.state, self.got, self.ma = "clock", [], 0
            self.phase = "ack" if self.biss else "latch"
        elif self.state == "clock":
            if self.ma:
                self.ma = 0
            else:
                self.ma = 1                                    # rising edge: slo holds the previous bit
                if self.phase == "latch":
                    self.phase = "data"
                elif self.phase == "ack":
                    if not slo:
                        self.phase = "start"
                elif self.phase == "start":
                    if slo:
                        self.phase = "data"
                else:
                    self.got.append(slo)
                    if len(self.got) == self.reads[0]:
                        self.state = "tail"
        elif self.state == "tail":
            self.after.append(slo)
            self.reads.pop(0)
            self.results.append(self.got)
            self.state, self.next = "idle", t + self.gap
        return self.ma

    def inputs(self, t, c):
        v = self.step(t, c.uo >> self.slo_bit & 1)
        return 0x08 | v << self.ma_bit, 0xFF


# ---------------- Profibus-DP line check (EN 50170 FDL character and telegram rules)
def pb_line(chars, bit):
    # [("ch", start, value, parity, stop_ok)] -> [(idle_before_in_bits, start, characters)]; raises on a rule break
    out, k, end = [], 0, None
    while k < len(chars):
        c = chars[k]
        sd = c[2]
        n = {0x10: 6, 0xA2: 14, 0xDC: 3, 0xE5: 1}.get(sd) or (chars[k + 1][2] + 6 if sd == 0x68 else 0)
        assert n and k + n <= len(chars), ("delimiter", sd, n)
        tg = chars[k:k + n]
        for x in tg:
            assert x[0] == "ch" and x[4] and x[3] == bin(x[2]).count("1") % 2, ("character", x)
        for a, b in zip(tg, tg[1:]):
            assert abs(b[1] - a[1] - 11 * bit) <= 2, ("gap inside a telegram", (b[1] - a[1]) / bit - 11)
        v = [x[2] for x in tg]
        if sd == 0x68:
            assert v[1] == v[2] and v[3] == 0x68 and v[-1] == 0x16 and v[-2] == sum(v[4:-2]) % 256, v
        elif sd in (0x10, 0xA2):
            assert v[-1] == 0x16 and v[-2] == sum(v[1:-2]) % 256, v
        out.append((None if end is None else (tg[0][1] - end) / bit, tg[0][1], v))
        end = tg[-1][1] + 11 * bit
        k += n
    return out


# ---------------- UPDI target on the wire (8E2, break, SYNCH, ACK 0x40, guard time)
class UpdiDevice:
    def __init__(self, bit, guard=2.0, pin=4, mem=None, rate=1.0):
        self.bit, self.guard, self.pin, self.mem = bit * rate, guard, pin, mem if mem is not None else {}
        self.edges, self.rx, self.sent, self.bad, self.breaks, self.keys = [], [], [], [], [], []
        self.cs, self.ptr, self.rep = {0: 0x30}, 0, 0
        self.prev, self.low, self.start, self.samples, self.busy = 1, None, None, [], 0.0
        self.script = self._program()
        next(self.script)
        self.mute = False
        self.log = []                                    # (time, line level) changes, both drivers

    def level(self, t):
        v = 1
        for a, x in self.edges:
            if a > t:
                break
            v = x
        return v

    def inputs(self, t, c):
        chip = 0 if c.uio_oe >> self.pin & 1 and not c.uio_out >> self.pin & 1 else 1
        mine = self.level(t)
        line = chip & mine
        if not self.log or self.log[-1][1] != line:
            self.log.append((t, line))
        if t >= self.busy:
            self._listen(t, line)
        else:
            self.prev, self.low, self.start = line, None, None
        return 8, 0xFF & ~(1 << self.pin) | line << self.pin

    def _listen(self, t, line):
        b = self.bit
        if self.prev and not line:
            self.low = t
            if self.start is None:
                self.start, self.samples = t, []
        if line and not self.prev and self.low is not None and t - self.low > 11.5 * b:
            self.breaks.append((t - self.low) / b)
            self.start = None
            self.script = self._program()
            next(self.script)
        self.prev = line
        if self.start is None or t < self.start + (len(self.samples) + 0.5) * b:
            return
        self.samples.append(line)
        if len(self.samples) < 12:
            return
        s = self.samples
        v = sum(x << i for i, x in enumerate(s[1:9]))
        if s[0] or not s[10] or not s[11] or sum(s[1:10]) & 1:
            if any(s):
                self.bad.append((self.start, s))
        else:
            self.rx.append(v)
            reply = self.script.send(v)
            if reply and not self.mute:
                self._send(self.start + 12 * b + self.guard * b, reply)
        if any(s):
            self.start = None
        else:
            self.start, self.samples = t + 1e9, []       # a break: wait for the line to rise

    def _send(self, t, data):
        self.edges = []
        for v in data:
            p = bin(v).count("1") & 1
            for x in [0] + [v >> i & 1 for i in range(8)] + [p, 1, 1]:
                self.edges.append((t, x))
                t += self.bit
            self.sent.append(v)
        self.busy = t

    def _program(self):
        reply = None
        while True:
            while (yield reply) != 0x55:
                reply = None
            op = yield None
            reply = None
            kind = op >> 5
            if kind == 4:
                reply = [self.cs.get(op & 15, 0)]
            elif kind == 6:
                self.cs[op & 15] = yield None
            elif kind in (0, 2):
                a = 0
                for k in range((op >> 2 & 3) + 1):
                    a |= (yield None) << (8 * k)
                if kind == 0:
                    reply = [self.mem.get(a, 0xFF)]
                else:
                    self.mem[a] = yield [0x40]
                    reply = [0x40]
            elif kind == 1:
                reply = [self.mem.get(self.ptr + k, 0xFF) for k in range(self.rep + 1)]
                self.ptr, self.rep = self.ptr + self.rep + 1, 0
            elif kind == 3 and op & 8:
                a = 0
                for k in range((op & 3) + 1):
                    a |= (yield None) << (8 * k)
                self.ptr, reply = a, [0x40]
            elif kind == 3:
                n, self.rep = self.rep + 1, 0
                for k in range(n):
                    self.mem[self.ptr] = yield ([0x40] if k else None)
                    self.ptr += 1
                reply = [0x40]
            elif kind == 5:
                self.rep = yield None
            elif op & 4:
                reply = list(b"tinyAVR P:0D:0-3")
            else:
                k = []
                for _ in range(8):
                    k.append((yield None))
                self.keys.append(bytes(k[::-1]))


# ---------------- SWIM target on the wire (single wire, low-speed 22 / high-speed 10 SWIM clocks per bit)
class SwimDevice:
    def __init__(self, hs=False, mem=None, clk=50.0, rate=1.0, ack_delay=2.0, gap=4.0, pin=4, entered=False,
                 sync_delay=100.0, h1=500.0):
        self.sw = clk / 8.0 * rate                       # chip clocks per SWIM clock
        self.hs, self.nbit = hs, 10 if hs else 22
        self.mem = mem if mem is not None else {}
        self.ack_delay, self.gap, self.pin, self.sync_delay = ack_delay, gap, pin, sync_delay
        self.edges, self.k, self.mine = [], 0, 1
        self.prev, self.fall, self.busy = 1, None, 0.0
        self.entered, self.h1 = entered, h1
        self.lows, self.log, self.widths, self.cmds, self.violations = [], [], [], [], []
        self.nack, self.badpar, self.mute, self.resets, self.badhdr = 0, 0, False, 0, 0
        self.comm_resets = 0
        self.script = self._program()
        self.want = next(self.script)
        self.got, self.last_fall = [], 0.0
        self.clk = clk

    def _level(self, t):
        while self.k < len(self.edges) and self.edges[self.k][0] <= t:
            self.mine = self.edges[self.k][1]
            self.k += 1
        return self.mine

    def inputs(self, t, c):
        chip = 0 if c.uio_oe >> self.pin & 1 and not c.uio_out >> self.pin & 1 else 1
        mine = self._level(t)
        line = chip & mine
        if chip != (self.log[-1][1] if self.log else 1):
            self.log.append((t, chip))                   # what the host alone drives
        if not chip and not mine:
            self.violations.append(("both drive", t))
        if chip != self.prev:
            self.prev = chip
            if not chip:
                self.fall = t
            elif self.fall is not None:
                self._pulse(t, self.fall, t - self.fall)
        return 0xE0, 0xFF & ~(1 << self.pin) | line << self.pin

    def _pulse(self, t, fall, low):
        if not self.entered:
            self._entry(t, fall, low)
            return
        if low >= 0.98 * 128 * self.sw:                  # communication reset: low >= 128 SWIM clocks
            self._comm_reset(t)
            return
        if fall < self.busy:
            self.violations.append(("host inside a target frame", fall))
        n = low / self.sw
        one, zero = (2, 8) if self.hs else (2, 20)
        if abs(n - one) <= 0.6:
            b = 1
        elif abs(n - zero) <= 0.09 * zero:
            b = 0
        else:
            self.violations.append(("low time", n))
            return
        self.widths.append((b, n, fall))
        if self.got and fall - self.last_fall < 0.93 * self.nbit * self.sw:
            self.violations.append(("short bit", (fall - self.last_fall) / self.sw))
        self.last_fall = fall
        self.got.append(b)
        if len(self.got) == self.want:
            bits, self.got = self.got, []
            self._run(bits, fall + self.nbit * self.sw)

    def _comm_reset(self, t):
        # whatever the target was sending or expecting is gone; it answers with the sync pulse
        self.comm_resets += 1
        self._level(t)
        self.edges, self.mine = self.edges[:self.k], 1
        self.script = self._program()
        self.want, self.got, self.busy = next(self.script), [], t
        if not self.mute:
            a = t + self.sync_delay
            self.edges += [(a, 0), (a + 128 * self.sw, 1)]
            self.busy = a + 128 * self.sw

    def _entry(self, t, fall, low):
        us = low / self.clk
        self.lows.append((fall, us))
        w = [x[1] for x in self.lows[-9:]]
        h = self.h1
        if len(w) == 9 and w[0] >= 16 and all(abs(x - h) < h / 10 for x in w[1:5]) and all(abs(x - h / 2) < h / 20 for x in w[5:]):
            self.entered = True
            if not self.mute:
                a = t + self.sync_delay
                self.edges += [(a, 0), (a + 128 * self.sw, 1)]
                self.busy = a + 128 * self.sw

    def _run(self, bits, end):
        r = self.script.send(bits)
        while isinstance(r, tuple):
            a = max(end, self.busy) + (self.ack_delay if len(r[1]) == 1 else self.gap) * self.sw
            for b in r[1]:
                low = (2 if b else (8 if self.hs else 20)) * self.sw
                if not self.mute:
                    self.edges += [(a, 0), (a + low, 1)]
                a += self.nbit * self.sw
            self.busy = a - self.nbit * self.sw + low        # the last release
            end = a
            r = self.script.send(None)
        self.want = r

    def _frame(self, n):
        # one host frame of n data bits: header 0, data, parity; ACK / NACK until accepted
        while True:
            bits = yield n + 2
            ok = bits[0] == 0 and sum(bits[1:]) % 2 == 0
            if not ok:
                self.violations.append(("host frame", bits))
            if self.nack:
                self.nack -= 1
                ok = False
            yield ("tx", [int(ok)])
            if ok:
                return int("".join(map(str, bits[1:-1])), 2)

    def _program(self):
        while True:
            cmd = yield from self._frame(3)
            self.cmds.append(cmd)
            if cmd == 0:
                self.resets += 1
                continue
            n = yield from self._frame(8)
            addr = 0
            for _ in range(3):
                addr = addr << 8 | (yield from self._frame(8))
            if cmd == 2:
                for k in range(n):
                    self.mem[addr + k] = yield from self._frame(8)
                continue
            for k in range(n):
                v = self.mem.get(addr + k, 0xFF)
                while True:
                    par = bin(v).count("1") & 1
                    if self.badpar:
                        self.badpar -= 1
                        par ^= 1
                    hdr = 1
                    if self.badhdr:
                        self.badhdr -= 1
                        hdr = 0
                    yield ("tx", [hdr] + [v >> (7 - i) & 1 for i in range(8)] + [par])
                    ack = yield 1
                    if ack[0]:
                        break


# ---------------- SD card in SPI mode (mode 0), CRC-7 on commands, CRC-16 on data blocks
def sd_crc7(data):
    r = poly_crc([b >> (7 - i) & 1 for b in data for i in range(8)], poly=(1, 0, 0, 0, 1, 0, 0, 1))
    return int("".join(map(str, r)), 2)


def sd_crc16(data):
    r = 0
    for b in data:
        for i in range(8):
            fb = (r >> 15 ^ b >> (7 - i)) & 1
            r = (r << 1 & 0xFFFF) ^ (0x1021 if fb else 0)
    return r


class SdCard:
    def __init__(self, blocks=None, td=2.0, acmd=2, ncr=1, nac=3, busy=5, sdsc=False):
        self.sdsc = sdsc                                 # byte addressed, block length 1024 until CMD16
        self.blocks = blocks if blocks is not None else {}
        self.td, self.acmd, self.ncr, self.nac, self.busy = td, acmd, ncr, nac, busy
        self.sck, self.cs, self.miso, self.sched = 0, 1, 1, []
        self.rx, self.nrx, self.out, self.obit, self.nout = 0, 0, 0xFF, 7, 0
        self.queue, self.cmdbuf, self.cmds, self.errors = [], [], [], []
        self.state, self.idle, self.powerclk, self.app, self.write = "cmd", None, 0, False, None
        self.bad_crc, self.reject, self.no_token, self.err_token, self.dead = False, None, False, None, False
        self.last_rise, self.min_init_period, self.min_period = None, 1e9, 1e9
        self.blen = 1024 if sdsc else 512

    def inputs(self, t, c):
        sck, cs, mosi = c.uio_out >> 3 & 1, c.uio_out & 1, c.uio_out >> 1 & 1
        if cs != self.cs:
            self.cs = cs
            self.nrx, self.rx = 0, 0
            if cs:
                self.sched.append((t + self.td, 1))
                self.queue, self.cmdbuf = [], []
                if self.state in ("data_in", "token_in"):
                    self.errors.append("CS released inside a write")
                self.state = "cmd"
            else:
                self.out, self.obit = 0xFF, 7
                self.sched.append((t + self.td, 1))
        if sck != self.sck:
            self.sck = sck
            if sck:
                self._rise(t, cs, mosi)
            elif not cs:
                self.obit -= 1
                if self.obit < 0:
                    self.out, self.obit = self.queue.pop(0) if self.queue else 0xFF, 7
                self.sched.append((t + self.td, self.out >> self.obit & 1 if not self.dead else 1))
        while self.sched and self.sched[0][0] <= t:
            self.miso = self.sched.pop(0)[1]
        return 0x08, 0xFF & ~4 | self.miso << 2

    def _rise(self, t, cs, mosi):
        if self.last_rise is not None:
            p = t - self.last_rise
            self.min_period = min(self.min_period, p)
            if self.idle is not False:
                self.min_init_period = min(self.min_init_period, p)
        self.last_rise = t
        if cs:
            self.powerclk += 1
            if not mosi:
                self.errors.append("MOSI low with CS high")
            return
        self.rx = self.rx << 1 & 0xFF | mosi
        self.nrx += 1
        if self.nrx == 8:
            self.nrx = 0
            self._byte(self.rx)

    def _byte(self, v):
        if self.state == "token_in":
            if v == 0xFE:
                self.state, self.buf = "data_in", []
            elif v != 0xFF:
                self.errors.append("bad write token %02X" % v)
        elif self.state == "data_in":
            self.buf.append(v)
            if len(self.buf) == self.blen + 2:
                self._written()
        elif self.cmdbuf or v & 0xC0 == 0x40:
            self.cmdbuf.append(v)
            if len(self.cmdbuf) == 6:
                self._command(self.cmdbuf)
                self.cmdbuf = []
        elif v != 0xFF:
            self.errors.append("byte %02X" % v)

    def _written(self):
        data, crc = bytes(self.buf[:-2]), self.buf[-2] << 8 | self.buf[-1]
        good = crc == sd_crc16(data)
        if not good:
            self.errors.append("write CRC")
        resp = self.reject if self.reject is not None else (0xE5 if good else 0xEB)
        if resp & 0x1F == 5:
            self.blocks[self.write] = data
        self.queue = [resp] + [0x00] * self.busy
        self.state = "cmd"

    def _data(self, data):
        if self.no_token:
            return []
        if self.err_token is not None:
            return [0xFF] * self.nac + [self.err_token]
        crc = sd_crc16(data) ^ (1 if self.bad_crc else 0)
        return [0xFF] * self.nac + [0xFE] + list(data) + [crc >> 8, crc & 255]

    def _command(self, c):
        idx, arg = c[0] & 63, int.from_bytes(bytes(c[1:5]), "big")
        if c[5] != (sd_crc7(c[:5]) << 1 | 1):
            self.errors.append("CRC-7 of CMD%d" % idx)
            return self._r1(0x09)
        app, self.app = self.app, False
        self.cmds.append(("A" if app else "") + "CMD%d" % idx)
        if self.dead:
            return None
        if idx == 0:
            if self.powerclk < 74:
                self.errors.append("only %d power-up clocks" % self.powerclk)
                return None
            self.idle = True
            return self._r1(0x01)
        if self.idle is None:
            return None
        r = 0x01 if self.idle else 0x00
        if idx == 8:
            return self._r1(r, [0, 0, arg >> 8 & 15, arg & 255])
        if idx == 55:
            self.app = True
            return self._r1(r)
        if idx == 41 and app:
            if self.acmd:
                self.acmd -= 1
                return self._r1(0x01)
            self.idle = False
            return self._r1(0x00)
        if idx == 58:
            return self._r1(r, [0x00 if self.idle else 0x80 if self.sdsc else 0xC0, 0xFF, 0x80, 0x00])
        if self.idle:
            return self._r1(0x05)
        if idx == 16:
            self.blen = arg if self.sdsc else 512
            return self._r1(0x00)
        if idx == 9:
            return self._r1(0x00, self._data(bytes(range(0x40, 0x50))))
        if idx == 17:
            return self._r1(0x00, self._data(self.blocks.get(arg, bytes(self.blen))[:self.blen].ljust(self.blen, b"\0")))
        if idx == 24:
            self.write, self.state = arg, "token_in"
            return self._r1(0x00)
        return self._r1(0x04)

    def _r1(self, r1, rest=()):
        self.queue = [0xFF] * self.ncr + [r1] + list(rest)


class CanXcvrBus:
    # CAN bus behind transceivers: a port's TXD reaches the wire txd clk later, the wire its RXD rxd clk later
    def __init__(self):
        self.ports, self.wire, self.log = [], {}, []

    def port(self, txd=0, rxd=0):
        self.ports.append((txd, rxd, {}))
        return len(self.ports) - 1

    def step(self, t, levels):
        # levels: TXD of every port at clk t (1 recessive) -> RXD of every port
        dom = 0
        for (txd, _, hist), v in zip(self.ports, levels):
            hist[t] = v
            dom |= not hist.pop(t - txd, 1)
        self.wire[t] = 0 if dom else 1
        self.log.append((t, self.wire[t]))
        return [self.wire.get(t - rxd, 1) for _, rxd, _ in self.ports]


# ---------------- SAE J1850, from the symbol definitions (bus level 1 = active) ----------------
def j1850_crc(data):
    r = 0xFF
    for b in data:
        r ^= b
        for _ in range(8):
            r = (r << 1 ^ (0x1D if r & 0x80 else 0)) & 0xFF
    return r ^ 0xFF


def msb_bits(data):
    return [b >> (7 - i) & 1 for b in data for i in range(8)]


def vpw_symbols(data, nb=None):
    # pulses (level, us): SOF (or the normalisation bit of a response), then one pulse per bit
    out = [(1, 200.0 if nb is None else nb)]
    for i, bit in enumerate(msb_bits(data)):
        level = i & 1
        out.append((level, 64.0 if bit == level else 128.0))
    return out


class VpwNode:
    MARGIN = 32.0

    def __init__(self, us, scale=1.0):
        self.us, self.scale = us, scale                  # clk per us; scale: this node's clock (>1: slow)
        self.sym, self.out, self.result = None, 0, []
        self.level, self.since, self.ifr = 0, 0, None
        self.idle, self.join = 0, None                   # join: us after another SOF's edge at which to join it

    def clk(self, d):
        return d * self.us * self.scale

    def send(self, data, t=0, nb=None, brk=False):
        self.pending = (t, [(1, 300.0)] if brk else vpw_symbols(data, nb))

    def respond(self, data, nb=64.0, after=200.0):
        self.ifr = (data, nb, after)                     # answer the next end of data

    pending = None

    def _next(self, t):
        self.i += 1
        if self.i == len(self.sym):
            self.sym, self.out = None, 0
            self.result.append("sent")
        else:
            self.start, self.out, self.released = t, self.sym[self.i][0], None

    def drive(self, t):
        # 0: drives the bus active (open-collector style, as the other nodes of the bus models)
        start = t >= self.pending[0] and not self.level and t - self.since >= self.clk(300.0) if self.pending else 0
        if self.pending and self.join is not None:
            start = self.level and self.idle >= self.clk(300.0) and t - self.since >= self.clk(self.join)
        if self.sym is None and start:
            self.sym, self.i, self.start, self.released = self.pending[1], 0, t, None
            self.out, self.pending = 1, None
        if self.sym is None and self.ifr and not self.level and self.since and \
                t - self.since >= self.clk(self.ifr[2]):
            data, nb, _ = self.ifr
            self.sym, self.i, self.start, self.released, self.out, self.ifr = vpw_symbols(data, nb), 0, t, None, 1, None
        return 0 if self.out else 1

    def observe(self, t, wire):
        bus = 1 - wire
        if bus != self.level:
            self.idle = t - self.since
            self.level, self.since = bus, t
        if self.sym is None:
            return
        level, d = self.sym[self.i]
        el = t - self.start
        if level:
            if self.released is None:
                if el >= self.clk(d):
                    self.out, self.released = 0, t
                    if self.i + 1 == len(self.sym) and self.sym[0][1] == 300.0:
                        self._next(t)
            elif not bus:
                self._next(t)
            elif t - self.released > self.clk(self.MARGIN):
                self.lose()
        elif bus:
            if self.clk(d) - el > self.clk(self.MARGIN):
                self.lose()
            else:
                self._next(t)
        elif el >= self.clk(d):
            self._next(t)

    def lose(self):
        self.sym, self.out = None, 0
        self.result.append("lost")


class PwmNode:
    def __init__(self, us, scale=1.0):
        self.us, self.scale = us, scale
        self.bits, self.out, self.result, self.pending, self.ifr = None, 0, [], None, None
        self.level, self.rise, self.join, self.idle = 0, None, None, 0     # join: as VpwNode

    def clk(self, d):
        return d * self.us * self.scale

    def send(self, data, t=0, brk=False):
        self.pending = (t, ["brk"] if brk else ["sof"] + msb_bits(data))

    def respond(self, data, after=48.0):
        self.ifr = (data, after)

    def _begin(self, t):
        self.start, self.out = t, 1

    def drive(self, t):
        idle = not self.level and (self.rise is None or t - self.rise >= self.clk(96.0))
        start = self.pending and t >= self.pending[0] and idle
        if self.pending and self.join is not None:
            start = self.level and self.idle >= self.clk(96.0) and t - self.rise >= self.clk(self.join)
        if self.bits is None and start:
            self.bits, self.i, self.pending = self.pending[1], 0, None
            self._begin(t)
        if self.bits is None and self.ifr and self.rise is not None and not self.level and \
                t - self.rise >= self.clk(self.ifr[1]):
            self.bits, self.i, self.ifr = msb_bits(self.ifr[0]), 0, None
            self._begin(t)
        return 0 if self.out else 1

    def observe(self, t, wire):
        bus = 1 - wire
        up = bus and not self.level
        self.level = bus
        if up:
            self.idle = t - (self.rise or 0)
            self.rise = t
        if self.bits is None:
            return
        s = self.bits[self.i]
        act = {"sof": 32.0, "brk": 40.0, 1: 8.0, 0: 16.0}[s]
        period = 48.0 if s == "sof" else 24.0
        el = t - self.start
        if self.out and el >= self.clk(act):
            self.out = 0
        if s == 1 and bus and self.clk(12.0) <= el < self.clk(12.0) + 1:
            self.bits, self.out = None, 0
            self.result.append("lost")
            return
        last = self.i + 1 == len(self.bits)
        if last:
            if el >= self.clk(act + 4.0):
                self.bits = None
                self.result.append("sent")
        elif el >= self.clk(period) or (up and el > self.clk(period - 6.0)):
            self.i += 1
            self._begin(t)


def pulses_of(log, us):
    # [(t, wire)] with wire 0 = active -> [(active, start_us, width_us)]
    out, level, t0 = [], 0, None
    for t, w in log:
        a = 1 - w
        if a != level:
            if t0 is not None:
                out.append((level, t0 / us, (t - t0) / us))
            level, t0 = a, t
    if t0 is not None:
        out.append((level, t0 / us, 1e9))
    return out


def vpw_decode(log, us, tol=34.0):
    # -> [("brk",) | ("frame", bytes, ifr)] with ifr = None or (nb_us, bytes); raises on a bad symbol
    p, out, i = pulses_of(log, us), [], 0

    def bits(i):
        got, level = [], 0
        while True:
            a, _, w = p[i]
            assert a == level
            if not a and w > 163:
                assert len(got) % 8 == 0, ("bits", len(got))
                return [int("".join(map(str, got[k:k + 8])), 2) for k in range(0, len(got), 8)], i, w
            nom = 64.0 if w <= 96 else 128.0
            assert abs(w - nom) <= tol, ("width", a, w)
            got.append(int((nom == 128.0) != bool(a)))
            i, level = i + 1, level ^ 1

    while i < len(p):
        a, _, w = p[i]
        if not a:
            i += 1
        elif w > 239:
            out.append(("brk", w))
            i += 1
        else:
            assert 163 < w, ("sof", w)
            data, i, gap = bits(i + 1)
            ifr = None
            if gap < 280:
                nb = p[i + 1][2]
                resp, i, _ = bits(i + 2)
                ifr = (nb, resp)
            out.append(("frame", data, ifr))
            i += 1
    return out


def pwm_decode(log, us):
    p, out, cur, ifr = pulses_of(log, us), [], None, None
    for k, (a, t, w) in enumerate(p):
        if not a:
            continue
        if 36 < w:
            out.append(("brk", w))
            continue
        gap = t - p[k - 2][1] if k >= 2 else 1e9
        if 28 <= w:
            assert cur is None
            cur, ifr = [], None
        else:
            assert 4 <= w <= 20, ("width", w)
            if ifr is None and cur and gap > 36:
                ifr = []
            (cur if ifr is None else ifr).append(int(w <= 12))
        nxt = p[k + 2][1] - t if k + 2 < len(p) else 1e9
        if nxt >= 72:
            def by(b):
                assert len(b) % 8 == 0, ("bits", len(b))
                return [int("".join(map(str, b[j:j + 8])), 2) for j in range(0, len(b), 8)]
            out.append(("frame", by(cur), None if ifr is None else by(ifr)))
            cur = None
    return out
