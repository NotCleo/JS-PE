from dg import D
from build import save

A = "02_applications"
W = 960
Y0, BH = 60, 104


def row(d, boxes):
    # boxes: (x, w, title, subs, role); returns dict title -> (x, y, w, h)
    return {b[2]: d.box(b[0], Y0, b[1], BH, b[2], b[3], role=b[4], dashed=b[4] == "ext") for b in boxes}


def link(d, a, b, lane, kind, badges=(), both=False):
    # horizontal arrow between two row boxes on lane 0 (upper) or 1 (lower)
    y = Y0 + (34 if lane == 0 else 72)
    ax, aw = a[0], a[2]
    bx, bw = b[0], b[2]
    pts = [(ax + aw, y), (bx - 2, y)] if bx > ax else [(ax, y), (bx + bw + 2, y)]
    d.arrow(pts, kind, both=both, badges=[(n, 0, "up" if lane == 0 else "down") for n in badges])


def finish(d, y, legend, groups, name, bullets, sources):
    d.legend(y, legend)
    d.steps(y + 46, groups)
    save(d, A, name, bullets=bullets, sources=sources)


def driver_test():
    d = D(W, "Testing a driver or firmware with Cleo as the device")
    d.container(255, 24, 490, 160, "TT demo board", role="board")
    B = row(d, [(30, 180, "PC", ["Test script: replies,", "faults, expected traffic"], "host"),
                (270, 200, "RP2350", ["host/jspe.py: load(),", "replies, logging"], "host"),
                (530, 200, "Cleo as the device", ["A target program, e.g.", "i2c_tgt.s or spi_flash.s"], "cleo"),
                (790, 150, "Under test", ["Driver or firmware", "on your MCU or SoC"], "test")])
    pc, rp, cl, dut = B["PC"], B["RP2350"], B["Cleo as the device"], B["Under test"]
    link(d, pc, rp, 0, "out", [1])
    link(d, rp, cl, 0, "out", [2])
    link(d, dut, cl, 0, "out", [3])
    link(d, cl, dut, 1, "ret", [4])
    link(d, cl, rp, 1, "ret", [5])
    link(d, rp, pc, 1, "ret", [6])
    finish(d, 224, [("out", "Load, request"), ("ret", "Reply, log"), ("role:cleo", "Cleo"), ("role:test", "Under test"), ("badge", "Step")],
           [("Setup", [(1, "PC → RP2350", "Copy the image and the test script: the device's registers, replies and faults"),
                       (2, "RP2350 → Cleo", "load(): the device program, its pads (open drain where the bus needs it) and any reply table in memory")]),
            ("Run", [(3, "Under test → Cleo", "The driver starts a transaction: read a register, a flash command, an AT command, a CAN frame, a USB token"),
                     (4, "Cleo → Under test", "Cleo answers in the protocol's timing, from its table in memory or with bytes the script sends"),
                     (5, "Cleo → RP2350", "What the driver sent: addresses, data bytes, events"),
                     (6, "RP2350 → PC", "The script checks the transaction and what the driver did with the reply")]),
            ("Note", [("i", "Example setup", "JS-PE runs these target programs against bus models in simulation (ISS, RTL). On the Arty S7-25 board Cleo's own SPI and I2C targets answered Cleo's own controllers. No customer driver has been tested against Cleo.")])],
           "driver_test",
           ["I2C sensor: load i2c_tgt.s, or i2c_regs.s for a register map, at the sensor's address; the script sets the register values; check that the driver reads the right registers and converts the values.",
            "SPI flash: load spi_flash.s with its array in Cleo's memory; check the driver's command sequence (read, page program, erase, status polling).",
            "UART modem or GPS: load uart_tx.s and uart_rx.s; the script answers AT commands or streams NMEA sentences; check parsing and timeouts.",
            "CAN node: load can2b.s; the script sends and answers frames; check the driver's filters, retries and error handling.",
            "USB HID: load usb_ls.s; the RP2350 builds the descriptors and reports; check enumeration and report handling on the host.",
            "Example setup: JS-PE tests these programs against bus models in simulation, not against a real driver."],
           "docs/PROGRAMS.md, docs/PROGRAMS_BY_PROTOCOL.md, docs/FPGA_MANUAL_ARTY_S7.md (tested on a board)")


def bus_monitor():
    d = D(W, "Bus monitor: Cleo listens and never drives")
    d.container(20, 24, 920, 150, "Bus under observation", role="board")
    d.box(40, 60, 200, 96, "Controller", ["MCU, SoC or PC"], role="dev")
    d.box(720, 60, 200, 96, "Target", ["Sensor, flash or device"], role="dev")
    d.arrow([(242, 108), (718, 108)], "line", both=True, badges=[(2, 0, "up", 0.3)])
    d.text(480, 96, "Bus lines", 12, anchor="middle")
    d.box(370, 210, 240, 104, "Cleo as a monitor", ["i2c_mon.s, spi_mon.s, uart_mon.s,", "usb_sniff.s or can2b.s LISTEN=1", "every pad enable = 0"], role="cleo")
    d.box(720, 210, 200, 104, "RP2350 + PC", ["host/monitor.py decodes", "and logs"], role="host")
    d.arrow([(490, 108), (490, 208)], "line", badges=[(3, 0, "left", 0.85)])
    d.arrow([(720, 240), (612, 240)], "ctl", badges=[(1, 0, "up")])
    d.arrow([(610, 284), (718, 284)], "ret", badges=[(4, 0, "down")])
    finish(d, 354, [("line", "Bus lines"), ("ctl", "Load"), ("ret", "Bytes and events"), ("role:cleo", "Cleo"), ("badge", "Step")],
           [("Setup", [(1, "RP2350 → Cleo", "Load a monitor program: it has no pad setting, so every pad stays enable = 0 and Cleo cannot drive the bus")]),
            ("Run", [(2, "Controller ↔ Target", "They talk as usual"),
                     (3, "Bus → Cleo", "The lines reach input pads; after the 2-FF synchronizer the engine decodes them"),
                     (4, "Cleo → RP2350", "Bytes plus events: START, STOP, NACK, CRC verdict, LOST when bytes were dropped")]),
            ("Note", [("i", "Rates", "Simulation figures: i2c_mon 400 kHz and 1 MHz; spi_mon SCK 12.5 MHz (bench figure ≤ 8 MHz until measured); uart_mon 2.63 Mbaud with TS=0; usb_sniff 1.5 Mbit/s; can2b LISTEN=1 at 1 Mbit/s."),
                      ("i", "Example setup", "Monitors run in simulation only (ISS; spi_mon, usb_sniff and can2b LISTEN=1 also at RTL). None has watched a real bus.")])],
           "bus_monitor",
           ["Pick the program for the bus: i2c_mon.s, spi_mon.s (MOSI and MISO on two engines), uart_mon.s (both directions on two engines), usb_sniff.s, or can2b.s with LISTEN=1 (FD=1 for a CAN FD monitor).",
            "Wire the bus lines to the input pads named in the program header.",
            "The image sets no pad enable, so Cleo cannot drive any pad: it is safe on a live bus (docs/spec/PINS.md 3.8).",
            "Read bytes and events from the engine's stream; host/monitor.py splits and decodes them.",
            "uart_mon.s with TS=1 or TS=2 adds timestamps; i2c_mon.s reports long SCL low phases (clock stretching).",
            "Example setup: the monitors are tested in simulation only."],
           "program headers of i2c_mon.s, spi_mon.s, uart_mon.s, usb_sniff.s, can2b.s; docs/PROGRAMS.md; docs/spec/PINS.md 3.8")




def protocol_bridge():
    d = D(W, "Protocol bridge: two engines, the data never passes through the host")
    d.box(380, 24, 200, 70, "RP2350 + PC", ["Loads the image, reads events"], role="host")
    d.container(200, 140, 570, 270, "Cleo chip", role="chip")
    d.box(20, 190, 130, 96, "UART sender", ["Module or MCU"], role="dev")
    e1 = d.box(225, 190, 170, 96, "E1 · UART RX", ["bridge_uart_spi.s", "8N1 receiver"], role="cleo")
    d.box(415, 300, 140, 76, "Ring in memory", ["words 480–511", "bit 15 = 1: free"], role="mem")
    d.box(575, 190, 170, 96, "E0 · SPI controller", ["Mode 0, MSB first", "one byte per CS"], role="cleo")
    d.box(810, 190, 130, 96, "SPI target", ["Display, DAC", "or flash"], role="dev")
    d.arrow([(485, 94), (485, 298)], "ctl", badges=[(1, 0, "left", 0.6)])
    d.arrow([(150, 238), (223, 238)], "out", badges=[(2, 0, "up", 0.3)])
    d.arrow([(310, 286), (310, 338), (413, 338)], "mem", badges=[(3, 0, "left")])
    d.arrow([(555, 338), (660, 338), (660, 288)], "mem", badges=[(4, 1, "right")])
    d.arrow([(745, 238), (808, 238)], "out", badges=[(5, 0, "up", 0.75)])
    d.arrow([(360, 190), (360, 59), (378, 59)], "ret", badges=[(6, 0, "left", 0.5)])
    finish(d, 450, [("ctl", "Load"), ("out", "Data on the wire"), ("mem", "Memory"), ("ret", "Events only"), ("role:cleo", "Cleo"), ("badge", "Step")],
           [("Setup", [(1, "RP2350 → Cleo", "load() the image: both engines, the pads and the ring, every slot marked free (bit 15 = 1); then RUN")]),
            ("Run", [(2, "UART sender → E1", "Bytes arrive on RXD (ui_in[7])"),
                     (3, "E1 → Ring", "Each byte is written into the next slot; a byte (bit 15 = 0) marks the slot full"),
                     (4, "Ring → E0", "E0 reads the slot, marks it free again and starts the transfer"),
                     (5, "E0 → SPI target", "SCK uio[3], CS uio[0], MOSI uio[1]: one byte per CS"),
                     (6, "E1 → RP2350", "Only events: 1 framing error (byte still forwarded), 2 overrun (byte dropped)")]),
            ("Note", [("i", "Rates", "UART in up to 3.57 Mbaud (UBIT 14) with no byte lost when the SPI side keeps up (SPI BIT ≤ 6 at CSDLY 16)."),
                      ("i", "Second bridge", "bridge_i2c_uart.s: I2C target writes (E0) → one mailbox word 479 → UART TX (E1); SCL is held low until the mailbox is empty; 38.8 kB/s at I2C 400 kHz; reads are NACKed."),
                      ("i", "Example setup", "Both bridges are tested in simulation (ISS, RTL in lockstep); not on hardware.")])],
           "protocol_bridge",
           ["Use it when two parts speak different buses and you do not want a CPU in between: the RP2350 only loads the image and reads error events.",
            "bridge_uart_spi.s: a UART stream (E1) becomes SPI writes (E0), buffered in a 32-slot ring in program memory (words 480–511).",
            "bridge_i2c_uart.s: an I2C controller writes to Cleo's target address (E0) and every byte goes out on UART TX (E1) through a one-word mailbox; SCL stretching is the back-pressure.",
            "Pick the rates so the output side keeps up: the program headers give the sustained limits and when the first byte is dropped.",
            "host/examples/bridge.py shows both; scenarios/bridge_uart_spi.yaml runs the UART → SPI bridge.",
            "Example setup: tested in simulation only."],
           "program headers of bridge_uart_spi.s and bridge_i2c_uart.s; docs/spec/MEMMAP.md; docs/PROGRAMS.md rows 11, 12")


def fault_testing():
    d = D(W, "Fault and robustness testing with -D FAULTS=1")
    d.container(420, 44, 520, 270, "Cleo chip", role="chip")
    d.box(20, 80, 150, 96, "PC", ["host/fault.py:", "seeded campaign"], role="host")
    d.box(220, 80, 150, 96, "RP2350", ["Writes fault words,", "logs events"], role="host")
    d.box(445, 80, 200, 96, "Engine, FAULTS=1", ["uart_tx.s, i2c_tgt.s,", "spi_tgt.s or can.s"], role="cleo")
    d.box(445, 216, 200, 76, "Fault word", ["FAULT_W + engine,", "words 475–478"], role="mem")
    d.box(720, 80, 200, 96, "Receiver", ["In the shipped campaign:", "uart_rx on E1 via a jumper"], role="test")
    d.arrow([(170, 114), (218, 114)], "out", badges=[(1, 0, "up")])
    d.arrow([(370, 114), (443, 114)], "out", badges=[(2, 0, "up", 0.27)])
    d.arrow([(295, 176), (295, 254), (443, 254)], "mem", badges=[(3, 0, "left")])
    d.arrow([(545, 216), (545, 178)], "mem", badges=[(4, 0, "right")])
    d.arrow([(645, 128), (718, 128)], "out", badges=[(5, 0, "up", 0.5)])
    d.arrow([(820, 80), (820, 22), (330, 22), (330, 78)], "ret", badges=[(6, 1, "on", 0.3)])
    finish(d, 354, [("out", "Load, wire"), ("mem", "Fault word"), ("ret", "Events"), ("role:test", "Receiver"), ("badge", "Step")],
           [("Setup", [(1, "PC → RP2350", "Copy the FAULTS=1 image and the campaign: the same seed gives the same campaign"),
                       (2, "RP2350 → Engine", "load() the base program built with -D FAULTS=1 (512-word build), then RUN")]),
            ("Run", [(3, "RP2350 → Fault word", "Between transactions WRMEM one word: ARMED, TYPE, POS (which byte), ARG (length, mask or count)"),
                     (4, "Fault word → Engine", "Read once per transaction (UART each start bit, I2C each ACK slot, SPI after CS falls, CAN at frame pull); cleared when done"),
                     (5, "Engine → Receiver", "The fault on the wire: parity, stop bit or break (uart_tx); NACK, stretch, no ACK, SDA low (i2c_tgt); flipped or slipped bits (spi_tgt); CRC error (can)"),
                     (6, "Receiver → RP2350", "The receiver's bytes and events, on its engine's stream; the script checks each fault shows up once, at its byte (shipped campaign: parity → event 2, stop 0 → event 1, break → 0x00 + event 1)")]),
            ("Note", [("i", "Cost", "Larger; UART ≤ 1.08 Mbaud and SPI ≤ 1 MHz; I2C ACKs stretched ≈ 40 clk; CAN rates unchanged."),
                      ("i", "Hot-unplug", "No program change: set a pad's enable to 0 (formally proven)."),
                      ("i", "Example setup", "Tested in simulation (ISS; the UART faults also RTL in lockstep); not run against a real device.")])],
           "fault_testing",
           ["Build the device program with -D FAULTS=1: uart_tx.s, i2c_tgt.s, spi_tgt.s or can.s. Each engine gets one fault word at FAULT_W + engine.",
            "Arm a fault between transactions: TYPE, the byte POS it hits and ARG; the program clears the word once the fault fired.",
            "Corrupted bits: a wrong parity or stop bit or a break (uart_tx), an XOR mask or a bit slip on a response byte (spi_tgt), a CRC error (can).",
            "Bus faults: NACK, longer SCL stretch, an ignored address, SDA held low (i2c_tgt); hot-unplug by setting a pad's enable to 0.",
            "Repeatable campaigns: host/fault.py with a seed; scenarios/fault_campaign_uart.yaml expects every fault to show up exactly once.",
            "Example setup: tested in simulation only."],
           "docs/spec/programs/fault_design.md; host/fault.py; scenarios/fault_campaign_uart.yaml; docs/PROGRAMS_BY_PROTOCOL.md (fault injection row)")


def hil_ci():
    d = D(W, "Scenario files: one YAML, run on ISS and RTL in CI, board plan ready")
    d.box(20, 150, 170, 96, "Scenario YAML", ["Programs, -D, engines,", "pins, stimulus, expect"], role="mem")
    d.box(230, 144, 160, 110, "host/scenario.py", ["Conflict check before", "anything is loaded"], role="host", title_dy=42)
    d.badge(248, 160, 2)
    d.box(450, 40, 220, 96, "ISS backend", ["sw/jspe_iss.py and models", "make scenario S=…"], role="cleo")
    d.box(450, 150, 220, 96, "RTL backend", ["cocotb, lockstep with the", "ISS over the real link"], role="cleo")
    d.box(450, 260, 220, 96, "Board plan", ["JSON plan and .bin for", "host/scenario_board.py"], role="ghost", dashed=True)
    d.box(730, 150, 200, 96, "PASS / FAIL", ["Streams, events, pad", "waveforms, partners"], role="test")
    d.arrow([(190, 198), (228, 198)], "mem", badges=[(1, 0, "up")])
    d.arrow([(390, 170), (420, 170), (420, 88), (448, 88)], "out", badges=[(3, 1, "left")])
    d.arrow([(390, 198), (448, 198)], "out", badges=[(4, 0, "on", 0.3)])
    d.arrow([(390, 226), (420, 226), (420, 308), (448, 308)], "out", badges=[(5, 1, "left")])
    d.arrow([(670, 88), (700, 88), (700, 170), (728, 170)], "ret", badges=[(6, 1, "right")])
    d.arrow([(670, 198), (728, 198)], "ret")
    d.arrow([(670, 308), (700, 308), (700, 226), (728, 226)], "ret", opacity=0.3)
    finish(d, 396, [("mem", "Files"), ("out", "Run"), ("ret", "Result"), ("role:ghost", "Not run on hardware"), ("badge", "Step")],
           [("Check", [(1, "YAML → scenario.py", "One file names the programs and -D options, engines, driven pins, stimulus and the expected results with tolerances"),
                       (2, "Inside scenario.py", "Rejects conflicts first: an engine, pad or memory region claimed twice, a chip-driven pad also driven from outside, link pads, slot maps that disagree, two LFSR users, a CLK_HZ mismatch")]),
            ("Run", [(3, "scenario.py → ISS", "make scenario S=scenarios/<name>.yaml (default backend)"),
                     (4, "scenario.py → RTL", "BACKEND=rtl for scenarios that list it (uart_echo, can_uart); CI runs all 7 on the ISS and uart_echo on the RTL"),
                     (5, "scenario.py → Board plan", "BACKEND=board writes a JSON plan and the .bin for host/scenario_board.py on the RP2350"),
                     (6, "Backends → report", "Streams, events, pad waveforms and partner verdicts against the expectations: PASS or FAIL")]),
            ("Note", [("i", "Example setup", "ISS and RTL backends run in this repository; the board plan has not run on hardware."),
                      ("i", "See also", "Verification diagram 21 (scenario runner) is the verification view of the same runner, with its tests.")])],
           "hil_ci",
           ["Write one YAML per test: programs and -D options, engines, the pins the RP2350 or a Pmod drives, stimulus (host writes, faults, a seeded campaign, partner models) and what to expect.",
            "The runner rejects a broken setup before loading anything, for example a pad with two owners or a clock mismatch.",
            "make scenario S=scenarios/<name>.yaml runs it on the ISS; BACKEND=rtl runs the RTL in lockstep with the ISS for scenarios that list rtl (uart_echo, can_uart).",
            "BACKEND=board writes a JSON plan and the .bin for host/scenario_board.py, so the same file can drive a bench with a TT demo board (example setup: not run on hardware).",
            "Seven scenarios ship in scenarios/: uart_echo, can_uart, bridge_uart_spi, fault_campaign_uart, meter, uart_monitor, usb_enum.",
            "The verification view of the same runner, with its tests and the board backend's limits: [diagram 21, scenario runner](04_verification/v21_scenario.light.svg)."],
           "docs/HOST_INTERFACE.md section 10; docs/spec/scenario_design.md; host/scenario.py; scenarios/")


def build_all():
    driver_test()
    bus_monitor()
    protocol_bridge()
    fault_testing()
    hil_ci()
