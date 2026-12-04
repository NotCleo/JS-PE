# Host side of the SPI programs (docs/spec/programs/spi_options_design.md): transfer streams, reply parsers and
# memory images. MicroPython and CPython.


def word_bytes(words, wl):
    # words of a shifter word length: one byte, or two bytes low first
    if wl > 8:
        return [b for w in words for b in (w & 0xFF, (w >> 8) & 0xFF)]
    return [w & 0xFF for w in words]


def join_words(data, wl):
    if wl > 8:
        return [data[k] | data[k + 1] << 8 for k in range(0, len(data) - 1, 2)]
    return list(data)


# ---------------- spi_ctrl.s
def transfer(words, wl=8, cs=None):
    # one CS window; cs = CS number for NCS = 2 / 4 builds
    if not 1 <= len(words) <= 255:
        raise ValueError("1..255 words")
    return ([] if cs is None else [cs & 0xFF]) + [len(words)] + word_bytes(words, wl)


# ---------------- daisy chain (spi_ctrl.s): device 0 is next to the controller's MOSI
def chain_stream(per_device, wl=8, cs=None):
    # one frame: the word for the last device goes first
    return transfer(list(per_device)[::-1], wl, cs)


def chain_replies(data, n, wl=8):
    # received bytes -> per frame the list of device words, device 0 first (the last device's word arrives first)
    w = join_words(data, wl)
    return [w[k:k + n][::-1] for k in range(0, len(w) - n + 1, n)]


# ---------------- 24 / 32-bit words over 8 / 12 / 16-bit shifter words (MSB first, CS held)
def wide_split(value, bits, wl):
    if bits % wl:
        raise ValueError("word length must divide the width")
    return [(value >> s) & ((1 << wl) - 1) for s in range(bits - wl, -1, -wl)]


def wide_join(words, bits, wl):
    n = bits // wl
    out = []
    for k in range(0, len(words) - n + 1, n):
        v = 0
        for w in words[k:k + n]:
            v = v << wl | w
        out.append(v)
    return out


def wide_stream(values, bits, wl, cs=None):
    return transfer([w for v in values for w in wide_split(v, bits, wl)], wl, cs)


# ---------------- spi_wtgt.s (24 / 32-bit target): 4 bytes, high half first, each half low byte first
def wtgt_response(value, bits=32):
    h = bits // 2
    return word_bytes([(value >> h) & ((1 << h) - 1), value & ((1 << h) - 1)], 16)


def wtgt_parse(items, bits=32):
    # chip -> host items -> list of received words; None = CS rose early (evt 1)
    out, i, h = [], 0, bits // 2
    while i < len(items):
        if items[i] & 0x100:
            out.append(None)
            i += 1
            continue
        if i + 4 > len(items):
            break
        hi, lo = join_words(items[i:i + 4], 16)
        out.append(hi << h | lo)
        i += 4
    return out


# ---------------- spi_hd.s (half duplex: 3-wire, dual)
def hd_transfer(wdata, nr=0, wl=8, dual=None):
    # one CS frame: words written on IO0, (DUAL build: bytes written on two lines,) nr words read
    if not 1 <= len(wdata) <= 255 or not 0 <= nr <= 255:
        raise ValueError("1..255 written, 0..255 read words")
    out = [len(wdata)] + word_bytes(wdata, wl)
    if dual is not None:
        out += [len(dual)] + [b & 0xFF for b in dual]
    return out + [nr]


def dual_join(io1, io0):
    # the two lines of a dual read (spi_hd.s and spi_dsmp.s streams, one byte per 8 clocks) -> data bytes
    out = []
    for a, b in zip(io1, io0):
        for s in (4, 0):
            v = 0
            for i in (3, 2, 1, 0):
                v = v << 2 | ((a >> (s + i)) & 1) << 1 | ((b >> (s + i)) & 1)
            out.append(v)
    return out


def dual_received(io0, io1, head):
    # a monitored frame (spi_mon.s lanes) with `head` single-line bytes, then data on two lines -> (head, data)
    return list(io0[:head]), dual_join(io1[head:], io0[head:])


def reverse(words, wl=8):
    # LSB-first peers on an MSB-first program (spi_ssi.s, spi_ssit.s): reverse each word both ways
    out = []
    for w in words:
        r = 0
        for i in range(wl):
            r = r << 1 | (w >> i) & 1
        out.append(r)
    return out


def dual_read(addr, n, dummy_in_read=False):
    # 3B dual output read of n bytes (n even) for spi_hd.s DUAL = 1; drop 2 data bytes per leading dummy word
    if n & 1 or not 2 <= n <= 508:
        raise ValueError("an even count 2..508")
    head = [0x3B, (addr >> 16) & 255, (addr >> 8) & 255, addr & 255]
    if dummy_in_read:
        return hd_transfer(head, n // 2 + 1, dual=[])
    return hd_transfer(head + [0], n // 2, dual=[])


def dual_io_read(addr, n, mode=0):
    # BB dual I/O read: address and mode byte on both lines
    if n & 1 or not 2 <= n <= 510:
        raise ValueError("an even count 2..510")
    return hd_transfer([0xBB], n // 2, dual=[(addr >> 16) & 255, (addr >> 8) & 255, addr & 255, mode])


def dual_program(addr, data):
    # A2 dual input program
    return hd_transfer([0xA2, (addr >> 16) & 255, (addr >> 8) & 255, addr & 255], 0, dual=list(data))


# ---------------- spi_mw.s (Microwire): command word, written words, read count, [ready poll flag]
MW_EVT_READY, MW_EVT_BUSY = 0x102, 0x103


def mw_xfer(cmd, wdata=(), nr=0, dw=16, poll=None):
    # poll = None: NSM build (no flags byte); False / True: 93C46 build
    if len(wdata) > 255 or not 0 <= nr <= 255:
        raise ValueError("0..255 words")
    out = [cmd & 255, (cmd >> 8) & 255, len(wdata)] + word_bytes(wdata, dw) + [nr]
    return out if poll is None else out + [int(poll)]


def mw_cmd(op, addr, abits=6):
    # start bit, 2-bit opcode, address
    return 1 << (abits + 2) | (op & 3) << abits | (addr & ((1 << abits) - 1))


def mw_read(addr, n=1, abits=6, dw=16):
    return mw_xfer(mw_cmd(2, addr, abits), [], n, dw, False)


def mw_write(addr, value, abits=6, dw=16, poll=True):
    return mw_xfer(mw_cmd(1, addr, abits), [value], 0, dw, poll)


def mw_erase(addr, abits=6, dw=16, poll=True):
    return mw_xfer(mw_cmd(3, addr, abits), [], 0, dw, poll)


def mw_control(name, value=0, abits=6, dw=16, poll=None):
    # "ewen", "ewds", "eral", "wral" (wral: value = the word)
    sub = {"ewds": 0, "wral": 1, "eral": 2, "ewen": 3}[name]
    if poll is None:
        poll = name in ("wral", "eral")
    return mw_xfer(mw_cmd(0, sub << (abits - 2), abits), [value] if name == "wral" else [], 0, dw, poll)


def mw_reply(items, nr, dw=16, poll=False):
    # one frame's items -> (dummy bit, words, None / True = ready / False = still busy), rest
    n = nr * (2 if dw > 8 else 1)
    head, data, rest = items[0], items[1:1 + n], items[1 + n:]
    ready = None
    if poll:
        ready, rest = rest[0] == MW_EVT_READY, rest[1:]
    return (head & 1, join_words(data, dw), ready), rest


def mw_base(abits=6, top=422):
    # spi_mwt.s: first word of the array
    n = 1 << abits
    return (top - n) // n * n


# ---------------- spi_flash.s (serial-flash personality): contents, and command streams for a controller (spi_ctrl.s)
def flash_base(size=128, top=422, page=16):
    return top - page - 1 - size


def flash_words(data, size=128):
    # memory words for WRMEM at flash_base(size): one byte per word, erased bytes 0xFF
    if len(data) > size:
        raise ValueError("image too large")
    return [b & 0xFF for b in data] + [0xFF] * (size - len(data))


def _a24(addr):
    return [(addr >> 16) & 255, (addr >> 8) & 255, addr & 255]


def flash_cmd(op, addr=None, data=(), nr=0, dummy=0, cs=None):
    # one CS frame as a spi_ctrl.s transfer; the reply's first len(frame) - nr bytes are the header
    head = [op] + ([] if addr is None else _a24(addr)) + [0] * dummy
    return transfer(head + list(data) + [0] * nr, 8, cs)


def flash_jedec(cs=None):
    return flash_cmd(0x9F, nr=3, cs=cs)


def flash_status(cs=None):
    return flash_cmd(0x05, nr=1, cs=cs)


def flash_read(addr, n, fast=False, cs=None):
    return flash_cmd(0x0B if fast else 0x03, addr, nr=n, dummy=int(fast), cs=cs)


def flash_program(addr, data, cs=None):
    # write enable, then page program (wraps inside the page)
    return flash_cmd(0x06, cs=cs) + flash_cmd(0x02, addr, data, cs=cs)


def flash_erase(addr, cs=None):
    return flash_cmd(0x06, cs=cs) + flash_cmd(0x20, addr, cs=cs)
