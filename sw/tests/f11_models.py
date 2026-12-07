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
