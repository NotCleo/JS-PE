# cleo_uart_echo.py - MicroPython for the RP2350 on the Tiny Tapeout demo board.
# Loads the assembler output of uart_tx.s (engine 0) + uart_rx.s (engine 1) into Cleo over the 3-pin host link
# (H_RX ui_in[3] / H_TX uo_out[4] / H_RDY uo_out[5]) and runs a UART echo with the RP2350's UART0 as the far end.
# Protocol: JS-PE docs/spec/HOSTIF.md; same load sequence as host/jspe.py Link.load(). Not run on hardware.
#
# Build on the PC (CLK_HZ and BAUD must match CLK and BAUD below):
#   python sw/jspe_asm.py -D CLK_HZ=50000000 -D BAUD=500000 -D uart_rx.s:RXPIN=1 \
#       docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o uart
# Copy uart.bin and this file to the board:  mpremote cp uart.bin : + run cleo_uart_echo.py
# Wiring: none. All ui_in DIP switches OFF. Partner = RP2350 UART0: TX GPIO18 -> ui_in[1], RX GPIO33 <- uo_out[0].
import struct
import time
import machine
from machine import Pin, UART
from ttboard.demoboard import DemoBoard

CLK = 50_000_000            # project clock; 40_000_000 for an Ethernet image (assemble with CLK_HZ=40000000)
BAUD = 500_000              # UART speed of uart_tx.s / uart_rx.s (integer divider at 40, 48 and 50 MHz)
IMAGE = "uart.bin"
ESC = 0x1B
DRAIN_MS = 200              # op_noflow: longest wait for data queued before it


# ---- 1. select the project, clock it, hold it in reset --------------------------------------------------------
tt = DemoBoard.get()
tt.shuttle.tt_um_notcleo_jspe.enable()   # name on the shuttle: unconfirmed until the chip exists
tt.reset_project(True)                   # rst_n low
tt.clock_project_PWM(CLK)                # firmware picks sys = k x CLK (100 MHz for 50 and for 25 MHz), PWMs GPIO16
f = machine.freq()
assert f % CLK == 0, "clk is not an exact division of the system clock"
machine.freq(f, f)                       # clk_peri = clk_sys so CLK // 16 is an exact UART baud (else 48 MHz)

# ---- 2. link UART (UART1, CTS on H_RDY) and partner UART (UART0), then release reset ---------------------------
LINK = dict(baudrate=CLK // 16, tx=Pin(20), rx=Pin(37), cts=Pin(38), flow=UART.CTS, rxbuf=4096)
link = UART(1, **LINK)
partner = UART(0, baudrate=BAUD, tx=Pin(18), rx=Pin(33), rxbuf=1024)
time.sleep_ms(1)                         # H_RX idle high before the chip leaves reset (low = break)
tt.reset_project(False)
time.sleep_ms(1)


# ---- 3. host link: chip -> host parser (HOSTIF 4) and commands (HOSTIF 3) --------------------------------------
class Rx:
    def __init__(self):
        self.buf, self.cur, self.rd_len = bytearray(), None, 0
        self.streams, self.events, self.notes, self.reply = {}, [], [], None

    def poll(self):
        n = link.any()
        if n:
            self.buf += link.read(n)
        b, k = self.buf, 0
        while k < len(b):
            if b[k] != ESC:                                   # stream data of the current engine
                self.streams.setdefault(self.cur, bytearray()).append(b[k])
                k += 1
                continue
            if k + 1 >= len(b):
                break
            c = b[k + 1]
            n = {0xC1: self.rd_len, 0xC3: 2, 0xC4: 2}.get(c, 0)
            if k + 2 + n > len(b):
                break
            arg = bytes(b[k + 2:k + 2 + n])
            k += 2 + n
            if c == ESC:
                self.streams.setdefault(self.cur, bytearray()).append(ESC)
            elif c <= 3:
                self.cur = c                                  # stream switch to engine c
            elif 0x40 <= c < 0x80:
                self.events.append((self.cur, c & 63))
            elif c in (0xC1, 0xC3, 0xC4):
                self.reply = (c, arg)
            else:
                self.notes.append(c)                          # 0x80|e OVR, 0x84|e halt, 0x88|e trap, 0x8C link error
        self.buf = self.buf[k:]

    def wait(self, code, ms=200):
        t = time.ticks_ms()
        while self.reply is None:
            self.poll()
            if time.ticks_diff(time.ticks_ms(), t) > ms:
                raise OSError("no reply 0x%02x" % code)
        c, arg = self.reply
        self.reply = None
        if c != code:
            raise OSError("reply 0x%02x, expected 0x%02x" % (c, code))
        return arg


rx = Rx()


def op(*b):                                              # ESC + operation + raw argument bytes
    link.write(bytes((ESC,) + b))


def op_noflow(*b):                                       # commands for a full stream: CTS would hold them back too
    t = time.ticks_ms()
    while not link.txdone():                             # data queued before it goes first, still under CTS
        if time.ticks_diff(time.ticks_ms(), t) > DRAIN_MS:
            raise OSError("queued data does not drain: stream blocked")
    link.init(**dict(LINK, flow=0))
    op(*b)
    link.flush()
    link.init(**LINK)


def sync():                                              # SYNC -> ESC 0xC4 + ID 0x4A10
    op(0x74)
    a = rx.wait(0xC4)
    if a[0] | a[1] << 8 != 0x4A10:
        raise OSError("bad ID")


def wrmem(addr, words):                                  # WRMEM addr lo, hi, n-1, n words (n <= 256)
    op(0x70, addr & 0xFF, addr >> 8, len(words) - 1)
    link.write(struct.pack("<%dH" % len(words), *words))


def rdmem(addr, n):                                      # RDMEM addr lo, hi, n-1 -> ESC 0xC1 + 2n bytes
    rx.rd_len = 2 * n
    op(0x71, addr & 0xFF, addr >> 8, n - 1)
    return struct.unpack("<%dH" % n, rx.wait(0xC1))


def load(path):
    # replay the .bin records in order (HOSTIF 7): CLK check, RST, REG, MEM (the word list) + read-back, EXEC, RUN
    d = open(path, "rb").read()
    if d[:5] != b"JSPE\x01":
        raise ValueError("not a version 1 .bin")
    p = 8
    for _ in range(struct.unpack_from("<H", d, 6)[0]):
        t = d[p]
        p += 1
        if t == 6:                                       # CLK: image clk_hz must equal the clock we drive
            hz = struct.unpack_from("<I", d, p)[0]
            p += 4
            if hz != CLK:
                raise ValueError("image built for %d Hz, board drives %d Hz" % (hz, CLK))
        elif t == 5:                                     # RST: STOP mask, RST mask
            op_noflow(0x20 | d[p], ESC, 0x50 | d[p])     # both: H_RDY can stay 1 until RST empties the FIFO
            p += 1
        elif t == 2:                                     # REG: WRREG reg, lo, hi
            r, v = struct.unpack_from("<BH", d, p)
            p += 3
            op(0x72, r, v & 0xFF, v >> 8)
        elif t == 1:                                     # MEM: words at addr, written then read back
            a, n = struct.unpack_from("<HH", d, p)
            ws = struct.unpack_from("<%dH" % n, d, p + 4)
            p += 4 + 2 * n
            for k in range(0, n, 256):
                wrmem(a + k, ws[k:k + 256])
            for k in range(0, n, 256):
                if rdmem(a + k, len(ws[k:k + 256])) != tuple(ws[k:k + 256]):
                    raise OSError("read-back mismatch at %d" % (a + k))
            print("MEM %3d words at 0x%03x ok" % (n, a))
        elif t == 3:                                     # EXEC e: one instruction into stopped engine e
            e, w = struct.unpack_from("<BH", d, p)
            p += 3
            op(0x60 | e, w & 0xFF, w >> 8)
        elif t == 4:                                     # RUN mask
            op(0x30 | d[p])
            p += 1
        else:
            raise ValueError("record type %d" % t)
    while not link.txdone():                             # return once RUN is on the wire
        pass


def send(e, data):                                       # SEL e twice, then data with 0x1B doubled
    op(e)
    op(e)
    link.write(bytes(data).replace(b"\x1b", b"\x1b\x1b"))


def recv(e):
    rx.poll()
    return bytes(rx.streams.pop(e, b""))


def partner_read(n, ms=100):
    got, t = bytearray(), time.ticks_ms()
    while len(got) < n and time.ticks_diff(time.ticks_ms(), t) < ms:
        if partner.any():
            got += partner.read(partner.any())
    return bytes(got)


# ---- 4. load and run ------------------------------------------------------------------------------------------
sync()
print("SYNC ok, ID 0x4A10")
load(IMAGE)
print("loaded", IMAGE, "- engines 0 and 1 running")
time.sleep_ms(2)
if partner.any():                         # TXD was low until its pad was enabled: drop that noise
    partner.read()

msg = b"hello Cleo\n"
send(0, msg)                              # host -> E0 (uart_tx) -> uo_out[0] -> UART0 RX
got = partner_read(len(msg))
print("partner got:", got, "ok" if got == msg else "MISMATCH")

line = b"echo me \x1b back\n"
partner.write(line)                       # UART0 TX -> ui_in[1] -> E1 (uart_rx) -> host stream 1
t = time.ticks_ms()
back = b""
while len(back) < len(line) and time.ticks_diff(time.ticks_ms(), t) < 100:
    back += recv(1)
print("host got:   ", back, "ok" if back == line else "MISMATCH")

send(0, back)                             # echo: what E1 received goes back out of E0
echo = partner_read(len(back))
print("echo back:  ", echo, "ok" if echo == line else "MISMATCH")
print("events", rx.events, "notices", rx.notes)
