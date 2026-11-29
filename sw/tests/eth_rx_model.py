# eth_rtl_design.md 3: sample-level model of the jspe_eth RX decoder (reference for the ISS model and the unit test).
# Line: 10 Mb/s Manchester, 1 = low then high; samples every 12.5 ns (40 MHz posedge + negedge = 4 per half-bit).
import random

BIT = 100.0                                   # ns


def wave(bits, jit=0.0, ppm=0.0, dcd=0.0, seed=0, pattern="uniform"):
    # transition times (ns) and the level before the first: per-edge jitter (uniform +-jit, or alternating
    # extremes), frequency offset ppm, duty-cycle distortion dcd (rising edges late by dcd/2, falling early)
    r = random.Random(seed)
    lv, t, edges, k = [], 0.0, [], 0
    for b in bits:
        lv += [1 - b, b]
    s = BIT / 2 * (1 + ppm * 1e-6)
    for i in range(1, len(lv)):
        if lv[i] != lv[i - 1]:
            j = r.uniform(-jit, jit) if pattern == "uniform" else (jit if k % 2 else -jit)
            k += 1
            edges.append((200.0 + i * s + j + (dcd / 2 if lv[i] else -dcd / 2), lv[i]))
    return edges, lv[0], 200.0 + len(lv) * s


def sample(edges, l0, t_end, step=12.5, phase=0.0, idle=0):
    # level at each sample time; idle before the first half-bit and after the end
    out, e, cur, t = [], 0, idle, phase
    first = 200.0
    while t < t_end + 600:
        while e < len(edges) and edges[e][0] <= t:
            cur = edges[e][1]
            e += 1
        out.append(cur if first <= t < t_end else (l0 if first <= t and e == 0 else (cur if t < t_end else idle)))
        t += step
    return out


def decode(s, gain=0.125, spb=8, sq=16, frac=4):
    # decoded bits after the SFD (incl. FCS), or None. ph = time since the recovered mid-bit point in 1/frac
    # sample units; an edge detected at ph happened in (ph - frac, ph]: estimate ph - frac/2. Estimate < 3/4 bit:
    # bit-boundary edge (ignored); 3/4 ... 5/4 bit: mid-bit edge, bit = new level, the recovered point moves by
    # gain x the error (gain 1 = hard re-time on every edge); no edge by 5/4 bit = end of frame. Carrier
    # ("squelch by pattern"): sq (16) mid-bit edges in a row with alternating bits (preamble), any other edge while
    # hunting restarts the hunt. SFD = the first "1,1"
    T = spb * frac
    prev, ph, run, last, on, bits, data = s[0], None, 0, None, False, [], None
    for i in range(1, len(s)):
        edge = s[i] != prev
        prev = s[i]
        if ph is None:
            if edge:
                ph, run, last = frac / 2, 1, s[i]
            continue
        ph += frac
        est = ph - frac / 2
        if edge and est >= 3 * T / 4:
            err = est - T
            ph = ph - T - (gain * err)
            if not on:
                run = run + 1 if s[i] != last else 1
                last = s[i]
                on = run >= sq
                continue
            bits.append(s[i])
            if data is None:
                if bits[-2:] == [1, 1]:
                    data = []
            else:
                data.append(s[i])
        elif edge and not on:
            ph, run, last = frac / 2, 1, s[i]
        elif not edge and est > 5 * T / 4:
            if on:
                return data
            ph = None
    return data


def frame_bits(payload, pre=True):
    out = []
    if pre:
        out = [1, 0] * 31 + [1, 1]
    for x in payload:
        out += [x >> i & 1 for i in range(8)]
    return out
