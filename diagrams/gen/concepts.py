from dg import D, tw
from build import save
from frame import cleo_frame, W as FW, STD_LEGEND

C = "01_concepts"
HW = 920


SRC = {
    "four_cases": "general background (hard IP and line parts on a typical board); case 4 example: docs/ETHERNET_PMOD.md, docs/spec/eth_rx.md",
    "hard_ip": "general background on a microcontroller's built-in peripheral; no Cleo numbers",
    "cleo_case_a": "docs/ARCHITECTURE.md; docs/HOST_INTERFACE.md; docs/spec/PINS.md section 5",
    "cleo_case_b": "docs/ETHERNET_PMOD.md; docs/spec/eth_rx.md; docs/spec/programs/eth_tx.s header; docs/ARCHITECTURE.md",
    "cleo_load": "docs/HOST_INTERFACE.md; docs/spec/HOSTIF.md; host/jspe.py (load); docs/ARCHITECTURE.md",
    "cleo_tx": "docs/ARCHITECTURE.md (host link, FIFOs, engines, pads); docs/spec/ARCH.md",
    "cleo_rx": "docs/ARCHITECTURE.md (pin synchronizer, engines, FIFOs, host link); docs/spec/ARCH.md",
}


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
    save(d, C, "four_cases", sources=SRC["four_cases"])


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
    save(d, C, f"hard_ip_{kind}", sources=SRC["hard_ip"])


def cleo_case(case):
    title = {"a": "Case 3 (hard IP missing, physical interface present): Cleo fills the IP",
             "b": "Case 4 (hard IP and physical interface missing): Cleo plus a breakout Pmod"}[case]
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
    save(d, C, f"cleo_case_{case}", sources=SRC[f"cleo_case_{case}"])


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
    save(d, C, f"cleo_{kind}", sources=SRC[f"cleo_{kind}"])


def build_all():
    four_cases()
    for k in ("setup", "tx", "rx"):
        hard_ip(k)
    cleo_case("a")
    cleo_case("b")
    for k in ("load", "tx", "rx"):
        cleo_general(k)
