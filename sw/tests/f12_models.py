# Reference models of family 12 (docs/spec/programs/f12_design.md), written from the specifications, independent of
# the chip programs and of host/f12_layers.py. Times in clk (50 MHz).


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


# ---------------- SpaceWire: ECSS-E-ST-50-12C Rev.1 figures 5-11 .. 5-15 as literal bit strings (wire order)
SPW_CTL = {"FCT": "100", "EOP": "101", "EEP": "110", "ESC": "111"}      # data-control flag + type


def spw_wire(chars):
    s, prev = "", ""
    for ch in chars:
        for p in (["ESC", "FCT"] if ch == "NULL" else ["ESC", ch[1]] if isinstance(ch, tuple) else [ch]):
            body = SPW_CTL[p] if isinstance(p, str) else "0" + format(p, "08b")[::-1]
            par = "1" if (prev + body[0]).count("1") % 2 == 0 else "0"
            s += par + body
            prev = body[1:]
    return [int(x) for x in s]


def ds_decode(chip, dbit=6, sbit=7):
    # data-strobe receiver on the pad trace -> (line bits, edge times); one of D / S changes per bit
    d = s = 0
    bits, times = [], []
    for t, uo, uout, uoe in chip.pad_trace:
        nd, ns = uo >> dbit & 1, uo >> sbit & 1
        if (nd, ns) == (d, s):
            continue
        assert nd == d or ns == s, "D and S changed together at %d" % t
        d, s = nd, ns
        bits.append(d)
        times.append(t)
    return bits, times


class DsLine:
    # bits -> D / S levels on two inputs, `bit` clk per bit
    def __init__(self, bits, bit, t0, dbit=6, sbit=5):
        self.tr, d, s, t = [], 0, 0, float(t0)
        for b in bits:
            if b == d:
                s ^= 1
            else:
                d = b
            self.tr.append((t, d, s))
            t += bit
        self.end, self.i, self.d, self.s, self.dbit, self.sbit = t, 0, 0, 0, dbit, sbit

    def inputs(self, t, c):
        while self.i < len(self.tr) and t >= self.tr[self.i][0]:
            _, self.d, self.s = self.tr[self.i]
            self.i += 1
        return 0x08 | self.d << self.dbit | self.s << self.sbit, 0xFF


# ---------------- quad SPI NOR flash, W25Q128JV: 50h, 31h, 35h, 6Bh; SPI mode 0, MSB first
class QspiFlash:
    # pads: SCK uio3, CS uio0, IO0..IO3 uio1, uio2, uio4, uio5; outputs change tv clk after the SCK fall
    IO = (1, 2, 4, 5)

    def __init__(self, mem, tv=0.3):
        self.mem, self.tv = mem, tv
        self.sr2, self.vwe = 0, False
        self.sck, self.cs = 0, 1
        self.drive, self.pend = {}, None
        self.reads, self.cmds = [], []
        self._reset()

    def _reset(self):
        self.bits, self.n, self.out = [], 0, None

    def _byte(self, i):
        return sum(b << (7 - k) for k, b in enumerate(self.bits[8 * i:8 * i + 8]))

    def inputs(self, t, c):
        pad = lambda k: (c.uio_out >> k & 1) if c.uio_oe >> k & 1 else None        # noqa: E731
        sck, cs = pad(3) or 0, 1 if pad(0) is None else pad(0)
        if cs != self.cs:
            self.cs = cs
            if cs:
                if self.bits:
                    self.cmds.append(self._byte(0))
                    if self._byte(0) == 0x50:
                        self.vwe = True
                    elif self._byte(0) == 0x31 and len(self.bits) == 16 and self.vwe:
                        self.sr2, self.vwe = self._byte(1), False
                self.drive, self.pend = {}, None
            self._reset()
        if sck != self.sck:
            self.sck = sck
            if not cs and sck:
                io0 = pad(1)
                if len(self.bits) < 40:
                    self.bits.append(io0 if io0 is not None else 1)
                self.n += 1
            elif not cs:
                op = self._byte(0) if len(self.bits) >= 8 else None
                if op == 0x35 and self.n >= 8:
                    self.pend = (t + self.tv, {2: self.sr2 >> (7 - (self.n - 8) % 8) & 1})
                elif op == 0x6B and self.n >= 40 and self.sr2 & 2:
                    addr = self._byte(1) << 16 | self._byte(2) << 8 | self._byte(3)
                    k = self.n - 40
                    v = self.mem[(addr + k // 2) % len(self.mem)]
                    nib = v >> 4 if k % 2 == 0 else v & 15
                    if k % 2 == 0:
                        self.reads.append(addr + k // 2)
                    self.pend = (t + self.tv, {pin: nib >> i & 1 for i, pin in enumerate(self.IO)})
        if self.pend and t >= self.pend[0]:
            self.drive, self.pend = self.pend[1], None
        uio = 0xFF
        for k in range(8):
            v = pad(k)
            if k in self.drive:
                assert v is None, "uio%d driven by both ends" % k
                uio &= ~(1 << k) | self.drive[k] << k
            elif v is not None:
                uio &= ~(1 << k) | v << k
        return 0x08, uio


# ---------------- Ethernet frame checker: FCS (bitwise CRC-32), ARP (RFC 826), IPv4 / UDP checksums (RFC 791 / 768)
def crc32_bits(data):
    r = 0xFFFFFFFF
    for byte in data:
        for k in range(8):
            fb = (r ^ byte >> k) & 1
            r >>= 1
            if fb:
                r ^= 0xEDB88320
    return r ^ 0xFFFFFFFF


def ones_sum(data):
    data = bytes(data) + bytes(len(data) & 1)
    s = 0
    for i in range(0, len(data), 2):
        s += int.from_bytes(data[i:i + 2], "big")
        s = (s & 0xFFFF) + (s >> 16)
    return s


def parse_frame(f):
    # destination .. FCS -> dict; asserts every length and checksum
    f = bytes(f)
    assert len(f) >= 64, "runt: %d" % len(f)
    assert crc32_bits(f[:-4]).to_bytes(4, "little") == f[-4:], "FCS"
    out = {"dst": f[0:6], "src": f[6:12], "type": int.from_bytes(f[12:14], "big")}
    p = f[14:-4]
    if out["type"] == 0x0806:
        assert p[:6] == bytes((0, 1, 8, 0, 6, 4)), p[:6]
        out.update(oper=int.from_bytes(p[6:8], "big"), sha=p[8:14], spa=p[14:18], tha=p[18:24], tpa=p[24:28])
        assert not any(p[28:]), "padding"
    elif out["type"] == 0x0800:
        assert p[0] == 0x45 and ones_sum(p[:20]) == 0xFFFF, "IPv4 header"
        total = int.from_bytes(p[2:4], "big")
        assert p[9] == 17 and not int.from_bytes(p[6:8], "big") & 0x3FFF and total <= len(p), "IPv4"
        u = p[20:total]
        n = int.from_bytes(u[4:6], "big")
        assert n == len(u) and u[6:8] != b"\x00\x00", "UDP length / checksum absent"
        assert ones_sum(p[12:20] + bytes((0, 17)) + u[4:6] + u) == 0xFFFF, "UDP checksum"
        assert not any(p[total:]), "padding"
        out.update(ttl=p[8], ident=int.from_bytes(p[4:6], "big"), sip=p[12:16], dip=p[16:20],
                   sport=int.from_bytes(u[0:2], "big"), dport=int.from_bytes(u[2:4], "big"), data=u[8:])
    return out


# ---------------- differential Manchester (12.8): an edge in every bit middle; ONE = 0 (IEEE 802.5): a 0 also has one
# at its start. Frame: start bit 1, bytes LSB first, then silence
def dman_bits(data):
    return [1] + [b >> i & 1 for b in data for i in range(8)]


class DmanLine:
    # frames = [bytes]; gap = silence after a frame in bits; jitter(k) per edge; drop = (frame, bit) without middle edge
    def __init__(self, frames, bit, t0=200.0, gap=4.0, one=0, level=0, jitter=None, drop=None, input_bit=6):
        self.tr, t, k = [], t0, 0
        for fi, data in enumerate(frames):
            edges = []
            for j, b in enumerate(dman_bits(data)):
                if j and (b == one):
                    edges.append(t + j * bit)
                edges.append(t + (j + 0.5) * bit)
            if drop and drop[0] == fi:                  # the middle edge of bit drop[1] (the start bit is 0)
                del edges[[i for i, e in enumerate(edges) if abs((e - t) / bit % 1 - 0.5) < 0.25][drop[1]]]
            for e in edges:
                k += 1
                level ^= 1
                self.tr.append((e + (jitter(k) if jitter else 0.0), level))
            t = edges[-1] + gap * bit
        self.end, self.i, self.v, self.input_bit = t, 0, self.tr[0][1] ^ 1 if self.tr else level, input_bit

    def inputs(self, t, c):
        while self.i < len(self.tr) and t >= self.tr[self.i][0]:
            self.v = self.tr[self.i][1]
            self.i += 1
        return 0x08 | self.v << self.input_bit, 0xFF


def dman_decode(trans, bit, one=0):
    # transitions [(t, level)] -> [(time of the start bit's middle, bytes)]; asserts the code and whole bytes
    ts = [t for t, _ in trans]
    frames, i = [], 0
    while i < len(ts):
        assert i == 0 or ts[i] - ts[i - 1] >= 1.5 * bit, "a frame starts after 1.5 bit of silence"
        mid, bits, i = ts[i], [], i + 1
        while i < len(ts) and ts[i] - mid < 1.25 * bit:
            if ts[i] - mid < 0.75 * bit:                  # an edge at the bit start
                assert abs(ts[i] - mid - bit / 2) <= bit / 4, "edge between start and middle"
                assert i + 1 < len(ts) and abs(ts[i + 1] - mid - bit) <= bit / 4, "no middle edge"
                bits.append(one)
                mid, i = ts[i + 1], i + 2
            else:
                bits.append(1 - one)
                mid, i = ts[i], i + 1
        assert len(bits) % 8 == 0, "not whole bytes: %d bits" % len(bits)
        frames.append((mid, [sum(bits[j + k] << k for k in range(8)) for j in range(0, len(bits), 8)]))
    return frames


# ---------------- biphase mark (12.9 LTC, 12.10 S/PDIF): an edge at every bit start, a second one in a 1's middle
class BmcLine:
    # bits -> transitions; bit = clk per bit; speed scales the bit time; jitter(k) per edge; gaps = {bit index: clk}
    # of silence inserted before that bit
    def __init__(self, bits, bit, t0=200.0, level=0, jitter=None, gaps=None, input_bit=6):
        self.tr, t, k = [], t0, 0
        for i, b in enumerate(bits):
            t += (gaps or {}).get(i, 0)
            for e in ((t, t + bit / 2) if b else (t,)):
                k += 1
                level ^= 1
                self.tr.append((e + (jitter(k) if jitter else 0.0), level))
            t += bit
        self.end, self.i, self.input_bit = t, 0, input_bit
        self.v = self.tr[0][1] ^ 1 if self.tr else level

    def inputs(self, t, c):
        while self.i < len(self.tr) and t >= self.tr[self.i][0]:
            self.v = self.tr[self.i][1]
            self.i += 1
        return 0x08 | self.v << self.input_bit, 0xFF


def bmc_decode(trans, bit):
    # transitions -> bits, from the intervals: a full bit = 0, two halves = 1; asserts the code
    ts = [t for t, _ in trans]
    out, i = [], 0
    while i + 1 < len(ts):
        d = ts[i + 1] - ts[i]
        if abs(d - bit) <= bit / 4:
            out.append(0)
            i += 1
        else:
            assert abs(d - bit / 2) <= bit / 4, "not biphase mark at %d" % ts[i]
            assert i + 2 == len(ts) or abs(ts[i + 2] - ts[i + 1] - bit / 2) <= bit / 4, "a half bit alone at %d" % ts[i]
            out.append(1)
            i += 2
    return out


# ---------------- SMPTE LTC (12.9): 80-bit frame, SMPTE 12M layout (from memory, the standard was not read)
LTC_SYNC = [0, 0] + [1] * 12 + [0, 1]
LTC_FIELDS = [("frame_u", 0, 4), ("frame_t", 8, 2), ("sec_u", 16, 4), ("sec_t", 24, 3), ("min_u", 32, 4),
              ("min_t", 40, 3), ("hour_u", 48, 4), ("hour_t", 56, 2)]


def ltc_bits_ref(hour, minute, sec, frame, fps=30, drop=0, color=0, user=0, bgf=(0, 0, 0)):
    b = [0] * 80
    val = {"frame_u": frame % 10, "frame_t": frame // 10, "sec_u": sec % 10, "sec_t": sec // 10,
           "min_u": minute % 10, "min_t": minute // 10, "hour_u": hour % 10, "hour_t": hour // 10}
    for name, at, n in LTC_FIELDS:
        for k in range(n):
            b[at + k] = val[name] >> k & 1
    for g, at in enumerate((4, 12, 20, 28, 36, 44, 52, 60)):
        for k in range(4):
            b[at + k] = user >> (4 * g + k) & 1
    b[10], b[11] = drop, color
    flags = (59, 27, 43, 58) if fps == 25 else (27, 43, 58, 59)   # polarity bit, BGF0, BGF1, BGF2
    for g in range(3):
        b[flags[1 + g]] = bgf[g]
    b[64:80] = LTC_SYNC
    b[flags[0]] = (80 - sum(b)) & 1                              # an even number of 0 bits per frame
    return b


def ltc_find(bits):
    # bit stream -> [64-bit frame bodies] in order, aligned on the sync word
    out, i = [], 0
    while i + 80 <= len(bits):
        if bits[i + 64:i + 80] == LTC_SYNC:
            out.append(bits[i:i + 64])
            i += 80
        else:
            i += 1
    return out


# ---------------- S/PDIF (12.10): IEC 60958 subframe = preamble (4 slots, 8 UI) + slots 4..31 in biphase mark
SPDIF_PRE = {"B": (1, 1, 1, 0, 1, 0, 0, 0), "M": (1, 1, 1, 0, 0, 0, 1, 0), "W": (1, 1, 1, 0, 0, 1, 0, 0)}


def spdif_slots(sample, v=0, u=0, c=0):
    # 24-bit sample (LSB first in slots 4..27), V U C, P = even parity over slots 4..31 -> 28 bits
    b = [sample >> i & 1 for i in range(24)] + [v, u, c]
    return b + [sum(b) & 1]


class SpdifLine:
    # subframes = [(kind, 28 bits)]; ui in clk; jitter(k) per edge; cut = (subframe index, UI) where the line stops
    # for `gap` clk
    def __init__(self, subframes, ui, t0=200.0, level=0, jitter=None, cut=None, gap=0.0, input_bit=6):
        uis = []
        for n, (kind, bits) in enumerate(subframes):
            pre = SPDIF_PRE[kind] if level == 0 else tuple(1 - x for x in SPDIF_PRE[kind])
            cur = list(pre)
            for b in bits:
                a = 1 - cur[-1]
                cur += [a, a ^ b]
            if cut and cut[0] == n:
                cur = cur[:cut[1]]
            uis.append(cur)
            level = cur[-1]
        self.tr, t, k, lv = [], t0, 0, None
        for n, cur in enumerate(uis):
            for x in cur:
                if x != lv:
                    k += 1
                    self.tr.append((t + (jitter(k) if jitter else 0.0), x))
                    lv = x
                t += ui
            if cut and cut[0] == n:
                t += gap
        self.end, self.i, self.input_bit = t, 0, input_bit
        self.v = 1 - self.tr[0][1] if self.tr else 0

    def inputs(self, t, c):
        while self.i < len(self.tr) and t >= self.tr[self.i][0]:
            self.v = self.tr[self.i][1]
            self.i += 1
        return 0x08 | self.v << self.input_bit, 0xFF
