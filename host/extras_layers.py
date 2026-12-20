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
    c = max(clk(t2, hz) - clk(t1, hz), clk(1.0, hz) - 5)             # c is also the recovery: >= 1 us (loop 6 clk)
    v1 = clk(t1, hz) + c
    return [0x0A] + le16(v1) + le16(clk(t3, hz) - v1 + c) + le16(c) + le16(clk(rstl, hz))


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


# ---------------- ir_tx.s: envelopes as [mark us, space us, mark us, ...] (mark first)
def ir_nec(address, command, extended=False):
    word = (address & 0xFFFF) if extended else (address & 0xFF) | ((~address & 0xFF) << 8)
    word |= (command & 0xFF) << 16 | ((~command & 0xFF) << 24)
    out = [9000, 4500]
    for i in range(32):
        out += [562.5, 1687.5 if word >> i & 1 else 562.5]
    return out + [562.5]


def ir_nec_repeat():
    return [9000, 2250, 562.5]


def ir_sony(address, command, bits=12, extended=0):
    if bits not in (12, 15, 20):
        raise ValueError("12, 15 or 20 bits")
    v = (command & 0x7F) | (address & (0xFF if bits == 15 else 0x1F)) << 7
    if bits == 20:
        v |= (extended & 0xFF) << 12
    out = [2400, 600]
    for i in range(bits):
        out += [1200 if v >> i & 1 else 600, 600]
    return out[:-1]


def _runs(levels, unit):
    # half-bit levels (1 = mark) -> [mark, space, ...] in us, leading and trailing spaces dropped
    while levels and not levels[0]:
        levels = levels[1:]
    while levels and not levels[-1]:
        levels = levels[:-1]
    out, k = [], 0
    while k < len(levels):
        j = k
        while j < len(levels) and levels[j] == levels[k]:
            j += 1
        out.append(unit * (j - k))
        k = j
    return out


RC5_HALF = 889
RC6_T = 444.4


def ir_rc5(address, command, toggle=0):
    # command 0..127 (bit 6 is sent inverted as the field bit)
    bits = [1, 0 if command & 0x40 else 1, toggle & 1]
    bits += [address >> i & 1 for i in range(4, -1, -1)] + [command >> i & 1 for i in range(5, -1, -1)]
    lv = []
    for b in bits:
        lv += [0, 1] if b else [1, 0]
    return _runs(lv, RC5_HALF)


def ir_rc6(address, command, toggle=0, mode=0):
    lv = [1] * 6 + [0] * 2 + [1, 0]                    # leader, start bit
    for i in range(2, -1, -1):
        lv += [1, 0] if mode >> i & 1 else [0, 1]
    lv += [1, 1, 0, 0] if toggle else [0, 0, 1, 1]     # trailer bit, double width
    v = (address & 0xFF) << 8 | (command & 0xFF)
    for i in range(15, -1, -1):
        lv += [1, 0] if v >> i & 1 else [0, 1]
    return _runs(lv, RC6_T)


def ir_stream(envelope, carrier=38000, gap_us=20000):
    # ir_tx.s host bytes: mark and space lengths in carrier periods; gap_us = space after the last mark
    env = list(envelope)
    if len(env) % 2:
        env.append(gap_us)
    out = []
    for k in range(0, len(env), 2):
        m = max(1, int(env[k] * carrier / 1000000 + 0.5))
        if m > 65535:                                    # would reach the chip as m - 65536, 0 included
            raise ValueError("mark longer than 65535 carrier periods")
        s = min(65535, int(env[k + 1] * carrier / 1000000 + 0.5))
        out += le16(m) + le16(s)
    return out


# ---------------- ir_rx.s: capture stream -> frames -> codes
IR_END, IR_STUCK = 1, 2


def ir_frames(items, hz=HZ, pre=2, sil_us=12000):
    # -> [(segments in us, mark first, "ok" | "stuck")]; a trailing unterminated frame is not returned
    step = (1 << (4 * pre)) * 1000000.0 / hz
    sil = int(sil_us / step)
    out, segs, b = [], [], []
    for x in items:
        if isinstance(x, tuple):
            out.append((segs, "ok" if x[1] == IR_END else "stuck"))
            segs, b = [], []
            continue
        b.append(x)
        if len(b) == 2:
            segs.append((sil - (b[0] | b[1] << 8) + 0.5) * step)
            b = []
    return out


def _units(segs, unit, allowed, bias):
    out = []
    for k, d in enumerate(segs):
        d += -bias if k % 2 == 0 else bias
        n = int(d / unit + 0.5)
        if n not in allowed or abs(d - n * unit) > 0.4 * unit:
            return None
        out.append(n)
    return out


def _halves(units, lead):
    lv, level = list(lead), 1
    for n in units:
        lv += [level] * n
        level ^= 1
    return lv


def decode_sony(segs, tol=0.3):
    if len(segs) not in (25, 31, 41) or abs(segs[0] - 2400) > 2400 * tol or segs[1] >= 750:
        return None
    v = 0
    for i in range((len(segs) - 1) // 2):
        space, mark = segs[1 + 2 * i], segs[2 + 2 * i]
        if not 300 <= space <= 900 or not 300 <= mark <= 1600:
            return None
        v |= (mark > 900) << i
    n = (len(segs) - 1) // 2
    out = {"proto": "sony", "bits": n, "command": v & 0x7F, "address": v >> 7 & (0xFF if n == 15 else 0x1F)}
    if n == 20:
        out["extended"] = v >> 12
    return out


def decode_rc5(segs, bias=0):
    u = _units(segs, RC5_HALF, (1, 2), bias)
    if u is None:
        return None
    lv = _halves(u, [0])
    if len(lv) % 2:
        lv.append(0)
    if len(lv) != 28:
        return None
    bits = []
    for k in range(0, 28, 2):
        if lv[k] == lv[k + 1]:
            return None
        bits.append(lv[k + 1])
    if not bits[0]:
        return None
    a, c = 0, 0
    for b in bits[3:8]:
        a = a << 1 | b
    for b in bits[8:]:
        c = c << 1 | b
    return {"proto": "rc5", "toggle": bits[2], "address": a, "command": c | (0 if bits[1] else 0x40)}


def decode_rc6(segs, bias=0):
    if len(segs) < 3 or not 2000 <= segs[0] - bias <= 3300 or not 750 <= segs[1] + bias <= 1200:
        return None
    u = _units(segs[2:], RC6_T, (1, 2, 3), bias)
    if u is None:
        return None
    lv = _halves(u, [])
    total = 2 + 6 + 4 + 32
    if not total - 1 <= len(lv) <= total:
        return None
    lv += [0] * (total - len(lv))
    pairs = [(lv[k], lv[k + 1]) for k in (0, 2, 4, 6)]
    if pairs[0] != (1, 0) or any(a == b for a, b in pairs) or lv[8] != lv[9] or lv[10] != lv[11] or lv[8] == lv[10]:
        return None
    mode = 0
    for a, _ in pairs[1:]:
        mode = mode << 1 | a
    v = 0
    for k in range(12, 44, 2):
        if lv[k] == lv[k + 1]:
            return None
        v = v << 1 | lv[k]
    return {"proto": "rc6", "mode": mode, "toggle": lv[8], "address": v >> 8, "command": v & 0xFF}


def decode_nec(segs, tol=0.3):
    if len(segs) == 3 and 6000 < segs[0] and 1800 < segs[1] < 2800:
        return {"proto": "nec", "repeat": True}
    if len(segs) != 67 or segs[0] < 6750 or segs[1] < 3375:
        return None
    v = 0
    for i in range(32):
        m, s = segs[2 + 2 * i], segs[3 + 2 * i]
        if not 200 <= m <= 900 or not 200 <= s <= 2200:
            return None
        v |= (s > 1100) << i
    if (v >> 16 & 0xFF) ^ (v >> 24) != 0xFF:
        return None
    ext = (v & 0xFF) ^ (v >> 8 & 0xFF) != 0xFF
    return {"proto": "nec", "repeat": False, "address": v & (0xFFFF if ext else 0xFF), "command": v >> 16 & 0xFF}


def ir_decode(segs, bias=0):
    # bias = us a receiver module lengthens marks and shortens spaces (RC5 / RC6 only need it above ~150 us)
    for d in (decode_sony(segs), decode_rc6(segs, bias), decode_nec(segs), decode_rc5(segs, bias)):
        if d is not None:
            return d
    return None


# ---------------- pwm.s
def pwm_duty(steps):
    # high time in timer steps: 0 = always low, >= PERIOD = always high
    return le16(max(0, min(65535, int(steps))))


def servo_us(us, hz=HZ, pre=1):
    # servo pulse width for pwm.s built with PERIOD = 20 ms at prescale 16
    return pwm_duty(clk(us, hz) / (1 << (4 * pre)) + 0.5)


# ---------------- ppm.s / meter.s
def ppm_frame(channels_us, frame_us=22500, pulse_us=300, hz=HZ):
    # one PPM frame: per pulse the gap after it, in 16-clk steps; channel = rise to rise; the sync gap closes the frame
    step = 16000000.0 / hz
    sync = frame_us - sum(channels_us)
    if sync < 2500:
        raise ValueError("frame too short for these channels")
    out = []
    for gap in list(channels_us) + [sync]:
        n = int((gap - pulse_us) / step + 0.5) - 1
        if n > 65535:
            raise ValueError("a channel or the sync gap exceeds 65536 timer steps")
        out += le16(max(1, n))
    return out


def ppm_decode(meter_records, sync_us=2500, hz=HZ):
    # records of host/measure.py meter(..., pre=1) on a PPM line -> list of frames (channel times, us)
    us = 1000000.0 / hz
    frames, cur, period, synced = [], [], 0, False
    for lv, n, _ in meter_records:
        if lv:
            period = n
            continue
        total = None if n is None or period is None else (period + n) * us
        if total is None or total >= sync_us:                    # the sync pulse and gap
            if synced and cur:
                frames.append(cur)
            cur, synced = [], True
        else:
            cur.append(total)
        period = None
    return frames


# ---------------- quad.s / quad_gen.s
def quad_pos(two_bytes):
    v = two_bytes[0] | two_bytes[1] << 8
    return v - 0x10000 if v & 0x8000 else v


def quad_cmd(cycles):
    # quad_gen.s: signed whole cycles -> command bytes
    out, n, d = [], abs(cycles), 0x80 if cycles < 0 else 0
    while n:
        k = min(n, 127)
        out.append(d | k)
        n -= k
    return out


# ---------------- tachometer (meter.s, freq.s)
def rpm_from_meter(records, pulses_per_rev, hz=HZ, pre=0):
    # whole periods of host/measure.py meter records
    hi = [n for lv, n, f in records if lv and n and not f]
    lo = [n for lv, n, f in records if not lv and n and not f]
    k = min(len(hi), len(lo))
    if not k:
        return 0.0
    per = (sum(hi[:k]) + sum(lo[:k])) / k
    return 60.0 * hz / (per * pulses_per_rev)


def rpm_from_freq(edges, window_s, pulses_per_rev):
    return 60.0 * edges / (window_s * pulses_per_rev)


# ---------------- hcsr04.s / hcsr04_dev.s
def sr04_us(reply, hz=HZ, pre=2):
    # hcsr04.s reply -> echo width in us, None on an event
    if not reply or isinstance(reply[0], tuple):
        return None
    return (reply[0] | reply[1] << 8) * (1 << (4 * pre)) * 1000000.0 / hz


def sr04_mm(reply, hz=HZ, pre=2, mm_per_us=0.1724):
    us = sr04_us(reply, hz, pre)
    return None if us is None else us * mm_per_us


def sr04_echo(us, hz=HZ, pre=2):
    # hcsr04_dev.s host bytes for an echo width in us; None = no echo
    if us is None:
        return le16(0)
    return le16(max(1, min(65535, int(us * hz / 1000000.0 / (1 << (4 * pre)) + 0.5) - 1)))


# ---------------- dali.s / dali_gear.s
def dali_short(address, command=True):
    # address byte for short address 0..63; command True: the data byte is a command, False: a direct arc level
    return (address & 63) << 1 | bool(command)


def dali_group(group, command=True):
    return 0x80 | (group & 15) << 1 | bool(command)


def dali_broadcast(command=True):
    return 0xFE | bool(command)


def dali_forward(address_byte, data):
    return [data & 0xFF, address_byte & 0xFF]


def dali_answer(items):
    # dali.s answer to one forward frame -> ("reply", byte) | ("none"|"violation"|"stuck", None)
    if not items:
        return ("pending", None)
    if isinstance(items[-1], tuple):
        code = items[-1][1]
        if code == 2 and len(items) == 2:
            return ("reply", items[0])
        return ({1: "none", 3: "violation", 4: "stuck"}[code], None)
    return ("pending", None)


def dali_commands(items):
    # dali_gear.s stream -> [(address byte, data)]; events are skipped
    b = [x for x in items if not isinstance(x, tuple)]
    return [(b[i + 1], b[i]) for i in range(0, len(b) - 1, 2)]


# ---------------- cec_init.s / cec_fol.s
CEC_STATUS = {1: "ok", 2: "nack", 3: "lost", 4: "stuck", 5: "late"}


def cec_message(blocks, retry=False):
    # blocks: header (initiator << 4 | destination), opcode, operands -> cec_init.s host bytes
    out, bcast = [], blocks[0] & 15 == 15
    for n, d in enumerate(blocks):
        w = (d & 0xFF) << 2 | (n == len(blocks) - 1) << 1 | bcast
        if n == 0:
            w |= 0x8000 | (0x4000 if retry else 0)
        out += le16(w)
    return out


def cec_status(items):
    return [CEC_STATUS.get(x[1], x[1]) for x in items if isinstance(x, tuple)]


def cec_receive(items):
    # cec_fol.s stream -> [(blocks, "ok" | "broken")]; an unfinished message is not returned
    out, cur, b = [], None, []
    for x in items:
        if isinstance(x, tuple):
            if x[1] == 1:
                cur, b = [], []
            elif x[1] == 2 and cur is not None:
                out.append((cur, "broken"))
                cur = None
            continue
        b.append(x)
        if len(b) == 2:
            w, b = b[0] | b[1] << 8, []
            if cur is not None:
                cur.append(w >> 1 & 0xFF)
                if w & 1:
                    out.append((cur, "ok"))
                    cur = None
    return out


# ---------------- sent_rx.s / sent_tx.s
def sent_crc(nibbles):
    c = 5
    for n in list(nibbles) + [0]:                      # data, then 4 augmenting zeros
        for i in range(3, -1, -1):
            c = (c << 1 | (n >> i & 1)) ^ (0x1D if c & 8 else 0)
            c &= 15
    return c


def sent_bytes(status, data):
    # sent_tx.s host bytes of one frame
    return [status & 15] + [d & 15 for d in data]


def sent_frames(items):
    # sent_rx.s stream -> [(status, [data], "ok" | "crc" | "pulse")]
    out, cur = [], []
    for x in items:
        if not isinstance(x, tuple):
            cur.append(x)
            continue
        if x[1] == 3:
            out.append((cur[0] if cur else None, cur[1:], "pulse"))
        elif len(cur) >= 2:
            out.append((cur[0], cur[1:-1], "ok" if x[1] == 1 else "crc"))
        cur = []
    return out


def sent_two_channels(data):
    # the common 6-nibble layout: 12-bit signal 1 MSN first, 12-bit signal 2 LSN first
    return data[0] << 8 | data[1] << 4 | data[2], data[5] << 8 | data[4] << 4 | data[3]


# ---------------- wiegand_tx.s / wiegand_rx.s
def _parity(bits, odd=False):
    return (sum(bits) + bool(odd)) & 1


def wiegand_26(facility, card):
    d = [facility >> i & 1 for i in range(7, -1, -1)] + [card >> i & 1 for i in range(15, -1, -1)]
    return [_parity(d[:12])] + d + [_parity(d[12:], True)]


def wiegand_34(facility, card):
    d = [facility >> i & 1 for i in range(15, -1, -1)] + [card >> i & 1 for i in range(15, -1, -1)]
    return [_parity(d[:16])] + d + [_parity(d[16:], True)]


def wiegand_parse(bits):
    # -> {"bits", "facility", "card", "parity_ok"} for 26 / 34 bit frames, else None
    if len(bits) not in (26, 34):
        return None
    d, half = bits[1:-1], (len(bits) - 2) // 2
    ok = bits[0] == _parity(d[:half]) and bits[-1] == _parity(d[half:], True)
    v = 0
    for b in d:
        v = v << 1 | b
    return {"bits": len(bits), "facility": v >> 16, "card": v & 0xFFFF, "parity_ok": ok}


def wiegand_stream(bits):
    # wiegand_tx.s host bytes for 1..255 bits
    if not 1 <= len(bits) <= 255:
        raise ValueError("1..255 bits")
    out = [len(bits)]
    for k in range(0, len(bits), 8):
        c = bits[k:k + 8]
        v = 0
        for b in c:
            v = v << 1 | b
        out.append(v << (8 - len(c)))
    return out


def wiegand_receive(items):
    # wiegand_rx.s stream -> [(bits, "ok" | "short") | ([], "both" | "stuck" | "lost")]
    out, b = [], []
    for x in items:
        if not isinstance(x, tuple):
            b.append(x)
            continue
        if x[1] == 1 and len(b) >= 2:
            n, rest = b[-1], b[-2]
            data = b[:-2]
            if n % 8 == 0 and n == 0:
                n = 256
            bits = [v >> i & 1 for v in data for i in range(7, -1, -1)]
            bits += [rest >> i & 1 for i in range(n % 8 - 1, -1, -1)]
            out.append((bits, "ok" if len(bits) % 256 == n % 256 else "short"))
        else:
            out.append(([], {2: "both", 3: "stuck", 4: "lost"}.get(x[1], "short")))
        b = []
    return out


# ---------------- i2s.s (the chip shifts 16-bit slots aligned with WS; the standard one-bit delay is made here)
def i2s_pack(samples, prev=0):
    # samples: left, right, left, ... (16 bit) -> host bytes
    out = []
    for s in samples:
        s &= 0xFFFF
        out += le16((prev & 1) << 15 | s >> 1)
        prev = s
    return out


def i2s_unpack(data):
    # DUPLEX bytes -> 16-bit samples, left first; the last sample is incomplete and dropped
    w = [data[i] | data[i + 1] << 8 for i in range(0, len(data) - 1, 2)]
    return [(w[i] << 1 | w[i + 1] >> 15) & 0xFFFF for i in range(len(w) - 1)]
