# Host side of the flexibility-trial programs (docs/FLEXIBILITY_TRIAL.md). Plain functions, MicroPython compatible.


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
