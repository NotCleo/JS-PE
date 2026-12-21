from dg import D, tw
from build import save
from frame import cleo_frame, W as FW, STD_LEGEND

C = "01_concepts"
U = "02_use_cases"
HW = 920


def four_cases():
    d = D(HW, "When Cleo helps: hard IP and physical interface present or missing")
    x0, cw, gap = 250, 320, 20
    xs = [x0, x0 + cw + gap]
    d.box(xs[0], 30, cw, 50, "Hard IP present", ["The chip has a block for this protocol"], role="host")
    d.box(xs[1], 30, cw, 50, "Hard IP missing", ["No block for this protocol"], role="host")
    ys = [100, 250]
    d.box(30, ys[0], 200, 130, "Physical interface", ["present", "transceiver, magnetics,", "or plain logic wires"], role="host")
    d.box(30, ys[1], 200, 130, "Physical interface", ["missing", "no transceiver or", "connector on the board"], role="host")
    cells = [
        (0, 0, "Case 1 · nothing needed", ["Use the hard IP and its driver", "Cleo: not needed"], "dev", False),
        (1, 0, "Case 3 · Cleo fills the IP", ["Program replaces the missing block", "Without Cleo: bit-bang a CPU core"], "cleo", False),
        (0, 1, "Case 2 · add a breakout", ["Transceiver Pmod to the IP's pins", "Cleo: not needed (no analog)"], "dev", False),
        (1, 1, "Case 4 · Cleo + breakout", ["Pmod adds the line parts only", "eth_tx.s sends frames from memory;", "jspe_eth_rx decodes, checks CRC-32"], "cleo", False),
    ]
    for cx, cy, t, subs, role, dash in cells:
        d.box(xs[cx], ys[cy], cw, 130, t, subs, role=role, dashed=dash)
        d.badge(xs[cx] + 18, ys[cy] + 18, int(t[5]))
    d.legend(410, [("role:cleo", "Cleo is the answer"), ("role:dev", "Cleo not needed")])
    d.steps(456, [(None, [
        (1, "Case 1", "Ideal: the board already has the IP and the line parts"),
        (2, "Case 2", "A breakout PCB adds the transceiver; GPIOs are routed to the existing IP"),
        (3, "Case 3", "Line parts exist (or the protocol is plain 3.3 V logic) but no IP: Cleo loads a program instead of a CPU core bit-banging"),
        (4, "Case 4", "Worst case: breakout for the analog part plus Cleo for the digital part, e.g. 10BASE-T: the Pmod carries the MagJack, line driver and comparator")])])
    save(d, C, "four_cases")


def hard_ip(kind):
    titles = {"setup": "Hard IP: mode setup", "tx": "Hard IP: transmit", "rx": "Hard IP: receive"}
    d = D(HW, titles[kind])
    d.container(30, 30, 600, 360, "Your chip (SoC)")
    d.box(60, 70, 200, 76, "CPU", ["Runs the driver"], role="test")
    d.box(60, 290, 200, 76, "DDR", ["Data buffers, descriptors"], role="mem")
    d.box(400, 150, 200, 210, "Hard IP", ["Config registers", "TX / RX FIFOs", "Clock divider", "Shift register + FSM",
                                          "DMA engine", "Interrupt logic"], role="hip")
    d.box(660, 200, 120, 100, "PHY", ["Physical interface", "Line levels"], role="dev")
    d.box(810, 200, 90, 100, "Device", ["Sensor, NIC"], role="dev")
    act = {
        "setup": {"cpu2ip", "cpu2ddr", "ip2phy", "phy2ip", "phy2dev", "dev2phy"},
        "tx": {"cpu2ip", "irq", "cpu2ddr", "ddr2ip", "ip2ddr", "ip2phy", "phy2dev"},
        "rx": {"cpu2ip", "irq", "cpu2ddr", "ddr2cpu", "ip2ddr", "phy2ip", "dev2phy"},
    }[kind]
    B = {
        "setup": {"cpu2ip": [(2, 0, "up", 0.3), (3, 0, "up", 0.5), (5, 0, "up", 0.7)], "cpu2ddr": [(4, 0, "left")],
                  "ip2phy": [(6, 0, "up")], "phy2dev": [(6, 0, "up")]},
        "tx": {"cpu2ddr": [(1, 0, "left")], "cpu2ip": [(2, 0, "down", 0.4)], "ddr2ip": [(3, 0, "up")], "ip2phy": [(5, 0, "up")],
               "phy2dev": [(6, 0, "up")], "irq": [(7, 1, "up", 0.4)], "ip2ddr": [(7, 0, "down")]},
        "rx": {"cpu2ddr": [(1, 0, "left")], "dev2phy": [(2, 0, "down")], "phy2ip": [(3, 0, "down")], "ip2ddr": [(5, 0, "down")],
               "irq": [(6, 1, "up", 0.4)], "cpu2ip": [(7, 0, "down", 0.4)], "ddr2cpu": [(7, 0, "right")]},
    }[kind]
    paths = {
        "cpu2ip": ([(260, 118), (450, 118), (450, 148)], "ctl"),
        "irq": ([(560, 150), (560, 88), (262, 88)], "ctl"),
        "cpu2ddr": ([(110, 146), (110, 288)], "mem"),
        "ddr2cpu": ([(210, 290), (210, 148)], "mem"),
        "ddr2ip": ([(260, 315), (398, 315)], "mem"),
        "ip2ddr": ([(400, 345), (262, 345)], "mem"),
        "ip2phy": ([(600, 235), (658, 235)], "out"),
        "phy2ip": ([(660, 270), (602, 270)], "ret"),
        "phy2dev": ([(780, 235), (808, 235)], "out"),
        "dev2phy": ([(810, 270), (782, 270)], "ret"),
    }
    for k, (pts, kd) in paths.items():
        d.arrow(pts, kd, opacity=1 if k in act else 0.18, badges=B.get(k, []))
    if kind == "setup":
        d.badge(76, 84, 1)
    elif kind == "tx":
        d.badge(418, 168, 4)
        d.badge(76, 84, 8)
    else:
        d.badge(418, 168, 4)
        d.badge(76, 84, 8)
    d.legend(420, [("ctl", "Control: registers, interrupt"), ("mem", "Memory, DMA"), ("out", "Bits out"),
                   ("ret", "Bits in"), ("badge", "Step")])
    S = {
        "setup": [(None, [
            (1, "Inside CPU", "Boot runs the IP's driver"),
            (2, "CPU → Hard IP", "Write the mode into config registers: speed, data bits, parity, bit order, controller or target"),
            (3, "CPU → Hard IP", "Set interrupt enables and FIFO thresholds"),
            (4, "CPU → DDR", "Big IPs only: build the buffer-descriptor list in DDR, then write its address into the IP"),
            (5, "CPU → Hard IP", "Set the enable bit; the IP is now live"),
            (6, "IP ↔ PHY ↔ Device", "Optional: link negotiation (Ethernet auto-negotiation, USB speed detect)")])],
        "tx": [(None, [
            (1, "CPU → DDR", "The application builds the data to send"),
            (2, "CPU → Hard IP", "Small IP: write bytes into the TX FIFO. Big IP: write a descriptor in DDR, then ring the doorbell register"),
            (3, "DDR → Hard IP", "Big IP only: DMA fetches the bytes into the TX FIFO"),
            (4, "Inside Hard IP", "The FSM adds framing (start/stop, parity, preamble, CRC), orders the bits, times each one with the clock divider"),
            (5, "Hard IP → PHY", "Logic-level bits, one per bit period"),
            (6, "PHY → Device", "Converted to line levels (differential, through magnetics, ...)"),
            (7, "Hard IP → CPU / DDR", "Interrupt: FIFO low or frame done; a big IP also writes the done status into the descriptor"),
            (8, "Inside CPU", "Refill the FIFO or free the buffer, then repeat from 1")])],
        "rx": [(None, [
            (1, "CPU → DDR", "Big IP: place empty buffers and descriptors first (a small IP skips this)"),
            (2, "Device → PHY", "The device drives the line, whenever it wants"),
            (3, "PHY → Hard IP", "Line levels become logic 0 and 1"),
            (4, "Inside Hard IP", "Detect the frame start, sample each bit mid-period, deserialize in the set bit order, check parity or CRC, strip the framing"),
            (5, "Hard IP → DDR", "Small IP: the byte lands in the RX FIFO. Big IP: DMA writes data plus length and error status into the buffer"),
            (6, "Hard IP → CPU", "Interrupt: data ready, frame received or error (or the CPU polls status)"),
            (7, "CPU ← IP / DDR", "The CPU reads the RX FIFO register (small IP) or the buffer in DDR (big IP)"),
            (8, "Inside CPU", "Process the data, hand the empty buffer back to the IP")])],
    }[kind]
    d.steps(466, S)
    save(d, C, f"hard_ip_{kind}")


def cleo_case(case):
    title = {"a": "Case 3: hard IP missing, physical interface present — Cleo fills the IP",
             "b": "Case 4: hard IP and physical interface missing — Cleo plus a breakout Pmod"}[case]
    d = D(HW, title)
    d.container(30, 30, 610, 370, "TT demo board")
    d.container(50, 60, 240, 320, "Host (RP2350)", role="hostbox", dashed=False)
    d.box(70, 100, 200, 84, "RP2350 core", ["MicroPython + jspe.py"], role="host")
    d.box(70, 284, 200, 76, "On-chip SRAM", ["Data buffers"], role="mem")
    d.box(370, 110, 230, 230, "Cleo", ["Program memory 512 × 16", "4 engines E0–E3", "Host link, 3 pins",
                                       "Protocol pads: ui, uo, uio"], role="cleo", title_dy=30)
    d.arrow([(270, 118), (378, 118)], "out", badges=[(1, 0, "up", 0.3), (3, 0, "up", 0.7)])
    d.arrow([(380, 152), (272, 152)], "ret", badges=[(10, 0, "up", 0.5)])
    d.arrow([(380, 176), (272, 176)], "ctl")
    d.arrow([(120, 184), (120, 282)], "mem", badges=[(11, 0, "left")])
    d.arrow([(220, 284), (220, 186)], "mem", badges=[(2, 0, "right")])
    d.badge(450, 312, 4)
    d.badge(520, 312, 9)
    if case == "a":
        d.box(670, 185, 120, 110, "PHY", ["Physical interface", "already there"], role="dev")
    else:
        d.box(670, 185, 120, 110, "Breakout", ["Pmod", "you add it"], role="ext", dashed=True)
        d.badge(730, 316, 0)
    d.box(830, 185, 76, 110, "Device", ["Target"], role="dev")
    d.arrow([(600, 222), (668, 222)], "out", badges=[(5, 0, "up")])
    d.arrow([(670, 262), (602, 262)], "ret", badges=[(8, 0, "down")])
    d.arrow([(790, 222), (828, 222)], "out", badges=[(6, 0, "up")])
    d.arrow([(830, 262), (792, 262)], "ret", badges=[(7, 0, "down")])
    leg = [("out", "Host link and data out"), ("ret", "Data back"), ("ctl", "H_RDY flow control"), ("mem", "Memory access")]
    if case == "b":
        leg.append(("role:ext", "Added part"))
    d.legend(430, leg)
    g = []
    if case == "b":
        g.append(("Hardware setup (once)", [(0, "Breakout → Pmod header", "Plug in the breakout carrying only line parts, e.g. MagJack, line driver and comparator for 10BASE-T")]))
    ex = "e.g. 10BASE-T: eth_tx.s and the jspe_eth_rx registers" if case == "b" else "the program is the mode"
    g += [("Mode setup (once)", [(1, "Core → Cleo", f"Load the protocol program and its parameters into Cleo's program memory; {ex}")]),
          ("Transmit", [
              (2, "SRAM → core", "The core fetches the bytes to send"),
              (3, "Core → Cleo", "The frame goes over the host link (H_RX) into program memory (WRMEM)" if case == "b" else "Bytes go over the host link (H_RX), paced by H_RDY"),
              (4, "Inside Cleo", "eth_tx.s sends the frame from memory (feeder): preamble and SFD from the program, then the Manchester-coded bytes; the FCS is in the frame" if case == "b" else "An engine frames, orders and times each bit as the program says"),
              (5, "Cleo → " + ("Breakout" if case == "b" else "PHY"), "Logic-level bits on the protocol pads, through the Pmod header"),
              (6, ("Breakout" if case == "b" else "PHY") + " → Device", "Magnetics couple the signal onto the cable" if case == "b" else "The existing interface converts to line levels")]),
          ("Receive", [
              (7, "Device → " + ("Breakout" if case == "b" else "PHY"), "The device drives the line"),
              (8, ("Breakout" if case == "b" else "PHY") + " → Cleo", "Logic-level bits arrive on the protocol pads"),
              (9, "Inside Cleo", "The jspe_eth_rx hardware block decodes Manchester, finds the SFD, checks CRC-32 and writes the frame into a memory ring" if case == "b" else "An engine detects the start, samples, deserializes, checks parity or CRC"),
              (10, "Cleo → core", "The core reads the frame from the ring (RDMEM) over H_TX" if case == "b" else "Clean bytes come back over the host link (H_TX)"),
              (11, "Core → SRAM", "Stored; the core never handled a single bit")])]
    d.steps(476, g)
    save(d, C, f"cleo_case_{case}")


GEN_ENG = [dict(name="Engine E0", prog="your_protocol.s", lines=["Guarded instructions:", "wait for event, act in that clock"])]
GEN_PADS = [dict(sig="OUT", pad="uio[1]", dir="out", eng=0, kind="out"), dict(sig="CLK", pad="uio[3]", dir="out", eng=0, kind="ctl"),
            dict(sig="IN", pad="uio[2]", dir="in", eng=0, kind="ret")]
MEM_LEG = [("ctl", "Control"), ("out", "Outgoing data"), ("ret", "Returning data"), ("mem", "Memory traffic"), ("badge", "Step")]


def cleo_general(kind):
    titles = {"load": "Cleo: how a protocol program is loaded and started",
              "tx": "Cleo: transmit path inside the chip", "rx": "Cleo: receive path inside the chip"}
    d = D(FW, titles[kind])
    tgt = ("Device", ["Any protocol partner"], "dev")
    if kind == "load":
        b = {"usb": [(1, 0)], "h_rx": [(2, 0, "left", 0.3), (4, 0, "left", 0.75)], "h_tx": [(3, 0, "right", 0.4), (7, 0, "right", 0.8)],
             "ctl_pad": [(5, 1, "on", 0.62), (9, 1, "on", 0.8)], "l2a": [(6, 0, "up")], "a2m": [(6, 0, "up")], "m2a": [(7, 0, "down")],
             "ctl_eng": [(8, 1, "on", 0.45), (10, 1, "on", 0.7)], "freq": [(11, 0, "left")], "fetch": [(11, 0, "right")]}
        faded = {"rx0", "rxe0", "tx0", "txl0", "pe:OUT", "pe:CLK", "pe:IN", "px:OUT", "px:CLK", "px:IN"}
        steps = [("Load and start (host/jspe.py load())", [
            (1, "PC → RP2350", "Assemble with sw/jspe_asm.py into a .bin image; copy it and the host script to the RP2350"),
            (2, "RP2350 → Host link", "Bring-up: clock from tt.clock_project_PWM, reset released, then SYNC"),
            (3, "Host link → RP2350", "Reply ESC 0xC4 + ID 0x4A10: the link works"),
            (4, "RP2350 → Host link", "Replay the image records: CLK check, then STOP and RST of the image's engines"),
            (5, "Host link → Pads", "REG records: SLOTMAP, input filters, PAD owner / mode with enable = 0"),
            (6, "Host link → Arbiter → Memory", "MEM records: WRMEM in chunks of up to 256 words, written in free slots"),
            (7, "Memory → Host link → RP2350", "RDMEM read-back and compare; a mismatch stops the load"),
            (8, "Host link → Engine", "EXEC injects the init instructions and jmp entry into the stopped engine"),
            (9, "Host link → Pads", "PAD records again, now with enable = 1: no pad drives a wrong level during setup"),
            (10, "Host link → Engine", "RUN mask: every engine in the mask starts in the same clock"),
            (11, "Engine ↔ Arbiter ↔ Memory", "The engine fetches its next instruction in its own slot; one prefetch word, jumps folded")])]
    elif kind == "tx":
        b = {"h_rx": [(1, 0, "left", 0.6)], "rx0": [(2, 0)], "rxe0": [(3, 0)], "fetch": [(4, 0, "right")],
             "pe:OUT": [(5, 0, "on")], "pe:CLK": [(5, 0, "on")], "px:OUT": [(6, 0, "left", 0.72)], "h_rdy": [(7, 0, "right")]}
        faded = {"usb", "h_tx", "ctl_pad", "ctl_eng", "tx0", "txl0", "pe:IN", "px:IN", "l2a", "a2m", "m2a"}
        steps = [("Transmit", [
            (1, "RP2350 → Host link", "Stream bytes after SEL e; 0x1B is escaped"),
            (2, "Host link → RX FIFO E0", "Each byte enters the engine's 4-entry FIFO"),
            (3, "RX FIFO → Engine E0", "pull, or auto-pull at the word boundary in the same clock as the last bit"),
            (4, "Memory → Engine E0", "The next guarded instruction is already armed (prefetch)"),
            (5, "Engine E0 → Pads", "When the guard fires (timer tock, edge, FIFO level) the pin changes in that clock; follow mode copies the shifter's out bit every clock"),
            (6, "Pads → Device", "Registered output flip-flop to the pad; timer events reach the pad cycle-exact"),
            (7, "Host link → RP2350", "H_RDY goes high when the FIFO is nearly full; the host UART's CTS stops within one byte")])]
    else:
        b = {"px:IN": [(1, 0, "left", 0.72)], "pe:IN": [(2, 0, "on")], "fetch": [(3, 0, "right")], "tx0": [(4, 0, "down")],
             "txl0": [(5, 0, "down")], "h_tx": [(6, 0, "right", 0.6)]}
        faded = {"usb", "h_rx", "h_rdy", "ctl_pad", "ctl_eng", "rx0", "rxe0", "pe:OUT", "pe:CLK", "px:OUT", "px:CLK", "l2a", "a2m", "m2a"}
        steps = [("Receive", [
            (1, "Device → Pads", "The device drives the line whenever it wants"),
            (2, "Pads → Engine E0", "2-FF synchronizer (+ optional 3-sample filter); an edge is latched even while the engine is busy"),
            (3, "Inside Engine E0", "The armed guard fires 3–4 clk after the pad edge: start the bit timer, sample mid-bit, shift into S"),
            (4, "Engine E0 → TX FIFO", "At the word boundary the byte is pushed; evt #n adds an event code (bit 8 set)"),
            (5, "TX FIFO → Host link", "Stream change announced (ESC e), then data; a stream is served until empty"),
            (6, "Host link → RP2350", "Bytes and events on H_TX; jspe.py poll() splits them per engine")])]
    cleo_frame(d, GEN_ENG, [dict(p) for p in GEN_PADS], tgt, mem=True, badges=b, faded=faded)
    d.legend(d.maxy + 30, MEM_LEG)
    d.steps(d.maxy + 46, steps)
    save(d, C, f"cleo_{kind}")


# ---------------- use cases ----------------
UW = 760


def row3(d, y, left, mid, right, arrows):
    """left/mid/right: (title, sub, role) or None"""
    X = [(36, 200), (290, 170), (520, 204)]
    for (x, w), b in zip(X, (left, mid, right)):
        if b:
            d.box(x, y, w, 60, b[0], [b[1]], role=b[2])
    for pts, kind, badges in arrows:
        d.arrow(pts, kind, badges=badges)


def four_uses():
    d = D(UW, "Four ways to use Cleo in a test setup")
    y = 30
    secs = []

    def head(t):
        nonlocal y
        d.text(36, y, t, 14, bold=True, color="text")
        y += 22

    head("A. Stand in for a missing sensor")
    row3(d, y, ("SoC board", "Driver under test", "test"), ("Cleo", "i2c_tgt.s FAULTS=1", "cleo"), ("Laptop + RP2350", "Chooses the fault", "host"),
         [([(236, y + 20), (288, y + 20)], "out", [(2, 0)]), ([(290, y + 42), (238, y + 42)], "ret", [(3, 0, "down")]),
          ([(520, y + 30), (462, y + 30)], "ctl", [(1, 0)])])
    y += 100
    head("B. Stand in for a missing controller")
    row3(d, y, ("Laptop + RP2350", "Sends test commands", "host"), ("Cleo", "spi_ctrl.s / i2c_ctrl.s", "cleo"), ("New chip", "Device under test", "test"),
         [([(236, y + 20), (288, y + 20)], "ctl", [(1, 0)]), ([(290, y + 42), (238, y + 42)], "ret", [(4, 0, "down")]),
          ([(460, y + 20), (518, y + 20)], "out", [(2, 0)]), ([(520, y + 42), (462, y + 42)], "ret", [(3, 0, "down")])])
    y += 100
    head("C. Translate between two chips")
    row3(d, y, ("Controller", "Has only I2C free", "dev"), ("Cleo", "bridge_i2c_uart.s", "cleo"), ("Old module", "Accepts only UART", "dev"),
         [([(236, y + 30), (288, y + 30)], "out", [(1, 0)]), ([(460, y + 30), (518, y + 30)], "out", [(2, 0)])])
    y += 100
    head("D. Listen without disturbing the bus")
    d.box(36, y, 200, 60, "SoC board", ["Fails now and then"], role="test")
    d.box(520, y, 204, 60, "Real sensor", ["On the same bus"], role="dev")
    d.arrow([(238, y + 30), (518, y + 30)], "ret", both=True, badges=[(1, 0, "up", 0.3)])
    d.arrow([(375, y + 30), (375, y + 98)], "ret", badges=[(2, 0, "left")])
    d.box(290, y + 100, 170, 60, "Cleo", ["i2c_mon.s, pads off"], role="cleo")
    d.box(520, y + 100, 204, 60, "Laptop + RP2350", ["Logs the traffic"], role="host")
    d.arrow([(460, y + 130), (518, y + 130)], "ret", badges=[(3, 0)])
    y += 180
    d.legend(y + 10, [("ctl", "Control: setup or command"), ("out", "Request or write"), ("ret", "Reply or bus traffic"), ("role:test", "Under test")])
    d.steps(y + 56, [
        ("A · Fake sensor: the sensor arrives in 3 weeks, the driver is due now", [
            (1, "Laptop → Cleo", "Loads the fake sensor and picks a fault"), (2, "SoC → Cleo", "Asks for a reading"),
            (3, "Cleo → SoC", "Replies, correctly or with the fault")]),
        ("B · Fake controller: a new sensor chip, but no board to drive it", [
            (1, "Laptop → Cleo", "Sends a test command"), (2, "Cleo → chip", "Drives the bus"), (3, "Chip → Cleo", "Answers"),
            (4, "Cleo → Laptop", "Returns the answer for checking")]),
        ("C · Translator: only I2C free, the old module takes only UART", [
            (1, "Controller → Cleo", "Writes over I2C (Cleo is an I2C target)"), (2, "Cleo → module", "Sends the same bytes over UART (one way, writes only)")]),
        ("D · Listener: a board fails once an hour and nobody knows why", [
            (1, "SoC ↔ sensor", "Talk normally"), (2, "Bus → Cleo", "Cleo watches with every pad enable at 0: it cannot drive the bus"),
            (3, "Cleo → Laptop", "The traffic is logged with events")]),
        ("Status", [("i", "All four", "Programs exist in the repository and pass in simulation (ISS and RTL); none has run on silicon yet")])])
    save(d, U, "four_uses")


def test_methods():
    d = D(UW, "Testing a sensor driver without Cleo")
    y = 30
    d.text(36, y, "A. Software only, no wires", 14, bold=True, color="text")
    y += 22
    d.box(36, y, 200, 60, "Sensor driver", ["Under test"], role="test")
    d.box(290, y, 170, 60, "I2C core", ["Linux kernel"], role="dev")
    d.box(520, y, 204, 60, "i2c-stub", ["Fake registers in RAM"], role="dev")
    d.arrow([(236, y + 20), (288, y + 20)], "out", badges=[(1, 0)])
    d.arrow([(460, y + 20), (518, y + 20)], "out", badges=[(2, 0)])
    d.arrow([(520, y + 42), (462, y + 42)], "ret", badges=[(3, 0, "down")])
    d.arrow([(290, y + 42), (238, y + 42)], "ret", badges=[(4, 0, "down")])
    y += 100
    d.text(36, y, "B. Real sensor and a logic analyzer", 14, bold=True, color="text")
    y += 22
    d.box(36, y, 200, 60, "SoC board", ["Driver under test"], role="test")
    d.box(520, y, 204, 60, "Real sensor", ["Usually behaves well"], role="dev")
    d.arrow([(238, y + 18), (518, y + 18)], "out", badges=[(1, 0, "up", 0.5)])
    d.arrow([(520, y + 42), (238, y + 42)], "ret", badges=[(2, 0, "down", 0.8)])
    d.arrow([(375, y + 42), (375, y + 98)], "ret", badges=[(3, 0, "left", 0.6)])
    d.box(290, y + 100, 170, 60, "Logic analyzer", ["Only watches"], role="dev")
    y += 180
    d.text(36, y, "C. Build a substitute sensor", 14, bold=True, color="text")
    y += 22
    d.box(36, y, 200, 60, "SoC board", ["Driver under test"], role="test")
    d.box(290, y, 170, 60, "Fake sensor", ["MCU, PIO, FPGA or Cleo"], role="cleo")
    d.box(520, y, 204, 60, "Laptop", ["Loads your fake"], role="host")
    d.arrow([(236, y + 20), (288, y + 20)], "out", badges=[(2, 0)])
    d.arrow([(290, y + 42), (238, y + 42)], "ret", badges=[(3, 0, "down")])
    d.arrow([(520, y + 30), (462, y + 30)], "ctl", badges=[(1, 0)])
    y += 80
    d.legend(y + 10, [("ctl", "Control: setup"), ("out", "Request"), ("ret", "Reply or bus traffic"), ("role:test", "Under test")])
    d.steps(y + 56, [
        ("A · Software only (i2c-stub) — good for driver logic; can't test anything on the wires", [
            (1, "Driver → I2C core", "The driver asks to read"), (2, "Core → i2c-stub", "The kernel passes it to a fake chip in RAM"),
            (3, "i2c-stub → core", "The value comes back"), (4, "Core → driver", "No clock, no stretching, no timing")]),
        ("B · Real sensor + analyzer — good for normal operation; can't create a fault on demand", [
            (1, "SoC → sensor", "The SoC asks"), (2, "Sensor → SoC", "The sensor replies"), (3, "Bus → analyzer", "The analyzer records it")]),
        ("C · Substitute sensor — faults on real wires; quality depends on what you build it from", [
            (1, "Laptop → fake", "Loads your fake sensor"), (2, "SoC → fake", "The SoC asks"), (3, "Fake → SoC", "The fake replies, or misbehaves on purpose")]),
        ("Where Cleo fits", [
            ("i", "MCU firmware", "Timing varies with interrupts; easy to change"),
            ("i", "FPGA", "Exact timing; slow to change (rebuild the bitstream)"),
            ("i", "RP2040 / RP2350 PIO", "Exact timing; easy to change"),
            ("i", "Cleo", "Exact reactions (3–4 clk); easy to change; the current SCL-stretch fault moves in 16-clock steps")])])
    save(d, U, "test_methods")


def linux_driver():
    d = D(UW, "Testing a Linux I2C sensor driver with Cleo as the sensor")
    d.container(26, 24, 300, 370, "Board under test (Linux SoC)", role="board", dashed=False)
    X, Wb = 46, 260
    d.box(X, 60, Wb, 52, "User app", ["Asks for the temperature"], role="dev")
    d.box(X, 140, Wb, 52, "Sensor driver", ["Knows the sensor's registers"], role="test")
    d.box(X, 220, Wb, 52, "I2C controller driver", ["Knows the SoC's registers"], role="test")
    d.box(X, 300, Wb, 52, "I2C peripheral", ["Fixed hardware, bus master"], role="dev")
    for (ya, yb), nd, nu in [((112, 140), 2, 10), ((192, 220), 3, 9), ((272, 300), 4, 8)]:
        d.arrow([(110, ya), (110, yb - 2)], "out", badges=[(nd, 0, "left")])
        d.arrow([(240, yb), (240, ya + 2)], "ret", badges=[(nu, 0, "right")])
    d.box(470, 290, 250, 62, "Cleo", ["i2c_tgt.s: pretends to be the sensor"], role="cleo")
    d.box(470, 60, 250, 52, "Real sensor", ["You don't have it yet"], role="ghost", dashed=True)
    d.arrow([(595, 112), (595, 288)], "line", head=False)
    d.text(605, 200, "Takes its place", 12)
    d.arrow([(306, 314), (468, 314)], "ctl", both=True, badges=[(5, 0, "up", 0.25), (6, 0, "up", 0.75)])
    d.text(387, 300, "SCL", 11.5)
    d.arrow([(470, 338), (308, 338)], "ret", both=True, badges=[(7, 0, "down", 0.25)])
    d.text(387, 352, "SDA", 11.5)
    d.box(470, 420, 250, 52, "RP2350 + laptop", ["Your test script"], role="host")
    d.arrow([(595, 420), (595, 354)], "out", badges=[(1, 0, "left")])
    d.legend(500, [("out", "Request or setup"), ("ret", "Data and reply"), ("ctl", "Clock line"), ("role:test", "Drivers being tested")])
    d.steps(546, [(None, [
        (1, "Script → Cleo", "Loads the fake-sensor program and says which fault to create"),
        (2, "App → sensor driver", "An app asks Linux for the temperature"),
        (3, "Sensor driver → controller driver", "Works out which sensor register to read"),
        (4, "Controller driver → peripheral", "Writes the SoC's I2C registers"),
        (5, "Peripheral → SCL", "The I2C peripheral drives SCL and sends the address"),
        (6, "Cleo → SCL", "Cleo answers as the sensor, and can hold SCL low (stretch)"),
        (7, "Cleo → SDA", "Cleo sends the data, or the fault"),
        (8, "Peripheral → controller driver", "The value or an error travels back up"),
        (9, "Controller driver → sensor driver", "Timeouts, retries and bus recovery run here"),
        (10, "Sensor driver → app", "The app gets the reading, or a clean error")]),
        ("Faults Cleo can create", [
            ("i", "Holds SCL low", "Real cause: sensor busy measuring. A good driver waits, then times out cleanly"),
            ("i", "No ACK", "Real cause: sensor unplugged or asleep. A good driver retries or returns an error"),
            ("i", "Holds SDA low", "Real cause: sensor stuck mid-byte. A good driver recovers the bus or reports it"),
            ("i", "Impossible value", "Real cause: failing sensor (900 °C). A good driver rejects it, if it checks ranges")])])
    save(d, U, "linux_driver")


def build_all():
    four_cases()
    for k in ("setup", "tx", "rx"):
        hard_ip(k)
    cleo_case("a")
    cleo_case("b")
    for k in ("load", "tx", "rx"):
        cleo_general(k)
    four_uses()
    test_methods()
    linux_driver()
