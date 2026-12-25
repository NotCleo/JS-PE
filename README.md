![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/verify/badge.svg)

# Cleo

<!-- the date is the day the form is sent; the tag, not main, is the judged version -->
> **Submitted to the Jane Street Protocol Emulator ASIC competition on 24 Dec 2026, judged version: tag [submission-v1](https://github.com/NotCleo/JS-PE/releases/tag/submission-v1).** Cleo is NotCleo's entry, developed in this repository since 20 Nov 2026; full commit and CI history public. Licensed under Apache-2.0: copies must keep this notice and the [LICENSE](https://github.com/NotCleo/JS-PE/blob/main/LICENSE) file.

<a id="1-summary"></a>

## 1. Cleo: a programmable protocol emulator ASIC

- **A protocol is a program, not a block.** Cleo is a Tiny Tapeout chip (IHP SG13 130 nm, 8x4 tiles, rated 50 MHz). Four engines each hold one `guard : operation` instruction and act in the clock its event arrives, so a pin edge becomes a pin change 3–4 clocks later.
- **It runs protocols nobody designed in.** Beyond the brief's UART, SPI and I2C, the same frozen RTL runs CAN, USB low speed, 10BASE-T, JTAG, SWD and more as programs: 130 program rows in 16 families. After the freeze, five protocols were drawn at random for a [flexibility trial](#flexibility-after-the-rtl-freeze): 4 of 5 passed; LPC failed only the sigrok decoder check. A new protocol takes [4 steps](#3-try-it-add-a-protocol).
- **Signed off as a hand-off would be.** Setup and hold are met in all three corners, and DRC, LVS, antenna and the TT precheck are clean. 191 system tests pass on the post-layout netlist, and the netlist is proven equivalent to the RTL. There is no silicon yet, and no hardware result is claimed.

*Results on the frozen design (tag `rtl-freeze`), 20 December 2026:*

| Item | Result | Source |
|---|---|---|
| Process, size, clock | IHP SG13 CMOS5L 130 nm, 8x4 tiles, rated 50 MHz | [info.yaml](info.yaml), [gds.yaml](.github/workflows/gds.yaml) (`ihp-sg13cmos5l`) |
| Timing, 3 corners | least setup slack 2.059 ns (slow), least hold slack 0.104 ns (fast), total negative slack 0 | [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595), [VERIFICATION 4](docs/VERIFICATION.md#4-timing-physical-and-power-sign-off) |
| Area | 41.1 % of the core, SRAM macro included (limit 60 %) | [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Physical checks | DRC 0, LVS 0 differences, antenna 0, TT precheck pass | [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Power, typical corner, 50 MHz (Gate 2 netlist, same `src/`) | 10.78 mW idle, 11.32 mW UART + SPI | [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642), [POWER](docs/POWER.md) |
| Assembler and simulator tests | 4 085 pass | [verification run](https://github.com/NotCleo/JS-PE/actions/runs/51518109734) |
| System and block tests | RTL 193/193; gate level 191/191 (the 2 use-case tests run at gate level in the final gds run); 65 block tests | [system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739), [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Formal | 232 properties proven, 329 covers reached | [verification run](https://github.com/NotCleo/JS-PE/actions/runs/50610209062) |
| Netlist equivalence (Gate 2 netlist, same `src/`) | 2 691 + 18 functions proven equal to the RTL | [netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945), [VERIFICATION 12](docs/VERIFICATION.md#12-netlist-equivalence) |
| Flexibility trial | 4 of 5 drawn protocols passed (LPC: sigrok check) | [PROTOCOLS 8](docs/PROTOCOLS.md#8-flexibility-trial) |

Counts as of 2026-12-24 (`src/` = tag `rtl-freeze`), all passing: 4 085 assembler and simulator tests, 232 formal properties and 329 covers in [verification run](https://github.com/NotCleo/JS-PE/actions/runs/51518109734); 193 system tests at RTL (15 of them trial tests) and 65 block tests in [system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739); gate level 191/191 (the 2 use-case tests run at gate level in the final gds run) in [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595); SDF, netlist equivalence and power in [SDF timing run](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), [netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) and [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Any other count below belongs to the older run named with it.

| Resource | What's in it | Link |
| :--- | :--- | :--- |
| Diagram gallery | numbered diagrams of the architecture, the protocols, applications and verification, the labelled chip layout, a highlights video and an animation of the project history | https://notcleo.github.io/cleo-gallery/ |
| Wiring | schematic and wiring picture for every protocol that needs external parts | [gallery, parts](https://notcleo.github.io/cleo-gallery/#parts) |
| GDS viewer | Cleo's layout in 3D in the browser, all layers | [Tiny Tapeout GDS viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas) |
| GDS Explorer | the layout simulated in the browser, transistor by transistor: drive the inputs, watch the outputs ([what to click](docs/GETTING_STARTED.md#712-without-a-board-cleo-in-the-gds-explorer)) | [Tiny Tapeout GDS Explorer](https://gds-explorer.tinytapeout.com/viewer?file=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas&pdk=ihp-sg13cmos5l) |
| Write-up | the long version of this page | [docs/WRITEUP.md](docs/WRITEUP.md) |
| Challenge | the Jane Street protocol emulator ASIC competition: rules and judging | https://blog.janestreet.com/protocol-emulator-asic-competition/ |

**The brief**, from the Jane Street post and the [Tiny Tapeout competition page](https://tinytapeout.com/competitions/jane-street-tt-protocol-emulator/):

- Build an open-source, reprogrammable protocol-emulator ASIC on IHP 130 nm through Tiny Tapeout, in at most 8x4 tiles. UART, SPI and I2C come first; low-speed USB and 10 Mbit Ethernet are stretch goals. AI tools are allowed if the write-up describes how they were used.
- Deliver a public repository with RTL, tests, a passing GDS and precheck, architecture and ISA documents, an assembler with example programs for each protocol, and a verification write-up. Gate-level simulation is strongly recommended.
- The judging has no fixed weights, but flexibility comes first: "can the chip be reprogrammed to support protocols it wasn't designed for?" Then come the protocols shown, unique capabilities, and the design and verification approach. The write-up is "weighed heavily", including how easy it is to read.

## 2. Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/01_concepts/architecture.dark.svg">
  <img alt="Cleo architecture: pin plane, host link, FIFOs, arbiter, SRAM, feeder, four engines, shared flags and LFSR, Ethernet receiver, with 27 numbered connections" src="diagrams/01_concepts/architecture.light.svg">
</picture>

*Every block and connection above is an instance or a port in [src/](src/tt_um_notcleo_jspe.v); the steps are also [a table](diagrams/DIAGRAMS.md#cleo-architecture-blocks-and-connections-of-the-rtl).*

Four identical engines share one 512 x 16 program memory. Each engine holds one armed `guard : operation` instruction and waits until the guard is true. The guard can be a pin edge, a timer event, a FIFO level or a condition. The whole operation then happens in that clock. Nothing protocol-specific is in hardware except the 10BASE-T receiver: the program decides what a bit, a frame or an acknowledge is.

| Part | What it does |
|---|---|
| Engine (x4) | sequencer, timer, shifter, ALU and four logical pins |
| Memory and arbiter | 512 x 16 SRAM macro; four time slots, so each engine's fetch time is known in advance |
| Pins | 2-flop input synchronizers and filter, one owner per output pad, output flip-flops |
| Host link and FIFOs | 3-pin serial link to the RP2350; a 4-entry byte FIFO in each direction per engine |
| Shared units | eight signal flags, one 32-bit LFSR for CRCs, a feeder that copies bytes from memory into a FIFO |
| Ethernet receiver | the only protocol-specific block: finds a 10BASE-T frame and stores it in memory |

More: [data paths](docs/ARCHITECTURE.md#2-data-paths), [the 19 RTL files](docs/ARCHITECTURE.md#module-map), [area, proofs and tests per module](docs/ARCHITECTURE.md#3-modules), and the [transmit](diagrams/01_concepts/cleo_tx.light.svg) and [receive](diagrams/01_concepts/cleo_rx.light.svg) paths inside the chip.

### The chip

![Cleo's layout in the Tiny Tapeout GDS viewer](docs/images/floorplan.jpeg)

*Cleo's layout in the Tiny Tapeout GDS viewer, in its colours: the 512 x 16 SRAM is at bottom left, logic in the middle and fill cells on the right (`src/` = tag `rtl-freeze`).*

![Labelled layout of Cleo: the GDS picture with the area of each block outlined and the pins on the top edge](diagrams/layout/layout_map.png)

*The same picture with each block outlined. Cells and flip-flops per block, and how they were counted: [AREA 4](docs/AREA.md#4-cells-per-block-after-layout).*

### Instruction set

16-bit instructions, 6 formats, 67 instructions, 15 configuration registers:

| Format | Waits on a guard | Instructions |
|---|---|---|
| E | yes | pin actions on up to two logical pins, shift-in, `loop` |
| JP | yes | jump on a pin level |
| JF | no | jump, 24 conditional jumps on flags |
| GM | yes | move, host stream, timer, control, events |
| IM | no | load, add and compare with an 8-bit immediate |
| RX | no | ALU, memory, configuration registers, far jump, call |

One file, [isa.yaml](docs/spec/isa.yaml), generates the assembler tables, the ISS tables and `src/jspe_isa.vh`, and a formal check proves that the RTL decoder matches it. Every encoding: [ISA 12](docs/ISA.md#12-every-encoding) (one landscape page: [PDF](docs/ISA_CARD.pdf)). Explanations and the assembler's directives: [ISA](docs/ISA.md). Normative text: [spec/ISA.md](docs/spec/ISA.md).

### Design choices

| Choice | Why | Alternative rejected |
|---|---|---|
| Four reactive engines, every instruction `guard : operation` (D009, D017) | reaction is 3–4 clk whatever the protocol, and everything protocol-specific is a program | bit lanes per family; one CPU; eFPGA |
| Strict time-division memory access, 1-word prefetch with jump folding (D018, D025) | each engine's fetch time depends only on the slot counter and the map, so timing can be proven before a program runs | fixed engine priority |
| Latched guard events, second event sets OVR (D019) | a busy engine answers late instead of silently missing an edge, and a real miss is visible | unlatched events |
| Generic shifter taps and one shared LFSR (D013, D029) | parity, bit stuffing, differential coding and CRC serve any protocol; CAN was built from them | fixed per-protocol coders |
| One owner per output pad, enable writable by the host only (D014, D033) | two engines can never drive one pad; a monitor loaded with all enables at 0 cannot drive the bus (proven, `a_safe`) | OR / priority output binding |
| 3-pin UART-style host link, push model (D001, D011, D031) | the host stays off the 8 bidirectional pins; the chip pushes stream data and events when it has them | SPI host link |
| Configuration through the ISA, initialisation as injected instructions (D030) | no second access path into every register; initialisation costs no memory | host configuration bus |
| Static arming bound in the assembler (D054, D100) | a program that can miss a deadline it states does not assemble | simulation only |
| Pads load the registered pin state (D081) | closed slow-corner timing (failed by 1.17 ns) for +1 clk latency | flow-side fix |

All reasons, with each alternative and why it lost: [ARCHITECTURE 11](docs/ARCHITECTURE.md#11-why-this-design). Candidate architectures and their scoring: [ARCH_CANDIDATES](docs/history/ARCH_CANDIDATES.md).

### The same RTL in Hardcaml

[src_hardcaml/](src_hardcaml/README.md) is a hand translation of the frozen RTL into [Hardcaml](https://github.com/janestreet/hardcaml), one OCaml module per Verilog module, with the same ports, hierarchy and instance names. All 19 modules are proven equivalent to `src/` in both memory builds by [scripts/hardcaml_equiv.sh](scripts/hardcaml_equiv.sh), run in CI ([hardcaml workflow](.github/workflows/hardcaml.yaml)). Three system tests (UART, SPI, I2C) also pass on the generated top; the other system tests have not been run on it. The silicon is built from `src/`.

<a id="adding-or-modifying-a-protocol-post-silicon-4-steps"></a>
<a id="adding-or-changing-a-protocol-after-tape-out"></a>

## 3. Try it: add a protocol

A protocol is a program, so nothing here touches the RTL or the chip. The example is the 8-word UART transmitter; a new protocol goes the same way. The trial used these steps, without `.deadline`. Set up the tools first ([section 8](#8-where-to-look-reproduce-licence-and-credits)).

**1. Write it.** Write one `guard : operation` per instruction, and add a `.deadline` where the next event must not be missed. Start from the nearest program in [PROTOCOLS](docs/PROTOCOLS.md). [uart_tx.s](docs/spec/programs/uart_tx.s) holds `.deadline 10, tx`: the next start bit may not be late. Its default build (8N1, no CTS, no faults) is these 8 words; the `.init` block before them sets the bit timer and is sent over the host link, so it takes no program memory:

```asm
idle:   @hrx  : nop                     ; line idle: wait for the host
        tsync                           ; fresh bit grid
tx:     pull  S                         ; next character (present: checked by @hrx or jrx)
        @tick : p0 <- 0                 ; start bit
        loop { @tick : p0 <- out }      ; data bits, LSB first
stop:   @tick : p0 <- 1                 ; stop bit
        .assume armed (BIT * DIV - 5) * (1 - STOP15) + ((BIT / 2) * DIV - 1) * STOP15  ; one bit (STOP15: half a bit) after the previous tick
        .deadline 10, tx
        jrx   tx                        ; another character is waiting: back to back
        jmp   idle
```

**2. Assemble: the timing is checked before anything runs.** A path that can miss its deadline is an error, and `build/uart_tx.lst` lists the bound of each path. Here it prints `8 words, 1 engines, 1 deadlines ok`.

**3. Run it in the simulator, then on the RTL.** The ISS test checks the bits against an independent UART receiver (3 s). The RTL test compares all 24 pads with the simulator in every clock (minutes). The same tests also run on the post-layout netlist (`make gl-local T=<test>`, [VERIFICATION](docs/VERIFICATION.md#6-how-to-rerun)).

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 \
    docs/spec/programs/uart_tx.s -o build/uart_tx            # step 2
python3 -m pytest -q sw/tests/test_uart.py -k tx_rates       # step 3, simulator
make test-par M=test_uart J=4                                # step 3, RTL
```

**4. Load it into the chip.** On the Tiny Tapeout demo board, the RP2350 does this with `link.load("uart_tx.bin")` and `link.send(0, b"Hello")`. To switch protocol, load another image: `load` first stops the old program and takes it off the pins.

The board steps are written but not yet run, because the chip is not made; the board script runs against the ISS in CI at 50, 48, 40 and 25 MHz. Hardware, commands and expected output: [GETTING_STARTED 7](docs/GETTING_STARTED.md#7-load-it-on-the-demo-board). Demos for every family: [host/examples/](host/examples/README.md).

<a id="75-writing-your-own-protocol"></a>

### Writing your own protocol

1. Start a work folder from the template: `python3 sw/trial/new_protocol.py --dry <name>` writes a program, a design note, an ISS test and an RTL test from [sw/trial/template](sw/trial/template) and adds the RTL test to `test/Makefile`. The flexibility trial started every drawn protocol this way.
2. Write the program and replace the partner model and the checks in the two tests.
3. Assemble it: `python3 sw/jspe_asm.py docs/spec/programs/<name>.s -o build/<name>` (no `-D CLK_HZ` here: the template does not define it).
4. Run it on the ISS with `JSPE_LINT=error python3 -m pytest -q sw/tests/test_trial_<name>.py`, and on the RTL with `make test-par M=test_trial_<name> J=1`.
5. To check the result with a third-party decoder, add a sigrok case ([VERIFICATION 14](docs/VERIFICATION.md#14-sigrok-cross-check)).

`make check` leaves your own protocol out of the test counts it compares with the docs. If `pytest` stops at start-up on a missing module of another toolchain (ROS sets `PYTHONPATH`), run `unset PYTHONPATH` first.

## 4. Protocols

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/03_protocols/how_a_protocol_runs.dark.svg">
  <img alt="How a protocol runs on Cleo (any program, any engine)" src="diagrams/03_protocols/how_a_protocol_runs.light.svg">
</picture>

*Any program, any engine. The PC assembles the program, and the RP2350 loads it over the host link. The engine then drives and reads the pads, and bytes and events go back to the host. Per protocol, three things change: the program, the pad settings and the external parts.*

Diagrams for single protocols, for example [UART](diagrams/03_protocols/uart.light.svg), [I2C target](diagrams/03_protocols/i2c_tgt.light.svg) or [CAN](diagrams/03_protocols/can.light.svg): [DIAGRAMS](diagrams/DIAGRAMS.md).

### Protocol families

**Brief: UART** ([programs](docs/PROTOCOLS.md#fam-uart))

| Protocol | Roles | Modes and options |
|---|---|---|
| UART | TX, RX | 5–9 data bits, parity, 1–2 stop bits, inverted, MSB first, RTS/CTS |
| UART layers | controller, target | RS-485 (driver enable), LIN, DMX512, Modbus RTU, Profibus-DP presets; idle-gap timing; break by length |
| UART variants | RX, TX + RX | autobaud on 0x55; 9-bit multidrop with address match; 3-sample majority; half duplex with collision detect (SDI-12, UPDI) |
| IrDA SIR, ISO 7816-3 T=0, MIDI, S.BUS | TX, RX; terminal or card | 3/16 pulses; character layer; 31 250 baud; 100 kbaud |
| UART monitor | monitor | both lines, optional timestamps, no pad driven |

**Brief: SPI** ([programs](docs/PROTOCOLS.md#fam-spi))

| Protocol | Roles | Modes and options |
|---|---|---|
| SPI | controller, target | modes 0–3, MSB or LSB first, 1–16-bit words, several chip selects; target is a register device |
| SPI variants | controller, target | 3-wire, dual read, Quad SPI flash read (`6Bh`), daisy chain, 24/32-bit words |
| Microwire, TI SSI | controller, target | 93C46 EEPROM emulation, National frame; SSI receive-only |
| Devices on SPI | target, controller | serial flash (JEDEC ID, read, program, erase); SD card; MAX7219 |
| SPI monitor | monitor | both data lines, 12.5 MHz SCK |

**Brief: I2C, and bridges** ([programs](docs/PROTOCOLS.md#fam-i2c))

| Protocol | Roles | Modes and options |
|---|---|---|
| I2C | controller, target | START, repeated START, STOP, ACK/NACK, clock stretching with timeout; 10-bit, general call, PEC; bus recovery |
| Multi-controller I2C, SMBus | controller + bus watcher | arbitration, clock synchronisation, bus-busy and SMBus timeout; Packet Error Checking |
| Device personalities, monitor | target, monitor | 24C01/24C02 EEPROM, register-map sensor; passive monitor |
| Bridges, no host in the data path | bridge | UART RX → SPI TX through a ring in memory; I2C target writes → UART TX, SCL stretched while busy |

**Stretch goals: USB low speed and 10BASE-T Ethernet** ([programs](docs/PROTOCOLS.md#fam-usb))

| Protocol | Roles | Modes and options |
|---|---|---|
| USB 2.0 low speed | device (HID keyboard), host for one device, sniffer | NRZI, bit stuffing, CRC5/16, ACK/NAK/STALL; the RP2350 answers SETUPs |
| 10BASE-T | TX, RX | TX: Manchester fed from memory; RX: hardware block, frames into a ring in memory; link pulses NLP/FLP; ARP and UDP transmit |
| MII, MDIO, CRC-32 | MAC; station, PHY emulator | MII 10 Mb/s TX; MDIO clauses 22 and 45; CRC-32 on the shared LFSR |

Only 10BASE-T needed dedicated RTL, all of it for receive: sampling at the falling clock edge (`jspe_eth_smp`), squelch, clock recovery and SFD detection (`jspe_eth_dpll`), the CRC-32 check (`jspe_eth_crc`), and writing frame and status into the memory ring (`jspe_eth_rx`). TX is an ordinary program on one engine, fed by the generic memory feeder; every other protocol uses no protocol-specific hardware. Simulation only, at 40 MHz: the Pmod has not been built ([diagram](diagrams/03_protocols/ethernet_10baset.light.svg), [circuit](docs/WIRING.md#8-ethernet-pmod-parts-and-calculations)).

**Vehicle, debug and programming** ([programs](docs/PROTOCOLS.md#fam-can))

| Protocol | Roles | Modes and options |
|---|---|---|
| CAN 2.0A/B | node, monitor | 11- and 29-bit IDs, overload frames, SJW resynchronisation, triple sampling; listen-only; CAN FD receive without bit-rate switching |
| SAE J1850, SENT, PSI5 | node; sensor and ECU sides | J1850 VPW and PWM; SENT (SAE J2716); PSI5 |
| JTAG, SWD, SWO | probe and target | JTAG TAP emulator; SWD DP v1 and v2 multidrop; SWO Manchester or NRZ |
| SWIM, UPDI, PS/2 | host, programmer, device | STM8 SWIM; UPDI (uart_hd preset); PS/2 keyboard or mouse side and host |

**Line codes, LEDs, motors and measurement** ([programs](docs/PROTOCOLS.md#fam-manchester))

| Protocol | Roles | Modes and options |
|---|---|---|
| Manchester, Differential Manchester | TX, RX | 802.3 or inverted, clock recovery, code-violation check |
| LEDs | controller | WS2812, SK6812 (`QUAD=1`), APA102 / SK9822 |
| Motors and RC | controller, decoder | PWM / servo, PPM, DShot150–600, quadrature decode and generate, step / direction |
| Infrared, ultrasonic | TX, RX, emulator | IR with carrier, demodulated RX, NEC frames; HC-SR04 and its emulator |
| Measurement | monitor | pulse widths ±1 clk, frequency per gate window (≤ 7.1 MHz) |

**Sensors, audio, timing and other links** ([programs](docs/PROTOCOLS.md#fam-sensors))

| Protocol | Roles | Modes and options |
|---|---|---|
| Sensor buses | controller and emulator | 1-Wire (standard, overdrive), DHT22, HX711, SSI / BiSS-C, Wiegand |
| Building and display buses | controller and target | DALI, HDMI-CEC, TM1637 with key scan |
| Audio and time code | TX, RX | I2S with optional receive, S/PDIF at 48 kHz, IRIG-B, SMPTE LTC |
| SpaceWire | TX, RX | signal and character level, 25 Mbit/s with ideal edges |
| Fault injection | as the base program | `-D FAULTS=1` builds of uart_tx, i2c_tgt, spi_tgt and can: wrong parity, NACK, stuck SDA, flipped bits, bad CAN CRC, armed by one host write |
| Flexibility trial (drawn) | controller, target, peer | TDM audio, LPC I/O cycles, EM4100, Qi backchannel, SEGA Maple |

### Speed

Pad edge to pin action takes 3–4 clocks plus the pad (70–90 ns at 50 MHz), whatever the program. Fastest rates, from simulation at 50 MHz unless noted:

| Protocol | Fastest rate |
|---|---|
| UART | TX 4.5 Mbaud, RX 3.3 Mbaud (8N1) |
| SPI | controller 6.25 MHz (8.3 write-only), target 4 MHz, monitor 12.5 MHz |
| I2C | controller 0.83 MHz, target 400 kHz (1 MHz marginal) |
| CAN 2.0A/B | 1 Mbit/s; 500 kbit/s with a transceiver's loop delay |
| USB low speed | 1.5 Mbit/s, fixed by USB, at 48 MHz |
| 10BASE-T | 10 Mbit/s, at 40 MHz |
| Manchester, SWO | TX 2.27 and RX 2.78 Mbit/s; SWO 4.17 Mbit/s |
| JTAG, SWD | probe 6.25 and 8.3 MHz, target 1.39 MHz and 781 kHz |
| UART → SPI bridge | 3.57 Mbaud in |

Clocks per bit, latencies and load times: [TIMING 5](docs/TIMING.md#summary).

### Programs, parts and pins

- **Every program** (130 rows: size, speed, demo, tests, sigrok decoder): [PROTOCOLS](docs/PROTOCOLS.md). The families checked against the standards: [PROTOCOLS 3](docs/PROTOCOLS.md#3-families). A diagram per protocol: [DIAGRAMS](diagrams/DIAGRAMS.md).
- <a id="44-external-parts-per-protocol"></a>**External parts.** UART, SPI with one chip select, Manchester, JTAG and quadrature need none; I2C needs two pull-ups. All I/O is 3.3 V, with no on-chip pull-ups, and only `uio` pads can be open drain. None of the circuits has been built. [Table per protocol](docs/WIRING.md#5-external-parts-per-protocol).
- <a id="74-io-usage-per-protocol"></a>**Pins.** Only the host link is fixed (`ui_in[3]`, `uo_out[4]`, `uo_out[5]`); a program can bind its logical pins to any other pad. [Default pins per protocol](docs/WIRING.md#6-io-usage-per-protocol).

### The two uses in the competition brief

1. **Sensor emulation.** Cleo stands in for an I2C sensor and stretches the clock on one chosen read, to see how the driver under test copes ([diagram](diagrams/02_applications/sensor_emulation.light.svg)).
2. **Talking to real devices.** Cleo is the UART, SPI or I2C controller of a system. When another protocol is needed, `load()` puts in the next program without a reset ([diagram](diagrams/02_applications/controller_reload.light.svg)).

[test/test_usecases.py](test/test_usecases.py) runs both on the RTL and [sw/tests/test_usecases.py](sw/tests/test_usecases.py) on the ISS.

| Also possible | What Cleo does there |
|---|---|
| [Driver and firmware test](diagrams/02_applications/driver_test.light.svg) | plays the device (SPI flash, CAN node, USB keyboard, modem), so the firmware under test talks to a programmable partner |
| [Bus monitor](diagrams/02_applications/bus_monitor.light.svg) | listens with every pad disabled: by construction it cannot drive the bus |
| [Protocol bridge](diagrams/02_applications/protocol_bridge.light.svg) | two engines convert between buses; the data never passes through the host |
| [Fault and robustness testing](diagrams/02_applications/fault_testing.light.svg) | a `-D FAULTS=1` build injects one armed fault where the host asks |
| [Scenario files in CI](diagrams/02_applications/hil_ci.light.svg) | one scenario file runs on the ISS and the RTL; the board backend is written, not run on hardware |

How to do each one, with its programs and tests: [APPLICATIONS](docs/APPLICATIONS.md). When Cleo helps at all (hard IP and line parts present or missing): [four cases](diagrams/01_concepts/four_cases.light.svg).

### Flexibility after the RTL freeze

The first protocols ran on the RTL of the 18 Nov freeze. Since then the RTL has changed three times: a reset bug fix found by formal verification (D109), a generic memory feeder (D249) and the 10BASE-T receive block (8 Dec). Every other protocol added since is a program on that chip. UART, SPI and I2C were in the brief. WS2812 and Manchester were sketched while the ISA was written. CAN 2.0A/B, USB low speed, JTAG, SWD, bridges, monitors, measurement, fault injection and families 11 and 12 came later.

**Flexibility trial.** After the freeze, five protocols were drawn by a public random beacon. Each had 72 hours to run as a program on the unchanged chip, under pass rules published before the draw ([PROTOCOLS 8](docs/PROTOCOLS.md#8-flexibility-trial), [diagram](diagrams/04_verification/v22_trial.light.svg)).

| Protocol | Words / engines | Verdict | Cause |
|---|---|---|---|
| TDM audio | 59 / 2 | PASS | |
| LPC bus | 144 / 2 | FAIL | sigrok's `lpc` decoder reads neither I/O writes nor wait states; ISS, RTL and gate level pass |
| EM4100 RFID | 66 / 2 | PASS | |
| Qi backchannel | 85 / 2 | PASS | |
| SEGA Maple bus | 138 / 1 | PASS | |

4 of 5 passed in about 3 h 50 min, review included, and no frozen file changed. LPC failed criterion 5, the sigrok decode check fixed before the draw. The 15 trial tests pass at RTL and at gate level in CI ([system-test run](https://github.com/NotCleo/JS-PE/actions/runs/50610226424), [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)).

<a id="6-verification-and-sign-off"></a>

## 5. Verification and sign-off

The ISS was written from the spec before the RTL. Every program was proven on it against bus models that share no code with it. The RTL was then compared with the ISS on every output pad in every clock. Formal proofs, gate-level and timing simulation, an equivalence proof and outside software followed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/04_verification/v24_overview.dark.svg">
  <img alt="Every verification method, by the layer it checks" src="diagrams/04_verification/v24_overview.light.svg">
</picture>

*Diagram v24: every method, by the layer it checks. Diagrams v01–v22 show one method each ([DIAGRAMS](diagrams/DIAGRAMS.md)).*

| Method | What it shows | What it cannot show | Result |
|---|---|---|---|
| [Assembler and simulator tests](diagrams/04_verification/v03_iss_tests.light.svg) | every program meets its protocol timing against independent bus models | a misreading of the spec shared with the RTL | 4 085 in `make swtest` and CI, all pass; 704 slow ones more: 696 pass in the [full run](https://github.com/NotCleo/JS-PE/actions/runs/48608906344), the other 8 pass locally (4 789 assembler/simulator tests in all) |
| [Arming bound](diagrams/04_verification/v04_bounds.light.svg) | the assembler's worst-case time is never below the measured one | | 0 violations over 4 slot maps x 4 phases |
| [Lint and structure](diagrams/04_verification/v01_lint.light.svg) | no warnings, combinational loops, latches or multiple drivers | function | clean |
| [RTL block tests](diagrams/04_verification/v05_block_tests.light.svg) | each block against its spec; one engine equals the ISS engine in every clock | glue between blocks | 65 pass ([system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739)) |
| [System tests, RTL in lockstep with the ISS](diagrams/04_verification/v07_system_lockstep.light.svg) | all 24 output pad bits equal in every clock | states no test reaches; the shared misreading | 193/193 system tests at RTL, the 15 trial tests included ([system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739)) |
| [Random regression](diagrams/04_verification/v08_random.light.svg) | random programs and random traffic | the shared misreading | 200 seeds, 27.9 M clocks, no divergence ([full run](https://github.com/NotCleo/JS-PE/actions/runs/48608906344)) |
| [Formal proofs](formal/RESULTS.md) (SymbiYosys, 15 blocks) | block properties in all reachable states | protocols | 232 formal properties proven, 329 covers reached ([verification run](https://github.com/NotCleo/JS-PE/actions/runs/50610209062)) |
| [Mutation testing](docs/VERIFICATION.md#11-mutation) of the proofs | the proofs catch planted errors | | 327 of 332 mutants caught, 5 equivalent ([mutation run](https://github.com/NotCleo/JS-PE/actions/runs/50354262902)) |
| [Code coverage](docs/VERIFICATION.md#10-coverage) (Verilator) | what the tests exercise | whether the checks are right | line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470 (167 system + 65 block tests) |
| [Gate level](diagrams/04_verification/v12_gate_level.light.svg) | the system tests on the post-layout netlist | timing (zero delay) | 191/191 from random power-up; the 2 use-case tests run at gate level in the final gds run ([gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)) |
| [Netlist equivalence](docs/VERIFICATION.md#12-netlist-equivalence) | the routed netlist computes the RTL, for all inputs | inside the SRAM macro; timing | 2 691 + 18 functions proven; 20 of 20 planted netlist errors caught ([netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945)) |
| [SDF timing simulation](docs/VERIFICATION.md#13-gate-level-with-real-delays-sdf) | the netlist works with slow-corner layout delays | paths the tests do not toggle | 10 of 10 pass, 0 setup, hold or width violations ([SDF timing run](https://github.com/NotCleo/JS-PE/actions/runs/50610217136)) |
| [Physical sign-off](diagrams/04_verification/v15_signoff.light.svg) | static timing in 3 corners, DRC, LVS, antenna, precheck | behaviour | clean, numbers in the scorecard above ([final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)) |
| [Power](docs/POWER.md) and [IR drop](docs/POWER.md#ir-drop-hand-estimate-verif_plan-9) | power from simulated activity; grid drop | glitches, pads, board | 8.76 to 11.32 mW (typical corner, 40 and 50 MHz), idle costs 95 % of busy ([power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642)); IR drop 4.2 % by hand estimate |
| [sigrok decoders](docs/VERIFICATION.md#14-sigrok-cross-check) | third-party decoders read what the tests assert | what a decoder does not support | 361 of 373 cases pass; 12 failures root-caused |
| [Timing margin](docs/VERIFICATION.md#16-timing-margin) | receivers pass inside the predicted clock error | the analog side | UART RX, SPI target: no predicted point fails; CAN within 0.30 % of theory |
| [OpenOCD, Linux USB, Linux ARP](docs/VERIFICATION.md#15-interoperability-with-outside-software) | outside software as the partner | only what that partner uses | OpenOCD reads and writes memory over JTAG and SWD ([interop run](https://github.com/NotCleo/JS-PE/actions/runs/49590575074)); Linux lists the keyboard, on the ISS ([interop run](https://github.com/NotCleo/JS-PE/actions/runs/48482964318)); Linux ARP gets its reply on the RTL ([interop run](https://github.com/NotCleo/JS-PE/actions/runs/49995903953)) |

Timing per corner, area in detail, the other layout checks and older sign-off points: [VERIFICATION 4](docs/VERIFICATION.md#4-timing-physical-and-power-sign-off). What each method catches that the others miss: [VERIFICATION](docs/VERIFICATION.md#what-each-method-catches-that-the-others-dont). Every CI run behind a number: [LOG_INDEX](docs/LOG_INDEX.md). `rtl-freeze` is the RTL of every result here, and a CI job on main fails if `src/` differs from it.

## 6. AI usage

Claude wrote the RTL, code, tests, proofs, programs and documents. The author set the requirements and rules, chose the architecture, made the 65 decisions logged as the author's in DECISIONS.md (rows saying "user decision", "user request" or "approved", 3 false matches removed; [AI_USAGE](docs/AI_USAGE.md#my-decisions)), ran the pushes and CI, and checked the evidence through test results and review reports, not by reading every RTL line.

- **Process.** 17 stages from 14 Nov to 20 Dec, spec first, then ISS, then RTL, with Fable 5.2, Opus 5.5 and Sonnet 5.5: [timeline](docs/AI_USAGE.md#all-stages-at-a-glance), [prompts](docs/ai/PROMPT-LIST/prompts.md), [token counts](docs/AI_USAGE.md#3-tokens-method-and-totals-self-reported-local-logs).
- **Where it went wrong.** [AI_USAGE 6](docs/AI_USAGE.md#6-where-the-models-failed) lists 25 failures with evidence, 6 of them false claims. The five most costly are listed below.
- **What we changed.** Eight changes replaced the AI's first version, among them the memory access scheme, the trimmed ISA and the timing bound: [AI_USAGE 5](docs/AI_USAGE.md#5-what-we-changed-beyond-the-ais-first-version).

The five most costly failures, ranked by lost time and risk (a judgement):

1. **F01, SRAM misdiagnosis.** An LVS failure was blamed on supply pin names, and the macro was dropped. In fact the macro's supply pins had never been connected. The chip spent 9 days on a quarter of the memory, until the author asked for a retry.
2. **F02 / P04, prefetcher.** It was planned at about 6k µm², built at about 10.7k µm², and failed slow-corner setup on the default 50 MHz path. 20 commits were reverted.
3. **F03, unsharded gate-level CI.** One job held every test. More than 14 h of runner time was lost in the week of the merge gate.
4. **F05, unsound timing bound.** The assembler's static bound, the chip's main guarantee, was wrong three times before exhaustive sweeps checked it.
5. **F04, slew violations in a green run.** The sign-off run had 15 slew and 2 capacitance violations that no check read. A green flow is not sign-off.

## 7. Limits

- **No silicon and no hardware result.** Every number is simulation, formal proof or layout sign-off. The RP2350 host code has run only against simulations.
- **One reading of the spec.** The ISS and the RTL share it; independent bus models, formal properties and outside software are the counterweight.
- **Memory.** All four engines share 512 words, so every combination of programs must fit.
- **One CRC unit.** The LFSR is shared: one CRC user per chip at a time. The assembler does not check this yet.
- **Speed.** Rated 50 MHz. USB full speed and RMII are out of reach; 10BASE-T receive needs exactly 40 MHz; I2C Fm+ is met only in part.
- **Deadlines.** 44 of 112 programs carry 118 `.deadline` checks. The other 68 have none: 60 rely on the arming sweep of [test_sweep.py](sw/tests/test_sweep.py) and lockstep tests, 8 on their own ISS and lockstep tests only.
- **No clock gating.** Power hardly depends on the load.

Every limit with its reason, and strengths against limitations by area: [LIMITS](docs/LIMITS.md). Per program: [PROTOCOLS 3](docs/PROTOCOLS.md#3-families).

## 8. Where to look, reproduce, licence and credits

| Deliverable | Where |
|---|---|
| RTL: 19 Verilog-2005 modules, one per file | [src/](src); encodings generated from [isa.yaml](docs/spec/isa.yaml) |
| Constraints | [src/config.json](src/config.json) (clock, die, macro, repair margins); resolved SDC (LibreLane's default, no hand-written SDC) in [files/05_CONSTRAINTS](files/05_CONSTRAINTS/README.md) |
| Gate-level netlist, GDS, LEF, OAS | artifacts `tt_submission` and `GDS_logs` of [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Flow reports, every step | [files/](files/README.md): one folder per flow step, from the PDK to the TT precheck, each listing its files |
| Datasheet | [docs/info.md](docs/info.md), [info.yaml](info.yaml) |
| Spec | [docs/spec/](docs/spec): REQUIREMENTS, ARCH, ISA + isa.yaml, PINS, HOSTIF, VERIF_PLAN |
| Tests and proofs | [test/](test) (cocotb system and block tests), [sw/tests/](sw/tests) (ISS, assembler, bus models), [formal/](formal/RESULTS.md) |
| Toolchain | [sw/jspe_asm.py](sw/jspe_asm.py) assembler, [sw/jspe_iss.py](sw/jspe_iss.py) cycle-accurate simulator, [sw/gen_isa.py](sw/gen_isa.py), [host/jspe.py](host/jspe.py) MicroPython host library |
| Programs | [docs/spec/programs/](docs/spec/programs), indexed in [PROTOCOLS](docs/PROTOCOLS.md) (130 rows) |
| Hardcaml translation | [src_hardcaml/](src_hardcaml/README.md): all 19 modules proven equivalent to `src/` |
| Documents | [WRITEUP](docs/WRITEUP.md), [PROTOCOLS](docs/PROTOCOLS.md), [WAVEFORMS](docs/WAVEFORMS.md), [WIRING](docs/WIRING.md), [ARCHITECTURE](docs/ARCHITECTURE.md), [ISA](docs/ISA.md), [SOFTWARE](docs/SOFTWARE.md), [VERIFICATION](docs/VERIFICATION.md), [IMPLEMENTATION](docs/IMPLEMENTATION.md), [POWER](docs/POWER.md), [TIMING](docs/TIMING.md), [AREA](docs/AREA.md), [APPLICATIONS](docs/APPLICATIONS.md), [GETTING_STARTED](docs/GETTING_STARTED.md), [AI_USAGE](docs/AI_USAGE.md), [LIMITS](docs/LIMITS.md), [DECISIONS](docs/DECISIONS.md), [LOG_INDEX](docs/LOG_INDEX.md) (every CI run behind a number) |
| Diagrams | [diagrams/](diagrams/DIAGRAMS.md) (63, light and dark SVG, each with its steps as a table; plus schematics and wiring guides), [labelled layout](diagrams/layout/layout_map.png) |

Every decision and its reason: [DECISIONS](docs/DECISIONS.md). Languages, tools and versions: [IMPLEMENTATION 5](docs/IMPLEMENTATION.md#5-tools-languages-and-libraries).

### File tree

Written by [scripts/repo_tree.py](scripts/repo_tree.py); doc_lint fails if a tracked file has no line here.

```
.
├── src/                          RTL (Verilog-2005), flat as Tiny Tapeout requires
│   ├── tt_um_notcleo_jspe.v      top module
│   ├── jspe_*.v                  the 18 blocks: engine, sequencer, shifter, timer, pins, link, memory, Ethernet RX, ...
│   ├── jspe_isa.vh               instruction encodings, generated from docs/spec/isa.yaml
│   ├── RM_IHPSG13_*.v            empty shell of the IHP SRAM macro, for synthesis
│   └── config.json, pdn_cfg.tcl  flow settings and power grid
├── sw/                           PC tools in Python
│   ├── jspe_asm.py               assembler
│   ├── jspe_iss.py               cycle-accurate simulator (ISS)
│   ├── jspe_lint.py              read-before-write check for programs
│   ├── gen_isa.py, isa_def.py    encodings from isa.yaml
│   ├── pio_emu.py                RP2350 PIO model for the host link
│   ├── tests/                    ISS and assembler tests, independent bus models
│   └── trial/                    flexibility-trial draw and the new-protocol template
├── test/                         simulation of the chip (cocotb)
│   ├── test*.py                  system tests, RTL in lockstep with the ISS
│   ├── unit/                     block tests, one folder per block
│   ├── interop_*.py              Linux and OpenOCD talk to the simulated chip
│   ├── power_gl.py               workloads for the power runs
│   ├── cycles_rtl.py             cycle counts on the RTL against the ISS
│   ├── power_replay.py           recorded host and pad inputs replayed on the netlist, for the power figures
│   ├── sdf_*, gl_rand.v          helpers for the timing and gate-level simulation
│   ├── ihp_sram/                 IHP's simulation model of the SRAM
│   ├── tb.v, Makefile            testbench and make targets
│   ├── sigrok_hook.py            records pads for the sigrok check
│   └── requirements.txt, README.md Python packages; how to run
├── formal/                       SymbiYosys proofs
│   ├── *.sby                     one proof job per block
│   ├── fv_*                      the properties and their environments
│   ├── jspe_fv_isa.vh, equiv_ties.txt encodings and nets the proofs use
│   ├── mutants/                  errors planted to test the proofs
│   └── RESULTS.md, PLAN.md       result per property; plan
├── host/                         code for the RP2350 on the demo board (MicroPython)
│   ├── jspe.py                   loader and streams over the host link
│   ├── scenario*.py              runs the benches in scenarios/, on the PC or the board
│   ├── *.py                      protocol layers on top of the programs
│   └── examples/                 demos, with the demo-board echo script
├── scenarios/                    one YAML per bench: programs, pins, stimulus, expected traffic
├── docs/                         reader documents: a few complete pages
│   ├── spec/                     the spec; programs/ = every protocol program and its design note
│   ├── *.md, *.pdf               protocols, wiring, architecture, ISA, software, verification, timing, area, power, decisions, limits
│   ├── images/                   pictures for the README and the datasheet
│   ├── ai/, history/             prompt list; process records
│   ├── scenarios/                every program and mode as a list, with the measured cycle counts
│   └── trial_logs/               logs of the flexibility trial
├── diagrams/                     63 numbered flow diagrams, schematics and wiring guides (SVG), indexed in DIAGRAMS.md
│   ├── 0*/, isa/                 the diagrams, by topic
│   ├── layout/                   labelled chip layout and pin headers
│   ├── schematics/, schematics/spice/ external circuit per protocol; three extra SPICE plots with netlists
│   ├── wiring/                   wiring guides with the demo board, not built
│   ├── gen/                      the scripts that draw them
│   └── *.md                      index and plan
├── files/                        one folder per ASIC flow step, from PDK to precheck, naming its files
├── src_hardcaml/                 the same RTL in Hardcaml, every module proven equivalent to src/; the chip is built from src/
├── scripts/                      doc lint, cycle counts, sigrok check, gate-level, power, layout and flow helpers
├── .github/                      CI
│   ├── workflows/                test, verify, gds, sdf, neteq, power, docs, interop, hardcaml, freeze, full
│   └── actions/                  shared install steps
├── .claude/                      Claude Code rules, phase commands and subagents
├── .devcontainer/                the toolchain as a container
├── Makefile                      every command; make help lists them
├── info.yaml                     Tiny Tapeout project file: pins, sources, tiles
├── CLAUDE.md, PROGRESS.md        rules and progress log of the AI-assisted work
└── README.md, LICENSE, .gitignore
```

### Reproduce

Needs Python 3.11+, Icarus Verilog, Verilator and Yosys; formal also needs the OSS CAD Suite. Everything here runs on a PC.

```sh
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
python3 -m venv .venv && . .venv/bin/activate
pip install -r test/requirements.txt
make check       # quick: freeze, lint, structure, ISA files, diagrams, doc lint
make lint        # Verilator lint
make struct      # yosys structure check: no combinational loops, no latches
make swtest      # assembler and simulator tests
make test        # system tests, RTL against the simulator, one at a time (hours)
                 # the same in parallel: make test-par J=8
make formal B=arb T="prove cover"   # one block's proofs into build/formal/, RESULTS.md untouched
```

A scenario holds programs, pins, stimulus and expected traffic in one YAML file, with conflicts rejected before load:

```sh
make scenario S=scenarios/uart_echo.yaml               # ISS: PASS/FAIL per expectation
make scenario S=scenarios/uart_echo.yaml BACKEND=rtl   # the same file on the RTL, in lockstep
make scenario S=scenarios/can_uart.yaml BACKEND=board  # files for host/scenario_board.py
```

`make help` lists every target. `scripts/fresh_clone_check.sh` runs the quick checks on a fresh clone, plus the RTL freeze and CI status, in under a minute. Other targets: `make unit B=<module>` (block tests; `make unit-all` runs every block), `make area`, `make mutate B=<block>`, `make formal B=<block>` without `T` (all tasks; updates formal/RESULTS.md), `make gl-all` (gate level). `MEM=flop` builds the 128 x 16 flip-flop fallback (assemble with `--mem 128`).

### Licence and credits

- Licence: [Apache-2.0](LICENSE).
- Thanks to Jane Street for the competition and the shuttle, and to Tiny Tapeout and IHP for the template, the flow and the process. Thanks also to the open-source EDA tools (LibreLane/OpenROAD, Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb), to Ken Pettit's IHP SRAM macro walkthrough, and to Anthropic's Claude.
- Code identifiers use the prefix `jspe_` (the project's working name); the chip is Cleo.

### Glossary

| Term | Meaning |
|---|---|
| engine | one of four identical units that hold and execute one instruction at a time (E0–E3) |
| guard | the event an instruction waits for: `@tick`, `@rise p0`, `@hrx`, …; written `guard : operation` |
| slot map | which engine owns each of the four memory slots; it fixes every engine's fetch time |
| arming bound | the assembler's worst-case clocks from one guard firing to the next being armed; `.deadline` turns it into an error |
| host link | the 3-pin UART-style link to the RP2350 that loads programs and carries data |
| ISS | instruction-set simulator, the cycle-accurate Python model of the chip ([sw/jspe_iss.py](sw/jspe_iss.py)) |
| lockstep | RTL and ISS run together, and every output pad is compared in every clock |
| GL | gate level: simulation of the post-layout netlist with the IHP cell models |
| X start-up | a gate-level run where every flip-flop starts unknown; the models keep X values that silicon would not have |
| Pmod | a small plug-in board on the demo board's connectors |
