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
