# CAN demo (can.s, CAN 2.0A, 250 kbit/s, bus on uio[4] = GPIO29, open drain): the host sends one frame through the
# chip, then receives one. The RP2350 is the other bus node (two PIO state machines: one ACKs the chip's frame, one
# sends a frame), so no transceiver and no second board are needed. Pull-up: 4.7 kOhm on uio[4] (pins.md 5), or the
# RP2350 internal one (functional only). clk = 48 MHz. On the PC (BIT = CLK / bit rate):
#   python sw/jspe_asm.py -D BIT=192 docs/spec/programs/can.s -o can     (can2b.s instead of can.s works too)
# Copy can.bin and host/jspe.py to the board, then run this file.
import time
import machine
import rp2
from machine import Pin, UART
from ttboard.demoboard import DemoBoard
from ttboard.mode import RPMode
import jspe

CLK = 48_000_000
RATE = 250_000                                     # CLK / 192
TX_ID, TX_DATA = 0x123, b"\x00\xff\xa5"            # chip -> bus
RX_ID, RX_DATA = 0x0F8, b"cleo CAN"                # bus -> chip
ETX, ERX = 0, 1                                    # can.s engines


@rp2.asm_pio(out_init=rp2.PIO.IN_LOW, out_shiftdir=rp2.PIO.SHIFT_LEFT, autopull=True, pull_thresh=32)
def pio_send():                                    # one bit per 8 cycles; 1 = drive dominant, 0 = release
    out(pindirs, 1)[7]


@rp2.asm_pio(set_init=rp2.PIO.IN_LOW)
def pio_ack():                                     # dominant for one bit, x + 1 bit times after the SOF edge
    pull()
    mov(x, osr)
    wait(0, pin, 0)
    label("bit")
    jmp(x_dec, "bit")[7]
    set(pindirs, 1)[7]
    set(pindirs, 0)


def frame_bits(ident, data):
    # data frame SOF .. CRC-15, before stuffing
    b = [0]
    for v, n in [(ident, 11), (0, 3), (len(data), 4)] + [(x, 8) for x in data]:
        b += [v >> (n - 1 - i) & 1 for i in range(n)]
    crc = 0
    for x in b:
        crc = (crc << 1 & 0x7FFF) ^ (0x4599 if x ^ crc >> 14 else 0)
    return b + [crc >> (14 - i) & 1 for i in range(15)]


def stuffed(bits):
    out, run = [], 0
    for x in bits:
        run = run + 1 if out and out[-1] == x else 1
        out.append(x)
        if run == 5:
            out.append(1 - x)
            run = 1
    return out


def host_tx(ident, data):
    # can.s TX stream: [NB] [SOF ID10 ID9 in bits 7:5] [ID8..0 RTR IDE r0 DLC data, MSB first]
    b = frame_bits(ident, data)[:-15]
    rest = [sum(x << (7 - i) for i, x in enumerate(b[k:k + 8])) for k in range(3, len(b), 8)]
    return bytes([len(rest), b[0] << 7 | b[1] << 6 | b[2] << 5] + rest)


def pio_words(bits):
    bits = bits + [1]                              # end released
    bits += [1] * (-len(bits) % 32)
    return [sum((1 - x) << (31 - i) for i, x in enumerate(bits[k:k + 32])) for k in range(0, len(bits), 32)]


def rx_frame(s):
    # can.s RX stream of one frame: 3 header bytes, data
    return ((s[0] & 7) << 8 | s[1], s[3:3 + (s[2] & 15)]) if len(s) >= 3 else None


tt = DemoBoard.get()
if tt.mode != RPMode.ASIC_MANUAL_INPUTS:           # the firmware's default mode drives all of ui_in (host/coldstart.py)
    tt.mode = RPMode.ASIC_MANUAL_INPUTS
tt.shuttle.tt_um_notcleo_jspe.enable()
tt.reset_project(True)                             # reset before the clock and the pins change
tt.uio_oe_pico.value = 0                           # the RP2350 drives no uio pin
tt.clock_project_PWM(CLK)
f = machine.freq()
assert f % CLK == 0, "clk is not an exact division of the system clock"
machine.freq(f, f)                                 # clk_peri on the system PLL: link UART exactly CLK / 16 at any CLK
link = jspe.Link(1, CLK, baudrate=CLK // 16, tx=Pin(20), rx=Pin(37), cts=Pin(38), flow=UART.CTS, rxbuf=8192)
Pin(29, Pin.IN, pull=Pin.PULL_UP)
time.sleep_ms(1)
tt.reset_project(False)
time.sleep_ms(1)
link.sync()
psend = rp2.StateMachine(0, pio_send, freq=8 * RATE, out_base=Pin(29))
pack = rp2.StateMachine(1, pio_ack, freq=8 * RATE, in_base=Pin(29), set_base=Pin(29))
link.load("can.bin")
time.sleep_ms(1)                                   # bus integration: 11 recessive bits


def frame_done(events_before, engines):
    # wait for event 1 (TX: sent and ACKed; RX: CRC good) of the engines; returns the E_RX bytes
    got, t = b"", time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), t) < 100:
        got += link.recv(ERX)
        seen = [e for e, c, _ in link.events[events_before:] if c == 1]
        if all(e in seen for e in engines):
            break
    return got + link.recv(ERX)


# send: the RP2350 knows the frame, so it knows where the ACK slot is
pack.active(1)
pack.put(len(stuffed(frame_bits(TX_ID, TX_DATA))))
n = len(link.events)
link.send(ETX, host_tx(TX_ID, TX_DATA))
got = frame_done(n, (ETX, ERX))                    # E_RX also receives the chip's own frame
sent = (ETX, 1) in [(e, c) for e, c, _ in link.events[n:]] and rx_frame(got) == (TX_ID, TX_DATA)
print("chip sent %03x:" % TX_ID, TX_DATA.hex(), "ok" if sent else "MISMATCH")

# receive: the partner sends, the chip ACKs
time.sleep_ms(1)
n = len(link.events)
psend.active(1)
for word in pio_words(stuffed(frame_bits(RX_ID, RX_DATA))):
    psend.put(word)
got = frame_done(n, (ERX,))
received = (ERX, 1) in [(e, c) for e, c, _ in link.events[n:]] and rx_frame(got) == (RX_ID, RX_DATA)
print("chip received:", rx_frame(got), "ok" if received else "MISMATCH")
ok = sent and received
print("all ok" if ok else "FAILED", "events", link.events, "notices", link.notes)
