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
