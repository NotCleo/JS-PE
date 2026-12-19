# Host side of the UART layers (docs/spec/programs/uart_options_design.md): byte streams for uart_frm.s, uart_hd.s,
# lin_resp.s, iso7816.s and parsers for their replies. MicroPython and CPython.

EV = 0x100                                       # event flag in a chip -> host item (HOSTIF 4)


def events(items):
    # [int | ("ev", n) | 0x100 | n] -> same list with every event as ("ev", n)
    return [("ev", x & 63) if not isinstance(x, tuple) and x & EV else x for x in items]


# ---------------- uart_frm.s
def frm(data, brk=0):
    # one frame: break length in bit times (0 = none), byte count, bytes
    n = len(data)
    if not (0 <= brk <= 255 and n <= 0xFFFF):
        raise ValueError("break 0..255 bit times, at most 65535 bytes")
    return bytes((brk, n & 0xFF, n >> 8)) + bytes(data)


# ---------------- LIN (2.x frame)
LIN_BREAK = 13


def lin_pid(fid):
    if not 0 <= fid <= 63:
        raise ValueError("frame identifier 0..63")
    b = [(fid >> i) & 1 for i in range(6)]
    p0 = b[0] ^ b[1] ^ b[2] ^ b[4]
    p1 = 1 ^ b[1] ^ b[3] ^ b[4] ^ b[5]
    return fid | p0 << 6 | p1 << 7


def lin_pid_check(pid):
    # identifier, or None if the parity bits are wrong
    return pid & 63 if lin_pid(pid & 63) == pid else None


def lin_checksum(data, pid=None):
    # inverted 8-bit sum with carry; pid given: enhanced checksum, else classic
    s = 0 if pid is None else pid
    for d in data:
        s += d
        if s > 255:
            s -= 255
    return s ^ 0xFF


def lin_uses_enhanced(fid, classic=False):
    return not classic and fid not in (60, 61)   # diagnostic frames always use the classic checksum


def lin_response(fid, data, classic=False):
    pid = lin_pid(fid)
    return list(data) + [lin_checksum(data, pid if lin_uses_enhanced(fid, classic) else None)]


def lin_header(fid):
    # uart_frm frame (BAUD 19200 or the bus rate): header only, a responder answers
    return frm([0x55, lin_pid(fid)], LIN_BREAK)


def lin_frame(fid, data, classic=False):
    # uart_frm frame: header and the controller's own response
    return frm([0x55, lin_pid(fid)] + lin_response(fid, data, classic), LIN_BREAK)


def lin_check_response(fid, resp, classic=False):
    # data bytes of a received response, or None on a checksum error
    if len(resp) < 2:
        return None
    return list(resp[:-1]) if lin_response(fid, resp[:-1], classic) == list(resp) else None


# lin_resp.s response records: NREC records of REC_N words: PID (0x100 = empty), count, count bytes
REC_N = 11


def lin_records(table, nrec=4):
    # table: [(fid, data) | (fid, data, classic)] -> words to WRMEM at the record base
    if len(table) > nrec:
        raise ValueError("too many records")
    words = []
    for k in range(nrec):
        if k < len(table):
            fid, data = table[k][0], table[k][1]
            if not 1 <= len(data) <= 8:
                raise ValueError("1..8 data bytes")
            resp = lin_response(fid, data, len(table[k]) > 2 and table[k][2])
            rec = [lin_pid(fid), len(resp)] + resp
        else:
            rec = [0x100, 0]
        words += rec + [0] * (REC_N - len(rec))
    return words


def lin_parse(items):
    # lin_resp.s stream -> [("sent",), ("frame", pid, [bytes]), ("sync_error",), ("framing",), ("bit_error",)]
    out = []
    it = iter(events(items))
    cur = None
    for x in it:
        if isinstance(x, tuple):
            if x[1] == 1:
                out.append(("framing",))
                continue
            cur = None
            if x[1] == 2:
                cur = ("frame", None, [])
                out.append(cur)
            elif x[1] == 3:
                out.append(("sent",))
            elif x[1] == 4:
                out.append(("sync_error",))
            elif x[1] == 5:
                out.append(("bit_error",))
        elif cur is not None:
            if cur[1] is None:
                out[out.index(cur)] = cur = ("frame", x, cur[2])
            else:
                cur[2].append(x)
    return out


# ---------------- Modbus RTU
def modbus_crc(data):
    crc = 0xFFFF
    for d in data:
        crc ^= d
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc


def modbus_adu(addr, pdu):
    d = [addr] + list(pdu)
    c = modbus_crc(d)
    return d + [c & 0xFF, c >> 8]


def modbus_gap(baud):
    # uart_frm.s GAP for Modbus RTU: t3.5 = 38.5 bit up to 19200 baud, the fixed 1.75 ms above
    return 39 if baud <= 19200 else baud * 7 // 4000 + 1


def modbus_send(addr, pdu):
    # uart_frm.s built with CRC=1 appends the CRC on chip
    return frm([addr] + list(pdu))


def modbus_parse(items):
    # uart_gap.s (MODBUS=1) stream -> [(good, [address, pdu...]), ...]; good frames have the CRC removed
    out, cur, bad = [], [], False
    for x in events(items):
        if not isinstance(x, tuple):
            cur.append(x)
        elif x[1] in (4, 5):
            good = x[1] == 4 and not bad and len(cur) >= 4
            out.append((good, cur[:-2] if good else cur))
            cur, bad = [], False
        else:
            bad = True                           # framing, parity or t1.5 violation
    return out


# ---------------- DMX512
DMX_BREAK_BITS = 25                              # 100 us at 250 kbaud


def dmx_packet(slots, start_code=0):
    if len(slots) > 512:
        raise ValueError("at most 512 slots")
    return frm([start_code] + list(slots), DMX_BREAK_BITS)


def dmx_parse(items):
    # uart_brk.s stream -> [(start_code, [slots]), ...]; a packet ends at the next break; one with a framing error
    # is dropped; the packet still in progress is the last entry
    out, cur = [], None
    for x in events(items):
        if isinstance(x, tuple):
            if x[1] == 3:
                if cur:
                    out.append((cur[0], cur[1:]))
                cur = []
            else:
                cur = None
        elif cur is not None:
            cur.append(x)
    if cur:
        out.append((cur[0], cur[1:]))
    return out


# ---------------- MIDI (running status is the host's job; the wire is plain 31250 8N1)
MIDI_BAUD = 31250


def midi_data_len(status):
    if status >= 0xF0:
        return {0xF1: 1, 0xF2: 2, 0xF3: 1}.get(status, 0)
    return 1 if 0xC0 <= status <= 0xDF else 2


class MidiEncoder:
    def __init__(self):
        self.status = None

    def encode(self, msg):
        status = msg[0]
        if status >= 0xF8:                       # real time: leaves the running status alone
            return bytes((status,))
        if status >= 0xF0:
            self.status = None
            return bytes(msg)
        if status == self.status:
            return bytes(msg[1:])
        self.status = status
        return bytes(msg)


class MidiParser:
    def __init__(self):
        self.status, self.data, self.sysex = None, [], None

    def feed(self, b):
        # one received byte -> a complete message (tuple) or None
        if b >= 0xF8:
            return (b,)
        if self.sysex is not None:
            if b < 0x80:
                self.sysex.append(b)
                return None
            msg, self.sysex = tuple(self.sysex) + (0xF7,), None
            if b == 0xF7:
                return msg
        if b & 0x80:
            self.data = []
            if b == 0xF0:
                self.sysex, self.status = [0xF0], None
                return None
            if b >= 0xF0 and midi_data_len(b) == 0:
                self.status = None
                return (b,) if b != 0xF7 else None
            self.status = b
            return None
        if self.status is None:
            return None                          # data byte without status: dropped
        self.data.append(b)
        if len(self.data) < midi_data_len(self.status):
            return None
        msg = (self.status,) + tuple(self.data)
        self.data = []
        if self.status >= 0xF0:
            self.status = None
        return msg

    def run(self, data):
        return [m for m in (self.feed(b) for b in events(data) if not isinstance(b, tuple)) if m]


# ---------------- SDI-12 over uart_hd.s (BAUD=1200 DBITS=7 PARITY=1 INV=1 OD=0 MARKB=10)
SDI_BREAK_BITS = 15                              # 12.5 ms of spacing


def sdi_command(text, brk=True):
    return frm_hd(text.encode(), SDI_BREAK_BITS if brk else 0)


def sdi_reply(text):
    # sensor: no break; the program drives the marking before the first start bit
    return frm_hd((text + "\r\n").encode(), 0)


def sdi_text(items):
    return bytes(x for x in events(items) if not isinstance(x, tuple) and x).decode()


# ---------------- uart_hd.s and iso7816.s
def frm_hd(data, brk=0):
    if not (0 <= brk <= 255 and 0 <= len(data) <= 255):
        raise ValueError("break 0..255 bit times, at most 255 bytes")
    return bytes((brk, len(data))) + bytes(data)


def t0_block(data):
    if not 1 <= len(data) <= 255:
        raise ValueError("1..255 bytes")             # a count of 0 would run 65536 characters
    return bytes((len(data),)) + bytes(data)


ISO_TS = (0x3B, 0x3F)                            # TS as read by the build of its own convention (INVC 0, 1)


def iso_ts_ok(items, invc):
    # first items after a card reset; False (wrong convention reads as a parity error): load the other build, reset
    return events(items)[:1] == [ISO_TS[invc]]
