# Host side of family 12 (docs/spec/programs/f12_design.md). MicroPython and CPython.
# Stream items: a data byte (int) or ("ev", code).

# ---------------- IRIG-B (irig_tx.s, irig_rx.s), RCC 200-16 table 5-4: BCD time of year, year, SBS; LSB first
IRIG_END = 1
IRIG_REF, IRIG_BAD, IRIG_LOST = 1, 2, 3
_IRIG_BCD = (("sec", (1, 2, 3, 4, 6, 7, 8)), ("min", (10, 11, 12, 13, 15, 16, 17)), ("hour", (20, 21, 22, 23, 25, 26)),
             ("day", (30, 31, 32, 33, 35, 36, 37, 38, 40, 41)), ("year", (50, 51, 52, 53, 55, 56, 57, 58)))
_IRIG_CF = tuple(range(60, 69)) + tuple(range(70, 79))
_IRIG_SBS = tuple(range(80, 89)) + tuple(range(90, 98))


def _bcd(v):
    return v % 10 | (v // 10 % 10) << 4 | (v // 100) << 8


def irig_frame(sec, min, hour, day, year=0, control=0, sbs=None):
    # -> the 100 element bytes of irig_tx.s (2 / 5 / 8 tenths), element 0 = Pr
    bits = [0] * 100
    val = {"sec": sec, "min": min, "hour": hour, "day": day, "year": year % 100}
    for name, pos in _IRIG_BCD:
        v = _bcd(val[name])
        for k, p in enumerate(pos):
            bits[p] = v >> k & 1
    for k, p in enumerate(_IRIG_CF):
        bits[p] = control >> k & 1
    s = hour * 3600 + min * 60 + sec if sbs is None else sbs
    for k, p in enumerate(_IRIG_SBS):
        bits[p] = s >> k & 1
    return [8 if i == 0 or i % 10 == 9 else 5 if bits[i] else 2 for i in range(100)]


def irig_fields(sym):
    # 100 symbols (0, 1, 2 = identifier) -> dict, or None if an identifier is missing or misplaced
    if len(sym) != 100 or any((sym[i] == 2) != (i == 0 or i % 10 == 9) for i in range(100)):
        return None
    out = {}
    for name, pos in _IRIG_BCD:
        v = sum(sym[p] << k for k, p in enumerate(pos))
        out[name] = (v & 15) + 10 * (v >> 4 & 15) + 100 * (v >> 8)
    out["control"] = sum(sym[p] << k for k, p in enumerate(_IRIG_CF))
    out["sbs"] = sum(sym[p] << k for k, p in enumerate(_IRIG_SBS))
    return out


def irig_parse(items):
    # irig_rx stream -> [frame dict | ("error", code)]; a frame needs evt 1, 100 symbols and no error
    out, cur = [], None
    for it in items:
        if isinstance(it, tuple):
            if it[1] == IRIG_REF:
                cur = []
            else:
                out.append(("error", it[1]))
                cur = None
        elif cur is not None:
            cur.append(it)
            if len(cur) == 100:
                f = irig_fields(cur)
                out.append(f if f else ("error", "format"))
                cur = None
    return out


# ---------------- PSI5 (psi5_tx.s, psi5_rx.s): data LSB first, even parity or CRC-3 (x^3 + x + 1, seed 111, C2 first)
PSI5_OK, PSI5_ERR = 1, 2


def psi5_crc3(data, n):
    r = 7
    for k in range(n + 3):
        top = r >> 2
        r = (r << 1 | (data >> k & 1 if k < n else 0)) & 7
        if top:
            r ^= 3
    return r


def psi5_bits(data, n, crc=False):
    if crc:
        c = psi5_crc3(data, n)
        return data | (c >> 2 | (c & 2) | (c & 1) << 2) << n, n + 3
    return data | (bin(data).count("1") & 1) << n, n + 1


def psi5_frame(data, n, crc=False):
    # -> the bytes of one psi5_tx.s frame; assemble with NBITS = n + 1 (parity) or n + 3 (CRC)
    v, k = psi5_bits(data, n, crc)
    return [v >> i & 255 for i in range(0, k, 8)]


def psi5_parse(items, n, crc=False):
    # psi5_rx stream -> [data | ("error", "code" / "check")]
    out, cur = [], []
    for it in items:
        if not isinstance(it, tuple):
            cur.append(it)
            continue
        if it[1] == PSI5_OK:
            v = sum(b << 8 * i for i, b in enumerate(cur))
            d = v & ((1 << n) - 1)
            out.append(d if v == psi5_bits(d, n, crc)[0] else ("error", "check"))
        else:
            out.append(("error", "code"))
        cur = []
    return out


# ---------------- differential Manchester (dman_tx.s, dman_rx.s): frames of whole bytes
DMAN_END, DMAN_BAD = 1, 2


def dman_parse(items):
    # dman_rx stream -> [bytes | ("error", "code")]
    out, cur = [], []
    for it in items:
        if not isinstance(it, tuple):
            cur.append(it)
            continue
        out.append(bytes(cur) if it[1] == DMAN_END else ("error", "code"))
        cur = []
    return out


# ---------------- SMPTE LTC (ltc_tx.s, ltc_rx.s): 80-bit frames, bits LSB first; SMPTE 12M layout from memory
LTC_FRAME, LTC_LOST = 1, 2
_LTC_BCD = ((0, 4, 0), (8, 2, 0), (16, 4, 1), (24, 3, 1), (32, 4, 2), (40, 3, 2), (48, 4, 3), (56, 2, 3))
_LTC_UB = (4, 12, 20, 28, 36, 44, 52, 60)


def _ltc_flags(fps):
    return (59, 27, 43, 58) if fps == 25 else (27, 43, 58, 59)   # polarity bit, BGF0, BGF1, BGF2


def ltc_frame(hour, minute, sec, frame, fps=30, drop=0, color=0, user=0, bgf=0):
    # -> the 10 bytes of one ltc_tx.s frame (bits 0..79, sync word included); bgf: BGF0..2 in bits 0..2
    v = 0
    t = (frame, sec, minute, hour)
    for k, (at, n, f) in enumerate(_LTC_BCD):
        d = t[f] % 10 if k % 2 == 0 else t[f] // 10
        v |= (d & ((1 << n) - 1)) << at
    for g, at in enumerate(_LTC_UB):
        v |= (user >> 4 * g & 15) << at
    pol, b0, b1, b2 = _ltc_flags(fps)
    v |= drop << 10 | color << 11 | (bgf & 1) << b0 | (bgf >> 1 & 1) << b1 | (bgf >> 2 & 1) << b2
    v |= 0xBFFC << 64
    if (80 - bin(v).count("1")) & 1:
        v |= 1 << pol
    return [v >> i & 255 for i in range(0, 80, 8)]


def ltc_fields(data, fps=30):
    # 8 bytes (bits 0..63) -> dict
    v = sum(b << 8 * i for i, b in enumerate(data))
    d = [v >> at & ((1 << n) - 1) for at, n, _ in _LTC_BCD]
    pol, b0, b1, b2 = _ltc_flags(fps)
    ones = bin(v).count("1") + 13                                # the sync word has 13 ones
    return {"hour": d[6] + 10 * d[7], "minute": d[4] + 10 * d[5], "sec": d[2] + 10 * d[3], "frame": d[0] + 10 * d[1],
            "drop": v >> 10 & 1, "color": v >> 11 & 1, "bgf": (v >> b0 & 1) | (v >> b1 & 1) << 1 | (v >> b2 & 1) << 2,
            "user": sum((v >> at & 15) << 4 * g for g, at in enumerate(_LTC_UB)), "parity_ok": (80 - ones) % 2 == 0}


def ltc_parse(items, fps=30):
    # ltc_rx stream -> [fields | ("error", "lost")]
    out, cur = [], []
    for it in items:
        if not isinstance(it, tuple):
            cur.append(it)
            continue
        out.append(ltc_fields(cur, fps) if it[1] == LTC_FRAME and len(cur) == 8 else ("error", "lost"))
        cur = []
    return out


# ---------------- S/PDIF receive (spdif_rx.s): 4 bytes per subframe, type nibble + slots 4..31
SPDIF_LOST = 2
SPDIF_TYPE = {0xC: "B", 0x3: "M", 0x9: "W"}


def spdif_parse(items):
    # spdif_rx stream -> [(kind, sample, v, u, c, parity_ok) | ("error", "lost") | ("error", "type")]. A subframe
    # counts once a byte of the next one follows (its preamble passed); evt 2 drops it (a false lock or a broken
    # subframe), so the last subframe of a stream is never given
    out, cur, held = [], [], None
    for it in items:
        if isinstance(it, tuple):
            out.append(("error", "lost"))
            cur, held = [], None
            continue
        if held is not None:
            out.append(held)
            held = None
        cur.append(it)
        if len(cur) == 4:
            w = sum(b << 8 * i for i, b in enumerate(cur))
            cur = []
            kind = SPDIF_TYPE.get(w & 15)
            d = w >> 4                                                  # slots 4..31
            sf = ((kind, d & 0xFFFFFF, d >> 24 & 1, d >> 25 & 1, d >> 26 & 1, bin(d).count("1") % 2 == 0)
                  if kind else ("error", "type"))
            held = sf
    return out


def spdif_status(subframes):
    # parsed subframes -> channel A's 192 channel status bits (one block from its B), as bytes; None if no whole block
    kinds = [x[0] for x in subframes]
    if "B" not in kinds:
        return None
    a = [x for x in subframes[kinds.index("B"):] if x[0] in ("B", "M")]
    if len(a) < 192:
        return None
    c = [x[4] for x in a[:192]]
    return bytes(sum(c[8 * i + k] << k for k in range(8)) for i in range(24))


# ---------------- S.BUS (uart_tx.s / uart_gap.s presets): 100 kbaud 8E2 inverted, 25 bytes
SBUS_TX = {"BAUD": 100000, "PARITY": 1, "STOP2": 1, "INV": 1}
SBUS_RX = {"BAUD": 100000, "PARITY": 1, "STOP2": 1, "INV": 1, "IDLEB": 20}
SBUS_CH17, SBUS_CH18, SBUS_LOST, SBUS_FAILSAFE = 1, 2, 4, 8
_UART_GAP = 3                                           # uart_gap.s: idle after a burst


def sbus_frame(channels, flags=0, end=0x00):
    # 16 channels of 11 bits, LSB first, packed into 22 bytes
    v = 0
    for k, c in enumerate(channels):
        v |= (c & 0x7FF) << 11 * k
    return [0x0F] + [v >> 8 * i & 255 for i in range(22)] + [flags, end]


def sbus_parse(items):
    # uart_gap stream -> [(channels, flags) | ("error", why)] per burst that the idle event has closed
    out, cur, bad = [], [], None
    for it in items:
        if not isinstance(it, tuple):
            cur.append(it)
        elif it[1] != _UART_GAP:
            bad = "framing" if it[1] == 1 else "parity"
        else:
            if bad is None and (len(cur) != 25 or cur[0] != 0x0F or (cur[24] != 0x00 and cur[24] & 0x0F != 0x04)):
                bad = "format"
            if bad:
                out.append(("error", bad))
            else:
                v = sum(b << 8 * i for i, b in enumerate(cur[1:23]))
                out.append(([v >> 11 * k & 0x7FF for k in range(16)], cur[23]))
            cur, bad = [], None
    return out


# ---------------- SpaceWire (spw_tx.s, spw_rx.s), ECSS-E-ST-50-12C Rev.1 5.4.3: parity, flag, data LSB first
SPW_SENT = 1
_SPW_CTL = {"FCT": (0, 0), "EOP": (0, 1), "EEP": (1, 0), "ESC": (1, 1)}


def spw_bits(chars):
    # chars: data byte (int), "FCT", "EOP", "EEP", "NULL", ("TIME", byte) -> line bits from a reset link
    out, ones = [], 0
    for ch in chars:
        parts = ["ESC", "FCT"] if ch == "NULL" else ["ESC", ch[1]] if isinstance(ch, tuple) else [ch]
        for p in parts:
            flag = 0 if isinstance(p, int) else 1
            body = _SPW_CTL[p] if flag else [p >> i & 1 for i in range(8)]
            out.append((ones + flag + 1) & 1)                   # odd parity over the previous body, P and the flag
            out.append(flag)
            out.extend(body)
            ones = sum(body)
    return out


def spw_burst(chars, lead=4, tail=2):
    # -> the byte stream of one spw_tx.s burst: lead Nulls, the characters, tail Nulls, then a data character that is
    # never finished (parity 1, flag 0, zeros), so the burst's end adds no character at the receiver
    b = spw_bits(["NULL"] * lead + list(chars) + ["NULL"] * tail)
    m = (len(b) + 1 + 7) // 8
    bits = [0] + (b + [1] + [0] * (8 * m - len(b) - 1))[:8 * m - 1]
    return [sum(v << i for i, v in enumerate(bits[8 * k:8 * k + 8])) for k in range(m)]


def spw_parse(data):
    # spw_rx.s bytes -> characters after the first Null (Nulls left out). Four 0x2E bytes after another byte are the
    # lead Nulls of a new spw_tx.s burst (lead >= 4): parity restarts there and the unfinished character before it is dropped.
    # ("error", "parity" / "esc") skips to the next burst
    data = list(data)
    bits = [b >> i & 1 for b in data for i in range(8)]
    starts = [8 * k for k in range(1, len(data) - 3) if data[k:k + 4] == [0x2E] * 4 and data[k - 1] != 0x2E]
    for k in range(1, len(bits) - 6):
        if bits[k:k + 7] == [1, 1, 1, 0, 1, 0, 0] and bits[k - 1] == 0:
            break
    else:
        return []
    i, ones, esc, added, out = k - 1, 0, False, False, []
    while i + 2 <= len(bits):
        if i in starts:
            ones, esc, added = 0, False, False
        nxt = ([s for s in starts if s > i] or [None])[0]
        flag = bits[i + 1]
        n = 2 if flag else 8
        if nxt is not None and i + 2 + n > nxt:
            i = nxt
            continue
        if i + 2 + n > len(bits):
            break
        bad = None
        body = bits[i + 2:i + 2 + n]
        ch = [c for c, v in _SPW_CTL.items() if list(v) == body][0] if flag else sum(b << j for j, b in enumerate(body))
        if (ones + bits[i] + flag) & 1 == 0:
            bad = "parity"                              # the parity bit covers the character before: drop that one
            if added:
                out.pop()
        elif esc and ch != "FCT" and not isinstance(ch, int):
            bad = "esc"
        if bad:
            out.append(("error", bad))
            if nxt is None:
                break
            i = nxt
            continue
        ones, added = sum(body), False
        if esc:
            if ch != "FCT":
                out.append(("TIME", ch))
                added = True
            esc = False
        elif ch == "ESC":
            esc = True
        else:
            out.append(ch)
            added = True
        i += 2 + n
    return out


# ---------------- quad SPI flash read 6Bh (spi_hd.s DUAL=1 + qspi_smp.s), W25Q128JV: SR2 bit 1 = QE
QSPI_HD = {"DUAL": 1}
QSPI_QE_ON = ([1, 0x50, 0, 0], [2, 0x31, 0x02, 0, 0])      # volatile write enable, then status register 2 (engine 0)


def qspi_cmd(addr, n):
    # engine 0 bytes for n data bytes (rounded up to 4, at most 1020): command, address, 8 dummy clocks, read words
    words = (n + 3) // 4
    if not 0 < words <= 255:
        raise ValueError("1..1020 bytes per read")
    return [5, 0x6B, addr >> 16 & 255, addr >> 8 & 255, addr & 255, 0, 0, words]


def qspi_join(io0, io1, io2, io3):
    # the four line streams (engine 1, engine 0, engine 2, engine 3) -> data bytes
    out = []
    for a, b, c, d in zip(io0, io1, io2, io3):
        nib = [(a >> k & 1) | (b >> k & 1) << 1 | (c >> k & 1) << 2 | (d >> k & 1) << 3 for k in range(7, -1, -1)]
        out += [nib[i] << 4 | nib[i + 1] for i in (0, 2, 4, 6)]
    return out


# ---------------- Ethernet II frames for eth_tx.s / mii_tx.s (host/eth.py mii_frame adds preamble, SFD, pad, FCS)
# gratuitous ARP = ARP announcement (RFC 826, RFC 5227); UDP over IPv4 (RFC 768, RFC 791), no fragments, no options
BROADCAST = b"\xff" * 6


def ip4(s):
    return bytes(int(x) for x in s.split("."))


def _be(v, n=2):
    return v.to_bytes(n, "big")


def _csum(data):
    if len(data) & 1:
        data = data + b"\x00"
    s = sum(data[i] << 8 | data[i + 1] for i in range(0, len(data), 2))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return ~s & 0xFFFF


def arp_announce(mac, ip):
    return BROADCAST + mac + _be(0x0806) + _be(1) + _be(0x0800) + bytes((6, 4)) + _be(1) + mac + ip4(ip) + \
        bytes(6) + ip4(ip)


def arp_answer(frame, mac, ip):
    # Ethernet II frame (no FCS, padding allowed) -> the ARP reply to its sender if it asks for ip, else None
    p = bytes(frame[14:42])
    if len(frame) < 42 or frame[12:14] != _be(0x0806) or p[:8] != _be(1) + _be(0x0800) + bytes((6, 4)) + _be(1) \
            or p[24:28] != ip4(ip):
        return None
    sha, spa = p[8:14], p[14:18]
    return sha + mac + _be(0x0806) + _be(1) + _be(0x0800) + bytes((6, 4)) + _be(2) + mac + ip4(ip) + sha + spa


def icmp_answer(frame, mac, ip):
    # Ethernet II frame (no FCS, padding allowed) -> the ICMP echo reply (RFC 792) if it is a whole, sound echo request
    # to mac and ip, else None. IPv4 without options and fragments; id, sequence and data go back as they came
    f, d = bytes(frame), ip4(ip)
    n = f[16] << 8 | f[17] if len(f) >= 42 else 0                      # total length: the padding after it is dropped
    if f[:6] != mac or f[12:15] != b"\x08\x00\x45" or not 28 <= n <= len(f) - 14 or f[23] != 1 or f[30:34] != d:
        return None
    if (f[20] & 0x3F) | f[21] or f[34:36] != b"\x08\x00" or _csum(f[14:34]) or _csum(f[34:14 + n]):
        return None
    icmp = bytes(4) + f[38:14 + n]
    icmp = bytes(2) + _be(_csum(icmp)) + icmp[4:]
    hdr = b"\x45\x00" + _be(n) + bytes(2) + _be(0x4000) + b"\x40\x01"
    return f[6:12] + mac + b"\x08\x00" + hdr + _be(_csum(hdr + d + f[26:30])) + d + f[26:30] + icmp


def net_answer(frame, mac, ip):
    # what a small node says to a frame: an ARP reply, an echo reply or None
    return arp_answer(frame, mac, ip) or icmp_answer(frame, mac, ip)


def udp_frame(src_mac, dst_mac, src_ip, dst_ip, sport, dport, payload, ident=0, ttl=64):
    payload = bytes(payload)
    if len(payload) > 1472:
        raise ValueError("no fragmentation: at most 1472 payload bytes")
    s, d, n = ip4(src_ip), ip4(dst_ip), 8 + len(payload)
    udp = _be(sport) + _be(dport) + _be(n) + b"\x00\x00" + payload
    ck = _csum(s + d + bytes((0, 17)) + _be(n) + udp) or 0xFFFF
    udp = udp[:6] + _be(ck) + payload
    hdr = b"\x45\x00" + _be(20 + n) + _be(ident) + _be(0x4000) + bytes((ttl, 17))
    return dst_mac + src_mac + _be(0x0800) + hdr + _be(_csum(hdr + s + d)) + s + d + udp
