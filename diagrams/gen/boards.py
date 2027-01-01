from dg import D
from build import save


def demo_board():
    # pins: pins.md 2, the firmware's demo board v3 map; script: host/examples/tt_demoboard/cleo_uart_echo.py
    d = D(1096, "UART echo on the demo board: which RP2350 pin meets which Cleo pin",
          "RP2350 on the Tiny Tapeout demo board and Cleo with uart_tx.s and uart_rx.s; not run on a board")
    d.container(12, 34, 340, 480, "RP2350 on the demo board", role="hostbox", dashed=False)
    d.container(560, 34, 524, 480, "Cleo", dashed=False, sub="tt_um_notcleo_jspe")
    d.box(36, 76, 292, 60, "Clock and reset", ["PWM on GPIO16, GPIO14"], role="host")
    d.box(36, 172, 292, 156, "UART1: host link", ["TX GPIO20", "RX GPIO37", "CTS GPIO38"], role="host")
    d.box(36, 372, 292, 118, "UART0: echo partner", ["RX GPIO33", "TX GPIO18"], role="host")
    pin = dict(role="dev", tsize=12, ssize=11, rx=6)
    d.box(580, 84, 130, 44, "clk, rst_n", **pin)
    d.box(580, 176, 130, 40, "H_RX", ["ui_in[3]"], **pin)
    d.box(580, 230, 130, 40, "H_TX", ["uo_out[4]"], **pin)
    d.box(580, 284, 130, 40, "H_RDY", ["uo_out[5]"], **pin)
    d.box(580, 380, 130, 40, "TXD", ["uo_out[0]"], **pin)
    d.box(580, 442, 130, 40, "RXD", ["ui_in[1]"], **pin)
    d.box(840, 172, 180, 156, "Host link", ["jspe_link"], role="cleo")
    d.box(840, 374, 180, 52, "Engine E0", ["uart_tx.s"], role="test")
    d.box(840, 436, 180, 52, "Engine E1", ["uart_rx.s, RXPIN=1"], role="test")

    d.arrow([(328, 106), (578, 106)], "ctl", badges=[(1, 0, "up", 0.5)])
    d.arrow([(328, 196), (578, 196)], "out", badges=[(2, 0, "up", 0.5)])
    d.arrow([(710, 196), (838, 196)], "out")
    d.arrow([(840, 250), (712, 250)], "out")
    d.arrow([(580, 250), (330, 250)], "out", badges=[(3, 0, "up", 0.5)])
    d.arrow([(840, 304), (712, 304)], "ctl")
    d.arrow([(580, 304), (330, 304)], "ctl", badges=[(4, 0, "up", 0.5)])
    d.arrow([(930, 328), (930, 372)], "out", badges=[(5, 0, "right", 0.45)])
    d.arrow([(840, 400), (712, 400)], "ret")
    d.arrow([(580, 400), (330, 400)], "ret", badges=[(6, 0, "up", 0.5)])
    d.arrow([(328, 462), (578, 462)], "ret", badges=[(7, 0, "up", 0.5)])
    d.arrow([(710, 462), (838, 462)], "ret")
    d.arrow([(1020, 462), (1052, 462), (1052, 250), (1022, 250)], "out", badges=[(8, 1, "on", 0.45)])
    d.legend(542, [("ctl", "Control: clock, reset, ready"), ("out", "Host link data"), ("ret", "UART line under test"), ("badge", "Step"),
                   ("role:cleo", "RTL"), ("role:test", "Program")])
    d.steps(588, [(None, [
        (1, "RP2350 → clk, rst_n", "Holds reset while the link UART opens, then releases it; clk is 50 MHz"),
        (2, "UART1 → H_RX", "SYNC, then the image: registers, program words, start"),
        (3, "H_TX → UART1", "The chip's ID, the memory read back, later the bytes of the engines"),
        (4, "H_RDY → UART1", "Low = Cleo can take a data byte"),
        (5, "Host link → Engine E0", "The host selects engine 0 and sends bytes"),
        (6, "TXD → UART0", "uart_tx.s puts each byte on uo_out[0], 8N1"),
        (7, "UART0 → RXD", "The partner sends bytes into ui_in[1]; uart_rx.s receives them"),
        (8, "Engine E1 → Host link", "The bytes go to the host as stream 1. The host sends them again through step 5: that is the echo")])])
    save(d, "01_concepts", "demo_board_echo", bullets=["Not run on a board: the script is checked against the simulator."],
         sources="docs/spec/pins.md section 2, host/examples/tt_demoboard/cleo_uart_echo.py, docs/07_wiring.md section 7.")


def eth_pmod():
    # parts and values: docs/07_wiring.md 8.2 to 8.4
    d = D(1096, "Ethernet Pmod: the analog parts between Cleo and the RJ45 jack",
          "Transmit and receive path of the 10BASE-T Pmod with part numbers and values; designed, not built")
    d.container(12, 34, 134, 390, "Cleo", dashed=False)
    d.container(162, 34, 632, 390, "Ethernet Pmod", role="board", sub="designed, not built")
    d.container(810, 34, 274, 390, "J1 MagJack", role="board", sub="LPJ0011FBNL")
    d.box(24, 86, 110, 60, "TXP, TXN", ["uio[0], uio[1]"], role="cleo")
    d.box(24, 296, 110, 60, "RXD", ["uio[2]"], role="cleo")
    d.box(256, 78, 140, 76, "U4, U5 and U1", ["2 x SN74LVC1G17", "SN74LVC125A"], role="test")
    d.box(452, 86, 120, 60, "R1 to R4", ["15 Ω, 1 per gate"], role="test", ssize=11)
    d.box(636, 86, 130, 60, "C1, C2", ["1 µF per leg"], role="test")
    d.box(176, 196, 120, 60, "R10, R11", ["1 kΩ to GND"], role="test")
    d.box(452, 196, 120, 60, "U3 ESD", ["TPD4E05U06"], role="ext")
    d.box(830, 86, 120, 60, "TX transformer", ["1:1, choke"], role="hip", tsize=13)
    d.box(830, 296, 120, 60, "RX transformer", ["1:1, choke"], role="hip", tsize=13)
    d.box(1000, 86, 72, 270, "RJ45", ["1, 2: TX", "3, 6: RX"], role="hip")
    d.box(646, 296, 120, 60, "R5, R6", ["2 x 49.9 Ω"], role="hip")
    d.box(646, 376, 120, 40, "Bias 1.65 V", ["R7, R8, 1 µF"], role="mem", tsize=12, ssize=11)
    d.box(476, 296, 120, 60, "Rin, Rf, Ra, Rb", ["hysteresis"], role="hip", tsize=13)
    d.box(322, 296, 104, 60, "U2 TLV3501", ["comparator"], role="hip", tsize=13)
    d.box(200, 296, 72, 60, "R9", ["33 Ω"], role="hip")

    d.arrow([(134, 116), (254, 116)], "out", badges=[(1, 0, "up", 0.6)])
    d.arrow([(236, 196), (236, 116)], "line", head=False)
    d.arrow([(396, 116), (450, 116)], "out", badges=[(2, 0, "up", 0.45)])
    d.arrow([(572, 116), (634, 116)], "out", badges=[(3, 0, "up", 0.45)])
    d.arrow([(766, 116), (828, 116)], "out", badges=[(4, 0, "up", 0.45)])
    d.arrow([(950, 116), (998, 116)], "out", badges=[(5, 0, "up", 0.45)])
    d.arrow([(512, 196), (512, 146)], "line", head=False)
    d.arrow([(572, 226), (706, 226), (706, 296)], "line", head=False)
    d.arrow([(1000, 326), (952, 326)], "ret", badges=[(6, 0, "up", 0.45)])
    d.arrow([(830, 326), (768, 326)], "ret", badges=[(7, 0, "up", 0.45)])
    d.arrow([(766, 396), (890, 396), (890, 358)], "ctl", badges=[(8, 0, "up", 0.36)])
    d.arrow([(706, 376), (706, 358)], "ctl")
    d.arrow([(646, 326), (598, 326)], "ret", badges=[(9, 0, "up", 0.45)])
    d.arrow([(476, 326), (428, 326)], "ret", badges=[(10, 0, "up", 0.45)])
    d.arrow([(322, 326), (274, 326)], "ret", badges=[(11, 0, "up", 0.45)])
    d.arrow([(200, 326), (136, 326)], "ret", badges=[(11, 0, "up", 0.4)])
    d.legend(452, [("out", "Transmit"), ("ret", "Receive"), ("ctl", "Bias, no data"), ("line", "Protection, pull-down"), ("badge", "Step")])
    d.steps(498, [
        ("Transmit", [
            (1, "TXP, TXN → U4, U5 → U1", "Two complementary 3.3 V levels. Between frames and link pulses Cleo releases both pins, and R10 and R11 pull them low. The Schmitt buffers U4 and U5 make that slow edge fast enough for the line driver U1"),
            (2, "U1 → R1 to R4", "Two gates in parallel per leg, so the chip's pads carry no line current"),
            (3, "R1 to R4 → C1, C2", "15 Ω each. The resistors set the source resistance and with it the amplitude on the line"),
            (4, "C1, C2 → TX transformer", "No DC: a pin that is stuck cannot short the driver through the winding"),
            (5, "TX transformer → RJ45", "2.45 V peak on the pair at pins 1 and 2 with typical parts; the standard asks for 2.2 to 2.8 V")]),
        ("Receive", [
            (6, "RJ45 → RX transformer", "The partner's signal at pins 3 and 6: 0.585 V peak at least after 100 m, about 2.5 V on a short cable"),
            (7, "RX transformer → R5, R6", "RD+ and RD−, terminated with 100 Ω"),
            (8, "Bias → R5, R6, RX transformer", "1.65 V at the midpoint and the centre tap, so the signal sits in the middle of the supply"),
            (9, "R5, R6 → resistor network", "The network sets the window: high above +400 mV, low below +130 mV"),
            (10, "Resistor network → U2", "Difference of the pair to a logic level"),
            (11, "U2 → R9 → RXD", "3.3 V logic level; Cleo samples it on both edges of 40 MHz")])])
    save(d, "03_protocols", "eth_pmod", bullets=["Nothing here has been built; amplitudes are calculated in docs/07_wiring.md 8.3 and 8.4."],
         sources="docs/07_wiring.md section 8.")
