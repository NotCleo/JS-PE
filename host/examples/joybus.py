# Joybus controller demo (docs/05_demo_new_protocol.md): the chip is the game controller on the console's data line and
# answers every poll by itself; the host only sends a new report when a button or the stick changes. clk = 48 MHz.
# Not run on a board: simulator only (sw/tests/test_trial_joybus.py).
# On the PC: python3 sw/jspe_asm.py -D CLK_HZ=48000000 docs/spec/programs/joybus_dev.s -o joybus
# Copy joybus.bin and host/jspe.py to the board, then: mpremote run host/examples/joybus.py
# Wiring: the console's data line on uio[7] (GPIO32 stays an input) with a pull-up to 3.3 V, and a common ground. The
#   3.3 V of the console and of the board are not joined.
# Prints what the console asked for: the numbers of identify and state commands, unknown commands and broken frames.
import time
import machine
from machine import Pin, UART
from ttboard.demoboard import DemoBoard
from ttboard.mode import RPMode
import jspe

CLK = 48_000_000
BUTTONS = ("A", "B", "Z", "START", "UP", "DOWN", "LEFT", "RIGHT",
           "", "", "L", "R", "C_UP", "C_DOWN", "C_LEFT", "C_RIGHT")         # in the order of the bits on the wire
SENT, IDENTIFIED, UNKNOWN, BROKEN = 1, 2, 3, 4                              # events of joybus_dev.s


def report(pressed, x=0, y=0):     # names from BUTTONS, stick -128..127 (a real one reaches about 80)
    v = 0
    for name in pressed:
        v |= 0x8000 >> BUTTONS.index(name)
    return bytes([v >> 8, v & 255, x & 255, y & 255])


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
time.sleep_ms(1)
tt.reset_project(False)
time.sleep_ms(1)
link.sync()
link.load("joybus.bin")

SHOW = [report([]), report(["A", "Z"], 80, -80), report(["START", "C_RIGHT"], -1, 1)]
MS = 2                                             # how long each report stays; a game polls about every 16 ms
for r in SHOW:
    link.send(0, r)
    time.sleep_ms(MS)

unknown = link.recv(0)                             # the unknown commands themselves
seen = [e[1] for e in link.events]
print("polls answered:", seen.count(SENT), " identify answered:", seen.count(IDENTIFIED))
print("unknown commands:", bytes(unknown), " broken frames:", seen.count(BROKEN))
