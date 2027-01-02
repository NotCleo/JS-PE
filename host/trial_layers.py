# Host side of the flexibility-trial programs (docs/06_flexibility_trial.md). Plain functions, MicroPython compatible.


# ---------------- tdm.s: 8 slots of 16 bits
def tdm_bytes(frames):
    # frames of 8 samples (0..65535) -> bytes for the transmitter, low byte first
    return [b for f in frames for s in f for b in (s & 0xFF, s >> 8)]


def tdm_frames(items):
    # receiver stream (bytes, ("ev", n)) -> (frames, damaged); a frame is 16 bytes, high byte first, then event 0
    out, cur, bad = [], [], 0
    for x in items:
        if not isinstance(x, tuple):
            cur.append(x)
            continue
        if x[1] == 0 and len(cur) == 16:
            out.append([cur[2 * k] << 8 | cur[2 * k + 1] for k in range(8)])
        else:
            bad += 1
        cur = []
    return out, bad


# ---------------- em4100.s: 40-bit ID <-> 64-bit frame
def em_bits(ident):
    # 9 ones, 10 rows of a nibble (high first) and its even parity, 4 column parities, 0
    rows = [ident >> (36 - 4 * k) & 15 for k in range(10)]
    out, col = [1] * 9, 0
    for r in rows:
        col ^= r
        out += [r >> 3 & 1, r >> 2 & 1, r >> 1 & 1, r & 1, (r >> 3 ^ r >> 2 ^ r >> 1 ^ r) & 1]
    return out + [col >> 3 & 1, col >> 2 & 1, col >> 1 & 1, col & 1, 0]


def em_frame(ident):
    # the 8 bytes for the tag engine: four 16-bit words, low byte first
    b, out = em_bits(ident), []
    for k in range(0, 64, 16):
        v = 0
        for x in b[k:k + 16]:
            v = v << 1 | x
        out += [v & 0xFF, v >> 8]
    return out


def em_ids(items):
    # reader stream -> (IDs with event 0, number of events 1 and 2)
    ids, cur, bad = [], [], 0
    for x in items:
        if not isinstance(x, tuple):
            cur.append(x)
            continue
        if x[1] == 0 and len(cur) == 5:
            v = 0
            for b in cur:
                v = v << 8 | b
            ids.append(v)
        else:
            bad += 1
        cur = []
    return ids, bad


# ---------------- qi.s: power receiver packets
def qi_size(header):
    # message bytes of a packet, from its header (Qi 1.x, packet header table)
    if header < 0x20:
        return 1 + header // 32
    if header < 0x80:
        return 2 + (header - 32) // 16
    if header < 0xE0:
        return 8 + (header - 128) // 8
    return 20 + (header - 224) // 4


def qi_packet(header, message):
    # bytes for the sender: count, header, message, checksum
    assert len(message) == qi_size(header)
    p, x = [header] + list(message), 0
    for b in p:
        x ^= b
    return [len(p) + 1] + p + [x]


def qi_signal_strength(value):
    return qi_packet(0x01, [value])


def qi_identification(manufacturer, device, version=0x12, ext=0):
    # 16-bit manufacturer code, 31-bit basic device identifier
    return qi_packet(0x71, [version, manufacturer >> 8, manufacturer & 0xFF, ext << 7 | device >> 24 & 0x7F,
                            device >> 16 & 0xFF, device >> 8 & 0xFF, device & 0xFF])


def qi_configuration(power_class, max_power, count=0, window=8, offset=2, prop=0):
    # maximum power in units of 0.5 W, count = optional packets that follow, window and offset in units of 4 ms
    return qi_packet(0x51, [power_class << 6 | max_power, 0, prop << 7 | count, window << 3 | offset, 0])


def qi_packets(items):
    # receiver stream -> (packets [header, message...] with event 0 and the right length, number of others)
    out, cur, bad = [], [], 0
    for x in items:
        if not isinstance(x, tuple):
            cur.append(x)
            continue
        if x[1] == 0 and len(cur) >= 3 and len(cur) == qi_size(cur[0]) + 2:
            out.append(cur[:-1])
        else:
            bad += 1
        cur = []
    return out, bad


# ---------------- maple.s: bus frames in wire order (count, source, destination, command, data)
MAPLE_HOST, MAPLE_MAIN = 0x00, 0x20                                 # port A: the console, its main peripheral
MAPLE_DEVICE_INFO, MAPLE_DEVICE_STATUS = 0x01, 0x05


def maple_request(command, dst=MAPLE_MAIN, src=MAPLE_HOST, data=()):
    # data: whole 32-bit words as bytes in wire order; the chip adds the checksum
    assert len(data) % 4 == 0 and len(data) < 1024
    return [len(data) // 4, src, dst, command] + list(data)


def maple_reply(items):
    # one transfer of the chip's stream -> (event, frame without checksum); event 0 = frame right, None = no event yet
    for k, x in enumerate(items):
        if isinstance(x, tuple):
            return x[1], list(items[:max(0, k - 1)] if x[1] < 2 else items[:k])
    return None, list(items)


def maple_word(frame, k):
    # k-th 32-bit data word: the wire sends its low byte last
    b = frame[4 + 4 * k:8 + 4 * k]
    return b[0] << 24 | b[1] << 16 | b[2] << 8 | b[3]


# ---------------- lpc.s: I/O cycles; two 16-bit words = 8 nibbles in wire order
def lpc_write(addr, data):
    # START, 0010, address high nibble first, data low nibble first
    return [addr >> 8 & 0xFF, 0x02, (data & 15) << 4 | data >> 4, addr & 0xFF]


def lpc_read(addr):
    return [addr >> 8 & 0xFF, 0x00, 0xFF, addr & 0xFF]


def lpc_results(items, cycles):
    # cycles: "r" / "w" in the order sent -> one (status, data) each; status: "ok", "error" (SYNC 1010), "none" (no
    # SYNC, aborted), "long" (wait limit, aborted); data only of a read that ended
    out, data, err = [], None, False
    for x in items:
        if not isinstance(x, tuple):
            data = (x & 15) << 4 | x >> 4
        elif x[1] == 1:
            err = True
        else:
            kind = cycles[len(out)]
            assert (data is not None) == (kind == "r" and x[1] == 0)
            out.append((("error" if err else "ok") if x[1] == 0 else {2: "none", 3: "long"}[x[1]], data))
            data, err = None, False
    return out
