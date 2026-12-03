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
