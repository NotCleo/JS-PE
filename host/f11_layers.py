# Host side of family 11 (docs/spec/programs/f11_design.md). MicroPython and CPython.


# ---------------- HX711 (hx711.s, hx711_dev.s)
HX_CMD = {("A", 128): 1, ("B", 32): 2, ("A", 64): 3}   # selects the gain of the NEXT conversion
HX_DOWN = [0]
HX_EV = {1: "ok", 2: "not ready", 3: "powered down", 4: "DOUT stuck low", 5: "bad command"}


def hx_read(channel="A", gain=128):
    return [HX_CMD[(channel, gain)]]


def hx_value(b):
    v = b[0] << 16 | b[1] << 8 | b[2]
    return v - 0x1000000 if v & 0x800000 else v


def hx_emu_bytes(v):
    return [v & 255, v >> 8 & 255, v >> 16 & 255]


# ---------------- TM1637 (tm1637.s)
SEG7 = (0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F, 0x77, 0x7C, 0x39, 0x5E, 0x79, 0x71)
TM_EV = {1: "ok", 2: "no ACK", 3: "DIO stuck low"}


def tm_write(*data):
    return [len(data)] + list(data)


def tm_display(segs, addr=0, brightness=7, on=True):
    # data command (auto increment), address + segments, display control: three frames
    return tm_write(0x40) + tm_write(0xC0 | addr, *segs) + tm_write(0x80 | (8 if on else 0) | brightness)


def tm_keys():
    return [0x81, 0x42]


def tm_key(b):
    # None = no key pressed, else the raw scan code (the module's wiring gives it a meaning)
    return None if b == 0xFF else b


# ---------------- MAX7219 chain (spi_ctrl.s, WL=16 BIT=8 SMP=4; device 0 is the one wired to MOSI)
def max_frame(reg, values):
    # one LOAD: register reg of every device (values[k] for device k); spi_ctrl answers with len(values) words
    out = [len(values)]
    for v in reversed(values):
        out += [v & 255, reg & 15]
    return out


def max_init(n, intensity=7, scan=7, decode=0):
    frames = []
    for reg, v in ((15, 0), (11, scan), (9, decode), (10, intensity), (12, 1)):
        frames.append(max_frame(reg, [v] * n))
    return frames


# ---------------- step / direction (stepdir.s)
STEP_EV = {1: "done", 2: "stopped"}


def step_cfg(clk_hz=50000000, pre=1, pulse_ns=2000):
    # (timer step in ns, the program's HIGH, smallest period - 1 in steps)
    step = (1 << (4 * pre)) * (1000000000 // clk_hz)
    high = (pulse_ns + step - 1) // step if pre == 0 else pulse_ns // step
    return step, high, high + (13 if pre == 0 else 1)


def step_move(direction, count, hz, clk_hz=50000000, pre=1, pulse_ns=2000):
    step, high, vmin = step_cfg(clk_hz, pre, pulse_ns)
    v = int(1e9 / (hz * step) + 0.5) - 1
    if not (vmin <= v <= 65535 and 0 <= count <= 65535):
        raise ValueError("rate or count out of range")
    return [direction & 1, count & 255, count >> 8, v & 255, v >> 8]


def step_ramp(direction, hz_from, hz_to, steps, segments, **kw):
    # linear ramp as a list of moves
    out = []
    for k in range(segments):
        n = steps * (k + 1) // segments - steps * k // segments
        out.append(step_move(direction, n, hz_from + (hz_to - hz_from) * (k + 1) / segments, **kw))
    return out


def step_left(b):
    return b[0] | b[1] << 8


# ---------------- S/PDIF (spdif_tx.s)
SPDIF_EV = {1: "stream ended", 2: "underrun"}
SPDIF_B, SPDIF_M, SPDIF_W = 0x3, 0xC, 0x6
SPDIF_FS_CODE = {44100: 0x00, 48000: 0x02, 32000: 0x03}


def spdif_status(fs=48000):
    # consumer channel status, 24 bytes: copy permitted, sample frequency
    s = bytearray(24)
    s[0] = 0x04
    s[3] = SPDIF_FS_CODE[fs]
    return s


def _parity(v):
    v ^= v >> 16
    v ^= v >> 8
    v ^= v >> 4
    return 0x6996 >> (v & 15) & 1


def spdif_subframe(sample, pre, c=0, u=0, valid=True):
    # sample: signed or unsigned 24 bit (16-bit audio: value << 8) -> (word A, word B)
    d = sample & 0xFFFFFF | (0 if valid else 1 << 24) | u << 25 | c << 26
    d |= _parity(d) << 27
    return pre | (d & 0xFFF) << 4, d >> 12


def spdif_stream(samples, status=None, first=0):
    # samples: [(left, right)] 24 bit; first: frame number of samples[0] (192-frame block position)
    status = status or spdif_status()
    words = []
    for k, (left, right) in enumerate(samples):
        f = (first + k) % 192
        c = status[f // 8] >> (f % 8) & 1
        words.append(spdif_subframe(left, SPDIF_B if f == 0 else SPDIF_M, c))
        words.append(spdif_subframe(right, SPDIF_W, c))
    out = bytearray()

    def put(w):
        out.append(w & 255)
        out.append(w >> 8)
    put(words[0][0])
    for k in range(len(words)):
        put(words[k + 1][0] if k + 1 < len(words) else 0)
        put(words[k][1])
    return out


# ---------------- SSI / BiSS-C (ssi.s, ssi_enc.s)
SSI_EV = {1: "ok", 2: "not ready", 3: "no ACK", 4: "no start bit", 5: "no timeout low", 6: "stuck low"}


def gray_encode(v):
    return v ^ v >> 1


def gray_decode(v):
    r = 0
    while v:
        r ^= v
        v >>= 1
    return r


def crc6(value, nbits):
    # polynomial x^6 + x + 1 (0x43), MSB first, start 0
    c = 0
    for i in range(nbits - 1, -1, -1):
        c ^= (value >> i & 1) << 5
        c = ((c << 1) ^ (0x03 if c & 0x20 else 0)) & 0x3F
    return c


def ssi_read(n):
    return [n]


def ssi_value(b, n, gray=False):
    v = 0
    for x in b[:6]:
        v = v << 8 | x
    v &= (1 << n) - 1
    return gray_decode(v) if gray else v


def biss_read(nb):
    return [0x80 | (nb + 9)]


def biss_parse(b, nb):
    # (position, error, warning, CDS, CRC ok); nError / nWarning are active low on the wire, the CRC is inverted
    v = ssi_value(b, nb + 9)
    pos = v >> 8 & ((1 << nb) - 1)
    ne, nw = v >> 7 & 1, v >> 6 & 1
    ok = crc6(pos << 2 | ne << 1 | nw, nb + 2) == (~v & 0x3F)
    return pos, not ne, not nw, v >> (nb + 8) & 1, ok


def _pack(bits):
    bits = bits + "0" * (-len(bits) % 8)
    return [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]


def ssi_emu(pos, n, gray=False):
    v = gray_encode(pos) if gray else pos
    return _pack("{:0{}b}".format(v & ((1 << n) - 1), n))


def biss_emu(pos, nb, error=False, warning=False, cds=0, ack=3, bad_crc=False):
    f = pos << 2 | (not error) << 1 | (not warning)
    crc = ~crc6(f, nb + 2) & 0x3F ^ (1 if bad_crc else 0)
    return _pack("1" + "0" * ack + "1" + str(cds) + "{:0{}b}".format(f, nb + 2) + "{:06b}".format(crc))


# ---------------- Profibus-DP UART layer (uart_frm.s + uart_gap.s presets)
PB_SD1, PB_SD2, PB_SD3, PB_SD4, PB_SC, PB_ED = 0x10, 0x68, 0xA2, 0xDC, 0xE5, 0x16
PB_MAX_TSDR = {9600: 60, 19200: 60, 45450: 60, 93750: 60, 187500: 60, 500000: 100, 1500000: 150}  # bit times


def pb_tx_defs(baud, master=True):
    # LEAD makes SYN (33 bit) resp. minimum T_SDR (11 bit, the request's last byte arrives 1.5 bit early) hold
    return {"BAUD": baud, "PARITY": 1, "LEAD": 34 if master else 13}


def pb_rx_defs(baud, clk_hz=50000000):
    cpb = clk_hz // baud
    return {"BAUD": baud, "PARITY": 1, "MODBUS": 1, "C15": 3 * cpb, "C35": 30 * cpb}


def pb_fcs(b):
    return sum(b) & 255


def pb_sd1(da, sa, fc):
    return [PB_SD1, da, sa, fc, pb_fcs((da, sa, fc)), PB_ED]


def pb_sd2(da, sa, fc, data):
    u = [da, sa, fc] + list(data)
    if not 4 <= len(u) <= 249:
        raise ValueError("SD2 carries 1..246 data bytes")
    return [PB_SD2, len(u), len(u), PB_SD2] + u + [pb_fcs(u), PB_ED]


def pb_sd3(da, sa, fc, data):
    u = [da, sa, fc] + list(data)
    if len(u) != 11:
        raise ValueError("SD3 carries 8 data bytes")
    return [PB_SD3] + u + [pb_fcs(u), PB_ED]


def pb_token(da, sa):
    return [PB_SD4, da, sa]


def pb_send(tg):
    # uart_frm record: no break, 16-bit count, the telegram
    return [0, len(tg) & 255, len(tg) >> 8] + list(tg)


def _pb_length(b):
    # total characters of the telegram that starts with b, None = not known yet, 0 = bad start
    if b[0] in (PB_SD1, PB_SD3, PB_SD4, PB_SC):
        return {PB_SD1: 6, PB_SD3: 14, PB_SD4: 3, PB_SC: 1}[b[0]]
    if b[0] != PB_SD2:
        return 0
    if len(b) < 4:
        return None
    return b[1] + 6 if b[1] == b[2] and b[3] == PB_SD2 and 4 <= b[1] <= 249 else 0


def _pb_decode(b):
    if b[0] == PB_SC:
        return ("SC",)
    if b[0] == PB_SD4:
        return ("SD4", b[1], b[2])
    body = b[4:] if b[0] == PB_SD2 else b[1:]
    u, fcs, ed = body[:-2], body[-2], body[-1]
    if ed != PB_ED:
        return ("error", "ED")
    if fcs != pb_fcs(u):
        return ("error", "FCS")
    return ({PB_SD1: "SD1", PB_SD2: "SD2", PB_SD3: "SD3"}[b[0]], u[0], u[1], u[2], u[3:])


class PbRx:
    # stream of uart_gap (bytes, ("ev", c)) -> [(syn, telegram)]; syn = SYN time seen before it
    def __init__(self):
        self.buf, self.syn, self.skip = [], True, False

    def feed(self, items):
        out = []
        for k, x in enumerate(items):
            if not isinstance(x, tuple):
                if self.skip:
                    continue
                self.buf.append(x)
                n = _pb_length(self.buf)
                nx = items[k + 1] if k + 1 < len(items) else None
                if n == 0:
                    self._fail(out, "start delimiter")
                elif n == len(self.buf) and nx not in (("ev", 1), ("ev", 2)):
                    out.append((self.syn, _pb_decode(self.buf)))
                    self.buf, self.syn = [], False
                continue
            c = x[1]
            if c in (4, 5):                              # SYN time passed (the CRC verdict means nothing here)
                if self.buf:
                    self._fail(out, "short")
                self.syn, self.skip = True, False
            elif c == 6:                                 # a start after idle, SYN time not reached
                if self.buf:
                    self._fail(out, "gap")
                else:
                    self.skip = False
            elif c in (1, 2) and not self.skip:
                self._fail(out, "framing" if c == 1 else "parity")
        return out

    def _fail(self, out, why):
        out.append((self.syn, ("error", why)))
        self.buf, self.syn, self.skip = [], False, True
