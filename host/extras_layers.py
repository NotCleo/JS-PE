# Host side of the extras programs (docs/spec/programs/extras_design.md): command streams, reply parsers and the
# checks done on the RP2350. MicroPython and CPython. A reply item is an int (data byte) or ("ev", code).
HZ = 50000000
EV = "ev"


def le16(v):
    return [v & 0xFF, (v >> 8) & 0xFF]


def clk(us, hz=HZ):
    return int(us * hz / 1000000 + 0.5)


# ---------------- onewire.s
OW_PRESENCE, OW_NONE, OW_STUCK = 1, 2, 3
# microseconds: write-1 release, sample, write-0 release, reset low, presence sample, rest of the reset high time
OW_STD = (6.0, 14.0, 62.0, 480.0, 70.0, 410.0)
OW_OD = (1.0, 1.8, 7.5, 70.0, 8.5, 40.0)


def ow_timing(od=False, hz=HZ):
    t1, t2, t3, rstl = (OW_OD if od else OW_STD)[:4]
    c = clk(t2, hz) - clk(t1, hz)
    return [0x0A] + le16(clk(t2, hz)) + le16(clk(t3, hz) - clk(t2, hz) + c) + le16(c) + le16(clk(rstl, hz))


def ow_reset(od=False, hz=HZ):
    tmsp, trest = (OW_OD if od else OW_STD)[4:]
    return [0x00] + le16(clk(tmsp, hz)) + le16(clk(trest, hz))


def ow_write(data):
    out = []
    for b in data:
        out += [0x08, b & 0xFF]
    return out


def ow_read(n):
    return ow_write([0xFF] * n)


def ow_bit(b=1):
    return [0x01, b & 1]


def ow_crc():
    return [0x09]


def crc8_maxim(data, crc=0):
    for b in data:
        for i in range(8):
            f = (crc ^ (b >> i)) & 1
            crc >>= 1
            if f:
                crc ^= 0x8C
    return crc


def ow_search(io, od=False, alarm=False, limit=64, hz=HZ):
    # io(command bytes, n) sends the bytes and returns the next n reply items. -> list of 8-byte ROM codes (family
    # first); raises ValueError on a missing answer in the middle of a pass or a ROM CRC error
    roms, last, prev = [], -1, 0
    while len(roms) < limit:
        got = io(ow_reset(od, hz), 1)
        if got[0] != (EV, OW_PRESENCE):
            if roms:
                raise ValueError("presence lost")
            return roms
        io(ow_write([0xEC if alarm else 0xF0]), 1)
        rom, zero = 0, -1
        for i in range(64):
            a, b = io(ow_bit(1) + ow_bit(1), 2)
            a, b = a & 1, b & 1
            if a and b:
                if i == 0 and not roms:
                    return roms
                raise ValueError("no device answered at bit %d" % i)
            if a != b:
                d = a
            else:                                   # discrepancy: repeat the previous choice, new ones take 0 first
                d = (prev >> i & 1) if i < last else (1 if i == last else 0)
                if not d:
                    zero = i
            rom |= d << i
            io(ow_bit(d), 1)
        code = [(rom >> (8 * k)) & 0xFF for k in range(8)]
        if crc8_maxim(code):
            raise ValueError("ROM CRC error")
        roms.append(code)
        last, prev = zero, rom
        if last < 0:
            break
    return roms


# ---------------- dht.s / dht_dev.s
DHT_OK, DHT_NONE, DHT_CUT, DHT_STUCK = 1, 2, 3, 4


def dht_frame(humidity, temperature):
    # humidity %RH, temperature degC -> the 5 wire bytes (DHT22: tenths, temperature sign-magnitude)
    h = int(round(humidity * 10))
    t = int(round(abs(temperature) * 10)) | (0x8000 if temperature < 0 else 0)
    b = [h >> 8, h & 0xFF, t >> 8, t & 0xFF]
    return b + [sum(b) & 0xFF]


def dht_parse(items):
    # reply of one read -> (humidity, temperature); raises ValueError
    if len(items) == 6 and items[5] == (EV, DHT_OK):
        b = items[:5]
        if sum(b[:4]) & 0xFF != b[4]:
            raise ValueError("checksum")
        t = ((b[2] & 0x7F) << 8 | b[3]) / 10
        return (b[0] << 8 | b[1]) / 10, -t if b[2] & 0x80 else t
    names = {DHT_NONE: "no response", DHT_CUT: "frame broken off", DHT_STUCK: "line stuck low"}
    raise ValueError(names.get(items[-1][1] if items and isinstance(items[-1], tuple) else None, "short reply"))


# ---------------- dshot.s (CRC-4 on the chip)
def dshot_word(throttle, telemetry=False):
    # throttle 0..2047 (0 = disarmed, 1..47 commands) -> the two bytes of one frame
    if not 0 <= throttle <= 2047:
        raise ValueError("throttle 0..2047")
    return le16(((throttle << 1) | bool(telemetry)) << 4)


# ---------------- apa102.s
def apa102_frame(leds):
    # leds = [(r, g, b)] or [(r, g, b, brightness 0..31)] -> the whole host stream of one update
    if len(leds) > 65535:
        raise ValueError("at most 65535 LEDs")
    out = le16(len(leds))
    for p in leds:
        br = p[3] if len(p) > 3 else 31
        out += [p[2] & 0xFF, 0xE0 | (br & 31), p[0] & 0xFF, p[1] & 0xFF]
    return out
