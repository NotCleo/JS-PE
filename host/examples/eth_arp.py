# Ethernet demo (eth_tx.s + the 10BASE-T RX block): send one ARP request, read back a received frame.
# LOOP = 1: the RX block listens to the chip's own TXP (ERXCFG loop), so no Pmod is needed and the frame read back is
# the request itself. LOOP = 0: Ethernet Pmod on TXP uio[0], TXN uio[1], RXD uio[2] (docs/07_wiring.md), and the
# frame waited for is TARGET's ARP reply. Verified in simulation only (not run on hardware).
# clk = 40 MHz (10BASE-T needs it), link 2.5 Mbaud. On the PC (FBUF_N keeps the frame buffer below the RX ring):
#   python sw/jspe_asm.py -D CLK_HZ=40000000 -D FBUF_N=262 docs/spec/programs/eth_tx.s -o eth
# Copy eth.bin, host/jspe.py and host/eth.py to the board, then run this file.
import time
import machine
from machine import Pin, UART
from ttboard.demoboard import DemoBoard
from ttboard.mode import RPMode
import jspe
import eth

LOOP = 1
CLK = 40_000_000
MAC = bytes.fromhex("02c1e0000002")
IP, TARGET = bytes([192, 168, 1, 50]), bytes([192, 168, 1, 1])
FBUF = 32                                          # eth_tx.s frame buffer at 40 MHz
RXB, SW, NS = 294, 64, 2                           # RX ring: 2 slots of 64 words below MEM_DATA (rx_ring.inc)

request = (b"\xff" * 6 + MAC + b"\x08\x06" + bytes.fromhex("0001080006040001") + MAC + IP + bytes(6) + TARGET)

tt = DemoBoard.get()
if tt.mode != RPMode.ASIC_MANUAL_INPUTS:           # the firmware's default mode drives all of ui_in (host/coldstart.py)
    tt.mode = RPMode.ASIC_MANUAL_INPUTS
tt.shuttle.tt_um_notcleo_jspe.enable()
tt.reset_project(True)                             # reset before the clock and the pins change
tt.uio_oe_pico.value = 0                           # the RP2350 drives no uio pin
tt.clock_project_PWM(CLK)
f = machine.freq()
assert f % (2 * CLK) == 0, "clk needs an even division: 50 % duty, the RX block samples on both edges"
machine.freq(f, f)                                 # clk_peri on the system PLL: link UART exactly CLK / 16 (else -0.26 %)
link = jspe.Link(1, CLK, baudrate=CLK // 16, tx=Pin(20), rx=Pin(37), cts=Pin(38), flow=UART.CTS, rxbuf=8192)
for g in (25, 26, 27):
    Pin(g, Pin.IN, pull=None)                                 # uio[0:2]: TXP, TXN from the chip, RXD from the Pmod
time.sleep_ms(1)
tt.reset_project(False)
time.sleep_ms(1)
link.sync()
link.load("eth.bin")
eth.erx_cfg(link, RXB, SW, NS, loop=LOOP)
link.op(1)                                         # select another stream than the TX engine's (eth_tx.s host rules)
eth.etx_send(link, FBUF, request)                  # preamble, SFD, padding and FCS added here


def wanted(frame):
    if LOOP:
        return frame[:len(request)] == request
    return frame[12:14] == b"\x08\x06" and frame[20:22] == b"\x00\x02" and frame[28:32] == TARGET


k, frame, t = 0, None, time.ticks_ms()
while frame is None and time.ticks_diff(time.ticks_ms(), t) < 1000:
    slot = eth.erx_recv(link, RXB, SW, NS, k)
    if slot is None:
        continue
    k += 1
    status, data = slot
    if data and status & eth.RX_CRCOK and wanted(data[:-4]):
        frame = data[:-4]
ok = frame is not None
print("sent ARP request for", ".".join(str(b) for b in TARGET))
if ok:
    print("received %d bytes, CRC good:" % len(frame), frame.hex())
print("all ok" if ok else "FAILED", "events", link.events, "notices", link.notes)
