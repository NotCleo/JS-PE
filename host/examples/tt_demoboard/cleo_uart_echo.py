# cleo_uart_echo.py - MicroPython for the RP2350 on the Tiny Tapeout demo board.
# Loads the assembler output of uart_tx.s (engine 0) + uart_rx.s (engine 1) into Cleo over the 3-pin host link
# (H_RX ui_in[3] / H_TX uo_out[4] / H_RDY uo_out[5]) and runs a UART echo with the RP2350's UART0 as the far end.
# Protocol: JS-PE docs/spec/hostif.md, spoken by host/jspe.py. Not run on hardware.
#
# Build on the PC (CLK_HZ and BAUD must match CLK and BAUD below):
#   python sw/jspe_asm.py -D CLK_HZ=50000000 -D BAUD=500000 -D uart_rx.s:RXPIN=1 \
#       docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o uart
# Copy uart.bin and host/jspe.py to the board, then run this file:
#   mpremote cp uart.bin host/jspe.py : + run host/examples/tt_demoboard/cleo_uart_echo.py
# Wiring: none. All ui_in DIP switches OFF. Partner = RP2350 UART0: TX GPIO18 -> ui_in[1], RX GPIO33 <- uo_out[0].
import time
import machine
from machine import Pin, UART
from ttboard.demoboard import DemoBoard
from ttboard.mode import RPMode
import jspe

CLK = 50_000_000            # project clock; 40_000_000 for an Ethernet image (assemble with CLK_HZ=40000000)
BAUD = 500_000              # UART speed of uart_tx.s / uart_rx.s (integer divider at 40, 48 and 50 MHz)
IMAGE = "uart.bin"


# ---- 1. select the project, clock it, hold it in reset --------------------------------------------------------
tt = DemoBoard.get()
if tt.mode != RPMode.ASIC_MANUAL_INPUTS:  # the firmware's default mode drives all of ui_in (host/coldstart.py)
    tt.mode = RPMode.ASIC_MANUAL_INPUTS
tt.shuttle.tt_um_notcleo_jspe.enable()   # name on the shuttle: unconfirmed until the chip exists
tt.reset_project(True)                   # rst_n low
tt.uio_oe_pico.value = 0                 # the RP2350 drives no uio pin
tt.clock_project_PWM(CLK)                # firmware picks sys = k x CLK (100 MHz for 50 and for 25 MHz), PWMs GPIO16
f = machine.freq()
assert f % CLK == 0, "clk is not an exact division of the system clock"
machine.freq(f, f)                       # clk_peri = clk_sys so CLK // 16 is an exact UART baud (else 48 MHz)

# ---- 2. link UART (UART1, CTS on H_RDY) and partner UART (UART0), then release reset ---------------------------
link = jspe.Link(1, CLK, baudrate=CLK // 16, tx=Pin(20), rx=Pin(37), cts=Pin(38), flow=UART.CTS, rxbuf=4096)
partner = UART(0, baudrate=BAUD, tx=Pin(18), rx=Pin(33), rxbuf=1024)
time.sleep_ms(1)                         # H_RX idle high before the chip leaves reset (low = break)
tt.reset_project(False)
time.sleep_ms(1)


def partner_read(n, ms=100):
    got, t = bytearray(), time.ticks_ms()
    while len(got) < n and time.ticks_diff(time.ticks_ms(), t) < ms:
        if partner.any():
            got += partner.read(partner.any())
    return bytes(got)


# ---- 3. load and run ------------------------------------------------------------------------------------------
link.sync()
print("SYNC ok, ID 0x4A10")
link.load(IMAGE)                          # every MEM word is read back
print("loaded", IMAGE, "- engines 0 and 1 running")
time.sleep_ms(2)
if partner.any():                         # TXD was low until its pad was enabled: drop that noise
    partner.read()

msg = b"hello Cleo\n"
link.send(0, msg)                         # host -> E0 (uart_tx) -> uo_out[0] -> UART0 RX
got = partner_read(len(msg))
print("partner got:", got, "ok" if got == msg else "MISMATCH")

line = b"echo me \x1b back\n"
partner.write(line)                       # UART0 TX -> ui_in[1] -> E1 (uart_rx) -> host stream 1
t = time.ticks_ms()
back = b""
while len(back) < len(line) and time.ticks_diff(time.ticks_ms(), t) < 100:
    back += link.recv(1)
print("host got:   ", back, "ok" if back == line else "MISMATCH")

link.send(0, back)                        # echo: what E1 received goes back out of E0
echo = partner_read(len(back))
print("echo back:  ", echo, "ok" if echo == line else "MISMATCH")
print("events", link.events, "notices", link.notes)
