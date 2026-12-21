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


def build_all():
    driver_test()
    bus_monitor()
