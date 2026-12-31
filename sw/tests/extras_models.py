# Reference models of the extras family (docs/spec/programs/extras_design.md), written from the protocol timing
# rules, independent of the chip programs and of host/extras_layers.py. Times in clk (50 MHz: 50 clk = 1 us).
import bisect
from models import level_at

US = 50.0


def drives_low(c, bit):
    return bool(c.uio_oe >> bit & 1 and not c.uio_out >> bit & 1)


def edges_of(chip, getbit, init=0, t0=0.0):
    # changes [(t, level)] of one pad bit from the pad trace
    out, last = [], init
    for t, uo, uout, uoe in chip.pad_trace:
        v = getbit(uo, uout, uoe)
        if v != last:
            if t >= t0:
                out.append((t, v))
            last = v
    return out


def uo_changes(chip, bit, init=0, t0=0.0):
    return edges_of(chip, lambda uo, o, e: uo >> bit & 1, init, t0)


class Wave:
    # level(t) from [(time, level)]
    def __init__(self, edges, init=0):
        self.edges, self.init = edges, init
        self.ts = [e[0] for e in edges]

    def __call__(self, t):
        k = bisect.bisect_right(self.ts, t)
        return self.edges[k - 1][1] if k else self.init


# ---------------- 1-Wire
def maxim_crc8(data):
    c = 0
    for b in data:
        for i in range(8):
            mix = (c ^ (b >> i)) & 1
            c = (c >> 1) ^ (0x8C if mix else 0)
    return c


def rom_code(family, serial):
    r = [family] + [(serial >> (8 * i)) & 0xFF for i in range(6)]
    return r + [maxim_crc8(r)]


class OwDevice:
    # DS18B20-like slave: reset / presence, ROM commands (33 55 CC F0 3C 69), scratchpad read (BE).
    # pdh / pdl = presence delay and length (us), hold = how long a read 0 is held, smp = write sample point (us)
    def __init__(self, rom, scratch=(), od_capable=True, pdh=(30.0, 3.0), pdl=(120.0, 12.0), hold=(15.0, 2.0),
                 smp=(30.0, 3.0), bad_crc=False, us=US):
        self.us = us
        self.rom, self.od_capable = rom, od_capable
        self.scratch = list(scratch) + [maxim_crc8(scratch)] if scratch else []
        if bad_crc and self.scratch:
            self.scratch[-1] ^= 0x40
        self.pdh, self.pdl, self.hold, self.smp = pdh, pdl, hold, smp
        self.od, self.state, self.bits = False, "idle", []
        self.low = None                 # (from, to) while pulling
        self.sample_at = None
        self.tx = []
        self.log = []

    def reset(self, t, od_pulse):
        if not od_pulse:
            self.od = False
        elif not self.od:
            return
        k = int(self.od)
        self.low = (t + self.pdh[k] * self.us, t + (self.pdh[k] + self.pdl[k]) * self.us)
        self.state, self.bits, self.tx, self.sample_at = "cmd", [], [], None

    def slot(self, t):
        if self.state in ("idle", "off"):
            return
        k = int(self.od)
        if self.tx:
            bit = self.tx.pop(0)
            if not bit:
                self.low = (t, t + self.hold[k] * self.us)
            if not self.tx:
                self.after_tx()
        else:
            self.sample_at = t + self.smp[k] * self.us

    def after_tx(self):
        self.state = {"search": "dir", "send": "off", "readrom": "fn"}.get(self.state, self.state)

    def rombit(self, i):
        return self.rom[i // 8] >> (i % 8) & 1

    def received(self, b):
        self.bits.append(b)
        n = len(self.bits)
        if self.state in ("cmd", "fn") and n == 8:
            v = sum(x << i for i, x in enumerate(self.bits))
            self.bits = []
            self.log.append(v)
            if self.state == "fn":
                if v == 0xBE:
                    self.state, self.tx = "send", [x >> i & 1 for x in self.scratch for i in range(8)]
                else:
                    self.state = "off"
                return
            if v == 0x33:
                self.state, self.tx = "readrom", [self.rombit(i) for i in range(64)]
            elif v == 0x55:
                self.state = "match"
            elif v == 0xCC:
                self.state = "fn"
            elif v == 0x3C and self.od_capable:
                self.od, self.state = True, "fn"
            elif v == 0xF0:
                self.n = 0
                self.state, self.tx = "search", [self.rombit(0), 1 - self.rombit(0)]
            else:
                self.state = "off"
        elif self.state == "match" and n == 64:
            ok = all(self.bits[i] == self.rombit(i) for i in range(64))
            self.state, self.bits = "fn" if ok else "off", []
        elif self.state == "dir":
            self.bits = []
            if b != self.rombit(self.n):
                self.state = "off"
                return
            self.n += 1
            if self.n == 64:
                self.state = "fn"
            else:
                self.state, self.tx = "search", [self.rombit(self.n), 1 - self.rombit(self.n)]


class OwBus:
    # open-drain wire on uio[pad]: the chip, any number of devices, stuck = held low from time `stuck` on.
    # Checks the master's timing (standard / overdrive limits); viol = list of findings
    def __init__(self, devs, pad=4, stuck=None, us=US):
        self.devs, self.pad, self.stuck, self.us = devs, pad, stuck, us
        for d in devs:
            d.us = us
        self.m, self.t_fall, self.t_rise, self.lv = False, None, None, 1
        self.viol, self.slots, self.resets, self.hist = [], [], [], [(0, 1)]
        self.od = False

    def inputs(self, t, c):
        assert not (c.uio_oe >> self.pad & 1 and c.uio_out >> self.pad & 1), "DQ driven high"
        m = drives_low(c, self.pad)
        if m and not self.m:
            if self.t_rise is not None and t - self.t_rise < 0.98 * self.us:
                self.viol.append(("recovery", t, (t - self.t_rise) / self.us))
            self.t_fall = t
            self.od_fall = self.od or any(d.od for d in self.devs)    # speed in force when the slot began
            for d in self.devs:
                d.slot(t)
        elif self.m and not m:
            w = (t - self.t_fall) / self.us
            self.t_rise = t
            if w >= 480 or (self.od_fall and 48 <= w <= 80):
                od = w < 480
                self.od = od
                self.resets.append((t, w))
                for d in self.devs:
                    d.reset(t, od)
            else:
                self.slots.append((self.t_fall, w))
                hi, lo = (2.0, (6.0, 16.0)) if self.od else (15.0, (60.0, 120.0))
                if not (0.98 <= w <= hi or lo[0] <= w <= lo[1]):
                    self.viol.append(("low time", t, w))
        self.m = m
        v = 0 if m or (self.stuck is not None and t >= self.stuck) else 1
        for d in self.devs:
            if d.sample_at is not None and t >= d.sample_at:
                d.sample_at = None
                d.received(0 if m or any(x.low and x.low[0] <= t < x.low[1] for x in self.devs) else v)
            if d.low and d.low[0] <= t < d.low[1]:
                v = 0
        if v != self.lv:
            self.lv = v
            self.hist.append((t, v))
        return 0x08, 0xFF & ~(1 << self.pad) | v << self.pad


class OwMaster:
    # independent 1-Wire master waveform: ops "reset", ("w", byte), ("r", n). Presence and read samples are recorded
    STD = {"rstl": 480.0, "msp": 70.0, "rsth": 480.0, "w1": 6.0, "w0": 60.0, "smp": 14.0, "slot": 70.0}
    OD = {"rstl": 70.0, "msp": 8.5, "rsth": 48.0, "w1": 1.0, "w0": 7.5, "smp": 1.9, "slot": 9.0}

    def __init__(self, ops, pad=7, od=False, t0=400.0, us=US, **tm):
        p = dict(self.OD if od else self.STD, **tm)
        self.pad, t = pad, t0
        self.pulses, self.samples = [], []          # (from, to); (time, kind, index)
        n = 0
        for op in ops:
            if op == "reset":
                self.pulses.append((t, t + p["rstl"] * us))
                self.samples.append((t + (p["rstl"] + p["msp"]) * us, "presence", None))
                t += (p["rstl"] + p["rsth"]) * us
                continue
            bits = [op[1] >> i & 1 for i in range(8)] if op[0] == "w" else [1] * (8 * op[1])
            for i, b in enumerate(bits):
                self.pulses.append((t, t + (p["w1"] if b else p["w0"]) * us))
                self.samples.append((t + p["smp"] * us, op[0], n + i // 8))
                t += p["slot"] * us
            n += (len(bits) + 7) // 8
        self.end = t
        self.got, self.presence, self.k, self.j, self.bits = {}, [], 0, 0, {}

    def inputs(self, t, c):
        while self.k < len(self.pulses) and t >= self.pulses[self.k][1]:
            self.k += 1
        m = self.k < len(self.pulses) and self.pulses[self.k][0] <= t
        v = 0 if m or drives_low(c, self.pad) else 1
        while self.j < len(self.samples) and t >= self.samples[self.j][0]:
            _, kind, i = self.samples[self.j]
            if kind == "presence":
                self.presence.append(v == 0)
            else:
                b = self.bits.setdefault(i, [])
                b.append(v)
                if len(b) == 8:
                    self.got[i] = sum(x << k for k, x in enumerate(b))
            self.j += 1
        return 0x08, 0xFF & ~(1 << self.pad) | v << self.pad


# ---------------- DHT22
class DhtSensor:
    # open drain on uio[pad]: a host low >= 0.8 ms arms it; tgo after the release: 80 / 80 us, bits 50 us low +
    # th0 / th1 high, tail low. nbits < 40 cuts the frame; respond = False: never answers
    def __init__(self, data, pad=4, us=US, tgo=30.0, resp=80.0, low=50.0, th0=27.0, th1=70.0, tail=50.0, nbits=40,
                 respond=True):
        self.data, self.pad, self.us = data, pad, us
        self.t = (tgo, resp, low, th0, th1, tail)
        self.nbits, self.respond = nbits, respond
        self.m, self.t_fall, self.wave, self.starts = False, 0, [], []

    def inputs(self, t, c):
        m = drives_low(c, self.pad)
        assert not (c.uio_oe >> self.pad & 1 and c.uio_out >> self.pad & 1), "DATA driven high"
        if m and not self.m:
            self.t_fall = t
        if self.m and not m:
            w = (t - self.t_fall) / self.us
            self.starts.append(w)
            if w >= 800 and self.respond:
                self.wave = self.frame(t)
        self.m = m
        low = any(a <= t < b for a, b in self.wave)
        v = 0 if m or low else 1
        return 0x08, 0xFF & ~(1 << self.pad) | v << self.pad

    def frame(self, t):
        tgo, resp, low, th0, th1, tail = (x * self.us for x in self.t)
        t += tgo
        out = [(t, t + resp)]
        t += 2 * resp
        bits = [self.data[i // 8] >> (7 - i % 8) & 1 for i in range(40)][:self.nbits]
        for b in bits:
            out.append((t, t + low))
            t += low + (th1 if b else th0)
        if self.nbits == 40:
            out.append((t, t + tail))
        elif bits:
            out.append((t, t + tail))               # the last bit sent still ends; then silence
        return out


class DhtHost:
    # independent DHT22 reader: pulls low `start` us at each t in times, then decodes the answer from the line
    def __init__(self, times, pad=7, us=US, start=1100.0):
        self.pulses = [(t, t + start * us) for t in times]
        self.pad, self.us, self.edges, self.v = pad, us, [], 1

    def inputs(self, t, c):
        h = any(a <= t < b for a, b in self.pulses)
        v = 0 if h or drives_low(c, self.pad) else 1
        if v != self.v:
            self.v = v
            self.edges.append((t, v))
        return 0x08, 0xFF & ~(1 << self.pad) | v << self.pad

    def decode(self, k=0):
        # -> (gap, response low, response high, [bit highs], [bit lows], final low), all us
        t0 = self.pulses[k][1]
        t1 = self.pulses[k + 1][0] if k + 1 < len(self.pulses) else 1e18
        e = [x for x in self.edges if t0 <= x[0] < t1]
        d = [(b[0] - a[0]) / self.us for a, b in zip(e, e[1:])]
        assert e[0][1] == 1 and e[1][1] == 0 and len(e) == 1 + 2 + 80 + 2, len(e)
        return (e[1][0] - e[0][0]) / self.us, d[1], d[2], d[4::2][:40], d[3::2][:40], d[83]


# ---------------- pulse trains
def high_pulses(changes):
    # [(rise, high time, time to the next rise or None)]
    r = [(t, changes[k + 1][0] - t) for k, (t, v) in enumerate(changes) if v and k + 1 < len(changes)]
    return [(t, h, r[k + 1][0] - t if k + 1 < len(r) else None) for k, (t, h) in enumerate(r)]


def dshot_decode(changes, rate_kbit, us=US):
    # ESC side: a bit is 1 if high longer than 9/16 bit; frames end at a gap > 1.5 bit. Each frame ->
    # (value 11 bit, telemetry, crc ok, [high / nominal bit])
    bit = 1000.0 / rate_kbit * us
    frames, cur = [], []
    for t, h, per in high_pulses(changes):
        cur.append((h, per))
        if per is None or per > 1.5 * bit:
            assert len(cur) == 16, len(cur)
            w = 0
            for h_, p_ in cur:
                w = w << 1 | (h_ > bit * 9 / 16)
            v = w >> 4
            crc = (v ^ v >> 4 ^ v >> 8) & 15
            frames.append((v >> 1, v & 1, crc == w & 15, [x[0] / bit for x in cur], [x[1] / bit for x in cur[:-1]],
                           None if per is None else per / bit))
            cur = []
    assert not cur
    return frames


def apa102_decode(chip, cki=6, di=7, t0=0.0):
    # an LED chain: DI sampled at every CKI rise -> (bits, [(rise time, setup clk, high clk)])
    ck, d = uo_changes(chip, cki, t0=t0), Wave(uo_changes(chip, di))
    dt = [e[0] for e in d.edges]
    bits, tm = [], []
    for k, (t, v) in enumerate(ck):
        if v:
            bits.append(d(t))
            i = bisect.bisect_right(dt, t)
            tm.append((t, t - dt[i - 1] if i else t, ck[k + 1][0] - t if k + 1 < len(ck) else None))
    return bits, tm


def apa102_frames(bits, n):
    # one update of n LEDs -> [(brightness, b, g, r)]; asserts the start frame and the end clocks
    assert bits[:32] == [0] * 32, "start frame"
    leds = []
    for k in range(n):
        w = bits[32 + 32 * k:64 + 32 * k]
        assert w[:3] == [1, 1, 1], "LED header"
        v = [sum(b << (7 - i) for i, b in enumerate(w[j:j + 8])) for j in range(0, 32, 8)]
        leds.append((v[0] & 31, v[1], v[2], v[3]))
    end = bits[32 + 32 * n:]
    assert not any(end) and len(end) >= 32 + n / 2, "end clocks: %d" % len(end)
    return leds, len(end)


# ---------------- infrared. Reference envelopes written from the protocol descriptions: [(level, us)], 1 = mark
def ir_ref(proto, address, command, toggle=0, bits=12):
    if proto == "nec":
        out = [(1, 9000), (0, 4500)]
        for byte in (address, address ^ 0xFF, command, command ^ 0xFF):
            for i in range(8):
                out += [(1, 562.5), (0, 1687.5 if byte >> i & 1 else 562.5)]
        return out + [(1, 562.5)]
    if proto == "sony":
        v = command | address << 7
        out = [(1, 2400), (0, 600)]
        for i in range(bits):
            out += [(1, 1200 if v >> i & 1 else 600), (0, 600)]
        return out[:-1]
    if proto == "rc5":
        word = 1 << 13 | (0 if command & 64 else 1) << 12 | toggle << 11 | address << 6 | (command & 63)
        out = []
        for i in range(13, -1, -1):
            b = word >> i & 1
            out += [(1 - b, 889), (b, 889)]
    if proto == "rc6":
        t = 444.4
        out = [(1, 6 * t), (0, 2 * t), (1, t), (0, t)]
        out += [(0, t), (1, t)] * 3
        out += [(toggle, 2 * t), (1 - toggle, 2 * t)]
        v = address << 8 | command
        for i in range(15, -1, -1):
            b = v >> i & 1
            out += [(b, t), (1 - b, t)]
    m = []
    for lv, d in out:
        if m and m[-1][0] == lv:
            m[-1] = (lv, m[-1][1] + d)
        elif m or lv:
            m.append((lv, d))
    while not m[-1][0]:
        m.pop()
    return m


def ir_receiver_edges(frames, t0, rng=None, jitter=0.0, scale=1.0, stretch=0.0, gap=30000.0, us=US):
    # output of an active-low receiver module for reference frames: [(t, level)], idle 1. jitter = fraction of each
    # segment (uniform), scale = transmitter clock error, stretch = us added to marks and taken from spaces
    edges, t = [], t0
    for f in frames:
        for lv, d in f:
            d = d * scale + (stretch if lv else -stretch)
            if rng:
                d *= 1 + rng.uniform(-jitter, jitter)
            edges.append((t, 0 if lv else 1))
            t += d * us
        edges.append((t, 1))
        t += gap * us
    return edges, t


class IrDemod:
    # a receiver module in front of the chip's carrier output: output low while carrier pulses arrive (a pause of
    # more than 1.5 periods ends the mark). Also records the marks as (start, end, pulses, [high], [period])
    def __init__(self, bit=6, carrier=38000, us=US):
        self.bit, self.per = bit, 1e6 / carrier * us
        self.v, self.rise, self.marks = 0, None, []

    def feed(self, t, c):
        v = c.uo >> self.bit & 1
        if v and not self.v:
            if self.rise is None or t - self.rise > 1.5 * self.per:
                self.marks.append([t, t, 0, [], []])
            else:
                self.marks[-1][4].append(t - self.rise)
            self.rise = t
            self.marks[-1][2] += 1
        if self.v and not v:
            self.marks[-1][3].append(t - self.rise)
        self.v = v
        on = self.rise is not None and t - self.rise < 1.3 * self.per
        if on:
            self.marks[-1][1] = self.rise + self.per
        return 0 if on else 1


# ---------------- HC-SR04. Reference sensor: a trigger of >= 10 us is answered after 450 us by an echo of width
# 58 us per cm (None = nothing)
class Sr04Sensor:
    def __init__(self, us_widths, bit=6, delay=450.0, us=US):
        self.q, self.bit, self.us, self.delay = list(us_widths), bit, us, delay
        self.v, self.rise, self.pulse, self.trigs = 0, None, None, []

    def feed(self, t, c):
        v = c.uo >> self.bit & 1
        if v and not self.v:
            self.rise = t
        if self.v and not v:
            w = (t - self.rise) / self.us
            self.trigs.append(w)
            if w >= 10.0 and self.q:
                e = self.q.pop(0)
                if e is not None:
                    a = t + self.delay * self.us
                    self.pulse = (a, a + e * self.us)
        self.v = v
        return int(self.pulse is not None and self.pulse[0] <= t < self.pulse[1])


# ---------------- DALI. Bus idle 1; bit 1 = low then high, TE = half bit; start bit 1, then MSB first
DALI_TE = 416.667                                                      # us


def dali_edges(value, nbits, t0, te):
    # reference frame -> [(t, level)] changes of a driver that releases the bus after it
    halves = []
    for b in [1] + [value >> i & 1 for i in range(nbits - 1, -1, -1)]:
        halves += [0, 1] if b else [1, 0]
    out, v = [], 1
    for k, h in enumerate(halves):
        if h != v:
            out.append((t0 + k * te, h))
            v = h
    if not v:
        out.append((t0 + len(halves) * te, 1))
    return out


def dali_frames(changes, te):
    # decode a driver's changes -> [(value, nbits, t_start, t_end of last bit, worst edge offset)]
    out, i = [], 0
    while i < len(changes):
        t0, v = changes[i]
        assert v == 0, "frame does not start with a fall"
        j = i
        while j + 1 < len(changes) and changes[j + 1][0] - changes[j][0] < 2.6 * te:
            j += 1
        seg = changes[i:j + 1]
        err = max(abs((t - t0) / te - round((t - t0) / te)) for t, _ in seg) * te

        def lv(t):
            x = 1
            for a, b in seg:
                if a <= t:
                    x = b
            return x
        bits, k = [], 0
        while True:
            a, b = lv(t0 + (2 * k + 0.5) * te), lv(t0 + (2 * k + 1.5) * te)
            if a == b:
                assert a == 1, "code violation"
                break
            bits.append(b)
            k += 1
        assert bits and bits[0] == 1
        value = 0
        for x in bits[1:]:
            value = value << 1 | x
        out.append((value, len(bits) - 1, t0, t0 + 2 * len(bits) * te, err))
        i = j + 1
    return out


class DaliSlave:
    # reference control gear on the master's bus: answers the n-th forward frame from its own list
    # (chip TX = uo_out[6]); reply: None | (value, delay in TE after the stop bits, te factor) | ("raw", delay, [(dt in TE, level)])
    def __init__(self, replies, te):
        self.q, self.tx, self.last, self.seen, self.pending, self.te = list(replies), [], 1, [], None, te

    def feed(self, t, c):
        mine = c.uo >> 6 & 1
        if mine != self.last:
            self.seen.append((t, mine))
            self.last = mine
            self.pending = t
        if self.pending is not None and t - self.pending > 3 * self.te:       # forward frame over
            end = self.pending if mine else t
            self.pending = None
            r = self.q.pop(0) if self.q else None
            if r is not None:
                if r[0] == "raw":
                    t0 = end + r[1] * self.te
                    self.tx += [(t0 + dt * self.te, v) for dt, v in r[2]]
                else:
                    t0 = end + (4 + r[1]) * self.te
                    self.tx += dali_edges(r[0], 8, t0, self.te * r[2])
        bus = 1
        for a, v in self.tx:
            if a <= t:
                bus = v
        return bus & mine


# ---------------- HDMI-CEC. Times in ms; line idle 1, wired AND. Bit: low 0.6 (1) / 1.5 (0), period 2.4, sampled
# 1.05 after the fall; start bit low 3.7, total 4.5; block = 8 data MSB first, EOM, ACK
class CecInit:
    # reference initiator: low intervals of one message, tolerance figures as arguments
    def __init__(self, blocks, t0, ms, start=(3.7, 4.5), low=(1.5, 0.6), period=2.4, gap=0.0):
        self.ms, self.lows, self.acks = ms, [(t0, t0 + start[0] * ms)], []
        t = t0 + start[1] * ms
        for n, data in enumerate(blocks):
            word = data << 1 | (n == len(blocks) - 1)
            for i in range(8, -1, -1):
                self.lows.append((t, t + low[word >> i & 1] * ms))
                t += period * ms
            self.lows.append((t, t + low[1] * ms))                    # ACK bit, released
            self.acks.append(t)
            t += (period + gap) * ms
        self.end = t

    def low(self, t):
        return any(a <= t < b for a, b in self.lows)

    def acked(self, drive_changes):
        # follower drive [(t, level)] -> per block True if it held the line at 1.05 ms of the ACK bit
        w = Wave(drive_changes, 1)
        return [not w(a + 1.05 * self.ms) for a in self.acks]


class CecWatch:
    # reference follower on the line: decodes what an initiator sends and acknowledges address addr (or, with
    # reject, pulls the ACK of a broadcast); records low / period times in ms
    def __init__(self, ms, addr=None, reject=False, nack_block=None):
        self.ms, self.addr, self.reject, self.nack = ms, addr, reject, nack_block
        self.v, self.fall, self.mode, self.bits, self.msgs = 1, None, "idle", [], []
        self.lows, self.periods, self.starts, self.pull, self.sample, self.mine = [], [], [], None, None, False

    def step(self, t, line):
        # line = level with this model's own pull included; returns True while the model pulls low
        ms = self.ms
        if self.v and not line:
            if self.mode != "idle" and self.fall is not None:
                self.periods.append((t - self.fall) / ms)
            self.fall = t
            if self.mode == "bits":
                if len(self.bits) == 9:
                    b = len(self.msgs[-1]) == 1
                    dest = self.msgs[-1][0][0] & 15
                    if b:
                        self.mine = dest == self.addr
                    want = self.mine or (dest == 15 and self.reject)
                    if want and self.nack != len(self.msgs[-1]) - 1:
                        self.pull = (t, t + 1.5 * ms)
                self.sample = t + 1.05 * ms
        if not self.v and line and self.fall is not None:
            w = (t - self.fall) / ms
            if w >= 3.5:
                self.mode, self.bits = "bits", []
                self.msgs.append([])
                self.starts.append(w)
                self.sample = None
            elif self.mode == "bits":
                self.lows.append(w)
        if self.sample is not None and t >= self.sample:
            self.sample = None
            self.bits.append(line)
            if len(self.bits) == 9:
                v = 0
                for x in self.bits:
                    v = v << 1 | x
                self.msgs[-1].append((v >> 1, v & 1))
            elif len(self.bits) == 10:
                eom = self.msgs[-1][-1][1]
                self.msgs[-1][-1] = self.msgs[-1][-1] + (line,)
                self.bits = []
                if eom:
                    self.mode = "idle"
        self.v = line
        return self.pull is not None and self.pull[0] <= t < self.pull[1]


# ---------------- SENT (SAE J2716). Reference CRC: table method of the standard (seed 5, final augmentation)
def sent_ref_crc(data):
    table = [0, 13, 7, 10, 14, 3, 9, 4, 1, 12, 6, 11, 15, 2, 8, 5]
    c = 5
    for n in data:
        c = n ^ table[c]
    return table[c]


def sent_edges(frames, t0, tick_us, rng=None, jitter=0.0, low=5, us=US):
    # frames: [(nibbles status..crc, pause ticks or None, tick factor)] -> [(t, level)], idle high; jitter in ticks
    edges, t = [], t0
    for nibbles, pause, factor in frames:
        for n in [56] + [12 + v if v is not None else v for v in nibbles] + ([pause] if pause else []):
            j = rng.uniform(-jitter, jitter) if rng else 0.0
            a = t + j * tick_us * factor * us
            edges += [(a, 0), (a + low * tick_us * factor * us, 1)]
            t += n * tick_us * factor * us
    edges += [(t, 0), (t + low * tick_us * us, 1)]                    # closing pulse
    return edges, t


def sent_pulses(changes):
    # a transmitter's [(t, level)] -> [(period fall to fall, low width)]
    falls = [(t, i) for i, (t, v) in enumerate(changes) if not v]
    return [(falls[k + 1][0] - t, changes[i + 1][0] - t) for k, (t, i) in enumerate(falls[:-1])]


# ---------------- Wiegand. Both lines idle 1; a bit is a low pulse on D0 (0) or D1 (1)
def wiegand_edges(bits, t0, pulse=50.0, spacing=2000.0, us=US):
    # reference sender -> ([(t, level)] for D0, for D1, end)
    d, t = [[], []], t0
    for b in bits:
        d[b] += [(t, 0), (t + pulse * us, 1)]
        t += spacing * us
    return d[0], d[1], t


def wiegand_pulses(d0, d1):
    # a transmitter's changes -> [(t fall, bit, width)]
    out = []
    for b, ch in enumerate((d0, d1)):
        out += [(t, b, ch[i + 1][0] - t) for i, (t, v) in enumerate(ch[:-1]) if not v]
    return sorted(out)


# ---------------- I2S (Philips format): WS low = left; a word's MSB is on the second BCLK rise after the WS change
class I2sWire:
    # reference codec: samples WS / SD on BCLK rises; drives its own ADC words on BCLK falls (SDIN)
    # td: output delay of the codec, clk from the BCLK fall to SDIN
    def __init__(self, adc=(), bclk=6, ws=7, sd=3, td=0):
        self.late = [0] * (td + 1)
        self.pins, self.bits, self.rises, self.falls, self.v = (bclk, ws, sd), [(1, 0)], [], [], 1
        self.adc, self.out, self.prev_ws, self.queue, self.n = list(adc), 0, 1, [], 0

    def feed(self, t, c):
        b, w, d = (c.uo >> p & 1 for p in self.pins)
        if b and not self.v:
            self.bits.append((w, d))
            self.rises.append(t)
        if self.v and not b:
            self.falls.append(t)
            if w != self.prev_ws:                                      # one more bit of the old word, then the new
                nxt = self.adc.pop(0) if self.adc else 0
                last = self.queue.pop(0) if self.queue else 0
                self.queue = [nxt >> i & 1 for i in range(15, -1, -1)]
                self.out, self.prev_ws = last, w
            else:
                self.out = self.queue.pop(0) if self.queue else 0
        self.v = b
        self.late = self.late[1:] + [self.out]
        return self.late[0]

    def words(self):
        # -> [(channel, 16-bit word)] of every complete slot
        out = []
        for i in range(1, len(self.bits) - 16):
            if self.bits[i][0] != self.bits[i - 1][0]:
                v = 0
                for k in range(1, 17):
                    v = v << 1 | self.bits[i + k][1]
                out.append((self.bits[i][0], v))
        return out
