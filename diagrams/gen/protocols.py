from dg import D
from frame import cleo_frame, W, STD_LEGEND, ENG_X as ENG_X_
from build import save

FOLDER = "03_protocols"


COMMON = "; docs/PROGRAMS.md; docs/spec/PINS.md section 5; setup steps: docs/HOST_INTERFACE.md"
SRC = {
    "jtag_ctrl": "docs/spec/programs/jtag_ctrl.s header; docs/spec/programs/debug_design.md; host/debug.py",
    "uart": "docs/spec/programs/uart_tx.s and uart_rx.s headers; host/examples/uart.py",
    "spi_ctrl": "docs/spec/programs/spi_ctrl.s header; host/examples/spi.py",
    "spi_tgt": "docs/spec/programs/spi_tgt.s header; host/examples/spi.py",
    "i2c_ctrl": "docs/spec/programs/i2c_ctrl.s header; host/examples/i2c.py",
    "i2c_tgt": "docs/spec/programs/i2c_tgt.s header; docs/spec/programs/i2c_options_design.md; docs/spec/programs/fault_design.md",
    "swd_host": "docs/spec/programs/swd_host.s header; docs/spec/programs/debug_design.md; host/debug.py",
    "mdio_ctrl": "docs/spec/programs/mdio_ctrl.s header; docs/spec/programs/eth_design.md; host/eth.py",
    "can": "docs/spec/programs/can2b.s header; docs/spec/programs/can_design.md; host/examples/can.py",
    "ws2812": "docs/spec/programs/ws2812.s header; docs/spec/programs/extras_design.md (SK6812); host/examples/ws2812.py",
    "manchester": "docs/spec/programs/manchester.s header; host/examples/manchester.py",
    "usb_ls": "docs/spec/programs/usb_ls.s header; docs/spec/programs/usb_ls_design.md; host/examples/usb_hid.py",
    "eth_tx": "docs/spec/programs/eth_tx.s header; docs/spec/programs/eth_design.md; docs/ETHERNET_PMOD.md; host/eth.py",
    "eth_rx": "docs/spec/eth_rx.md; docs/spec/programs/rx_ring.inc; docs/spec/MEMMAP.md; docs/ETHERNET_PMOD.md; host/eth.py",
    "how_a_protocol_runs": "docs/ARCHITECTURE.md; host/jspe.py; docs/PROGRAMS_BY_PROTOCOL.md; docs/FPGA_MANUAL_ARTY_S7.md (status)",
    "bridge_uart_spi": "docs/spec/programs/bridge_uart_spi.s header; docs/spec/programs/bridge_design.md; docs/spec/MEMMAP.md; host/examples/bridge.py",
    "bridge_i2c_uart": "docs/spec/programs/bridge_i2c_uart.s header; docs/spec/programs/bridge_design.md; docs/spec/MEMMAP.md; host/examples/bridge.py",
    "monitor": "docs/spec/programs/spi_mon.s header; docs/spec/programs/monitor_design.md; formal/RESULTS.md (a_mon); host/monitor.py",
    "fault_injection": "docs/spec/programs/fault_design.md; docs/spec/programs/uart_tx.s header; host/fault.py; scenarios/fault_campaign_uart.yaml",
    "memory_data": "docs/spec/MEMMAP.md; headers of i2c_eeprom.s, i2c_regs.s, spi_flash.s, lin_resp.s, eth_tx.s; docs/spec/programs/rx_ring.inc; fpga/programs/uart_echo.s",
}


def setup_steps(script, prog, extra=None, override=None):
    s = [(1, "PC → RP2350", f"Copy the image built by jspe_asm.py from {prog} and start {script}"),
         (2, "RP2350 → Host link", "SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back"),
         (3, "Host link → Pads", "PAD registers: owner engine, logical pin, open-drain, invert; enable is written last"),
         (4, "Host link → Engine", "EXEC the init instructions and jmp entry, then RUN starts the engine(s)")]
    if override:
        s = [x for x in s if x[0] not in override] + list(override.values())
        s.sort(key=lambda t: t[0])
    if extra:
        s += extra
    return ("Setup (once per load)", s)


SETUP_B = {"usb": [(1, 0)], "h_rx": [(2, 0, "left", 0.3)], "ctl_pad": [(3, 1, "on", 0.62)], "ctl_eng": [(4, 1, "on", 0.45)]}


def proto(name, title, engines, pads, target, op_badges, op_steps, script, prog, pmod=None, mem=False,
          extra_setup=None, legend=None, host=None, faded=(), after=None, note=None, setup_override=None):
    d = D(W, title)
    b = dict(SETUP_B)
    for k, v in op_badges.items():
        b[k] = b.get(k, []) + v
    P = cleo_frame(d, engines, pads, target, pmod=pmod, mem=mem, badges=b, host=host, faded=faded)
    if after:
        after(d, P)
    ly = P["chip_bottom"] + 30
    d.legend(ly, legend or STD_LEGEND)
    groups = [setup_steps(script, prog, extra_setup, setup_override), ("Operation", op_steps)]
    if note:
        groups.append(("Note", note))
    d.steps(ly + 46, groups)
    save(d, FOLDER, name, sources=SRC[name] + COMMON)


def E(name, prog, *lines, rx=True, tx=True):
    return dict(name=name, prog=prog, lines=list(lines), rx=rx, tx=tx)


def Pd(sig, pad, dir_, eng, kind, **kw):
    return dict(sig=sig, pad=pad, dir=dir_, eng=eng, kind=kind, **kw)


def build_jtag():
    # JTAG
    proto("jtag_ctrl", "JTAG controller (jtag_ctrl.s)",
          [E("Engine E0", "jtag_ctrl.s · 23 words", "Drives TCK, TMS, TDI", "Samples TDO on the TCK edge")],
          [Pd("TCK", "uio[3]", "out", 0, "ctl"), Pd("TMS", "uio[0]", "out", 0, "ctl"),
           Pd("TDI", "uio[1]", "out", 0, "out"), Pd("TDO", "uio[2]", "in", 0, "ret")],
          ("Target chip", ["Its TAP and scan registers"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "rx0": [(7, 0)], "rxe0": [(8, 0)],
           "pe:TDI": [(9, 0, "on")], "px:TCK": [(10, 0, "left", 0.72)],
           "px:TDO": [(11, 0, "left", 0.72)], "pe:TDO": [(12, 0, "on")], "tx0": [(13, 0, "down")],
           "txl0": [(14, 0, "down")], "h_tx": [(15, 0, "right", 0.5)]},
          [(5, "PC → RP2350", "host/debug.py Jtag builds a scan: TMS path, IR or DR bits"),
           (6, "RP2350 → Host link", "Per command: header byte (held level, to-TMS bit, bit count − 1) and one data byte"),
           (7, "Host link → RX FIFO E0", "Bytes land in engine 0's 4-entry input FIFO"),
           (8, "RX FIFO → Engine E0", "The engine pulls the header, then the data byte into its shifter"),
           (9, "Engine E0 → Pads", "Each TCK period: TMS and TDI set, TCK toggled by the bit timer"),
           (10, "Pads → Target", "TCK, TMS, TDI reach the target's TAP state machine"),
           (11, "Target → Pads", "The target shifts TDO out on the falling TCK edge"),
           (12, "Pads → Engine E0", "TDO passes the 2-FF synchronizer and is sampled into the shifter"),
           (13, "Engine E0 → TX FIFO", "One TDO byte per command is pushed"),
           (14, "TX FIFO → Host link", "The link sends it on engine 0's stream"),
           (15, "Host link → RP2350", "H_TX carries the byte; debug.py rebuilds IDCODE or DR contents")],
          "host/debug.py", "jtag_ctrl.s")


def build_rest():
    LEG_WIRE = STD_LEGEND
    # UART
    proto("uart", "UART TX and RX (uart_tx.s on E0, uart_rx.s on E1)",
          [E("Engine E0 · TX", "uart_tx.s · 8–12 words", "Start, 5–9 data bits, parity, stop", "Bit timer with 1/256 fraction", rx=True, tx=False),
           E("Engine E1 · RX", "uart_rx.s · 8–12 words", "Start edge, mid-bit sample", "Framing and parity check", rx=False, tx=True)],
          [Pd("TXD", "uo_out[0]", "out", 0, "out"), Pd("CTS", "ui_in[2]", "in", 0, "ctl"),
           Pd("RXD", "ui_in[7]", "in", 1, "ret"), Pd("RTS", "uo_out[1]", "out", 1, "ctl")],
          ("UART device", ["Demo partner: RP2350 UART0"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "rx0": [(7, 0)], "rxe0": [(8, 0)],
           "pe:TXD": [(9, 0, "on")], "px:TXD": [(10, 0, "left", 0.72)], "px:RXD": [(11, 0, "left", 0.72)],
           "pe:RXD": [(12, 0, "on")], "tx1": [(13, 0, "down")], "txl1": [(14, 0, "down")], "h_tx": [(15, 0, "right")]},
          [(5, "PC → RP2350", "host/examples/uart.py sends text; one stream byte per character (two for 9 bits)"),
           (6, "RP2350 → Host link", "SEL 0, then the bytes; H_RDY low means the chip can take one more"),
           (7, "Host link → RX FIFO E0", "Bytes queue in engine 0's input FIFO"),
           (8, "RX FIFO → Engine E0", "Auto-pull at the word boundary: the next byte loads while the stop bit runs"),
           (9, "Engine E0 → Pads", "TXD follows the shifter's out tap, one bit per BIT clocks; optional CTS holds the next start bit"),
           (10, "Pads → UART device", "Idle-high 3.3 V line, LSB first (MSB and inverted line are options)"),
           (11, "UART device → Pads", "The partner's TX arrives on RXD"),
           (12, "Pads → Engine E1", "Falling start edge re-times the bit timer; each bit sampled mid-period"),
           (13, "Engine E1 → TX FIFO", "Received byte pushed; event 1 framing error, event 2 parity error"),
           (14, "TX FIFO → Host link", "Sent on engine 1's stream"),
           (15, "Host link → RP2350", "uart.py prints what came back")],
          "host/examples/uart.py", "uart_tx.s + uart_rx.s",
          note=[("i", "Limits at 50 MHz", "TX 4.5 Mbaud, RX 3.3 Mbaud 8N1 (program bounds). RS-485, LIN, DMX512, MIDI, IrDA use the same pads with uart_frm.s, uart_brk.s and related programs.")])

    # SPI controller
    proto("spi_ctrl", "SPI controller (spi_ctrl.s on E0)",
          [E("Engine E0", "spi_ctrl.s · 18 words (CPHA 1: 17)", "Modes 0–3, 1–16-bit words", "One held instruction pair per byte")],
          [Pd("SCK", "uio[3]", "out", 0, "ctl"), Pd("CS", "uio[0]", "out", 0, "ctl"),
           Pd("MOSI", "uio[1]", "out", 0, "out"), Pd("MISO", "uio[2]", "in", 0, "ret")],
          ("SPI target device", ["Flash or sensor; demo: RP2350 PIO"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "rx0": [(7, 0)], "rxe0": [(8, 0)],
           "pe:MOSI": [(9, 0, "on")], "px:SCK": [(10, 0, "left", 0.72)], "px:MISO": [(11, 0, "left", 0.72)],
           "pe:MISO": [(12, 0, "on")], "tx0": [(13, 0, "down")], "txl0": [(14, 0, "down")], "h_tx": [(15, 0, "right")]},
          [(5, "PC → RP2350", "host/examples/spi.py builds a transfer"),
           (6, "RP2350 → Host link", "Stream: [n], then n words to send (n = 1–255)"),
           (7, "Host link → RX FIFO E0", "Words queue in the 4-entry FIFO"),
           (8, "RX FIFO → Engine E0", "Auto-pull loads the next word at each word boundary"),
           (9, "Engine E0 → Pads", "CS low (CSDLY setup), then SCK toggles while MOSI follows the shifter"),
           (10, "Pads → Target", "SCK, CS, MOSI reach the target; CPOL by pad invert"),
           (11, "Target → Pads", "The target drives MISO"),
           (12, "Pads → Engine E0", "MISO sampled on the CPHA edge into the same shifter"),
           (13, "Engine E0 → TX FIFO", "Each word read back is pushed"),
           (14, "TX FIFO → Host link", "Engine 0's stream"),
           (15, "Host link → RP2350", "n words return; CS rises after the last word")],
          "host/examples/spi.py", "spi_ctrl.s",
          note=[("i", "Rates at 50 MHz", "6.25 MHz read/write, 8.3 MHz write-only, 12.5 MHz with the solo slot map. WL > 8 adds 3 words. NCS=4 adds open-drain chip selects on uio[4], uio[5], uio[6].")])

    # SPI target (register table)
    proto("spi_tgt", "SPI target with a register table (spi_tgt.s on E0)",
          [E("Engine E0", "spi_tgt.s · 12 words + table", "Waits for CS and SCK edges", "Reads the reply from the table", rx=False, tx=False)],
          [Pd("SCK", "uio[3]", "in", 0, "ctl"), Pd("CS", "uio[0]", "in", 0, "ctl"),
           Pd("MOSI", "uio[1]", "in", 0, "out"), Pd("MISO", "uio[2]", "out", 0, "ret")],
          ("SPI controller under test", ["SoC or MCU running its driver"], "test"),
          {"l2a": [(5, 0, "up")], "a2m": [(6, 0, "up")], "px:CS": [(7, 0, "left", 0.72)], "pe:CS": [(8, 0, "on")],
           "freq": [(9, 0, "left")], "fetch": [(10, 0, "right")], "pe:MISO": [(11, 0, "on")], "px:MISO": [(12, 0, "left", 0.72)]},
          [(5, "Host link → Arbiter", "WRMEM writes the register table (the reply bytes) into free memory slots"),
           (6, "Arbiter → Memory", "Table words stored next to the program"),
           (7, "Controller → Pads", "The controller under test pulls CS low and starts SCK"),
           (8, "Pads → Engine E0", "CS fall and SCK edges are the guards; MOSI shifts in the register address"),
           (9, "Engine E0 → Arbiter", "ld request: table address = base + register number"),
           (10, "Memory → Engine E0", "The reply word comes back one clock after the grant"),
           (11, "Engine E0 → Pads", "MISO driven within 4 clk + pad of CS falling; released (Z) while CS is high"),
           (12, "Pads → Controller", "The controller reads the register value")],
          "host/examples/spi.py", "spi_tgt.s", mem=True,
          faded=("h_tx",),
          legend=STD_LEGEND[:3] + [("mem", "Memory"), ("role:test", "Under test"), ("badge", "Step")],
          note=[("i", "Timing rule", "CS high ≥ 500 ns between transfers, first sampling edge ≥ 140 ns after CS falls, SCK ≤ 4 MHz (2 MHz is the requirement; about 6 MHz in the solo slot map). The host can rewrite the table while the bus is idle.")])

    # I2C controller
    proto("i2c_ctrl", "I2C controller (i2c_ctrl.s on E0)",
          [E("Engine E0", "i2c_ctrl.s · 41–42 words", "START, bytes, ACK, STOP", "Waits while SCL is stretched")],
          [Pd("SCL", "uio[6]", "od", 0, "ctl"), Pd("SDA", "uio[5]", "od", 0, "out")],
          ("I2C target device", ["Sensor; demo: RP2350 I2C1"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "rx0": [(7, 0)], "rxe0": [(8, 0)],
           "pe:SDA": [(9, 0, "on")], "px:SCL": [(10, 0, "left", 0.5)], "pm:SDA": [(11, 0, "left")],
           "tx0": [(12, 0, "down")], "txl0": [(13, 0, "down")], "h_tx": [(14, 0, "right")]},
          [(5, "PC → RP2350", "host/examples/i2c.py builds a transaction"),
           (6, "RP2350 → Host link", "Two bytes per step: flags (START, transfer, ninth bit, STOP) and data (0xFF to read)"),
           (7, "Host link → RX FIFO E0", "Step pairs queue in the FIFO"),
           (8, "RX FIFO → Engine E0", "The engine takes one step at a time"),
           (9, "Engine E0 → Pads", "Open drain: the pad is driven only to 0; a 1 releases it and the pull-up raises the line"),
           (10, "Pads → Pull-ups → Target", "SCL timing from TLOW and THIGH; the engine waits while the target holds SCL low"),
           (11, "Target → SDA", "The target pulls SDA for ACK and read data; the engine samples it at SCL high"),
           (12, "Engine E0 → TX FIFO", "Per byte: two bytes as sampled on the bus; event 3 if SCL was held past the deadline"),
           (13, "TX FIFO → Host link", "Engine 0's stream"),
           (14, "Host link → RP2350", "i2c.py checks ACKs and read data")],
          "host/examples/i2c.py", "i2c_ctrl.s",
          pmod=("Pull-up Pmod", ["2 × 4.7 kΩ to 3.3 V on SCL, SDA"], "ext"),
          legend=STD_LEGEND[:3] + [("role:ext", "External parts"), ("badge", "Step")],
          note=[("i", "Rates", "100 and 400 kHz; Fast-mode Plus controller 0.83 MHz. RECOV=1 adds bus recovery (up to 9 SCL pulses, then STOP).")])

    # I2C target (fake sensor)
    proto("i2c_tgt", "I2C target: Cleo plays the sensor (i2c_tgt.s on E0)",
          [E("Engine E0", "i2c_tgt.s · 32 words", "Matches its address, ACKs", "Stretches SCL until data arrive")],
          [Pd("SCL", "uio[6]", "od", 0, "ctl"), Pd("SDA", "uio[5]", "od", 0, "ret")],
          ("I2C controller under test", ["SoC running the sensor driver"], "test"),
          {"usb": [(5, 0, "down")], "pm:SCL": [(6, 0, "left")], "px:SCL": [(7, 0, "left", 0.5)], "pe:SCL": [(8, 0, "on")],
           "tx0": [(9, 0, "down")], "txl0": [(10, 0, "down")], "h_tx": [(11, 0, "right")], "h_rx": [(12, 0, "left", 0.75)],
           "rx0": [(13, 0)], "rxe0": [(14, 0)], "pe:SDA": [(15, 0, "on")], "px:SDA": [(16, 0, "left", 0.5)]},
          [(5, "PC → RP2350", "Your test script picks the sensor's address and the values or fault to return"),
           (6, "Controller → Pull-ups", "The SoC's I2C peripheral sends START and the address"),
           (7, "Pull-ups → Pads", "SCL and SDA arrive at the open-drain pads"),
           (8, "Pads → Engine E0", "The engine shifts in the address on SCL rising, ACKs its own address by pulling SDA low"),
           (9, "Engine E0 → TX FIFO", "Address byte, then any register byte written by the controller"),
           (10, "TX FIFO → Host link", "Engine 0's stream"),
           (11, "Host link → RP2350", "The script sees which register the driver asked for"),
           (12, "RP2350 → Host link", "The reply bytes for the read"),
           (13, "Host link → RX FIFO E0", "Meanwhile SCL is held low (clock stretching) until they arrive"),
           (14, "RX FIFO → Engine E0", "The engine releases SCL and shifts the byte out"),
           (15, "Engine E0 → Pads", "SDA driven low for 0 bits, released for 1 bits"),
           (16, "Pads → Controller", "The driver receives the value, or the fault you chose")],
          "your test script", "i2c_tgt.s",
          pmod=("Pull-up Pmod", ["2 × 4.7 kΩ to 3.3 V on SCL, SDA"], "ext"),
          legend=STD_LEGEND[:3] + [("role:test", "Under test"), ("role:ext", "External parts"), ("badge", "Step")],
          note=[("i", "Fault build", "-D FAULTS=1 adds a fault word per engine: NACK chosen ACK slots, stretch SCL, ignore its address, or hold SDA low. Options: TEN (10-bit address), GC (general call), PEC (SMBus CRC).")])

    # SWD host
    proto("swd_host", "SWD host (swd_host.s on E0)",
          [E("Engine E0", "swd_host.s · 68 words", "Request, turnaround, ACK", "Data and parity, line reset")],
          [Pd("SWCLK", "uio[3]", "out", 0, "ctl"), Pd("SWDIO", "uio[1]", "bi", 0, "out")],
          ("Arm target", ["Debug port (DP) and access ports"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "rx0": [(7, 0)], "rxe0": [(8, 0)],
           "pe:SWDIO": [(9, 0, "on")], "px:SWCLK": [(10, 0, "left", 0.5)], "pm:SWDIO": [(11, 0, "left")],
           "tx0": [(12, 0, "down")], "txl0": [(13, 0, "down")], "h_tx": [(14, 0, "right")]},
          [(5, "PC → RP2350", "host/debug.py swd_xfer, swd_line_reset, swd_jtag_to_swd, swd_targetsel"),
           (6, "RP2350 → Host link", "Request byte (+ 4 data bytes and parity for writes), or a raw header and data byte"),
           (7, "Host link → RX FIFO E0", "Queued for engine 0"),
           (8, "RX FIFO → Engine E0", "The engine builds the 8-bit request"),
           (9, "Engine E0 → Pads", "SWDIO driven for the request, released for turnaround"),
           (10, "Pads → Target", "SWCLK clocks the target's debug port"),
           (11, "Target → SWDIO", "The target drives the 3-bit ACK and, for reads, 32 data bits and parity"),
           (12, "Engine E0 → TX FIFO", "ACK byte (+ 4 data bytes and parity for OK reads)"),
           (13, "TX FIFO → Host link", "Engine 0's stream"),
           (14, "Host link → RP2350", "debug.py checks the ACK and parity")],
          "host/debug.py", "swd_host.s",
          pmod=("Pull-up", ["SWDIO pull-up to 3.3 V"], "ext"),
          legend=STD_LEGEND[:3] + [("role:ext", "External parts"), ("badge", "Step")])

    # MDIO
    proto("mdio_ctrl", "MDIO station, clause 22 and 45 (mdio_ctrl.s on E0)",
          [E("Engine E0", "mdio_ctrl.s · 48 words", "Preamble, ST, OP, PHY and REG", "Turnaround, 16 data bits")],
          [Pd("MDC", "uio[4]", "out", 0, "ctl"), Pd("MDIO", "uio[5]", "bi", 0, "out")],
          ("Ethernet PHY", ["Management registers"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "rx0": [(7, 0)], "rxe0": [(8, 0)],
           "pe:MDIO": [(9, 0, "on")], "px:MDC": [(10, 0, "left", 0.5)], "pm:MDIO": [(11, 0, "left")],
           "tx0": [(12, 0, "down")], "txl0": [(13, 0, "down")], "h_tx": [(14, 0, "right")]},
          [(5, "PC → RP2350", "host/eth.py c22_read, c22_write, c45_* build the frame"),
           (6, "RP2350 → Host link", "Header 2 bytes (+ 2 data bytes for writes)"),
           (7, "Host link → RX FIFO E0", "Queued for engine 0"),
           (8, "RX FIFO → Engine E0", "The engine loads the header"),
           (9, "Engine E0 → Pads", "Optional 32-bit preamble, then start, opcode, PHY and register address"),
           (10, "Pads → PHY", "MDC clocks the PHY (2.5 MHz as written, 8.3 MHz max)"),
           (11, "PHY → MDIO", "After turnaround the PHY drives 16 data bits"),
           (12, "Engine E0 → TX FIFO", "Read data, 2 bytes; event 1 NOPHY if no PHY answered"),
           (13, "TX FIFO → Host link", "Engine 0's stream"),
           (14, "Host link → RP2350", "eth.py mdio_parse returns the register value")],
          "host/eth.py", "mdio_ctrl.s",
          pmod=("Pull-up", ["MDIO pull-up to 3.3 V"], "ext"),
          legend=STD_LEGEND[:3] + [("role:ext", "External parts"), ("badge", "Step")])

    # CAN with transceiver
    proto("can", "CAN 2.0A/B node with a transceiver (can2b.s, XCVR=1)",
          [E("Engine E0 · TX", "can2b.s TX · node 215–294 words", "Bit stuffing, CRC-15, arbitration", rx=True, tx=True),
           E("Engine E1 · RX", "can2b.s RX", "Sync, sample point, destuff", "CRC, form and stuff checks", rx=False, tx=True)],
          [Pd("TXD", "uio[4]", "out", 0, "out"), Pd("RXD", "ui_in[6]", "in", 1, "ret")],
          ("CAN bus", ["Other nodes, 120 Ω at each end"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "rx0": [(7, 0)], "rxe0": [(8, 0)],
           "pe:TXD": [(9, 0, "on")], "px:TXD": [(10, 0, "left", 0.5)], "pm:TXD": [(11, 0, "left")],
           "px:RXD": [(12, 0, "left", 0.5)], "pe:RXD": [(13, 0, "on")], "tx1": [(14, 0, "down")], "txl1": [(15, 0, "down")],
           "h_tx": [(16, 0, "right")]},
          [(5, "PC → RP2350", "host/examples/can.py queues a frame (29-bit ID: first byte | 0x80)"),
           (6, "RP2350 → Host link", "Frame bytes on engine 0's stream"),
           (7, "Host link → RX FIFO E0", "Queued for the TX engine"),
           (8, "RX FIFO → Engine E0", "Waits for bus idle (11 recessive bits)"),
           (9, "Engine E0 → Pads", "SOF, ID, control, data, CRC-15 with stuff bits; loses arbitration cleanly"),
           (10, "Pads → Transceiver", "3.3 V logic TXD"),
           (11, "Transceiver ↔ Bus", "CANH and CANL; the bus level comes back on RXD"),
           (12, "Transceiver → Pads", "Every node, Cleo included, hears the bus"),
           (13, "Pads → Engine E1", "Hard sync on SOF, resync with SJW, sample at SPP; destuff and check"),
           (14, "Engine E1 → TX FIFO", "Header (3 or 6 bytes), data, event: 1 good, 2 CRC, 3 stuff, 4 form"),
           (15, "TX FIFO → Host link", "Engine 1's stream"),
           (16, "Host link → RP2350", "can.py decodes the frame")],
          "host/examples/can.py", "can2b.s",
          pmod=("CAN transceiver", ["3.3 V logic, CANH / CANL"], "ext"),
          legend=STD_LEGEND[:3] + [("role:ext", "External parts"), ("badge", "Step")],
          note=[("i", "Without a transceiver", "Bench build: one open-drain wire on uio[4] with a 2.2 kΩ pull-up, the RP2350 as the other node. LISTEN=1 runs E1 alone and drives no pad. The ACK slot is driven by E0 from E1's result.")])

    # WS2812
    proto("ws2812", "WS2812 / SK6812 LEDs (ws2812.s on E0)",
          [E("Engine E0", "ws2812.s · 9 words", "Bit 1.26 µs: high 0.42 or 0.84 µs", "SK6812 needs QUAD=1", tx=False)],
          [Pd("DOUT", "uo_out[2]", "out", 0, "out")],
          ("LED strip", ["WS2812B or SK6812 (QUAD=1)"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "rx0": [(7, 0)], "rxe0": [(8, 0)],
           "pe:DOUT": [(9, 0, "on")], "px:DOUT": [(10, 0, "left", 0.5)], "pm:DOUT": [(11, 0, "left")]},
          [(5, "PC → RP2350", "host/examples/ws2812.py builds the colours"),
           (6, "RP2350 → Host link", "3 bytes per LED (G, R, B) as one burst; 4 with QUAD=1"),
           (7, "Host link → RX FIFO E0", "Bytes stream in faster than the LEDs use them"),
           (8, "RX FIFO → Engine E0", "Auto-pull at each byte boundary, no gap between bytes"),
           (9, "Engine E0 → Pads", "The bit timer shapes every pulse"),
           (10, "Pads → Buffer", "3.3 V data, 330 Ω series resistor"),
           (11, "Buffer → LED strip", "5 V data; each LED takes 24 bits and passes the rest on; a pause ≥ 280 µs latches")],
          "host/examples/ws2812.py", "ws2812.s",
          pmod=("Level shifter", ["74AHCT1G125, 330 Ω, 5 V supply"], "ext"),
          legend=STD_LEGEND[:2] + [("role:ext", "External parts"), ("badge", "Step")],
          note=[("i", "SK6812", "QUAD=1: 10 words, bit 1.2 µs, high 0.30 or 0.60 µs, 4 bytes per RGBW LED, a pause ≥ 80 µs latches."),
                ("i", "Short strips", "A few LEDs run straight from the 3.3 V pad without the buffer.")])

    # Manchester
    proto("manchester", "Manchester TX and RX (manchester.s: TX on E0, RX on E1)",
          [E("Engine E0 · TX", "manchester.s TX · 9 words", "Two half-bits per bit, MSB first", tx=False),
           E("Engine E1 · RX", "manchester.s RX · 11–14 words", "Locks on the mid-bit edge", rx=False)],
          [Pd("TX", "uo_out[3]", "out", 0, "out"), Pd("RX", "ui_in[4]", "in", 1, "ret")],
          ("Manchester peer", ["Demo: jumper uo_out[3] → ui_in[4]"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "rx0": [(7, 0)], "rxe0": [(8, 0)],
           "pe:TX": [(9, 0, "on")], "px:TX": [(10, 0, "left", 0.72)], "px:RX": [(11, 0, "left", 0.72)],
           "pe:RX": [(12, 0, "on")], "tx1": [(13, 0, "down")], "txl1": [(14, 0, "down")], "h_tx": [(15, 0, "right")]},
          [(5, "PC → RP2350", "host/examples/manchester.py"),
           (6, "RP2350 → Host link", "TX bytes, sent MSB first without gaps"),
           (7, "Host link → RX FIFO E0", "Queued for the TX engine"),
           (8, "RX FIFO → Engine E0", "Auto-pull per byte"),
           (9, "Engine E0 → Pads", "Transition in every bit centre; pad invert picks the other convention"),
           (10, "Pads → Peer", "Self-clocked line, no separate clock"),
           (11, "Peer → Pads", "The peer's line arrives on RX"),
           (12, "Pads → Engine E1", "Locks on each mid-bit edge and samples 3/4 bit later; CVCHK flags code violations"),
           (13, "Engine E1 → TX FIFO", "Bytes after the SFD; event 4 = end of frame or code violation"),
           (14, "TX FIFO → Host link", "Engine 1's stream"),
           (15, "Host link → RP2350", "manchester.py compares what came back")],
          "host/examples/manchester.py", "manchester.s")

    # USB LS device
    proto("usb_ls", "USB 2.0 low-speed device (usb_ls.s: TX on E0, RX on E1)",
          [dict(E("Engine E1 · RX", "usb_ls.s RX", "Resync on every edge, destuff", "CRC-16, token keys, events", rx=False, tx=True), eng=1),
           dict(E("Engine E0 · TX", "usb_ls.s TX", "NRZI, bit stuffing, CRC-16, EOP", "Replies in about 3 bit times", rx=False, tx=False), eng=0)],
          [Pd("D+", "uio[4]", "bi", 1, "out"), Pd("D−", "uio[5]", "bi", 1, "out"), Pd("PU", "uio[6]", "out", 1, "ctl"),
           Pd("D+ in", "uio[4]", "in", 0, "ret", noext=True), Pd("D− in", "uio[5]", "in", 0, "ret", noext=True)],
          ("USB host", ["PC: enumerates a HID keyboard"], "dev"),
          {"usb": [(5, 0, "down")], "pm:D+": [(6, 0, "left")], "pe:D+ in": [(7, 0, "on")], "tx0": [(8, 0, "down")],
           "txl0": [(9, 0, "down")], "h_tx": [(10, 0, "right")], "h_rx": [(11, 0, "left", 0.75)], "l2a": [(12, 0, "up")],
           "fetch": [(13, 0, "right")], "pe:D+": [(14, 0, "on")], "px:D+": [(15, 0, "left", 0.5)]},
          [(5, "PC → RP2350", "host/examples/usb_hid.py; clk must be 48 MHz (32 clk per bit)"),
           (6, "USB host → Pmod → Pads", "The PC sends SETUP or IN tokens and data on D+ / D−"),
           (7, "Pads → Engine E1", "E1 resyncs on every NRZI edge, removes stuff bits, checks CRC-16"),
           (8, "Engine E1 → TX FIFO", "DATA PID, payload, CRC, token PID + event 1 (OK) or 2 (CRC error)"),
           (9, "TX FIFO → Host link", "Engine 1's stream"),
           (10, "Host link → RP2350", "usb_hid.py decodes the request (GET_DESCRIPTOR, SET_ADDRESS, ...)"),
           (11, "RP2350 → Host link", "WRMEM the reply into the IN buffer and the token keys"),
           (12, "Host link → Arbiter → Memory", "Written in free slots, never delaying an engine"),
           (13, "Memory → Engine E0", "On the next IN token E0 reads the IN buffer"),
           (14, "Engine E0 → Pads", "SYNC, PID, data, CRC-16, EOP (2 bits SE0 + J), about 3 bit times after the token (USB allows 6.5)"),
           (15, "Pads → USB host", "The PC ACKs; E1 sees it and sends event 3 to the RP2350")],
          "host/examples/usb_hid.py", "usb_ls.s", mem=True,
          pmod=("USB Pmod", ["Connector, resistors, 1.5 kΩ on D−"], "ext"),
          legend=STD_LEGEND[:3] + [("mem", "Memory"), ("role:ext", "External parts"), ("badge", "Step")],
          note=[("i", "Rule", "No host command with a reply while the bus is active: a reply holds the chip → host link and the 4-entry FIFO would overflow. Line levels are read on the RP2350's own GPIOs instead.")])

    # 10BASE-T TX
    proto("eth_tx", "10BASE-T transmit (eth_tx.s on E0, fed from memory by jspe_feed)",
          [E("Engine E0", "eth_tx.s · 31 words at 40 MHz", "Manchester, 2 clk per half-bit", "Link pulses between frames", tx=False)],
          [Pd("TXP", "uio[0]", "out", 0, "out"), Pd("TXN", "uio[1]", "out", 0, "out")],
          ("Link partner", ["Switch or PC, 10 Mbit/s"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "l2a": [(7, 0, "down")],
           "ctl_pad": [], "a2f": [(8, 0, "up")], "f2rx": [(9, 1, "right", 0.15)], "rxe0": [(10, 0)], "pe:TXP": [(11, 0, "on")],
           "px:TXP": [(12, 0, "left", 0.5)], "pm:TXP": [(13, 0, "left")]},
          [(5, "PC → RP2350", "host/eth.py etx_send builds the frame: MACs, EtherType, payload"),
           (6, "RP2350 → Host link", "WRMEM the frame to FBUF, then write FADDR, FLEN, FEED"),
           (7, "Host link → Arbiter → Memory", "Frame words land in free memory slots"),
           (8, "Arbiter → Feeder", "jspe_feed reads FLEN bytes from FADDR, one free slot at a time"),
           (9, "Feeder → RX FIFO E0", "Bytes go straight into engine 0's input FIFO, no host link bandwidth used"),
           (10, "RX FIFO → Engine E0", "Auto-pull per byte; preamble and SFD come from the program"),
           (11, "Engine E0 → Pads", "Manchester half-bits of 50 ns on TXP, the inverse on TXN; both released when idle"),
           (12, "Pads → Pmod", "Line driver and resistor network make the differential signal"),
           (13, "Pmod → Partner", "Magnetics couple it onto pins 1, 2 of the RJ45; FEED done flag tells the host")],
          "host/eth.py", "eth_tx.s", mem="feed",
          pmod=("Ethernet Pmod", ["Line driver, resistors, MagJack"], "ext"),
          legend=STD_LEGEND[:3] + [("mem", "Memory traffic"), ("role:ext", "External parts")],
          note=[("i", "Clock and status", "10BASE-T runs at clk = 40 MHz. The FCS (CRC-32) is in the frame written by the host. Simulation only; the analog Pmod is unbuilt.")])


def build_eth_rx():
    def after(d, P):
        ey, eh, _, _ = P["eng_rows"][0]
        d.badge(ENG_X_ + 18, ey + 18, 8)

    proto("eth_rx", "10BASE-T receive (hardware block jspe_eth_rx, frames into a memory ring)",
          [dict(E("Ethernet receiver", "jspe_eth_smp → jspe_eth_dpll", "Squelch, clock recovery, Manchester", "SFD, CRC-32 (jspe_eth_crc), status"), fifos=False)],
          [Pd("RXD", "uio[2]", "in", 0, "ret")],
          ("Link partner", ["Switch or PC, 10 Mbit/s"], "dev"),
          {"usb": [(5, 0, "down")], "pm:RXD": [(6, 0, "left")], "px:RXD": [(7, 0, "left", 0.5)], "pe:RXD": [(8, 0, "on")],
           "freq": [(9, 0, "left")], "a2m": [(10, 0, "up")], "h_rx": [(11, 0, "left", 0.75)], "l2a": [(12, 0, "up")],
           "m2a": [(13, 0, "down")], "h_tx": [(14, 0, "right")]},
          [(5, "PC → RP2350", "host/eth.py waits for frames (eth_arp.py answers ARP)"),
           (6, "Partner → Pmod", "Manchester on RJ45 pins 3, 6 through the RX magnetics"),
           (7, "Pmod → Pads", "Termination, bias, comparator with hysteresis: a 3.3 V CMOS level, idle low"),
           (8, "Pads → Receiver", "Sampled at both clock edges: 8 samples per bit at clk = 40 MHz; squelch needs 16 good edges, the DPLL locks, SFD found, CRC-32 checked"),
           (9, "Receiver → Arbiter", "Frame bytes, then a status word, written into the next ring slot in free memory slots"),
           (10, "Arbiter → Memory", "Ring at words 294–421; the signal flag rxg is set one clock after the status write"),
           (11, "RP2350 → Host link", "The host sees rxg (RDREG SIG) and ERXST, then sends RDMEM for the slot"),
           (12, "Host link → Arbiter", "The host leg reads in slots no engine uses"),
           (13, "Memory → Arbiter → Link", "Status word and frame words"),
           (14, "Host link → RP2350", "Reply ESC 0xC1 + data; ERXCMD clears rxg")],
          "host/eth.py", "the receiver block (no program needed)", mem=True,
          pmod=("Ethernet Pmod", ["MagJack, termination, comparator"], "ext"),
          legend=STD_LEGEND[:3] + [("mem", "Memory traffic"), ("role:ext", "External parts")],
          faded=("fetch",),
          setup_override={1: (1, "PC → RP2350", "Start host/eth.py; the image holds pad settings and the receiver registers"), 4: (4, "Host link → Receiver", "ERXB and ERXS set ring base and slot size; ERXCFG en = 1 and the rxg flag index")},
          note=[("i", "Without an engine", "Reception is a fixed hardware block: no engine, no FIFO. Engines can still wait on rxg as a pin. Simulation only; the analog Pmod is unbuilt.")])


def build_general():
    proto("how_a_protocol_runs", "How a protocol runs on Cleo (any program, any engine)",
          [E("Engine E0 (any of E0–E3)", "your_protocol.s", "Waits on a guard: edge, timer, FIFO", "and acts in that same clock")],
          [Pd("OUT", "uo_out", "out", 0, "out"), Pd("IN", "ui_in", "in", 0, "ret"), Pd("BUS", "uio", "od", 0, "line")],
          ("Device", ["Sensor, bus, cable or another chip"], "dev"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "rx0": [(7, 0)], "rxe0": [(8, 0)],
           "fetch": [(9, 0, "right")], "pe:OUT": [(10, 0, "on")], "pm:OUT": [(11, 0, "left")],
           "pm:IN": [(12, 0, "left")], "pe:IN": [(13, 0, "on")], "tx0": [(14, 0, "down")],
           "txl0": [(15, 0, "down")], "h_tx": [(16, 0, "right")]},
          [(5, "PC → RP2350", "The host script prepares what to send: bytes, words, commands"),
           (6, "RP2350 → Host link", "SEL e, then the stream bytes; H_RDY high means wait"),
           (7, "Host link → RX FIFO", "Each engine has its own 4-entry input FIFO"),
           (8, "RX FIFO → Engine", "pull, or auto-pull at the word boundary"),
           (9, "Memory → Engine", "The next guarded instruction is fetched in the engine's own memory slot"),
           (10, "Engine → Pads", "When the guard fires, the pin changes in that clock; pads are registered"),
           (11, "Pads → External parts → Device", "Plain 3.3 V logic, or through pull-ups, a transceiver or a level shifter"),
           (12, "Device → External parts → Pads", "The device answers or sends on its own"),
           (13, "Pads → Engine", "2-FF synchronizer; the armed guard reacts 3–4 clk after the pad edge"),
           (14, "Engine → TX FIFO", "Received bytes, and events (bit 8) such as errors or frame ends"),
           (15, "TX FIFO → Host link", "ESC e announces the engine's stream, then its bytes"),
           (16, "Host link → RP2350", "host/jspe.py splits the streams per engine")],
          "its host script", "the protocol program (.s)", mem=True,
          pmod=("External parts", ["Pull-ups, transceiver or level", "shifter, if the protocol needs it"], "ext"),
          legend=[("ctl", "Control"), ("out", "Outgoing data"), ("ret", "Returning data"), ("line", "Bus line"),
                  ("mem", "Memory"), ("role:ext", "External parts")],
          note=[("i", "Per protocol", "Three things change: the program (.s file and -D options), the pads (PAD owner, pin, open drain, invert) and the external parts (docs/spec/PINS.md section 5)."),
                ("i", "Which program", "Every program and its pads: the index under Protocols in DIAGRAMS.md (131 rows of docs/PROGRAMS_BY_PROTOCOL.md)."),
                ("i", "Status", "All programs run in simulation (ISS, RTL); 11 functions ran on an Arty S7-25 FPGA board; nothing has run on silicon.")])


def _handoff(d, P, flag, st_badge, g_badge, both=False):
    # producer (row 0) stores to memory via x=400; G0 flag between the rows on the right
    ey0, eh0, _, _ = P["eng_rows"][0]
    ey1, _, _, _ = P["eng_rows"][1]
    y = ey0 + eh0 - 10
    d.arrow([(ENG_X_, y), (400, y), (400, P["arb_y"] - 2)], "mem", badges=[(st_badge, 1, "on", 0.13)])
    gx, ya, yb = 688, ey0 + eh0 - 8, ey1 + 12
    d.arrow([(ENG_X_ + 230, ya), (gx, ya), (gx, yb), (ENG_X_ + 232, yb)], "ctl", both=both,
            badges=[(g_badge, 1, "on", 0.5)])
    d.text(658, ey0 + eh0 + 15, flag, 11, color="sub")


MEM_LEG = STD_LEGEND[:3] + [("mem", "Memory"), ("badge", "Step")]


def build_bridges():
    proto("bridge_uart_spi", "Bridge UART RX → SPI controller TX (bridge_uart_spi.s on E1 and E0)",
          [dict(E("Engine E1 · UART RX", "bridge_uart_spi.s E1 · 22 words", "8N1, mid-bit samples", "Ring producer, overrun check", rx=False, tx=True), eng=1),
           dict(E("Engine E0 · SPI", "bridge_uart_spi.s E0 · 23 words", "Mode 0, MSB first", "One byte per CS", rx=False, tx=False), eng=0)],
          [Pd("RXD", "ui_in[7]", "in", 0, "ret"), Pd("SCK", "uio[3]", "out", 1, "ctl"),
           Pd("CS", "uio[0]", "out", 1, "ctl"), Pd("MOSI", "uio[1]", "out", 1, "out")],
          ("UART sender, SPI target", ["Sender on RXD; target on", "SCK, CS, MOSI (MISO unused)"], "dev"),
          {"px:RXD": [(5, 0, "left", 0.3)], "pe:RXD": [(6, 0, "on")], "a2m": [(8, 0, "up")],
           "freq": [(10, 0, "left")], "fetch": [(11, 0, "right")], "pe:MOSI": [(12, 0, "on")],
           "px:MOSI": [(13, 0, "left", 0.72)], "tx0": [(14, 0, "up")], "txl0": [(15, 0, "down")], "h_tx": [(16, 0, "right")]},
          [(5, "UART sender → Pads", "8N1 at UBIT clk per bit: up to 3.57 Mbaud (UBIT 14) with senders at −2 %, 0, +2 %"),
           (6, "Pads → Engine E1", "Start edge, then mid-bit samples; RXD is an input (RXPIN), no pad is driven"),
           (7, "Engine E1 → Arbiter", "st the byte into ring slot WP; bit 15 = 0 marks the slot full. Slot still full: the byte is dropped (overrun)"),
           (8, "Arbiter → Memory", "Ring of 32 words at 480–511 (BR_RING, docs/spec/MEMMAP.md)"),
           (9, "Engine E1 → Engine E0", "sset #0 sets flag G0; E0 waits on G0 as a pin (BIND source 16, @c0)"),
           (10, "Engine E0 → Arbiter", "ld slot RP, then st the wrap mask to free it; ring empty: sclr #0 and wait for G0 again"),
           (11, "Memory → Engine E0", "The byte comes back one clock after the grant"),
           (12, "Engine E0 → Pads", "CS low, 8 SCK periods of BIT clk with MOSI, CS high ≥ CSDLY clk between bytes"),
           (13, "Pads → SPI target", "One byte per CS; MISO is not read"),
           (14, "Engine E1 → TX FIFO", "Events only: 1 framing error (byte still forwarded), 2 overrun (byte dropped)"),
           (15, "TX FIFO → Host link", "Engine 1's stream"),
           (16, "Host link → RP2350", "host/examples/bridge.py (BRIDGE = \"uart_spi\") prints the events; the data never reach it")],
          "host/examples/bridge.py", "bridge_uart_spi.s", mem=True, faded=("rx0", "rxe0"),
          setup_override={4: (4, "Host link → Engine", "EXEC the 31 init instructions and jmp entry, then RUN starts E0 and E1; the image loads every ring slot free (bit 15 = 1)")},
          after=lambda d, P: _handoff(d, P, "G0", 7, 9), legend=MEM_LEG,
          note=[("i", "Rate", "SPI byte period P = 9·BIT + 3·CSDLY + 36 clk; no drop while P ≤ 10·UBIT (BIT ≤ 6 at 3.57 Mbaud). A slower SPI side drops bytes once the ring fills: first drop near byte 307, 117, 68 at BIT 8, 12, 20."),
                ("i", "Status", "ISS and RTL in lockstep: sw/tests/test_bridge.py (ISS), test/test_bridge.py (RTL); scenarios/bridge_uart_spi.yaml runs on the ISS; not run on hardware.")])

    proto("bridge_i2c_uart", "Bridge I2C target write → UART TX (bridge_i2c_uart.s on E0 and E1)",
          [E("Engine E0 · I2C target", "bridge_i2c_uart.s E0 · 20 words", "Address match, ACK, write bytes", "Holds SCL low while G0 is set", rx=False, tx=False),
           dict(E("Engine E1 · UART TX", "bridge_i2c_uart.s E1 · 8 words", "8N1 at UBIT clk per bit", rx=False, tx=False), eng=1)],
          [Pd("TXD", "uo_out[0]", "out", 1, "out", nopmod=True), Pd("SCL", "uio[6]", "od", 0, "ctl"),
           Pd("SDA", "uio[5]", "od", 0, "out")],
          ("I2C controller, UART receiver", ["Controller writes to ADDR;", "receiver on TXD"], "dev"),
          {"pm:SDA": [(5, 0, "left")], "pe:SDA": [(6, 0, "on")], "a2m": [(8, 0, "up")],
           "freq": [(10, 0, "left")], "fetch": [(11, 0, "right")], "pe:TXD": [(12, 0, "on")],
           "px:TXD": [(13, 0, "left", 0.72)], "pe:SCL": [(14, 0, "on")]},
          [(5, "I2C controller → Pull-ups", "START, then the 7-bit address ADDR with R/W = 0 and the data bytes"),
           (6, "Pads → Engine E0", "Own address with a write: every byte is ACKed; a read or another address gets no ACK"),
           (7, "Engine E0 → Arbiter", "st the byte into the mailbox"),
           (8, "Arbiter → Memory", "One word at 479 (BR_MBOX, docs/spec/MEMMAP.md)"),
           (9, "Engine E0 ↔ Engine E1", "sset #0: G0 = mailbox full. E1 waits on it; only E0 sets it, only E1 clears it"),
           (10, "Engine E1 → Arbiter", "ld the mailbox, then sclr #0 empties it"),
           (11, "Memory → Engine E1", "The byte comes back one clock after the grant"),
           (12, "Engine E1 → Pads", "Start bit as soon as the mailbox fills, 8 data bits, stop bit ≥ UBIT"),
           (13, "Pads → UART receiver", "Idle-high 3.3 V line"),
           (14, "Engine E0 → Pads", "Back-pressure: after the ACK, SCL is held low until the mailbox is empty (3 275 clk at UBIT 434)")],
          "host/examples/bridge.py", "bridge_i2c_uart.s", mem=True, faded=("rx0", "rxe0", "rx1", "rxe1", "h_tx"),
          setup_override={4: (4, "Host link → Engine", "EXEC the init instructions and jmp entry, then RUN starts E0 and E1; after that the host only watches")},
          pmod=("Pull-ups", ["2 × 4.7 kΩ to 3.3 V"], "ext", 764, 176),
          after=lambda d, P: _handoff(d, P, "G0", 7, 9, both=True),
          legend=STD_LEGEND[:3] + [("mem", "Memory"), ("role:ext", "External parts"), ("badge", "Step")],
          note=[("i", "Rate", "38.8 kB/s at 400 kHz, 9.96 kB/s at 100 kHz (12-byte writes with START, address, STOP; UBIT 50). SMBus: each stretch < 25 ms needs > 400 baud; 32 bytes in 25 ms need > 13 kbaud."),
                ("i", "Status", "ISS and RTL in lockstep: sw/tests/test_bridge.py (ISS), test/test_bridge.py (RTL); host/examples/bridge.py BRIDGE = \"i2c_uart\" not run on hardware.")])


def build_monitor():
    proto("monitor", "SPI monitor: two engines listen, no pad is driven (spi_mon.s on E0 and E1)",
          [E("Engine E0 · MOSI", "spi_mon.s · 14 words, shared", "Samples MOSI on each SCK edge", "Frame events on CS", rx=False, tx=True),
           E("Engine E1 · MISO", "spi_mon.s, same code", "Samples MISO", rx=False, tx=True)],
          [Pd("SCK", "uio[3]", "in", 0, "ctl"), Pd("CS", "uio[0]", "in", 0, "ctl"), Pd("MOSI", "uio[1]", "in", 0, "out"),
           Pd("MISO", "uio[2]", "in", 1, "ret"), Pd("SCK, CS", "uio[3, 0]", "in", 1, "ctl", noext=True)],
          ("SPI bus under watch", ["Controller and target talk;", "Cleo only listens"], "dev"),
          {"px:SCK": [(5, 0, "left", 0.3)], "pe:MOSI": [(6, 0, "on")], "pe:MISO": [(7, 0, "on")],
           "tx0": [(8, 0, "down")], "tx1": [(9, 0, "down")], "txl0": [(10, 0, "down")], "h_tx": [(11, 0, "right")]},
          [(5, "SPI bus → Pads", "The controller clocks SCK with CS low; MOSI from the controller, MISO from the target"),
           (6, "Pads → Engine E0", "2-FF synchronizer; MOSI sampled when the SCK edge is seen (modes 0, 3; MODE12 = 1 for 1, 2)"),
           (7, "Pads → Engine E1", "The same code samples MISO; SCK and CS reach E1 through its own BIND"),
           (8, "Engine E0 → TX FIFO E0", "evt 1 CS fall, MOSI bytes MSB first, evt 2 CS rise; evt 3 cut mid-byte, evt 63 LOST"),
           (9, "Engine E1 → TX FIFO E1", "MISO bytes: the n-th pairs with the n-th MOSI byte"),
           (10, "TX FIFOs → Host link", "Both streams, each announced by ESC e"),
           (11, "Host link → RP2350", "host/monitor.py spi() rebuilds the frames: start, end, mosi, miso, lost")],
          "host/monitor.py", "spi_mon.s", faded=("ctl_pad",),
          setup_override={3: (3, "Host link → Pads", "Nothing written: the program has no .pad, so every pad keeps enable = 0 (formal: a_mon, the pad drives nothing)"),
                          4: (4, "Host link → Engine", "EXEC the init (BIND: SCK, CS and the data pin of each engine), then RUN starts both engines")},
          legend=STD_LEGEND,
          note=[("i", "Rates", "SCK 12.5 MHz in simulation (bench ≤ 8 MHz until measured). The host link sets the sustained rate: SCK ≤ 830 kHz at B = 16, ≤ 3.3 MHz with the PIO link; faster traffic is lossless in bursts, then evt 63 LOST."),
                ("i", "Other monitors", "uart_mon.s (two lines on two engines), i2c_mon.s, usb_sniff.s, i2c_busw.s, can2b.s LISTEN=1: the same shape, inputs only."),
                ("i", "Status", "ISS and RTL in lockstep (test/test_monitor.py, sw/tests/test_mon1.py); not run on hardware.")])


def build_d2():
    proto("fault_injection", "Fault injection: a fault word per engine, written by the host, read by the engine (uart_tx.s FAULTS=1)",
          [dict(E("Engine E1 · UART RX", "uart_rx.s · ORG 64, PARITY=1", "Checks start, parity, stop", rx=False, tx=True), eng=1),
           dict(E("Engine E0 · UART TX", "uart_tx.s -D FAULTS=1 · 29 + 1 words", "Reads the fault word", "in every start bit", rx=True, tx=False), eng=0)],
          [Pd("TXD", "uo_out[0]", "out", 1, "out"), Pd("RXD", "ui_in[7]", "in", 0, "ret")],
          ("Pmod jumper", ["uo_out[0] → ui_in[7]; or the", "receiver under test"], "ext"),
          {"usb": [(5, 0, "down")], "h_rx": [(6, 0, "left", 0.75)], "l2a": [(7, 0, "up")], "a2m": [(8, 0, "up")],
           "rx1": [(9, 0)], "freq": [(10, 0, "left")], "fetch": [(11, 0, "right")], "pe:TXD": [(12, 0, "on")],
           "px:TXD": [(13, 0, "left", 0.72)], "pe:RXD": [(14, 0, "on")], "tx0": [(15, 0, "down")],
           "txl0": [(16, 0, "down")], "h_tx": [(17, 0, "right")]},
          [(5, "PC → RP2350", "host/fault.py campaign(seed 2026): 6 of 24 characters get a parity, stop-bit-0 or break fault; the same seed gives the same list"),
           (6, "RP2350 → Host link", "Between characters: WRMEM one word ARMED[15] TYPE[14:12] POS[11:8] ARG[7:0]; fault.py refuses undefined TYPEs"),
           (7, "Host link → Arbiter", "The write uses a free memory slot"),
           (8, "Arbiter → Memory", "FAULT_W + engine: words 475–478, one per engine (docs/spec/MEMMAP.md)"),
           (9, "Host link → RX FIFO E0", "The next character on engine 0's stream, 8E1 at 1 Mbaud"),
           (10, "Engine E0 → Arbiter", "In every start bit: ld the fault word"),
           (11, "Memory → Engine E0", "ARMED: TYPE 1 inverts the parity bit, 2 sends stop bit 0, 3 holds the line low ARG bits; then st 0: it fires once"),
           (12, "Engine E0 → Pads", "The character, with the fault, on TXD"),
           (13, "Pads → Jumper → Pads", "uo_out[0] back to ui_in[7]"),
           (14, "Pads → Engine E1", "uart_rx.s samples start, data, parity and stop"),
           (15, "Engine E1 → TX FIFO", "Parity fault → event 2, stop 0 → event 1, break → 0x00 + event 1"),
           (16, "TX FIFO → Host link", "Engine 1's stream"),
           (17, "Host link → RP2350", "Every fault must show up exactly once, at its character (scenarios/fault_campaign_uart.yaml)")],
          "host/fault.py", "uart_tx.s (-D FAULTS=1) and uart_rx.s", mem=True,
          legend=STD_LEGEND[:3] + [("mem", "Memory"), ("role:ext", "External parts"), ("badge", "Step")],
          note=[("i", "Other programs", "Same word, other faults: i2c_tgt.s NACK, longer stretch, not addressed, SDA low; spi_tgt.s XOR mask or bit slip on a response byte; can.s CRC error. Hot-unplug needs no program: PAD enable = 0."),
                ("i", "Cost", "uart_tx.s FAULTS=1: 29 words + the fault word, BIT ≥ 46 clk (≤ 1.08 Mbaud); default images are byte-identical."),
                ("i", "Status", "Simulation: ISS, and the UART faults also RTL in lockstep; not run against a real device.")])

    MAP = [("0–421", ["Code, tables,", "per-image regions"]), ("422–454", ["MDIO_BOX", "mdio_phy"]),
           ("455–464", ["SWD_BOX", "swd_dp"]), ("465–474", ["USB_BUF", "usb_ls, usb_hc"]),
           ("475–478", ["FAULT_W", "FAULTS=1"]), ("479", ["BR_MBOX", "i2c → uart"]), ("480–511", ["BR_RING", "uart → spi"])]

    def mem_map(d, P):
        y = P["chip_bottom"] + 34
        d.text(30, y, "Program memory, 512-word build: the chip-wide map (docs/spec/MEMMAP.md)", 13, bold=True, color="text")
        x, gap, w0 = 30, 6, 190
        w = (930 - x - w0 - gap * (len(MAP) - 1)) / (len(MAP) - 1)
        for k, (t, s) in enumerate(MAP):
            bw = w0 if k == 0 else w
            d.box(x, y + 14, bw, 74, t, s, role="mem")
            x += bw + gap
        P["chip_bottom"] = y + 88

    proto("memory_data", "Data in program memory: tables, buffers, rings and the feeder",
          [E("Engine E0 (any of E0–E3)", "A program with a data region", "ld / st in its own memory slot", "Table, buffer, ring or mailbox")],
          [Pd("OUT", "uo_out", "out", 0, "out"), Pd("IN", "ui_in", "in", 0, "ret")],
          ("Device", ["Controller, PHY, debugger", "or reader on the bus"], "dev"),
          {"h_rx": [(5, 0, "left", 0.75)], "l2a": [(6, 0, "down")], "a2m": [(7, 0, "up")], "freq": [(8, 0, "left")],
           "fetch": [(9, 0, "right")], "pe:OUT": [(10, 0, "on")], "pe:IN": [(11, 0, "on")], "a2f": [(12, 0, "up")],
           "f2rx": [(13, 1, "right", 0.15)], "m2a": [(14, 0, "down")], "h_tx": [(15, 0, "right")]},
          [(5, "RP2350 → Host link", "WRMEM: register maps, reply data, frames, fault words; RDMEM to read back"),
           (6, "Host link → Arbiter", "Host accesses take free slots only; each engine keeps its own slot"),
           (7, "Arbiter → Memory", "Into the program's region: a fixed region of the chip-wide map, or a per-image region below MEM_DATA (.reserve)"),
           (8, "Engine E0 → Arbiter", "ld / st in the engine's slot: look up a register, store a received byte, advance a ring pointer"),
           (9, "Memory → Engine E0", "The word one clock after the grant"),
           (10, "Engine E0 → Pads", "The reply on the wire comes from memory (EEPROM read, register value, PHY register)"),
           (11, "Pads → Engine E0", "Written data the engine stores (EEPROM page write, register write)"),
           (12, "Arbiter → Feeder", "jspe_feed reads FLEN bytes from FADDR after the host writes FEED, in free slots"),
           (13, "Feeder → RX FIFO E0", "Bytes straight into the engine's input FIFO, no host link bandwidth (eth_tx.s)"),
           (14, "Memory → Arbiter", "RDMEM reply: what the engine stored, a ring slot or the 10BASE-T RX ring"),
           (15, "Host link → RP2350", "The host sees the data without stopping the engine")],
          "its host script", "the program", mem="feed", after=mem_map,
          legend=STD_LEGEND[:3] + [("mem", "Memory traffic"), ("badge", "Step")],
          note=[("i", "Per-image regions", "Below MEM_DATA = 422, sized by -D TOP and the options: i2c_eeprom 158–421, spi_flash 277–421, 10BASE-T RX ring 294–421, spi_mwt 320–383, i2c_regs 358–421, eth_tx.s frame buffer FBUF; the assembler rejects overlaps."),
                ("i", "Programs", "Index rows drawn here: uart_echo, lin_resp, spi_3wt, spi_mwt, spi_flash, i2c_eeprom, i2c_regs, mii_tx, mdio_phy, swd_dp, em4100."),
                ("i", "Status", "Simulation (ISS, RTL); uart_echo ran on the Arty S7-25 FPGA board; nothing on silicon.")])
