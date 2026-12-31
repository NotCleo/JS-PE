# MicroPython host side of the Cleo host link (hostif.md): .bin loader with read-back, stream send / receive.
import struct
import time

ESC = 0x1B
ID = 0x4A10
RECORD = {1: 4, 2: 3, 3: 3, 4: 1, 5: 1, 6: 4}       # .bin record type -> payload bytes (1 = MEM: and n words)


PADS = [r for r in range(0x10, 0x20) if r not in (0x14, 0x15)]      # PAD_* registers; uo_out[5:4] are the host link


def records(d):
    # (type, payload) of a checked .bin
    p = 8
    while p < len(d):
        n = RECORD[d[p]]
        if d[p] == 1:
            n += 2 * struct.unpack_from("<H", d, p + 3)[0]
        yield d[p], d[p + 1:p + 1 + n]
        p += 1 + n


def pin_levels(w, v):
    # levels v[0..3] of an engine's logical pins after one .init instruction (ISA 8.1); follow and toggle count as 0
    if w >> 15 == 0:
        a, b = w >> 10 & 7, w >> 7 & 3
        if a and a != 3:
            v[w >> 13] = int(a == 2)
        if b:
            v[w >> 9 & 1] = int(b == 2)


def check_bin(d):
    # whole structure first, before anything is sent: a cut or padded file never leaves the chip half loaded
    if d[:5] != b"JSPE\x01":
        raise ValueError("not a version 1 .bin")
    n, p = struct.unpack_from("<H", d, 6)[0] if len(d) >= 8 else 1, 8
    while n and p < len(d):
        if d[p] not in RECORD:
            raise ValueError("record type %d" % d[p])
        size = RECORD[d[p]]
        if d[p] == 1:
            if p + 5 > len(d):
                break
            size += 2 * struct.unpack_from("<H", d, p + 3)[0]
        p += 1 + size
        n -= 1
    if n or p != len(d):
        raise ValueError("truncated or trailing .bin data")


class Parser:
    # chip -> host byte stream (HOSTIF 4-5): streams, events, notices, replies. MicroPython and CPython (pass-through).
    def __init__(self):
        self.buf = bytearray()
        self.cur = None
        self.rx = {}           # engine -> bytearray of stream data
        self.events = []       # (engine, code, index in that engine's stream: the event follows that many bytes)
        self.notes = []        # notice codes 0x80-0x8C
        self.reply = None
        self.replies = 0       # replies seen so far
        self.rd_len = 0
        self.dropped = 0       # stream bytes before any SEL (start, or after a PIO ring overrun): no engine to give them to

    def stream(self, x):
        if self.cur is None:
            self.dropped += 1
        else:
            self.rx.setdefault(self.cur, bytearray()).append(x)

    def feed(self, data):
        self.buf += data
        b, k = self.buf, 0
        while k < len(b):
            x = b[k]
            if x != ESC:
                self.stream(x)
                k += 1
                continue
            if k + 1 >= len(b):
                break
            c = b[k + 1]
            n = {0xC1: self.rd_len, 0xC3: 2, 0xC4: 2}.get(c, 0)
            if k + 2 + n > len(b):
                break
            p = bytes(b[k + 2:k + 2 + n])
            k += 2 + n
            if c == ESC:
                self.stream(ESC)
            elif c <= 3:
                self.cur = c
            elif 0x40 <= c < 0x80:
                self.events.append((self.cur, c & 63, len(self.rx.get(self.cur, b""))))
            elif c in (0xC1, 0xC3, 0xC4):
                self.reply = (c, p)
                self.replies += 1
                if c == 0xC1:
                    self.rd_len = 0
            else:
                self.notes.append(c)
        self.buf = self.buf[k:]


class UartPort:
    # hardware UART, CTS on H_RDY (flow=UART.CTS in uart_kw)
    def __init__(self, uart_id, uart_kw):
        from machine import UART
        self.uid, self.kw = uart_id, uart_kw
        self.u = UART(uart_id, **uart_kw)

    def cmd(self, b):
        self.u.write(b)

    def data(self, b):
        self.u.write(bytes(b).replace(b"\x1b", b"\x1b\x1b"))

    drain_ms = 200

    def flow(self, on):
        # off: commands pass a blocked stream, hardware CTS would hold them back too (HOSTIF 1). Data queued before is
        # sent first, still under CTS (D258: never dropped, never sent past a full FIFO); a stream that never drains
        # raises instead of hanging. CTSEN = UARTCR bit 15, set / clear aliases (RP2350 datasheet): init() would reset
        # the UART and lose the bytes the chip is sending, such as the reply (D468)
        if not self.kw.get("flow", 0) & self.u.CTS:
            return
        import machine
        if on:
            self.u.flush()
        else:
            t = time.ticks_ms()
            while not self.u.txdone():
                if time.ticks_diff(time.ticks_ms(), t) > self.drain_ms:
                    raise OSError("queued data does not drain: stream blocked")
        machine.mem32[0x40070030 + 0x8000 * self.uid + (0x2000 if on else 0x3000)] = 1 << 15

    def cmd_noflow(self, b):
        self.flow(False)
        self.u.write(b)
        self.flow(True)

    def txdone(self):
        return self.u.txdone()

    def read(self):
        n = self.u.any()
        return self.u.read(n) if n else b""

    def set_rate(self, clk_hz, B):
        self.kw = dict(self.kw, baudrate=clk_hz // B)
        self.u.init(**self.kw)


_progs = None


def pio_progs():
    # PIO link programs (docs/spec/pio_link_design.md), 8 PIO cycles per bit; built on first use (needs rp2)
    global _progs
    if _progs:
        return _progs
    import rp2

    # FIFO word = data << 1 | force; force skips the H_RDY wait (command bytes, HOSTIF 1)
    @rp2.asm_pio(set_init=rp2.PIO.OUT_HIGH, out_init=rp2.PIO.OUT_HIGH, out_shiftdir=rp2.PIO.SHIFT_RIGHT)
    def tx():
        pull()
        out(x, 1)
        jmp(x_dec, "send")
        wait(0, pin, 0)
        label("send")
        set(pins, 0)        [6]
        set(y, 7)
        label("bit")
        out(pins, 1)
        jmp(y_dec, "bit")   [6]
        set(pins, 1)        [4]

    # byte in ISR[31:24]; a low stop bit (framing error, break) drops the byte and waits for idle
    @rp2.asm_pio(in_shiftdir=rp2.PIO.SHIFT_RIGHT)
    def rx():
        label("start")
        wait(0, pin, 0)
        set(x, 7)           [10]
        label("bit")
        in_(pins, 1)
        jmp(x_dec, "bit")   [6]
        jmp(pin, "ok")
        wait(1, pin, 0)
        jmp("start")
        label("ok")
        push(block)

    _progs = (tx, rx)
    return _progs


class PioPort:
    # PIO UART on the link pins; chip -> host bytes go by DMA into a ring that Python only reads
    def __init__(self, clk_hz, B, tx=20, rx=37, rdy=38, sm=0, ring_bits=14):
        import rp2
        import machine
        import uctypes
        self.rp2, self.Pin = rp2, machine.Pin
        self.sys_hz = machine.freq()
        self.tx_pin, self.rx_pin, self.rdy_pin, self.smi = tx, rx, rdy, sm
        if max(tx, rx, rdy) > 31:
            rp2.PIO(sm // 4).gpio_base(self.Pin(16))      # RP2350B: bench check (design note)
        self.R = 1 << ring_bits
        self.mem = bytearray(2 * self.R)
        base = uctypes.addressof(self.mem)
        a = (base + self.R - 1) & ~(self.R - 1)            # write-ring needs size alignment
        self.ring = memoryview(self.mem)[a - base:a - base + self.R]
        self.N = 0x0FFFFFFF                                # 28-bit transfer count
        self.got = self.lost = 0
        self.set_rate(clk_hz, B)
        pio, k = sm // 4, (sm + 1) % 4
        self.dma = rp2.DMA()
        ctrl = self.dma.pack_ctrl(size=0, inc_read=False, inc_write=True, ring_size=ring_bits, ring_sel=True,
                                  treq_sel=8 * pio + 4 + k, chain_to=self.dma.channel)   # own channel = no chaining
        rxf = 0x50200000 + 0x100000 * pio + 0x20 + 4 * k + 3   # PIOx RXF[k], byte [31:24]
        # TRANS_COUNT mode 1 (RP2350 TRIGGER_SELF): the channel restarts itself with the same count at 0
        self.dma.config(read=rxf, write=a, count=1 << 28 | self.N, ctrl=ctrl, trigger=True)
        self.last = self.N

    def set_rate(self, clk_hz, B):
        self.f = 8 * clk_hz // B
        if self.sys_hz % self.f:
            raise ValueError("sys %d Hz is not a multiple of 8 x link baud" % self.sys_hz)
        self.byte_us = 81 * 1_000_000 // self.f + 1
        P = self.Pin
        self.rxsm = self.rp2.StateMachine(self.smi + 1, pio_progs()[1], freq=self.f, in_base=P(self.rx_pin),
                                          jmp_pin=P(self.rx_pin))
        self.rxsm.active(1)
        self._tx_init()

    def _tx_init(self):
        # (re)start the TX state machine: FIFO and OSR cleared, H_RX high
        P = self.Pin
        self.txsm = self.rp2.StateMachine(self.smi, pio_progs()[0], freq=self.f, out_base=P(self.tx_pin),
                                          set_base=P(self.tx_pin), in_base=P(self.rdy_pin))
        self.txsm.active(1)

    def cmd(self, b):
        from array import array
        self.txsm.put(array("H", [x << 1 | 1 for x in b]))

    def data(self, b):
        from array import array
        w = []
        for x in b:
            w += [ESC << 1 | 1, ESC << 1] if x == ESC else [x << 1]
        self.txsm.put(array("H", w))

    drain_ms = 200
    WAIT_RDY = 0x2020                                    # tx program: wait(0, pin, 0), no delay

    def _held(self):
        # a pulled data byte waits for H_RDY: SMx_INSTR (PIO base + 0x0D8 + 0x18 x sm, RP2350 datasheet) = the wait
        import machine
        pio, k = self.smi // 4, self.smi % 4
        return machine.mem32[0x50200000 + 0x100000 * pio + 0x0D8 + 0x18 * k] & 0xFFFF == self.WAIT_RDY

    def _drained(self):
        return self.txsm.tx_fifo() == 0 and not self._held()

    def flow(self, on):
        # D259 as UartPort: queued data drains first under H_RDY (FIFO empty, no byte held at the wait; checked
        # twice so a byte just pulled is seen), never dropped; a stream that never drains raises. Commands are forced.
        if on:
            return
        t = time.ticks_ms()
        while True:
            if self._drained():
                time.sleep_us(2)
                if self._drained():
                    break
            if time.ticks_diff(time.ticks_ms(), t) > self.drain_ms:
                raise OSError("queued data does not drain: stream blocked")
        time.sleep_us(self.byte_us)                      # the last data byte off the wire

    def cmd_noflow(self, b):
        self.flow(False)
        self.cmd(b)

    def txdone(self):
        # FIFO empty; the last byte may still be on the wire (≤ 1 byte time)
        return self.txsm.tx_fifo() == 0

    def brk(self, us=20):
        # H_RX low for >= 11 bit times (HOSTIF 9), after the TX FIFO has drained
        t = time.ticks_ms()
        while self.txsm.tx_fifo():
            if time.ticks_diff(time.ticks_ms(), t) > self.drain_ms:
                raise OSError("queued data does not drain: stream blocked")
        time.sleep_us(self.byte_us)
        self.txsm.exec("set(pins, 0)")
        time.sleep_us(us)
        self.txsm.exec("set(pins, 1)")

    def read(self):
        # new ring bytes; more than the ring since the last read = overrun: keep the newest R, count the rest lost
        c = self.dma.count & self.N
        n = (self.last - c) % self.N
        self.last = c
        w = (self.got + n) % self.R
        if n > self.R:
            self.lost += n - self.R
            n = self.R
        a = (w - n) % self.R
        self.got = w
        if a + n <= self.R:
            return bytes(self.ring[a:a + n])
        return bytes(self.ring[a:]) + bytes(self.ring[:a + n - self.R])


class Link(Parser):
    # notes gets 0x100 on a PIO ring overrun (chip -> host bytes lost; resync with SYNC)
    # clk_hz: the clk the host drives; B: link bit time in clk (LINK register, 16 after reset)
    # uart_kw: arguments of machine.UART for the link, incl. flow=UART.CTS on H_RDY
    # pio: None = hardware UART (default); a dict (tx, rx, rdy, sm) = PIO link (docs/spec/pio_link_design.md)
    def __init__(self, uart_id, clk_hz, B=16, pio=None, **uart_kw):
        Parser.__init__(self)
        self.clk_hz, self.B = clk_hz, B
        self.port = PioPort(clk_hz, B, **pio) if pio is not None else UartPort(uart_id, uart_kw)
        self.pads = None           # enabled pads: PAD register -> value; None: chip state not known yet
        self.idle = {}             # PAD register of a uo_out pad -> level its program idles at
        self.loaded = 0            # engines that hold a program

    def op(self, code, *args):
        self.port.cmd(bytes((ESC, code) + args))

    def poll(self):
        lost = getattr(self.port, "lost", 0)
        d = self.port.read()
        if getattr(self.port, "lost", 0) != lost:
            self.buf, self.cur = bytearray(), None       # ring overrun: resync (HOSTIF 9)
            self.notes.append(0x100)
        if d:
            self.feed(d)

    def op_noflow(self, code, *args):
        self.port.cmd_noflow(bytes((ESC, code) + args))

    timeout_ms = 200
    asked = 0                  # commands with a reply sent so far; more than `replies`: one is still owed

    def fresh(self):
        # before a command with a reply: one still owed must not answer it. Replies come in order, so wait for it, at
        # most timeout_ms; then it counts as lost. A piece of a sequence in buf (a reply cut short, a stray ESC) gets the
        # same time and is then dropped: the next reply would complete it to a wrong value (D646)
        self.poll()
        t = time.ticks_ms()
        while self.replies < self.asked or self.buf:
            if time.ticks_diff(time.ticks_ms(), t) > self.timeout_ms:
                self.buf = bytearray()
                break
            self.poll()
        self.asked = self.replies + 1
        self.reply = None

    def sent(self, ms=None):
        ms = ms or self.timeout_ms
        t = time.ticks_ms()
        while not self.port.txdone():
            if time.ticks_diff(time.ticks_ms(), t) > ms:
                raise OSError("host bytes do not leave: H_RDY high?")

    def wait_reply(self, code, ms=None):
        ms = ms or self.timeout_ms
        t = time.ticks_ms()
        while self.reply is None:
            self.poll()
            if time.ticks_diff(time.ticks_ms(), t) > ms:
                raise OSError("no reply %02x" % code)
        c, p = self.reply
        self.reply = None
        if c != code:
            raise OSError("reply %02x, expected %02x" % (c, code))
        return p

    def sync(self):
        self.fresh()
        self.op(0x74)
        p = self.wait_reply(0xC4)
        if p[0] | p[1] << 8 != ID:
            raise OSError("bad ID")

    def rdreg(self, r):
        self.fresh()
        self.op(0x73, r)
        p = self.wait_reply(0xC3)
        return p[0] | p[1] << 8

    def wrreg(self, r, v):
        self.op(0x72, r, v & 0xFF, v >> 8)
        if r in PADS and self.pads is not None:
            self.pads.pop(r, None)
            if v & 0x40:
                self.pads[r] = v

    def rdmem(self, a, n):
        if not (0 <= a < 512 and 1 <= n <= 256):
            raise ValueError("rdmem: address 0-511, 1-256 words")
        self.fresh()
        self.rd_len = 2 * n
        self.op(0x71, a & 0xFF, a >> 8, n - 1)
        return struct.unpack("<%dH" % n, self.wait_reply(0xC1))

    def wrmem(self, a, words):
        if not (0 <= a < 512 and 1 <= len(words) <= 256):
            raise ValueError("wrmem: address 0-511, 1-256 words")
        self.op(0x70, a & 0xFF, a >> 8, len(words) - 1)
        self.port.cmd(struct.pack("<%dH" % len(words), *words))

    def start(self, *engines):
        # RUN: a loaded or stopped program goes on from its next instruction, all of them in the same clock
        self.op_noflow(0x30 | sum(1 << e for e in engines))

    def stop(self, *engines):
        # STOP between two instructions: pads keep their level, registers and FIFOs stay, start() goes on
        self.op_noflow(0x20 | sum(1 << e for e in engines))

    def remove(self, *engines):
        # takes programs off the pins as load() does (D571) and resets their engines; the others run on
        self.port.flow(False)
        try:
            new = sum(1 << e for e in engines)
            self._retire(new, [self.rdreg(0x08 + e) for e in range(4)], True)
            self.op(0x50 | new)
            self.sent()
        finally:
            self.port.flow(True)

    def load(self, path, keep=False, run=True):
        # HOSTIF 7: replay the records in file order; every MEM chunk is read back, in short RDMEMs while other
        # engines run so their streams never wait > 2000 clk behind a reply (HOSTIF 8, D088).
        # The program before it is taken off the pins first (D571): all engines stop, its uio pads are released, its
        # uo_out pads (always driven) keep their idle level. keep=True: engines the image does not name run on.
        # run=False: everything but the RUN at the end, start() does it later
        with open(path, "rb") as f:
            d = f.read()
        check_bin(d)
        # no flow control: a load sends only commands, and H_RDY of a full stream would hold them back (D468)
        self.port.flow(False)
        try:
            self._replay(d, keep, run)
            self.sent()        # D258: return only once RUN is on the wire, so callers time from RUN
        finally:
            self.port.flow(True)

    def _retire(self, new, st, keep):
        # new: mask of the engines the image replaces; st: EST0-3
        if self.pads is None:                  # first load of this Link: all 0 = chip fresh from reset
            self.pads = dict((r, 0x40) for r in PADS) if any(st) and not keep else {}
        if not any(st) and not self.pads:
            return
        old = new if keep else 15
        self.op(0x20 | old)
        if not keep:
            self.wrreg(0x02, 0xE4)             # SLOTMAP and SIG as after reset
            self.wrreg(0x03, 0)
        mine = [r for r in self.pads if old >> (self.pads[r] >> 2 & 3) & 1]
        # a pin at 0 of an engine without a program holds the uo_out pads, inverted for idle high
        busy = [new >> e & 1 or keep and (self.loaded >> e & 1 or st[e]) for e in range(4)]
        used = [v & 15 for v in self.pads.values()]
        free = [h for h in range(16) if not busy[h >> 2] and h not in used]
        hold = free[0] if free else None       # an image on all four engines: uo_out pads drop to 0 for the load
        if hold is not None and any(self.idle.get(r) for r in mine):
            w = (hold & 3) << 13 | 1 << 10     # pK <- 0
            self.op(0x60 | hold >> 2, w & 0xFF, w >> 8)
        for r in mine:
            self.wrreg(r, 0x50 | hold if hold is not None and self.idle.get(r) else 0)
        if old & ~new:
            self.op(0x50 | old & ~new)
        self.loaded &= ~old

    def _replay(self, d, keep, run):
        new, lev = 0, {}
        for t, p in records(d):
            if t == 5:
                new |= p[0]
            elif t == 6 and struct.unpack("<I", p)[0] != self.clk_hz:
                raise ValueError("image assembled for clk %d Hz, host drives %d Hz"
                                 % (struct.unpack("<I", p)[0], self.clk_hz))
        st = [self.rdreg(0x08 + e) for e in range(4)]
        self._retire(new, st, keep)
        running = keep and any(st[e] >> 9 & 1 for e in range(4) if not new >> e & 1)
        chunk = (200 // self.B - 3) // 2 if running else 256
        for t, p in records(d):
            if t == 1:
                a, n = struct.unpack_from("<HH", p, 0)
                ws = struct.unpack_from("<%dH" % n, p, 4)
                for k in range(0, n, 256):
                    self.wrmem(a + k, ws[k:k + 256])
                for k in range(0, n, chunk):
                    ch = ws[k:k + chunk]
                    if self.rdmem(a + k, len(ch)) != tuple(ch):
                        raise OSError("load read-back")
            elif t == 2:
                r, v = struct.unpack("<BH", p)
                if v & 0x40 or not (r < 0x18 and r in self.pads):      # a held uo_out pad would drop to 0
                    self.wrreg(r, v)
            elif t == 3:
                e, w = struct.unpack("<BH", p)
                pin_levels(w, lev.setdefault(e, [0] * 4))
                self.op(0x60 | e, w & 0xFF, w >> 8)
            elif t == 4:
                if run:
                    self.op(0x30 | p[0])
            elif t == 5:
                self.op(0x20 | p[0])
                self.op(0x50 | p[0])
        self.loaded |= new
        for r, v in self.pads.items():
            if r < 0x18 and v >> 2 & 3 in lev:
                self.idle[r] = lev[v >> 2 & 3][v & 3] ^ (v >> 4 & 1)

    def send(self, e, data):
        if e not in (0, 1, 2, 3):      # ESC + any other code is a command, or keeps the old stream
            raise ValueError("send: engine 0-3")
        self.op(e)
        self.op(e)             # SEL twice: H_RDY shows stream e before the first data byte
        self.port.data(data)

    def recv(self, e):
        self.poll()
        return bytes(self.rx.pop(e, b""))

    def set_rate(self, B, tries=3):
        # LINK register (HOSTIF 6): wait for H_TX idle, change the host baud, SYNC
        self.wrreg(0x01, {16: 0, 8: 1, 4: 2}[B])
        self.sent()
        time.sleep_us(3 * 10 * self.B * 1_000_000 // self.clk_hz + 1)   # last byte out, H_TX idle
        self.port.set_rate(self.clk_hz, B)
        self.B = B
        for _ in range(tries):
            try:
                return self.sync()
            except OSError:
                self.buf = bytearray()
        raise OSError("link at B = %d failed" % B)

    def forward(self, out, ms):
        # pass-through: raw chip -> host bytes to out (USB CDC) for ms, no decoding on the board; PC side: Parser
        t = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), t) < ms:
            d = self.port.read()
            if d:
                out.write(d)


def connect(clk_hz, uart_kw, pio=None, reset=None, B=4):
    # PIO link at B if possible, else (reset() = rst_n pulse) the hardware UART at B = 16; the caller then loads
    if pio is not None:
        try:
            k = Link(None, clk_hz, 16, pio=pio)
            k.sync()
            k.set_rate(B)
            return k
        except OSError:
            if reset:
                reset()
    k = Link(1, clk_hz, 16, **uart_kw)
    k.sync()
    return k
