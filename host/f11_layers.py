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
