# Reference models of family 12 (docs/spec/programs/f12_design.md), written from the specifications, independent of
# the chip programs and of host/f12_layers.py. Times in clk (50 MHz).


def edges(chip, getbit, init=0):
    out, last = [], init
    for t, uo, uout, uoe in chip.pad_trace:
        v = getbit(uo, uout, uoe)
        if v != last:
            out.append((t, v))
            last = v
    return out


# ---------------- IRIG-B: RCC 200-16 table 5-4, bit time (element index) of every weight
IRIG_WEIGHTS = {"sec": {1: 1, 2: 2, 3: 4, 4: 8, 6: 10, 7: 20, 8: 40},
                "min": {10: 1, 11: 2, 12: 4, 13: 8, 15: 10, 16: 20, 17: 40},
                "hour": {20: 1, 21: 2, 22: 4, 23: 8, 25: 10, 26: 20},
                "day": {30: 1, 31: 2, 32: 4, 33: 8, 35: 10, 36: 20, 37: 40, 38: 80, 40: 100, 41: 200},
                "year": {50: 1, 51: 2, 52: 4, 53: 8, 55: 10, 56: 20, 57: 40, 58: 80},
                "sbs": dict([(80 + i, 1 << i) for i in range(9)] + [(90 + i, 512 << i) for i in range(8)])}
IRIG_IDENT = (0, 9, 19, 29, 39, 49, 59, 69, 79, 89, 99)


def irig_ms(**val):
    # -> the 100 pulse widths of one frame in ms (10 ms elements)
    w = [8.0 if i in IRIG_IDENT else 2.0 for i in range(100)]
    for name, weights in IRIG_WEIGHTS.items():
        left = val.get(name, 0)
        for i in sorted(weights, key=lambda k: -weights[k]):
            if left >= weights[i]:
                left -= weights[i]
                w[i] = 5.0
        assert left == 0, (name, val[name])
    return w


class IrigLine:
    # drives widths (clk) on one input: element period `elem`, first rise at t0; extra = {index: (high, low)} overrides
    def __init__(self, widths, elem, t0=100.0, bit=6):
        self.spans, t, self.bit = [], t0, bit
        for w in widths:
            if isinstance(w, tuple):
                high, per = w
            else:
                high, per = w, elem
            self.spans.append((t, t + high))
            t += per
        self.end, self.i = t, 0

    def level(self, t):
        while self.i < len(self.spans) and t >= self.spans[self.i][1]:
            self.i += 1
        return int(self.i < len(self.spans) and t >= self.spans[self.i][0])

    def inputs(self, t, c):
        return 0x08 | self.level(t) << self.bit, 0xFF


# ---------------- PSI5: frame = start bits 0 0, data LSB first, even parity or CRC-3 sent C2 C1 C0
def psi5_wire(data, n, crc=False):
    d = [data >> i & 1 for i in range(n)]
    if crc:
        # remainder of (seed 111, data in wire order, 000) modulo x^3 + x + 1, as long division
        reg = [1, 1, 1] + d + [0, 0, 0]
        for i in range(len(reg) - 3):
            if reg[i]:
                for k, g in enumerate((1, 0, 1, 1)):
                    reg[i + k] ^= g
        chk = reg[-3:]
    else:
        chk = [sum(d) & 1]
    return [0, 0] + d + chk


class Psi5Line:
    # sensor output: 0 = low then high, 1 = high then low; frames = [bit list]; gap in bits; jitter(k) per edge
    def __init__(self, frames, bit, t0=200.0, gap=1.5, jitter=None, input_bit=6, cut=None):
        self.tr, t, k = [], t0, 0
        level = 0
        for fi, bits in enumerate(frames):
            halves = [h for b in bits for h in ((1, 0) if b else (0, 1))]
            if cut and fi == cut[0]:
                halves = halves[:cut[1]]
            for h in halves + [0]:
                if h != level:
                    k += 1
                    self.tr.append((t + (jitter(k) if jitter else 0.0), h))
                    level = h
                t += bit / 2
            t += gap * bit - bit / 2
        self.end, self.i, self.v, self.input_bit = t, 0, 0, input_bit

    def inputs(self, t, c):
        while self.i < len(self.tr) and t >= self.tr[self.i][0]:
            self.v = self.tr[self.i][1]
            self.i += 1
        return 0x08 | self.v << self.input_bit, 0xFF


def psi5_decode(trans, bit, nbits):
    # transitions [(t, level)] of the sensor output -> [(start time, bits, gap before in bits)]; asserts Manchester
    def level(t):
        v = 0
        for tt, lv in trans:
            if tt > t:
                break
            v = lv
        return v
    frames, i, last_end = [], 0, None
    while i < len(trans):
        mid = trans[i][0]
        assert trans[i][1] == 1, "a frame starts with the rising mid-bit edge of a 0"
        start = mid - bit / 2
        bits = []
        for k in range(nbits + 2):
            a, b = level(start + (k + 0.25) * bit), level(start + (k + 0.75) * bit)
            assert a != b, "no mid-bit transition in bit %d" % k
            bits.append(a)
        end = start + (nbits + 2) * bit
        while i < len(trans) and trans[i][0] < end + bit / 4:
            i += 1
        frames.append((start, bits, None if last_end is None else (start - last_end) / bit))
        last_end = end
    return frames


# ---------------- S.BUS: UART 100 kbaud, 8 data LSB first, even parity, 2 stop, logic inverted (idle low)
def sbus_bytes(channels, flags):
    bits = [c >> i & 1 for c in channels for i in range(11)]
    assert len(bits) == 176
    return [0x0F] + [sum(bits[8 * k + i] << i for i in range(8)) for k in range(22)] + [flags, 0x00]


def sbus_cells(byte, parity_ok=True, stop_ok=True):
    # the 12 line levels of one character
    d = [byte >> i & 1 for i in range(8)]
    p = (sum(d) & 1) ^ (not parity_ok)
    cells = [0] + d + [p, 1 if stop_ok else 0, 1]
    return [1 - v for v in cells]


class SbusLine:
    # chars = [(cells, idle bit times before)]
    def __init__(self, chars, bit=500.0, t0=1000.0, input_bit=7):
        self.tr, t, last = [], t0, 0
        for cells, idle in chars:
            if last != 0:
                self.tr.append((t, 0))
                last = 0
            t += idle * bit
            for v in cells:
                if v != last:
                    self.tr.append((t, v))
                    last = v
                t += bit
        if last != 0:
            self.tr.append((t, 0))
        self.end, self.i, self.v, self.input_bit = t, 0, 0, input_bit

    def inputs(self, t, c):
        while self.i < len(self.tr) and t >= self.tr[self.i][0]:
            self.v = self.tr[self.i][1]
            self.i += 1
        return 0x08 | self.v << self.input_bit, 0xFF


def sbus_decode(trans, bit=500.0):
    # transitions of an inverted 8E2 line -> [(start time, byte)]; asserts parity and both stop bits
    def level(t):
        v = 0
        for tt, lv in trans:
            if tt > t:
                break
            v = lv
        return v
    out, t_free = [], 0
    for tt, lv in trans:
        if lv != 1 or tt < t_free:
            continue
        cells = [1 - level(tt + (k + 0.5) * bit) for k in range(12)]
        assert cells[0] == 0 and cells[10] == 1 and cells[11] == 1, ("framing", cells)
        assert sum(cells[1:10]) & 1 == 0, ("parity", cells)
        out.append((tt, sum(v << i for i, v in enumerate(cells[1:9]))))
        t_free = tt + 11.5 * bit
    return out
