# 10BASE-T line decoder for eth_tx.s (ISS and RTL tests): line levels per clock -> NLPs and Manchester frames.
# No harness import (the cocotb run must not put sw/tests ahead of test/ on sys.path).
import zlib

PRE = [1, 0] * 31 + [1, 1]          # preamble (7 x 0x55) + SFD 0xD5, LSB first


def bursts(lv):
    # (start, end) of driven stretches separated by >= 4 idle clk
    out, s, idle = [], None, 0
    for t, x in enumerate(lv):
        if x:
            if s is None:
                s = t
            idle, e = 0, t + 1
        elif s is not None:
            idle += 1
            if idle >= 4:
                out.append((s, e))
                s = None
    if s is not None:
        out.append((s, e))
    return out


def manchester(lv, s, e, h=1):
    # clock recovery on mid-bit edges (one bit = 2h clk apart; boundary edges h after a mid-bit edge are skipped)
    edges = [t for t in range(s + 1, e) if lv[t] and lv[t - 1] and lv[t] != lv[t - 1]]
    bits, last, err, mids = [], None, None, []
    for t in edges:
        if last is None or t - last == 2 * h:
            bits.append(1 if lv[t] > 0 else 0)
            last = t
            mids.append(t)
        elif t - last != h:
            err = "edge %d clk after a mid-bit edge at %d" % (t - last, last)
            break
    return bits, mids, err


def decode(lv, h=1):
    # list of dicts: kind nlp (t, width) or frame (t, bits, data, idl, err)
    out = []
    for s, e in bursts(lv):
        if all(x > 0 for x in lv[s:e]) and e - s <= 4 * h:
            out.append(dict(kind="nlp", t=s, width=e - s))
            continue
        bits, mids, err = manchester(lv, s, e, h)
        f = dict(kind="frame", t=s, end=e, bits=bits, err=err, data=b"", idl=None)
        if err is None and bits[:len(PRE)] == PRE:
            body = bits[len(PRE):]
            nb = len(body) // 8
            # a final 0 bit ends low: the TP_IDL rise one cell later reads as one dribble bit (1), as on a receiver
            f["dribble"] = len(body) % 8
            f["data"] = bytes(sum(body[8 * k + i] << i for i in range(8)) for k in range(nb))
            last = mids[len(PRE) + 8 * nb - 1]
            k = e
            while lv[k - 1] > 0:
                k -= 1
            f["idl"] = e - max(last + h, k)     # high after the end of the last whole bit cell
            f["idl_ok"] = k <= last + h + h     # the final low half-bit may hold one extra half-bit
        elif err is None:
            f["err"] = "preamble/SFD %s" % bits[:len(PRE)]
        out.append(f)
    return out


def fcs_ok(data):
    return len(data) >= 4 and zlib.crc32(data[:-4]).to_bytes(4, "little") == data[-4:]


def stream_words(frame_with_fcs):
    b = bytes([0x55] * 7 + [0xD5]) + frame_with_fcs
    return [b[k] | (b[k + 1] if k + 1 < len(b) else 0) << 8 for k in range(0, len(b), 2)], len(b)
