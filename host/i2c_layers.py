# Host side of the I2C programs (docs/spec/programs/i2c_options_design.md): step streams for the controllers, reply
# parsers, SMBus PEC, EEPROM and register-map images. MicroPython and CPython.

EV = 0x100                                       # event flag in a chip -> host item (HOSTIF 4)

# ---------------- i2c_ctrl.s / i2c_pec.s steps: (flags, data)
START, BYTE, REL, STOP = 1, 2, 4, 8
RECOVER = 0x10                                   # i2c_ctrl.s RECOV = 1
EV_TIMEOUT, EV_RECOVERED, EV_STUCK = 3, 4, 5
GENERAL_CALL, START_BYTE = 0x00, 0x01
GC_RESET, GC_PROGRAM = 0x06, 0x04                # second byte of a general call (UM10204 3.1.13)


def ten_first(addr, rd=0):
    if not 0 <= addr <= 1023:
        raise ValueError("10-bit address 0..1023")
    return 0xF0 | (addr >> 8) << 1 | rd


def addr_steps(addr, rd, ten=False):
    # START (or repeated START) and the address; a 10-bit read is preceded by both bytes with W (UM10204 3.1.11)
    if not ten:
        if not 0 <= addr <= 127:
            raise ValueError("7-bit address 0..127")
        return [(START | BYTE | REL, addr << 1 | rd)]
    return [(START | BYTE | REL, ten_first(addr, rd))] + ([] if rd else [(BYTE | REL, addr & 255)])


def _stop(steps, stop):
    if stop:
        f, d = steps[-1]
        steps[-1] = (f | STOP, d)
    return steps


def write(addr, data, ten=False, stop=True):
    return _stop(addr_steps(addr, 0, ten) + [(BYTE | REL, d) for d in data], stop)


def read(addr, n, wdata=None, ten=False, stop=True):
    # n >= 1 bytes; wdata not None (or a 10-bit address): write first, then repeated START
    if n < 1:
        raise ValueError("read at least one byte")
    head = []
    if ten or wdata is not None:
        head = write(addr, wdata or (), ten, stop=False)
    body = [(BYTE, 0xFF)] * (n - 1) + [(BYTE | REL, 0xFF)]     # ACK all but the last
    return _stop(head + addr_steps(addr, 1, ten) + body, stop)


def general_call(data, stop=True):
    return _stop([(START | BYTE | REL, GENERAL_CALL)] + [(BYTE | REL, d) for d in data], stop)


def start_byte():
    # prefix: START, 0x01, not acknowledged; the following START step becomes the repeated START (UM10204 3.1.15)
    return [(START | BYTE | REL, START_BYTE)]


def recover():
    return [(RECOVER, 0)]


def stop():
    # a STOP alone (i2c_ctrl.s, i2c_pec.s): sent on a free bus after event 3, it ends the abandoned message
    return [(STOP, 0)]


# ---------------- i2c_mc.s: as above plus READ and NEW
READ, NEW = 0x10, 0x20
EV_DONE, EV_ARBITRATION = 1, 4


def mc(steps):
    # an i2c_ctrl.s step list that is one transaction (START .. STOP) -> i2c_mc.s steps
    if not steps or not steps[0][0] & START or not steps[-1][0] & STOP:
        raise ValueError("a transaction runs from a START step to a STOP step")
    out, rd = [], 0
    for f, d in steps:
        if f & START:
            out.append((f, d))
            rd = d & 1
        else:
            out.append((f | (READ if rd and f & BYTE else 0), d))
    out[0] = (out[0][0] | NEW, out[0][1])
    return out


def nbytes(steps):
    return sum(1 for f, d in steps if f & BYTE)


class McHost:
    # one transaction at a time on an i2c_mc.s engine; after an arbitration loss the same transaction is sent again.
    # feed(items) takes chip -> host items and returns the bytes to send now
    def __init__(self, transactions, retries=8):
        self.queue = [mc(t) for t in transactions]
        self.cur, self.got, self.retries, self.left = None, [], retries, retries
        self.results, self.lost, self.errors = [], 0, []

    def done(self):
        return self.cur is None and not self.queue

    def feed(self, items):
        out = b""
        for x in items:
            if self.cur is None:
                continue
            if not x & EV:
                self.got.append(x)
            elif x & 63 == EV_DONE and len(self.got) == 2 * nbytes(self.cur):
                self.results.append(parse(self.got)[0])
                self.cur = None
            elif x & 63 == EV_ARBITRATION and self.left:
                self.lost, self.left, self.got = self.lost + 1, self.left - 1, []
                out += flat(self.cur)
            else:
                self.errors.append(x & 63)
                self.cur = None
        if self.cur is None and self.queue:
            self.cur, self.got, self.left = self.queue.pop(0), [], self.retries
            out += flat(self.cur)
        return out


# ---------------- SMBus with PEC: i2c_pec.s (controller), i2c_tgt.s PEC = 1 (target)
PEC, CHECK = 0x10, 0x20
EV_PEC_GOOD, EV_PEC_BAD = 5, 6                   # i2c_pec.s
EV_TGT_GOOD, EV_TGT_BAD = 1, 2                   # i2c_tgt.s PEC = 1, at STOP after a write


def crc8(data):
    # SMBus PEC: x^8 + x^2 + x + 1, initial 0, MSB first
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = (c << 1 ^ (0x07 if c & 0x80 else 0)) & 0xFF
    return c


def smbus_write(addr, data):
    # data = command + bytes; the chip appends the PEC and a STOP
    return addr_steps(addr, 0) + [(BYTE | REL, d) for d in data] + [(BYTE | REL | PEC | STOP, 0)]


def smbus_read(addr, command, n):
    # command write, repeated START, n data bytes (all acknowledged), the PEC (checked on chip, NACK), STOP
    return (addr_steps(addr, 0) + [(BYTE | REL, command)] + addr_steps(addr, 1) + [(BYTE, 0xFF)] * n +
            [(BYTE | REL | CHECK | STOP, 0xFF)])


def parse_pec(items):
    # i2c_pec.s replies: two bytes per byte (value, ninth bit) -> ([(byte, nack)], [event codes])
    # an event drops half a reply (a timeout between the two pushes), so the pairs stay aligned
    words, ev, half = [], [], None
    for x in items:
        if x & EV:
            ev.append(x & 63)
            half = None
        elif half is None:
            half = x
        else:
            words.append((half, x))
            half = None
    return words, ev


def target_read(data, pec=True):
    # bytes for i2c_tgt.s PEC = 1 reads: (control, byte) per byte the controller reads; the PEC last
    out = []
    for d in data:
        out += [0, d]
    return bytes(out + ([1, 0] if pec else []))


# ---------------- EEPROM (24C01 / 24C02 class): i2c_eeprom.s as the device, i2c_ctrl.s as the controller
MEM_DATA = 422                                   # cleo_mem.inc
EV_EE_WRITTEN = 1                                # a write cycle of i2c_eeprom.s ended


def eeprom_base(size=256, page=8, top=MEM_DATA):
    return top - page - size                     # WRMEM / RDMEM address of the array


def eeprom_words(data, size=256):
    # array contents for WRMEM: one byte per word, unused cells erased
    return [b & 255 for b in data] + [0xFF] * (size - len(data))


def eeprom_writes(dev, offset, data, page=8):
    # page-aligned write transactions; after each one poll until the device acknowledges
    out, k = [], 0
    while k < len(data):
        n = min(page - (offset + k) % page, len(data) - k)
        out.append(write(dev, [(offset + k) & 255] + list(data[k:k + n])))
        k += n
    return out


def eeprom_poll(dev):
    # address only: acknowledged when the write cycle is over (starts no write cycle)
    return write(dev, [])


def eeprom_read(dev, offset, n):
    return read(dev, n, wdata=[offset & 255])    # random + sequential read; read(dev, n) = current address


# ---------------- register-map sensor: i2c_regs.s as the device, i2c_ctrl.s as the controller
def regs_base(nreg=64, top=MEM_DATA):
    return top - nreg                            # WRMEM / RDMEM address of register 0


def regs_words(values):
    return [v & 255 for v in values]             # one register per word


def be16(value):
    return [(value >> 8) & 255, value & 255]     # a 16-bit reading as two registers, high first


def reg_write(dev, reg, data):
    return write(dev, [reg & 255] + list(data))


def reg_read(dev, reg, n):
    return read(dev, n, wdata=[reg & 255])


def parse_notify(items):
    # i2c_regs.s NOTIFY = 1: (register, value) pairs of accepted bus writes
    return [(items[k] & 255, items[k + 1] & 255) for k in range(0, len(items) - 1, 2)]


def flat(steps):
    out = []
    for f, d in steps:
        out += [f, d]
    return bytes(out)


def parse(items):
    # chip -> host items -> ([(byte as seen on the bus, nack)], [event codes])
    data = [x for x in items if not x & EV]
    words = [(data[k] >> 1 | (data[k + 1] & 1) << 7, data[k] & 1) for k in range(0, len(data) - 1, 2)]
    return words, [x & 63 for x in items if x & EV]
