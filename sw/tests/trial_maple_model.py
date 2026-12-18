# maple (pool row 14): a device on the bus, written from the public description of the Maple bus (maple_design.md), not
# from the program: it decodes the host's frame from the line levels and answers Device Info with its own timing.
import bisect


def xor(data):
    x = 0
    for v in data:
        x ^= v
    return x


def frame_edges(data, t0, bit, pulses=4, hold=0.5, end=2, r=None, jitter=0):
    # [(time, sdcka, sdckb)] of a frame, data includes the checksum. bit: clk per bit; hold: part of a bit for which a
    # data line stays valid behind its clock edge
    out, t, a, b = [], t0, 1, 1

    def put(dt, na, nb):
        nonlocal t, a, b
        t += dt
        a, b = na, nb
        out.append((t + (r.uniform(-jitter, jitter) if jitter else 0), a, b))
    put(0, 0, 1)
    for _ in range(pulses):
        put(bit / 2, 0, 0)
        put(bit / 2, 0, 1)
    put(bit / 2, 1, 1)
    first = True
    for v in data:
        for k in range(8):
            d = v >> (7 - k) & 1
            lo = bit / 2 if first else bit * hold
            first = False
            if k % 2 == 0:
                put(lo, 1, d)                                         # clock line back up, data out
                put(bit - lo if lo != bit / 2 else bit / 2, 0, d)
            else:
                put(lo, d, 1)
                put(bit - lo if lo != bit / 2 else bit / 2, d, 0)
    put(bit / 2, 1, 0)
    for _ in range(end):
        put(bit / 2, 0, 0)
        put(bit / 2, 1, 0)
    put(bit / 2, 1, 1)
    return out


class Bus:
    # two lines with pull-ups; the chip drives them by (oe, out), the device by its edge list
    def __init__(self, reply=None, delay=1500, bit=50.0, **kw):
        self.reply, self.delay, self.bit, self.kw = reply, delay, bit, kw
        self.log = [(0, 1, 1)]
        self.lv = (1, 1)
        self.frames, self.viol, self.ends = [], [], []
        self.dev, self.dt = [], []
        self.reset()

    def reset(self):
        self.st, self.n, self.bits, self.data = "idle", 0, [], []

    def step(self, t, oe, out):
        # levels at time t; oe and out = (sdcka, sdckb) of the chip; returns the line levels
        k = bisect.bisect_right(self.dt, t) - 1
        drive = k >= 0 and t < self.dt[-1] + self.bit
        if drive and (oe[0] or oe[1]):
            self.viol.append((t, "both ends drive"))
        dv = self.dev[k][1:] if drive else (1, 1)
        lv = tuple(out[i] if oe[i] else dv[i] for i in (0, 1))
        if lv != self.lv:
            self.event(t, self.lv, lv, not drive)
            self.log.append((t,) + lv)
            self.lv = lv
        return lv

    def event(self, t, old, new, host):
        # decoder of the line, one call per change; `host`: the chip is sending
        if not host:
            return
        fa, fb = old[0] and not new[0], old[1] and not new[1]
        if fa and fb:
            self.viol.append((t, "both lines fall together"))
        if self.st == "idle":
            if fa and new[1]:
                self.st, self.n = "start", 0
        elif self.st == "start":
            self.n += bool(fb)
            if new[0] and not old[0]:
                if self.n != 4 or not new[1]:
                    self.viol.append((t, "start pattern with %d pulses" % self.n))
                self.st, self.turn = "data", 0
                self.stable = t
        elif self.st == "data":
            if self.turn == 0 and fa:                                 # SDCKA is the clock
                self.take(t, new[1], old[1] == new[1])
            elif self.turn == 1 and fb:                               # SDCKB is the clock
                self.take(t, new[0], old[0] == new[0])
            elif self.turn == 1 and fa and not new[1]:                # SDCKA again with SDCKB low: end pattern
                if len(self.bits) % 8 != 1 or self.bits[-1]:
                    self.viol.append((t, "end pattern inside a byte"))
                self.st, self.n = "end", 2                        # the first pulse was taken as a bit
            elif fa or (fb and not (self.turn == 0 and new[0])):
                self.viol.append((t, "wrong line falls"))
            if new[1 - self.turn] != old[1 - self.turn]:
                self.stable = t
        elif self.st == "end" and new != (1, 1):
            self.n += bool(fa)
        elif self.st == "end":
            if self.n != 2:
                self.viol.append((t, "end pattern with %d pulses" % self.n))
            b = self.bits[:-1]
            d = [int("".join(map(str, b[i:i + 8])), 2) for i in range(0, len(b), 8)]
            if xor(d) or len(d) != 4 * (d[0] + 1) + 1:
                self.viol.append((t, "checksum or length"))
            self.frames.append(d[:-1])
            self.ends.append(t)
            self.reset()
            if self.reply is not None:
                data = self.reply(d[:-1])
                if data:
                    self.dev = frame_edges(data, t + self.delay, self.bit, **self.kw)
                    self.dt = [e[0] for e in self.dev]

    def take(self, t, v, quiet):
        if not quiet or t - self.stable < 10:
            self.viol.append((t, "data not stable 200 ns before its clock edge"))
        self.bits.append(v)
        self.turn ^= 1
        self.clocks = getattr(self, "clocks", []) + [t]


def info_words():
    # Device Status payload of a standard controller: function word, 3 function data words, region, connector, name (30),
    # licence (60), standby and maximum current (16 bits each): 28 words
    p = [0x01, 0, 0, 0] + [0x00, 0x0F, 0x06, 0xFE] + [0] * 8 + [0xFF, 0x00]
    p += list(b"Dreamcast Controller".ljust(30)) + list(b"Produced By or Under License From SEGA ENTERPRISES,LTD.".ljust(60))
    p += [0x01, 0xAE, 0x01, 0xF4]
    assert len(p) == 112
    return p


def device(frame):
    # main peripheral of port A: answers Device Info request 0x01 with Device Status 0x05
    if frame[2] == 0x20 and frame[3] == 0x01:
        p = [28, 0x20, frame[1], 0x05] + info_words()
        return p + [xor(p)]
    return None
