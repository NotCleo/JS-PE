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
