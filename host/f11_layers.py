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
    if not 1 <= len(data) <= 127:                        # the chip counts down: 0 would wrap to 65536 bytes
        raise ValueError("a TM1637 frame is 1..127 bytes")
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
    step = (1 << (4 * pre)) * 1e9 / clk_hz
    clk = pulse_ns * (clk_hz // 1000)                    # pulse length in clk, x 1e6; the program's arithmetic
    high = (clk + 999999) // 1000000 if pre == 0 else clk // (1000000 << (4 * pre))
    return step, high, high + (13 if pre == 0 else 1)


def step_move(direction, count, hz, clk_hz=50000000, pre=1, pulse_ns=2000, rearm=False):
    # rearm: only on the first move after evt 2 (stopped)
    step, high, vmin = step_cfg(clk_hz, pre, pulse_ns)
    v = int(1e9 / (hz * step) + 0.5) - 1
    if not (vmin <= v <= 65535 and 0 <= count <= 65535):
        raise ValueError("rate or count out of range")
    return [direction & 1 | (2 if rearm else 0), count & 255, count >> 8, v & 255, v >> 8]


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


class SpdifStream:
    # chunked encoder: the B of the newest subframe waits for the next A; end() closes the stream
    def __init__(self, status=None, first=0):
        self.status = status or spdif_status()
        self.frame, self.b = first, None                 # first: position of the first frame in the 192-frame block

    def feed(self, samples):
        # samples: [(left, right)] 24 bit
        out = bytearray()
        for left, right in samples:
            f = self.frame % 192
            c = self.status[f // 8] >> (f % 8) & 1
            for a, b in (spdif_subframe(left, SPDIF_B if f == 0 else SPDIF_M, c),
                         spdif_subframe(right, SPDIF_W, c)):
                _put16(out, a)
                if self.b is not None:
                    _put16(out, self.b)
                self.b = b
            self.frame += 1
        return out

    def end(self):
        out = bytearray()
        if self.b is not None:
            _put16(out, 0)
            _put16(out, self.b)
            self.b = None
        return out


def _put16(out, w):
    out.append(w & 255)
    out.append(w >> 8)


def spdif_stream(samples, status=None, first=0):
    # one whole stream; do not concatenate two of these (SpdifStream for chunks)
    s = SpdifStream(status, first)
    return s.feed(samples) + s.end()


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
    if not 1 <= n <= 48:
        raise ValueError("SSI reads 1..48 bits")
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
    # stream of uart_gap (bytes, ("ev", c)) -> [(syn, telegram)]; syn = SYN time seen before it.
    # A token or SC (no FCS) waits for the next item (a character error, or the SYN mark); SD1..SD3 are returned at
    # once (T_SDR): a character error on their ED that comes with a later feed() is reported after the telegram
    def __init__(self):
        self.buf, self.syn, self.skip, self.held = [], True, False, None

    def feed(self, items):
        out = []
        for k, x in enumerate(items):
            if self.held:
                (syn, tg), self.held = self.held, None
                if x in (("ev", 1), ("ev", 2)):
                    out.append((syn, ("error", "framing" if x[1] == 1 else "parity")))
                    self.skip = True
                    continue
                out.append((syn, tg))
            if not isinstance(x, tuple):
                if self.skip:
                    continue
                self.buf.append(x)
                n = _pb_length(self.buf)
                nx = items[k + 1] if k + 1 < len(items) else None
                if n == 0:
                    self._fail(out, "start delimiter")
                elif n == len(self.buf) and nx not in (("ev", 1), ("ev", 2)):
                    tg = _pb_decode(self.buf)
                    if self.buf[0] in (PB_SD4, PB_SC):
                        self.held = (self.syn, tg)
                    else:
                        out.append((self.syn, tg))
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


# ---------------- UPDI (uart_hd.s: programmer and target emulator)
UPDI_SYNCH, UPDI_ACK = 0x55, 0x40
UPDI_BREAK_US = 24600                                    # long enough for a target at any baud rate
UPDI_KEYS = {"nvmprog": b"NVMProg ", "chiperase": b"NVMErase", "userrow": b"NVMUs&te"}


def updi_brku(baud):
    # break unit of the preset, so that one record (BRK <= 255) can hold the long break
    return max(2, (UPDI_BREAK_US * baud // 1000000 + 254) // 255)


def updi_defs(baud, pin2=False):
    d = {"BAUD": baud, "PARITY": 1, "STOP2": 1, "BRKU": updi_brku(baud)}
    if pin2:
        d["PIN2"] = 1
    return d


def updi_frame(data, brk=0):
    return [brk, len(data)] + list(data)


def updi_break(baud, long=False):
    u = updi_brku(baud)
    bits = UPDI_BREAK_US * baud // 1000000 + 1 if long else 12
    return updi_frame((), min(255, (bits + u - 1) // u))


def _updi(op, *args):
    return updi_frame([UPDI_SYNCH, op] + list(args))


def _addr(a, n):
    return [(a >> (8 * k)) & 255 for k in range(n)]


def updi_ldcs(cs):
    return _updi(0x80 | cs)


def updi_stcs(cs, v):
    return _updi(0xC0 | cs, v)


def updi_lds(addr, n=2):
    return _updi((n - 1) << 2, *_addr(addr, n))


def updi_sts(addr, n=2):
    # then, after the ACK, updi_frame([value]) and a second ACK
    return _updi(0x40 | (n - 1) << 2, *_addr(addr, n))


def updi_set_ptr(addr, n=2):
    return _updi(0x68 | (n - 1), *_addr(addr, n))


def updi_repeat(count):
    return _updi(0xA0, count - 1)


def updi_ld_inc():
    return _updi(0x24)


def updi_st_inc(value):
    # one ACK; further bytes of a repeated store: updi_frame([value]) each, one ACK each
    return _updi(0x64, value)


def updi_key(name):
    return _updi(0xE0, *reversed(UPDI_KEYS[name]))


def updi_sib():
    return _updi(0xE5)                                   # 16 bytes back


class UpdiTarget:
    # behind uart_hd.s on the wire: feed its stream (bytes, ("ev", c)), send what comes back
    def __init__(self, mem=None, sib=b"tinyAVR P:0D:0-3"):
        self.mem, self.cs, self.sib, self.keys = mem if mem is not None else {}, {0: 0x30}, sib, []
        self.ptr, self.repeat, self.last, self.errors = 0, 0, None, 0
        self.reset()

    def reset(self):
        self.state, self.args, self.repeat = "synch", [], 0

    def feed(self, items):
        out = []
        for x in items:
            if isinstance(x, tuple):
                if x[1] == 1 and self.last == 0:         # a break
                    self.reset()
                elif x[1] in (1, 2):
                    self.errors += 1
                    self.state = "dead"                  # until a break
                continue
            self.last = x
            if self.state == "synch":
                if x == UPDI_SYNCH:
                    self.state = "op"
            elif self.state == "op":
                self._op(x, out)
            elif self.state != "dead":
                self.args.append(x)
                if len(self.args) == self.need:
                    self._args(out)
        return out

    def _want(self, n, state):
        self.need, self.state, self.args = n, state, []

    def _reply(self, out, data):
        out.append(updi_frame(data))

    def _op(self, op, out):
        self.op, self.state, g = op, "synch", op >> 5
        if g == 4:
            self._reply(out, [self.cs.get(op & 15, 0)])
        elif g == 6:
            self._want(1, "stcs")
        elif g in (0, 2):
            self._want((op >> 2 & 3) + 1, "addr")
        elif g == 1:
            n = self.repeat + 1
            self.repeat = 0
            self._reply(out, [self.mem.get(self.ptr + k, 0xFF) for k in range(n)])
            self.ptr += n
        elif g == 3:
            self._want((op & 3) + 1, "ptr") if op & 8 else self._want(1, "stinc")
        elif g == 5:
            self._want(1, "repeat")
        elif op & 4:
            self._reply(out, list(self.sib))
        else:
            self._want(8, "key")

    def _args(self, out):
        v = sum(b << (8 * k) for k, b in enumerate(self.args))
        s, self.state = self.state, "synch"
        if s == "stcs":
            self.cs[self.op & 15] = v
        elif s == "addr" and self.op >> 5 == 0:
            self._reply(out, [self.mem.get(v, 0xFF)])
        elif s == "addr":
            self.addr = v
            self._reply(out, [UPDI_ACK])
            self._want(1, "data")
        elif s == "data":
            self.mem[self.addr] = v
            self._reply(out, [UPDI_ACK])
        elif s == "ptr":
            self.ptr = v
            self._reply(out, [UPDI_ACK])
        elif s == "stinc":
            self.mem[self.ptr] = v
            self.ptr += 1
            self._reply(out, [UPDI_ACK])
            if self.repeat:
                self.repeat -= 1
                self._want(1, "stinc")
        elif s == "repeat":
            self.repeat = v
        elif s == "key":
            self.keys.append(bytes(reversed(self.args)))


# ---------------- SWIM (swim.s): record = frames to send, bytes to receive
SWIM_SRST, SWIM_ROTF, SWIM_WOTF = 0, 1, 2
SWIM_EV = {1: "ok", 2: "NACK", 3: "timeout", 4: "parity", 5: "header"}
SWIM_ENTRY = [0, 8]                                      # activation, 4 + 4 pulses, sync
SWIM_RESET = [0, 0]                                      # communication reset, sync; after evt 2, 3 or 5


def swim_record(frames, nr=0):
    return [len(frames)] + list(frames) + [nr]


def swim_srst():
    return swim_record([SWIM_SRST])


def _swim_addr(addr):
    return [addr >> 16 & 255, addr >> 8 & 255, addr & 255]


def swim_rotf(addr, n):
    if not 1 <= n <= 255:
        raise ValueError("ROTF reads 1..255 bytes")
    return swim_record([SWIM_ROTF, n] + _swim_addr(addr), n)


def swim_wotf(addr, data):
    if not 1 <= len(data) <= 250:
        raise ValueError("WOTF writes 1..250 bytes per record")
    return swim_record([SWIM_WOTF, len(data)] + _swim_addr(addr) + list(data))


def swim_sync_clocks(b):
    # low time of the target's sync pulse in chip clocks (nominal 128 SWIM clocks = 800 at 50 MHz)
    return 65535 - (b[0] | b[1] << 8)


# ---------------- SD card, SPI mode (sd_spi.s): one record per operation, each reply ends with an event
SD_EV = {1: "ok", 2: "no response", 3: "timeout", 4: "read CRC", 5: "error token", 6: "write rejected"}


def sd_crc7(data):
    r = 0
    for b in data:
        for i in range(7, -1, -1):
            fb = (r >> 6 ^ b >> i) & 1
            r = (r << 1 & 127) ^ (9 if fb else 0)
    return r


def sd_speed(bit, smp=None):
    # SCK period in chip clocks (125 = 400 kHz for init, 8 = 6.25 MHz); no reply
    smp = smp or bit - max(2, bit // 4)                  # the sample instant is the rising edge
    return [0, bit - 1, bit - smp]


def sd_clocks(n=10):
    if not 1 <= n <= 255:
        raise ValueError("1..255 clock bytes")
    return [1, n]


def sd_cmd(index, arg=0, extra=0, keep=False):
    c = [0x40 | index] + [arg >> s & 255 for s in (24, 16, 8, 0)]
    return [2] + c + [sd_crc7(c) << 1 | 1, extra, int(keep)]


def sd_read(n=512):
    if not 1 <= n <= 65535:
        raise ValueError("SD reads 1..65535 bytes")
    return [3, n & 255, n >> 8]


def sd_write(data):
    if not 1 <= len(data) <= 65535:                      # 0 would wrap and take the next commands as data
        raise ValueError("SD writes 1..65535 bytes")
    return [4, len(data) & 255, len(data) >> 8] + list(data)


class SdError(Exception):
    pass


def _sd_ok(got, what):
    if got[-1] != ("ev", 1):
        raise SdError(what, SD_EV.get(got[-1][1]), got[:-1])
    return got[:-1]


def sd_init(do, send, fast=8, tries=2000):
    # do(record) sends it and returns the reply up to its event; send(record) for the one without a reply.
    # Returns True for a block-addressed (SDHC) card
    send(sd_speed(125))
    _sd_ok(do(sd_clocks(10)), "clocks")
    if _sd_ok(do(sd_cmd(0)), "CMD0")[0] != 1:
        raise SdError("CMD0")
    r7 = _sd_ok(do(sd_cmd(8, 0x1AA, 4)), "CMD8")
    v2 = r7[0] == 1
    if v2 and r7[3:] != [1, 0xAA]:
        raise SdError("CMD8 echo", r7)
    for _ in range(tries):
        _sd_ok(do(sd_cmd(55)), "CMD55")
        if _sd_ok(do(sd_cmd(41, 0x40000000 if v2 else 0)), "ACMD41")[0] == 0:
            break
    else:
        raise SdError("ACMD41")
    ocr = _sd_ok(do(sd_cmd(58, 0, 4)), "CMD58")
    hc = bool(ocr[1] & 0x40)
    if not hc and _sd_ok(do(sd_cmd(16, 512)), "CMD16")[0] != 0:
        raise SdError("CMD16")
    send(sd_speed(fast))
    return hc


def sd_read_block(do, lba, block_addressed=True):
    r1 = _sd_ok(do(sd_cmd(17, lba if block_addressed else lba * 512, keep=True)), "CMD17")
    if r1[0] != 0:
        raise SdError("CMD17", r1)                       # CS still low: the next command releases it
    return bytes(_sd_ok(do(sd_read()), "read"))


def sd_write_block(do, lba, data, block_addressed=True):
    if len(data) != 512:                                 # before CMD24: the card would be left waiting
        raise ValueError("a block is 512 bytes")
    r1 = _sd_ok(do(sd_cmd(24, lba if block_addressed else lba * 512, keep=True)), "CMD24")
    if r1[0] != 0:
        raise SdError("CMD24", r1)
    _sd_ok(do(sd_write(data)), "write")


# ---------------- SAE J1850 (j1850_vpw.s, j1850_pwm.s)
J_BREAK = [0]
J_TX_EV = {1: "sent", 2: "arbitration lost", 3: "bit error", 4: "late byte", 5: "response dropped"}
J_RX_EV = {1: "crc ok", 2: "crc bad", 3: "bad symbol", 4: "response follows", 6: "long normalisation bit",
           7: "break"}


def j1850_crc(data):
    c = 0xFF
    for b in data:
        c ^= b
        for _ in range(8):
            c = (c << 1 ^ (0x1D if c & 0x80 else 0)) & 0xFF
    return c ^ 0xFF


def j1850_frame(data, crc=True):
    d = list(data) + ([j1850_crc(data)] if crc else [])
    if not 0 < len(d) < 128:
        raise ValueError("frame length")
    return [len(d)] + d


def j1850_response(data, long_nb=False, crc=False):
    # in-frame response; long_nb: VPW normalisation bit
    d = list(data) + ([j1850_crc(data)] if crc else [])
    if not 0 < len(d) < 64:
        raise ValueError("response length")
    return [0x80 | (0x40 if long_nb else 0) | len(d)] + d


def j1850_rx(items, ev=lambda x: x >= 0x100):
    # engine 1 stream (events as 0x100 | code) -> [dict]; the response is attached to the frame before it
    out, buf, resp = [], [], None
    for x in items:
        if not ev(x):
            buf.append(x)
            continue
        code = x & 0x3F
        if code in (1, 2):
            if resp is None:
                out.append({"data": buf[:-1], "crc_ok": code == 1})
            else:
                out[-1].update(response=buf, **resp)
                resp = None
        elif code == 4:
            resp = {"long_nb": False}
        elif code == 6:
            resp["long_nb"] = True
        else:
            out.append({"error": J_RX_EV[code]})
            resp = None
        buf = []
    return out
