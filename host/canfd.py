# RP2350 side of can2b.s -D LISTEN=1 -D FD=1: one received FD frame (the data bytes before event 6) to its fields,
# with the stuff count and CRC-17 / CRC-21 checks the chip does not make. RRS of an 11-bit frame is not in the
# stream and is taken as dominant (a transmitter must send it so).
LEN = (0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 16, 20, 24, 32, 48, 64)


def _bits(v, n):
    return [(v >> (n - 1 - i)) & 1 for i in range(n)]


def _crc(bits, width, poly):
    reg, mask = 1 << (width - 1), (1 << width) - 1
    for b in bits:
        top = (reg >> (width - 1)) ^ b
        reg = (reg << 1) & mask
        if top:
            reg ^= poly
    return reg


def decode(chunk):
    # chunk: header, data and CRC bytes of one frame; -> dict, key "ok" = stuff count and CRC good
    ext = bool(chunk[2] & 0x20)
    ident = (chunk[0] & 7) << 8 | chunk[1]
    if ext:
        low = (chunk[2] & 0x1F) << 13 | chunk[3] << 5 | (chunk[4] >> 2 & 31)
        head = [0] + _bits(ident, 11) + [chunk[2] >> 6 & 1, 1] + _bits(low, 18) + [chunk[4] >> 1 & 1]
        ident, pos = ident << 18 | low, 5
    else:
        head, pos = [0] + _bits(ident, 11) + [0, 0], 2
    ctl = chunk[pos]
    n = LEN[ctl & 15]
    data = list(chunk[pos + 1:pos + 1 + n])
    tail = chunk[pos + 1 + n:]
    groups = 5 if n <= 16 else 6
    f = {"ident": ident, "ext": ext, "brs": ctl >> 5 & 1, "esi": ctl >> 4 & 1, "res": ctl >> 6 & 1, "data": data,
         "ok": False}
    if f["res"] or len(data) != n or len(tail) != groups + 1:         # res recessive: not this format (form error)
        return f
    got = []
    for v in tail[:-1]:
        got += _bits(v, 4)
    got.append(tail[-1] & 1)
    body = head + _bits(ctl, 8)
    for b in data:
        body += _bits(b, 8)
    wire, run, count = [], 0, 0
    for i, b in enumerate(body):
        run = run + 1 if wire and wire[-1] == b else 1
        wire.append(b)
        if run == 5 and i + 1 < len(body):
            wire.append(1 - b)
            run, count = 1, count + 1
    gray = _bits((count & 7) ^ ((count & 7) >> 1), 3)
    count_bits = gray + [(gray[0] + gray[1] + gray[2]) & 1]
    width, poly = (17, 0x1685B) if n <= 16 else (21, 0x102899)
    crc = 0
    for b in got[4:]:
        crc = crc << 1 | b
    f["count_ok"] = got[:4] == count_bits
    f["ok"] = f["count_ok"] and crc == _crc(wire + got[:4], width, poly)
    return f
