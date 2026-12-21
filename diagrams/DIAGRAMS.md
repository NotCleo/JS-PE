# Cleo diagrams

Numbered flow diagrams (UML calls this a *communication diagram*: blocks, arrows, and numbered messages on the arrows). Every diagram comes in a light and a dark SVG; the `<picture>` snippets below pick the one that matches the reader's GitHub theme. PNG copies at 2x are rendered into `build/png/` (not committed). Regenerate from the repository root with `python3 diagrams/gen/run.py diagrams && python3 diagrams/gen/package.py diagrams` (needs Pillow, the Inter font and rsvg-convert).

## Concepts

### When Cleo helps: hard IP and physical interface present or missing

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/four_cases.dark.svg">
  <img alt="When Cleo helps: hard IP and physical interface present or missing" src="01_concepts/four_cases.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | Case 1 | Ideal: the board already has the IP and the line parts |
| 2 | Case 2 | A breakout PCB adds the transceiver; GPIOs are routed to the existing IP |
| 3 | Case 3 | Line parts exist (or the protocol is plain 3.3 V logic) but no IP: Cleo loads a program instead of a CPU core bit-banging |
| 4 | Case 4 | Worst case: breakout for the analog part plus Cleo for the digital part, e.g. 10BASE-T: the Pmod carries the MagJack, line driver and comparator |

</details>

### Hard IP: mode setup

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/hard_ip_setup.dark.svg">
  <img alt="Hard IP: mode setup" src="01_concepts/hard_ip_setup.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | Inside CPU | Boot runs the IP's driver |
| 2 | CPU → Hard IP | Write the mode into config registers: speed, data bits, parity, bit order, controller or target |
| 3 | CPU → Hard IP | Set interrupt enables and FIFO thresholds |
| 4 | CPU → DDR | Big IPs only: build the buffer-descriptor list in DDR, then write its address into the IP |
| 5 | CPU → Hard IP | Set the enable bit; the IP is now live |
| 6 | IP ↔ PHY ↔ Device | Optional: link negotiation (Ethernet auto-negotiation, USB speed detect) |

</details>

### Hard IP: transmit

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/hard_ip_tx.dark.svg">
  <img alt="Hard IP: transmit" src="01_concepts/hard_ip_tx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | CPU → DDR | The application builds the data to send |
| 2 | CPU → Hard IP | Small IP: write bytes into the TX FIFO. Big IP: write a descriptor in DDR, then ring the doorbell register |
| 3 | DDR → Hard IP | Big IP only: DMA fetches the bytes into the TX FIFO |
| 4 | Inside Hard IP | The FSM adds framing (start/stop, parity, preamble, CRC), orders the bits, times each one with the clock divider |
| 5 | Hard IP → PHY | Logic-level bits, one per bit period |
| 6 | PHY → Device | Converted to line levels (differential, through magnetics, ...) |
| 7 | Hard IP → CPU / DDR | Interrupt: FIFO low or frame done; a big IP also writes the done status into the descriptor |
| 8 | Inside CPU | Refill the FIFO or free the buffer, then repeat from 1 |

</details>

### Hard IP: receive

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/hard_ip_rx.dark.svg">
  <img alt="Hard IP: receive" src="01_concepts/hard_ip_rx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | CPU → DDR | Big IP: place empty buffers and descriptors first (a small IP skips this) |
| 2 | Device → PHY | The device drives the line, whenever it wants |
| 3 | PHY → Hard IP | Line levels become logic 0 and 1 |
| 4 | Inside Hard IP | Detect the frame start, sample each bit mid-period, deserialize in the set bit order, check parity or CRC, strip the framing |
| 5 | Hard IP → DDR | Small IP: the byte lands in the RX FIFO. Big IP: DMA writes data plus length and error status into the buffer |
| 6 | Hard IP → CPU | Interrupt: data ready, frame received or error (or the CPU polls status) |
| 7 | CPU ← IP / DDR | The CPU reads the RX FIFO register (small IP) or the buffer in DDR (big IP) |
| 8 | Inside CPU | Process the data, hand the empty buffer back to the IP |

</details>

### Case 3: hard IP missing, physical interface present — Cleo fills the IP

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/cleo_case_a.dark.svg">
  <img alt="Case 3: hard IP missing, physical interface present — Cleo fills the IP" src="01_concepts/cleo_case_a.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Mode setup (once)**

| Step | Where | What happens |
|---|---|---|
| 1 | Core → Cleo | Load the protocol program and its parameters into Cleo's program memory; the program is the mode |

**Transmit**

| Step | Where | What happens |
|---|---|---|
| 2 | SRAM → core | The core fetches the bytes to send |
| 3 | Core → Cleo | Bytes go over the host link (H_RX), paced by H_RDY |
| 4 | Inside Cleo | An engine frames, orders and times each bit as the program says |
| 5 | Cleo → PHY | Logic-level bits on the protocol pads, through the Pmod header |
| 6 | PHY → Device | The existing interface converts to line levels |

**Receive**

| Step | Where | What happens |
|---|---|---|
| 7 | Device → PHY | The device drives the line |
| 8 | PHY → Cleo | Logic-level bits arrive on the protocol pads |
| 9 | Inside Cleo | An engine detects the start, samples, deserializes, checks parity or CRC |
| 10 | Cleo → core | Clean bytes come back over the host link (H_TX) |
| 11 | Core → SRAM | Stored; the core never handled a single bit |

</details>

### Case 4: hard IP and physical interface missing — Cleo plus a breakout Pmod

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/cleo_case_b.dark.svg">
  <img alt="Case 4: hard IP and physical interface missing — Cleo plus a breakout Pmod" src="01_concepts/cleo_case_b.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Hardware setup (once)**

| Step | Where | What happens |
|---|---|---|
| 0 | Breakout → Pmod header | Plug in the breakout carrying only line parts, e.g. MagJack, line driver and comparator for 10BASE-T |

**Mode setup (once)**

| Step | Where | What happens |
|---|---|---|
| 1 | Core → Cleo | Load the protocol program and its parameters into Cleo's program memory; e.g. 10BASE-T: eth_tx.s and the jspe_eth_rx registers |

**Transmit**

| Step | Where | What happens |
|---|---|---|
| 2 | SRAM → core | The core fetches the bytes to send |
| 3 | Core → Cleo | The frame goes over the host link (H_RX) into program memory (WRMEM) |
| 4 | Inside Cleo | eth_tx.s sends the frame from memory (feeder): preamble and SFD from the program, then the Manchester-coded bytes; the FCS is in the frame |
| 5 | Cleo → Breakout | Logic-level bits on the protocol pads, through the Pmod header |
| 6 | Breakout → Device | Magnetics couple the signal onto the cable |

**Receive**

| Step | Where | What happens |
|---|---|---|
| 7 | Device → Breakout | The device drives the line |
| 8 | Breakout → Cleo | Logic-level bits arrive on the protocol pads |
| 9 | Inside Cleo | The jspe_eth_rx hardware block decodes Manchester, finds the SFD, checks CRC-32 and writes the frame into a memory ring |
| 10 | Cleo → core | The core reads the frame from the ring (RDMEM) over H_TX |
| 11 | Core → SRAM | Stored; the core never handled a single bit |

</details>

### Cleo: how a protocol program is loaded and started

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/cleo_load.dark.svg">
  <img alt="Cleo: how a protocol program is loaded and started" src="01_concepts/cleo_load.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Load and start (host/jspe.py load())**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Assemble with sw/jspe_asm.py into a .bin image; copy it and the host script to the RP2350 |
| 2 | RP2350 → Host link | Bring-up: clock from tt.clock_project_PWM, reset released, then SYNC |
| 3 | Host link → RP2350 | Reply ESC 0xC4 + ID 0x4A10: the link works |
| 4 | RP2350 → Host link | Replay the image records: CLK check, then STOP and RST of the image's engines |
| 5 | Host link → Pads | REG records: SLOTMAP, input filters, PAD owner / mode with enable = 0 |
| 6 | Host link → Arbiter → Memory | MEM records: WRMEM in chunks of up to 256 words, written in free slots |
| 7 | Memory → Host link → RP2350 | RDMEM read-back and compare; a mismatch stops the load |
| 8 | Host link → Engine | EXEC injects the init instructions and jmp entry into the stopped engine |
| 9 | Host link → Pads | PAD records again, now with enable = 1: no pad drives a wrong level during setup |
| 10 | Host link → Engine | RUN mask: every engine in the mask starts in the same clock |
| 11 | Engine ↔ Arbiter ↔ Memory | The engine fetches its next instruction in its own slot; one prefetch word, jumps folded |

</details>

### Cleo: transmit path inside the chip

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/cleo_tx.dark.svg">
  <img alt="Cleo: transmit path inside the chip" src="01_concepts/cleo_tx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Transmit**

| Step | Where | What happens |
|---|---|---|
| 1 | RP2350 → Host link | Stream bytes after SEL e; 0x1B is escaped |
| 2 | Host link → RX FIFO E0 | Each byte enters the engine's 4-entry FIFO |
| 3 | RX FIFO → Engine E0 | pull, or auto-pull at the word boundary in the same clock as the last bit |
| 4 | Memory → Engine E0 | The next guarded instruction is already armed (prefetch) |
| 5 | Engine E0 → Pads | When the guard fires (timer tock, edge, FIFO level) the pin changes in that clock; follow mode copies the shifter's out bit every clock |
| 6 | Pads → Device | Registered output flip-flop to the pad; timer events reach the pad cycle-exact |
| 7 | Host link → RP2350 | H_RDY goes high when the FIFO is nearly full; the host UART's CTS stops within one byte |

</details>

### Cleo: receive path inside the chip

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/cleo_rx.dark.svg">
  <img alt="Cleo: receive path inside the chip" src="01_concepts/cleo_rx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Receive**

| Step | Where | What happens |
|---|---|---|
| 1 | Device → Pads | The device drives the line whenever it wants |
| 2 | Pads → Engine E0 | 2-FF synchronizer (+ optional 3-sample filter); an edge is latched even while the engine is busy |
| 3 | Inside Engine E0 | The armed guard fires 3–4 clk after the pad edge: start the bit timer, sample mid-bit, shift into S |
| 4 | Engine E0 → TX FIFO | At the word boundary the byte is pushed; evt #n adds an event code (bit 8 set) |
| 5 | TX FIFO → Host link | Stream change announced (ESC e), then data; a stream is served until empty |
| 6 | Host link → RP2350 | Bytes and events on H_TX; jspe.py poll() splits them per engine |

</details>

## Use cases

### Four ways to use Cleo in a test setup

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_use_cases/four_uses.dark.svg">
  <img alt="Four ways to use Cleo in a test setup" src="02_use_cases/four_uses.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**A · Fake sensor: the sensor arrives in 3 weeks, the driver is due now**

| Step | Where | What happens |
|---|---|---|
| 1 | Laptop → Cleo | Loads the fake sensor and picks a fault |
| 2 | SoC → Cleo | Asks for a reading |
| 3 | Cleo → SoC | Replies, correctly or with the fault |

**B · Fake controller: a new sensor chip, but no board to drive it**

| Step | Where | What happens |
|---|---|---|
| 1 | Laptop → Cleo | Sends a test command |
| 2 | Cleo → chip | Drives the bus |
| 3 | Chip → Cleo | Answers |
| 4 | Cleo → Laptop | Returns the answer for checking |

**C · Translator: only I2C free, the old module takes only UART**

| Step | Where | What happens |
|---|---|---|
| 1 | Controller → Cleo | Writes over I2C (Cleo is an I2C target) |
| 2 | Cleo → module | Sends the same bytes over UART (one way, writes only) |

**D · Listener: a board fails once an hour and nobody knows why**

| Step | Where | What happens |
|---|---|---|
| 1 | SoC ↔ sensor | Talk normally |
| 2 | Bus → Cleo | Cleo watches with every pad enable at 0: it cannot drive the bus |
| 3 | Cleo → Laptop | The traffic is logged with events |

**Status**

| Step | Where | What happens |
|---|---|---|
| i | All four | Programs exist in the repository and pass in simulation (ISS and RTL); none has run on silicon yet |

</details>

### Testing a sensor driver without Cleo

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_use_cases/test_methods.dark.svg">
  <img alt="Testing a sensor driver without Cleo" src="02_use_cases/test_methods.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**A · Software only (i2c-stub) — good for driver logic; can't test anything on the wires**

| Step | Where | What happens |
|---|---|---|
| 1 | Driver → I2C core | The driver asks to read |
| 2 | Core → i2c-stub | The kernel passes it to a fake chip in RAM |
| 3 | i2c-stub → core | The value comes back |
| 4 | Core → driver | No clock, no stretching, no timing |

**B · Real sensor + analyzer — good for normal operation; can't create a fault on demand**

| Step | Where | What happens |
|---|---|---|
| 1 | SoC → sensor | The SoC asks |
| 2 | Sensor → SoC | The sensor replies |
| 3 | Bus → analyzer | The analyzer records it |

**C · Substitute sensor — faults on real wires; quality depends on what you build it from**

| Step | Where | What happens |
|---|---|---|
| 1 | Laptop → fake | Loads your fake sensor |
| 2 | SoC → fake | The SoC asks |
| 3 | Fake → SoC | The fake replies, or misbehaves on purpose |

**Where Cleo fits**

| Step | Where | What happens |
|---|---|---|
| i | MCU firmware | Timing varies with interrupts; easy to change |
| i | FPGA | Exact timing; slow to change (rebuild the bitstream) |
| i | RP2040 / RP2350 PIO | Exact timing; easy to change |
| i | Cleo | Exact reactions (3–4 clk); easy to change; the current SCL-stretch fault moves in 16-clock steps |

</details>

### Testing a Linux I2C sensor driver with Cleo as the sensor

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_use_cases/linux_driver.dark.svg">
  <img alt="Testing a Linux I2C sensor driver with Cleo as the sensor" src="02_use_cases/linux_driver.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | Script → Cleo | Loads the fake-sensor program and says which fault to create |
| 2 | App → sensor driver | An app asks Linux for the temperature |
| 3 | Sensor driver → controller driver | Works out which sensor register to read |
| 4 | Controller driver → peripheral | Writes the SoC's I2C registers |
| 5 | Peripheral → SCL | The I2C peripheral drives SCL and sends the address |
| 6 | Cleo → SCL | Cleo answers as the sensor, and can hold SCL low (stretch) |
| 7 | Cleo → SDA | Cleo sends the data, or the fault |
| 8 | Peripheral → controller driver | The value or an error travels back up |
| 9 | Controller driver → sensor driver | Timeouts, retries and bus recovery run here |
| 10 | Sensor driver → app | The app gets the reading, or a clean error |

**Faults Cleo can create**

| Step | Where | What happens |
|---|---|---|
| i | Holds SCL low | Real cause: sensor busy measuring. A good driver waits, then times out cleanly |
| i | No ACK | Real cause: sensor unplugged or asleep. A good driver retries or returns an error |
| i | Holds SDA low | Real cause: sensor stuck mid-byte. A good driver recovers the bus or reports it |
| i | Impossible value | Real cause: failing sensor (900 °C). A good driver rejects it, if it checks ranges |

</details>

## Protocols

### JTAG controller (jtag_ctrl.s)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/jtag_ctrl.dark.svg">
  <img alt="JTAG controller (jtag_ctrl.s)" src="03_protocols/jtag_ctrl.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from jtag_ctrl.s and start host/debug.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/debug.py Jtag builds a scan: TMS path, IR or DR bits |
| 6 | RP2350 → Host link | Per command: header byte (held level, to-TMS bit, bit count − 1) and one data byte |
| 7 | Host link → RX FIFO E0 | Bytes land in engine 0's 4-entry input FIFO |
| 8 | RX FIFO → Engine E0 | The engine pulls the header, then the data byte into its shifter |
| 9 | Engine E0 → Pads | Each TCK period: TMS and TDI set, TCK toggled by the bit timer |
| 10 | Pads → Target | TCK, TMS, TDI reach the target's TAP state machine |
| 11 | Target → Pads | The target shifts TDO out on the falling TCK edge |
| 12 | Pads → Engine E0 | TDO passes the 2-FF synchronizer and is sampled into the shifter |
| 13 | Engine E0 → TX FIFO | One TDO byte per command is pushed |
| 14 | TX FIFO → Host link | The link sends it on engine 0's stream |
| 15 | Host link → RP2350 | H_TX carries the byte; debug.py rebuilds IDCODE or DR contents |

</details>

### UART TX and RX (uart_tx.s on E0, uart_rx.s on E1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/uart.dark.svg">
  <img alt="UART TX and RX (uart_tx.s on E0, uart_rx.s on E1)" src="03_protocols/uart.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from uart_tx.s + uart_rx.s and start host/examples/uart.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/uart.py sends text; one stream byte per character (two for 9 bits) |
| 6 | RP2350 → Host link | SEL 0, then the bytes; H_RDY low means the chip can take one more |
| 7 | Host link → RX FIFO E0 | Bytes queue in engine 0's input FIFO |
| 8 | RX FIFO → Engine E0 | Auto-pull at the word boundary: the next byte loads while the stop bit runs |
| 9 | Engine E0 → Pads | TXD follows the shifter's out tap, one bit per BIT clocks; optional CTS holds the next start bit |
| 10 | Pads → UART device | Idle-high 3.3 V line, LSB first (MSB and inverted line are options) |
| 11 | UART device → Pads | The partner's TX arrives on RXD |
| 12 | Pads → Engine E1 | Falling start edge re-times the bit timer; each bit sampled mid-period |
| 13 | Engine E1 → TX FIFO | Received byte pushed; event 1 framing error, event 2 parity error |
| 14 | TX FIFO → Host link | Sent on engine 1's stream |
| 15 | Host link → RP2350 | uart.py prints what came back |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Limits at 50 MHz | TX 4.5 Mbaud, RX 3.3 Mbaud 8N1 (program bounds). RS-485, LIN, DMX512, MIDI, IrDA use the same pads with uart_frm.s, uart_brk.s and related programs. |

</details>

### SPI controller (spi_ctrl.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/spi_ctrl.dark.svg">
  <img alt="SPI controller (spi_ctrl.s on E0)" src="03_protocols/spi_ctrl.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from spi_ctrl.s and start host/examples/spi.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/spi.py builds a transfer |
| 6 | RP2350 → Host link | Stream: [n], then n words to send (n = 1–255) |
| 7 | Host link → RX FIFO E0 | Words queue in the 4-entry FIFO |
| 8 | RX FIFO → Engine E0 | Auto-pull loads the next word at each word boundary |
| 9 | Engine E0 → Pads | CS low (CSDLY setup), then SCK toggles while MOSI follows the shifter |
| 10 | Pads → Target | SCK, CS, MOSI reach the target; CPOL by pad invert |
| 11 | Target → Pads | The target drives MISO |
| 12 | Pads → Engine E0 | MISO sampled on the CPHA edge into the same shifter |
| 13 | Engine E0 → TX FIFO | Each word read back is pushed |
| 14 | TX FIFO → Host link | Engine 0's stream |
| 15 | Host link → RP2350 | n words return; CS rises after the last word |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rates at 50 MHz | 6.25 MHz read/write, 8.3 MHz write-only, 12.5 MHz with the solo slot map. WL > 8 adds 3 words. NCS=4 adds open-drain chip selects on uio[4], uio[5], uio[6]. |

</details>

### SPI target with a register table (spi_tgt.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/spi_tgt.dark.svg">
  <img alt="SPI target with a register table (spi_tgt.s on E0)" src="03_protocols/spi_tgt.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from spi_tgt.s and start host/examples/spi.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | Host link → Arbiter | WRMEM writes the register table (the reply bytes) into free memory slots |
| 6 | Arbiter → Memory | Table words stored next to the program |
| 7 | Controller → Pads | The controller under test pulls CS low and starts SCK |
| 8 | Pads → Engine E0 | CS fall and SCK edges are the guards; MOSI shifts in the register address |
| 9 | Engine E0 → Arbiter | ld request: table address = base + register number |
| 10 | Memory → Engine E0 | The reply word comes back one clock after the grant |
| 11 | Engine E0 → Pads | MISO driven within 4 clk + pad of CS falling; released (Z) while CS is high |
| 12 | Pads → Controller | The controller reads the register value |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Timing rule | CS high ≥ 500 ns between transfers, first sampling edge ≥ 140 ns after CS falls, SCK ≤ 4 MHz (2 MHz is the requirement; about 6 MHz in the solo slot map). The host can rewrite the table while the bus is idle. |

</details>

### I2C controller (i2c_ctrl.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/i2c_ctrl.dark.svg">
  <img alt="I2C controller (i2c_ctrl.s on E0)" src="03_protocols/i2c_ctrl.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from i2c_ctrl.s and start host/examples/i2c.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/i2c.py builds a transaction |
| 6 | RP2350 → Host link | Two bytes per step: flags (START, transfer, ninth bit, STOP) and data (0xFF to read) |
| 7 | Host link → RX FIFO E0 | Step pairs queue in the FIFO |
| 8 | RX FIFO → Engine E0 | The engine takes one step at a time |
| 9 | Engine E0 → Pads | Open drain: the pad is driven only to 0; a 1 releases it and the pull-up raises the line |
| 10 | Pads → Pull-ups → Target | SCL timing from TLOW and THIGH; the engine waits while the target holds SCL low |
| 11 | Target → SDA | The target pulls SDA for ACK and read data; the engine samples it at SCL high |
| 12 | Engine E0 → TX FIFO | Per byte: two bytes as sampled on the bus; event 3 if SCL was held past the deadline |
| 13 | TX FIFO → Host link | Engine 0's stream |
| 14 | Host link → RP2350 | i2c.py checks ACKs and read data |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rates | 100 and 400 kHz; Fast-mode Plus controller 0.83 MHz. RECOV=1 adds bus recovery (up to 9 SCL pulses, then STOP). |

</details>

### I2C target: Cleo plays the sensor (i2c_tgt.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/i2c_tgt.dark.svg">
  <img alt="I2C target: Cleo plays the sensor (i2c_tgt.s on E0)" src="03_protocols/i2c_tgt.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from i2c_tgt.s and start your test script |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | Your test script picks the sensor's address and the values or fault to return |
| 6 | Controller → Pull-ups | The SoC's I2C peripheral sends START and the address |
| 7 | Pull-ups → Pads | SCL and SDA arrive at the open-drain pads |
| 8 | Pads → Engine E0 | The engine shifts in the address on SCL rising, ACKs its own address by pulling SDA low |
| 9 | Engine E0 → TX FIFO | Address byte, then any register byte written by the controller |
| 10 | TX FIFO → Host link | Engine 0's stream |
| 11 | Host link → RP2350 | The script sees which register the driver asked for |
| 12 | RP2350 → Host link | The reply bytes for the read |
| 13 | Host link → RX FIFO E0 | Meanwhile SCL is held low (clock stretching) until they arrive |
| 14 | RX FIFO → Engine E0 | The engine releases SCL and shifts the byte out |
| 15 | Engine E0 → Pads | SDA driven low for 0 bits, released for 1 bits |
| 16 | Pads → Controller | The driver receives the value, or the fault you chose |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Fault build | -D FAULTS=1 adds a fault word per engine: NACK chosen ACK slots, stretch SCL, ignore its address, or hold SDA low. Options: TEN (10-bit address), GC (general call), PEC (SMBus CRC). |

</details>

### SWD host (swd_host.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/swd_host.dark.svg">
  <img alt="SWD host (swd_host.s on E0)" src="03_protocols/swd_host.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from swd_host.s and start host/debug.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/debug.py swd_xfer, swd_line_reset, swd_jtag_to_swd, swd_targetsel |
| 6 | RP2350 → Host link | Request byte (+ 4 data bytes and parity for writes), or a raw header and data byte |
| 7 | Host link → RX FIFO E0 | Queued for engine 0 |
| 8 | RX FIFO → Engine E0 | The engine builds the 8-bit request |
| 9 | Engine E0 → Pads | SWDIO driven for the request, released for turnaround |
| 10 | Pads → Target | SWCLK clocks the target's debug port |
| 11 | Target → SWDIO | The target drives the 3-bit ACK and, for reads, 32 data bits and parity |
| 12 | Engine E0 → TX FIFO | ACK byte (+ 4 data bytes and parity for OK reads) |
| 13 | TX FIFO → Host link | Engine 0's stream |
| 14 | Host link → RP2350 | debug.py checks the ACK and parity |

</details>

### MDIO station, clause 22 and 45 (mdio_ctrl.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/mdio_ctrl.dark.svg">
  <img alt="MDIO station, clause 22 and 45 (mdio_ctrl.s on E0)" src="03_protocols/mdio_ctrl.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from mdio_ctrl.s and start host/eth.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/eth.py c22_read, c22_write, c45_* build the frame |
| 6 | RP2350 → Host link | Header 2 bytes (+ 2 data bytes for writes) |
| 7 | Host link → RX FIFO E0 | Queued for engine 0 |
| 8 | RX FIFO → Engine E0 | The engine loads the header |
| 9 | Engine E0 → Pads | Optional 32-bit preamble, then start, opcode, PHY and register address |
| 10 | Pads → PHY | MDC clocks the PHY (2.5 MHz as written, 8.3 MHz max) |
| 11 | PHY → MDIO | After turnaround the PHY drives 16 data bits |
| 12 | Engine E0 → TX FIFO | Read data, 2 bytes; event 1 NOPHY if no PHY answered |
| 13 | TX FIFO → Host link | Engine 0's stream |
| 14 | Host link → RP2350 | eth.py mdio_parse returns the register value |

</details>

### CAN 2.0A/B node with a transceiver (can2b.s, XCVR=1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/can.dark.svg">
  <img alt="CAN 2.0A/B node with a transceiver (can2b.s, XCVR=1)" src="03_protocols/can.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from can2b.s and start host/examples/can.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/can.py queues a frame (29-bit ID: first byte | 0x80) |
| 6 | RP2350 → Host link | Frame bytes on engine 0's stream |
| 7 | Host link → RX FIFO E0 | Queued for the TX engine |
| 8 | RX FIFO → Engine E0 | Waits for bus idle (11 recessive bits) |
| 9 | Engine E0 → Pads | SOF, ID, control, data, CRC-15 with stuff bits; loses arbitration cleanly |
| 10 | Pads → Transceiver | 3.3 V logic TXD |
| 11 | Transceiver ↔ Bus | CANH and CANL; the bus level comes back on RXD |
| 12 | Transceiver → Pads | Every node, Cleo included, hears the bus |
| 13 | Pads → Engine E1 | Hard sync on SOF, resync with SJW, sample at SPP; destuff and check |
| 14 | Engine E1 → TX FIFO | Header (3 or 6 bytes), data, event: 1 good, 2 CRC, 3 stuff, 4 form |
| 15 | TX FIFO → Host link | Engine 1's stream |
| 16 | Host link → RP2350 | can.py decodes the frame |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Without a transceiver | Bench build: one open-drain wire on uio[4] with a 2.2 kΩ pull-up, the RP2350 as the other node. LISTEN=1 runs E1 alone and drives no pad. The ACK slot is driven by E0 from E1's result. |

</details>

### WS2812 / SK6812 LEDs (ws2812.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/ws2812.dark.svg">
  <img alt="WS2812 / SK6812 LEDs (ws2812.s on E0)" src="03_protocols/ws2812.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from ws2812.s and start host/examples/ws2812.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/ws2812.py builds the colours |
| 6 | RP2350 → Host link | 3 bytes per LED (G, R, B) as one burst; 4 with QUAD=1 |
| 7 | Host link → RX FIFO E0 | Bytes stream in faster than the LEDs use them |
| 8 | RX FIFO → Engine E0 | Auto-pull at each byte boundary, no gap between bytes |
| 9 | Engine E0 → Pads | The bit timer shapes every pulse |
| 10 | Pads → Buffer | 3.3 V data, 330 Ω series resistor |
| 11 | Buffer → LED strip | 5 V data; each LED takes 24 bits and passes the rest on; a pause ≥ 280 µs latches |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | SK6812 | QUAD=1: 10 words, bit 1.2 µs, high 0.30 or 0.60 µs, 4 bytes per RGBW LED, a pause ≥ 80 µs latches. |
| i | Short strips | A few LEDs run straight from the 3.3 V pad without the buffer. |

</details>

### Manchester TX and RX (manchester.s: TX on E0, RX on E1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/manchester.dark.svg">
  <img alt="Manchester TX and RX (manchester.s: TX on E0, RX on E1)" src="03_protocols/manchester.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from manchester.s and start host/examples/manchester.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/manchester.py |
| 6 | RP2350 → Host link | TX bytes, sent MSB first without gaps |
| 7 | Host link → RX FIFO E0 | Queued for the TX engine |
| 8 | RX FIFO → Engine E0 | Auto-pull per byte |
| 9 | Engine E0 → Pads | Transition in every bit centre; pad invert picks the other convention |
| 10 | Pads → Peer | Self-clocked line, no separate clock |
| 11 | Peer → Pads | The peer's line arrives on RX |
| 12 | Pads → Engine E1 | Locks on each mid-bit edge and samples 3/4 bit later; CVCHK flags code violations |
| 13 | Engine E1 → TX FIFO | Bytes after the SFD; event 4 = end of frame or code violation |
| 14 | TX FIFO → Host link | Engine 1's stream |
| 15 | Host link → RP2350 | manchester.py compares what came back |

</details>

### USB 2.0 low-speed device (usb_ls.s: TX on E0, RX on E1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/usb_ls.dark.svg">
  <img alt="USB 2.0 low-speed device (usb_ls.s: TX on E0, RX on E1)" src="03_protocols/usb_ls.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from usb_ls.s and start host/examples/usb_hid.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/usb_hid.py; clk must be 48 MHz (32 clk per bit) |
| 6 | USB host → Pmod → Pads | The PC sends SETUP or IN tokens and data on D+ / D− |
| 7 | Pads → Engine E1 | E1 resyncs on every NRZI edge, removes stuff bits, checks CRC-16 |
| 8 | Engine E1 → TX FIFO | DATA PID, payload, CRC, token PID + event 1 (OK) or 2 (CRC error) |
| 9 | TX FIFO → Host link | Engine 1's stream |
| 10 | Host link → RP2350 | usb_hid.py decodes the request (GET_DESCRIPTOR, SET_ADDRESS, ...) |
| 11 | RP2350 → Host link | WRMEM the reply into the IN buffer and the token keys |
| 12 | Host link → Arbiter → Memory | Written in free slots, never delaying an engine |
| 13 | Memory → Engine E0 | On the next IN token E0 reads the IN buffer |
| 14 | Engine E0 → Pads | SYNC, PID, data, CRC-16, EOP (2 bits SE0 + J), about 3 bit times after the token (USB allows 6.5) |
| 15 | Pads → USB host | The PC ACKs; E1 sees it and sends event 3 to the RP2350 |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rule | No host command with a reply while the bus is active: a reply holds the chip → host link and the 4-entry FIFO would overflow. Line levels are read on the RP2350's own GPIOs instead. |

</details>

### 10BASE-T transmit (eth_tx.s on E0, fed from memory by jspe_feed)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/eth_tx.dark.svg">
  <img alt="10BASE-T transmit (eth_tx.s on E0, fed from memory by jspe_feed)" src="03_protocols/eth_tx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from eth_tx.s and start host/eth.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/eth.py etx_send builds the frame: MACs, EtherType, payload |
| 6 | RP2350 → Host link | WRMEM the frame to FBUF, then write FADDR, FLEN, FEED |
| 7 | Host link → Arbiter → Memory | Frame words land in free memory slots |
| 8 | Arbiter → Feeder | jspe_feed reads FLEN bytes from FADDR, one free slot at a time |
| 9 | Feeder → RX FIFO E0 | Bytes go straight into engine 0's input FIFO, no host link bandwidth used |
| 10 | RX FIFO → Engine E0 | Auto-pull per byte; preamble and SFD come from the program |
| 11 | Engine E0 → Pads | Manchester half-bits of 50 ns on TXP, the inverse on TXN; both released when idle |
| 12 | Pads → Pmod | Line driver and resistor network make the differential signal |
| 13 | Pmod → Partner | Magnetics couple it onto pins 1, 2 of the RJ45; FEED done flag tells the host |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Clock and status | 10BASE-T runs at clk = 40 MHz. The FCS (CRC-32) is in the frame written by the host. Simulation only; the analog Pmod is unbuilt. |

</details>

### 10BASE-T receive (hardware block jspe_eth_rx, frames into a memory ring)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/eth_rx.dark.svg">
  <img alt="10BASE-T receive (hardware block jspe_eth_rx, frames into a memory ring)" src="03_protocols/eth_rx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Start host/eth.py; the image holds pad settings and the receiver registers |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Receiver | ERXB and ERXS set ring base and slot size; ERXCFG en = 1 and the rxg flag index |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/eth.py waits for frames (eth_arp.py answers ARP) |
| 6 | Partner → Pmod | Manchester on RJ45 pins 3, 6 through the RX magnetics |
| 7 | Pmod → Pads | Termination, bias, comparator with hysteresis: a 3.3 V CMOS level, idle low |
| 8 | Pads → Receiver | Sampled at both clock edges: 8 samples per bit at clk = 40 MHz; squelch needs 16 good edges, the DPLL locks, SFD found, CRC-32 checked |
| 9 | Receiver → Arbiter | Frame bytes, then a status word, written into the next ring slot in free memory slots |
| 10 | Arbiter → Memory | Ring at words 294–421; the signal flag rxg is set one clock after the status write |
| 11 | RP2350 → Host link | The host sees rxg (RDREG SIG) and ERXST, then sends RDMEM for the slot |
| 12 | Host link → Arbiter | The host leg reads in slots no engine uses |
| 13 | Memory → Arbiter → Link | Status word and frame words |
| 14 | Host link → RP2350 | Reply ESC 0xC1 + data; ERXCMD clears rxg |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Without an engine | Reception is a fixed hardware block: no engine, no FIFO. Engines can still wait on rxg as a pin. Simulation only; the analog Pmod is unbuilt. |

</details>
