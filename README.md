# Cleo

*Semper Mutans, Semper Idem*<br>
<sub>always changing, always the same</sub>

Submission to Jane Street's [Protocol Emulator ASIC Challenge](https://blog.janestreet.com/protocol-emulator-asic-competition/)

Cleo is a chip design that plays UART, SPI, I2C and many other protocols, each as a small program loaded at run time. [Demo video, 2:30](https://notcleo.github.io/cleo/gallery/#video)

[![gds: passed](https://img.shields.io/badge/gds-passed-2ea44f)](https://github.com/NotCleo/JS-PE/actions/runs/52278803811)
[![test](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml?query=branch%3Amain+event%3Apush)
[![verify: software tests and formal proofs](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml?query=branch%3Amain+event%3Apush)
[![hardcaml](https://github.com/NotCleo/JS-PE/actions/workflows/hardcaml.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/hardcaml.yaml?query=branch%3Amain+event%3Apush)
[![interop](https://github.com/NotCleo/JS-PE/actions/workflows/interop.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/interop.yaml?query=branch%3Amain+event%3Apush)
[![docs](https://github.com/NotCleo/JS-PE/actions/workflows/docs.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/docs.yaml?query=branch%3Amain+event%3Apush)
[![workspace](https://github.com/NotCleo/JS-PE/actions/workflows/workspace.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/workspace.yaml?query=branch%3Amain+event%3Apush)

Team Iris: Amruth Ayaan Gulawani, Joel Dan Philip, Arya Thakkar.

| Submission | Date | Release | Commit | Layout run |
|---|---|---|---|---|
| Cleo | 28 December 2026 | [submission-v2](https://github.com/NotCleo/JS-PE/releases/tag/submission-v2) | [98e6bea](https://github.com/NotCleo/JS-PE/commit/98e6bea) | [passed on this commit](https://github.com/NotCleo/JS-PE/actions/runs/52278803811) |

<img width="100%" alt="Cleo's layout in the Tiny Tapeout GDS viewer" src="docs/images/floorplan.jpeg">

<img width="100%" alt="Labelled layout of Cleo: the GDS picture with the area of each block outlined and the pins on the top edge" src="diagrams/09_layout/layout_map.png">

[Open in GDS Viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas) | [Open in GDS Explorer](https://gds-explorer.tinytapeout.com/viewer?file=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas&pdk=ihp-sg13cmos5l)

---

## Table of References

| Page | What's in it | Link |
|---|---|---|
| Write-up | The whole project in 15 minutes: idea, reasons, evidence, limits | [write-up](docs/01_writeup.md) |
| Demo video | The chip's simulation at work, in two and a half minutes | [video](https://notcleo.github.io/cleo/gallery/#video) |
| Simulator | Simulate any protocol in your browser: change I/O, speeds and modes, watch live waveforms and terminal output | [open](https://notcleo.github.io/cleo/sim/), [source](simulator/README.md) |
| Flexibility | Protocols the chip was not made for: one added after the freeze, five drawn at random | [demo](docs/05_demo_new_protocol.md), [trial](docs/06_flexibility_trial.md) |
| Instruction set | Every instruction, guard and register; the card has them on two pages | [manual](docs/03_isa.md), [card](docs/03_isa_card.pdf) |
| Architecture | Blocks, timing clock by clock, and the reason for each choice | [architecture](docs/02_architecture.md) |
| Verification | Every method, its result and what it does not show | [verification](docs/10_verification.md) |
| Test index | Every test file: what it checks, why, how to run it, how long it takes | [tests](docs/test_index.md), [proofs](formal/README.md) |
| Programming | From a clone to your own protocol in 15 minutes, with expected outputs | [guide](template/README.md) |
| Protocols | Every program: size, rate, options, tests, wiring | [list](docs/07_protocols.md), [wiring](docs/18_wiring.md) |
| Several at once | Programs swapped while others run; what fits together | [demo](docs/08_demo_hotswap.md), [budgets](docs/09_budgets.md) |
| Limits | What we do not claim, and why | [limits](docs/12_limits.md) |
| AI usage | Who did what, tokens, where the models failed | [AI usage](docs/20_ai_usage.md) |
| Implementation | Layout flow, settings, SRAM supply, sign-off reports | [flow](docs/14_implementation.md), [files](files/README.md) |
| FPGA | A prototype, the same Verilog on a board: demos, two recorded runs, their limits | [fpga](fpga/README.md) |
| Uses | Sensor, controller, monitor, bridge, fault injector; stock Linux drivers | [uses](docs/13_applications.md), [drivers](docs/11_driver_bench.md) |
| Datasheet | The Tiny Tapeout page: pins and how to test the chip | [datasheet](docs/info.md) |
| Website | All pages with search, a map of the project, drawings and waveforms | [website](https://notcleo.github.io/cleo/), [docs/](docs/README.md) |

## Introduction to Cleo (Protocol Emulator ASIC)

Cleo is a protocol emulator: a chip that takes the place of one end of a digital bus, or listens to it, and runs firmware that says how that bus works.

- **The firmware is the protocol.** A host loads a program of 4 to 227 words over three pins. A new protocol needs a new program, not a new chip.
- **Several protocols at once.** Four engines run four programs at the same time, each on its own pads.
- **Many protocols, roles and modes.** 112 programs cover 130 combinations of protocol and role: controller, target, monitor, bridge ([list](docs/07_protocols.md#2-every-protocol)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/01_concepts/overview.dark.svg">
  <img alt="Cleo in six blocks: host, host link, program memory, four engines, pin plane, your device, with the 10BASE-T receiver beside them; 8 numbered steps" src="diagrams/01_concepts/overview.light.svg">
</picture>

- Of the 24 pins the host needs 3; the other 21 are for your devices ([pins](docs/18_wiring.md)).
- All four engines fetch from one memory of 512 words, each in its own clocks ([slots](docs/09_budgets.md)).
- Only 10BASE-T reception has its own hardware; every other protocol is a program.
- All blocks and all lines: [full drawing](docs/02_architecture.md#2-data-paths).

Features:

- **Reacts in 3 to 4 clocks.** An engine waits with the whole instruction ready, `guard : operation`; with the pads an answer takes 70 to 90 ns at 50 MHz ([reaction times](docs/15_timing.md#3-reaction-times)).
- **Timing is checked before it runs.** The assembler proves each `.deadline` line, whatever the other engines do ([what that covers](docs/01_writeup.md#what-a-deadline-proves)).
- **Programs change while others run.** Each engine is loaded, started and stopped alone ([demo](docs/08_demo_hotswap.md)).
- **It can misbehave on purpose.** As a faulty sensor or target it tests drivers ([driver bench](docs/11_driver_bench.md)).

## One use: a driver meets a faulty sensor

Stock Linux reads a temperature sensor over I2C. Cleo plays the sensor and holds the data line low from the address on:

| Step | What happens |
|---|---|
| Healthy read | `cat temp1_input` gives 25500, which is 25.5 °C |
| Cleo holds SDA low for 4 080 clocks | the driver reports **0 °C and no error**, because every acknowledge looks right |
| Next read | correct again |

- The kernel and its `lm75` driver are unmodified and run in a virtual machine; Cleo is simulated ([every row and its log](docs/11_driver_bench.md)).
- The same bench covers an EEPROM, a clock chip, a GPIO expander, SPI memories, an ADC, USB devices, and OpenOCD over JTAG and SWD.
- More uses: [applications](docs/13_applications.md).

## Program Structure and ISA

The complete default UART transmitter, 8 words ([uart_tx.s](docs/spec/programs/uart_tx.s)):

```text
idle:   @hrx  : nop                 ; wait for a byte from the host
        tsync                       ; start the bit timer
tx:     pull  S                     ; byte into the shifter
        @tick : p0 <- 0             ; start bit
        loop { @tick : p0 <- out }  ; 8 data bits, one per tick
stop:   @tick : p0 <- 1             ; stop bit
        jrx   tx                    ; next byte is waiting: back to back
        jmp   idle
```


- `@tick : p0 <- 0` waits for the bit timer and drives the pin in that clock. No polling loop, so no jitter from one.
- `jrx` jumps if the next host byte is already there, so bytes follow each other without a gap.

A general template with every part that most programs use. It assembles and runs as it is: `./cleo.sh simulate template/first/general.s` ([general.s](template/first/general.s)).

```text
; general.s - a program with every part that most programs use. Copy it, keep what you need, change the numbers.
; Engine 0 sends a greeting from a table, then each host byte. Engine 1 receives
; bytes on ui_in[7] and passes them to the host. Engine 2 tells the host how many have come.

; 1. constants: "-D BAUD=500000" on the command line replaces a value without an edit
.equ   CLK_HZ, 50000000
.equ   BAUD,   1000000
.equ   BIT,    CLK_HZ / BAUD
.equ   COUNT,  80                       ; addresses of the data words
.equ   HELLO,  81
.slots 0, 1, 2, 1                       ; 2. memory slots: in every 4 clocks engine 1 reads twice, 0 and 2 once

.engine 0                               ; 3. the sender
.pad   uo0, p0                          ; output: p0 drives uo_out[0]. Open drain would be: .pad uio5, p0, od
.init                                   ; 4. set-up, sent once by the host; takes no program memory
        li    R0, #BIT - 1
        mov   P, R0                     ; bit timer: a tick every BIT clocks
        li    R0, #0x17
        wcfg  SHCFG, R0                 ; shifter: 8 bits, lowest bit first
        li    R1, #HELLO - 1            ; address before the table
        li    R2, #3                    ; its length
        p0 <- 1                         ; the line rests at 1
.entry greet
.code
.org   0
greet:  tsync                           ; 5. start the timer: the first tick is one bit from now
table:  ld    S, [R1+1]!                ; 6. next word of the table; the address moves on
        add   R2, #-1                   ;    one less to do
        jmp   send
idle:   @hrx  : nop                     ; 7. wait until the host has sent a byte
        tsync
more:   pull  S                         ; 8. byte from the host into the shifter
send:   @tick : p0 <- 0                 ; 9. guard : operation. At the tick, drive the start bit
        loop { @tick : p0 <- out }      ; 10. one bit per tick; ends by itself after the last bit
        @tick : p0 <- 1                 ; stop bit
        .assume armed BIT - 5
        .deadline 26, table             ; 11. proven by the assembler: the way over "table" is ready in 26 clocks
        cmp   R2, #0
        jnz   table                     ; 12. jumps: is the table finished?
        jrx   more                      ; another byte waits: send it without a gap
        jmp   idle

.engine 1                               ; the receiver, at the same time on its own engine
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT / 2
        mov   C, R0                     ; @tock: half a bit after the tick, the middle of a bit
        li    R0, #0x17
        wcfg  SHCFG, R0
        li    R0, #7
        wcfg  BIND01, R0                ; 13. input: p0 listens to ui_in[7]
        li    R1, #COUNT
        li    R2, #0
.entry  wait
.code
.org   40
wait:   @fall p0 : tsync                ; 14. an edge starts the timer, so we follow the sender
        @tock : jhi p0, wait            ; only a glitch: start over
        loop { @tock : shin }           ; sample each bit in its middle
        push  S                         ; 15. byte to the host
        add   R2, #1
        st    R2, [R1]                  ; 16. shared word: any engine can read it
        sset  #0                        ; 17. signal flag 0: any engine can wait for it
        jmp   wait

.engine 2                               ; a third engine waits for the flag and reports the count
.init
        li    R0, #16
        wcfg  BIND01, R0                ; p0 listens to flag 0 (16 + 0)
        li    R1, #COUNT
.entry  watch
.code
.org   60
watch:  @rise p0 : sclr #0
        ld    R0, [R1]
        push  R0
        jmp   watch

.reserve COUNT, 4                       ; 18. data words: no other program may use them
.org   COUNT
        .word 0
.org   HELLO
        .word 0x48, 0x69, 0x21          ; "Hi!"
```

- **1, constants:** `.equ` gives a number a name. `-D BAUD=500000` replaces it without an edit.
- **2, `.slots`:** which engine may read the memory in each of 4 clocks. Without it every engine gets one ([budgets](docs/09_budgets.md)).
- **3, `.engine` and `.pad`:** which engine runs the code, and which pad `p0` drives ([pads](docs/18_wiring.md)).
- **4, `.init`:** set-up that the host sends once. It takes no program memory ([registers](docs/03_isa.md#6-configuration-registers)).
- **5, bit timer:** `P` holds the clocks per bit minus 1. `tsync` starts it, `@tick` is its event.
- **6, table:** `ld S, [R1+1]!` reads the next data word and moves the address on.
- **7, guard for a host byte:** `@hrx` is true when a byte waits in the queue.
- **8, `pull`:** takes that byte into the shifter.
- **9, `guard : operation`:** waits for the event and acts in the same clock ([guards](docs/03_isa.md#4-guards)).
- **10, shifter and loop:** `loop` sends one bit per tick and ends after the last bit.
- **11, `.deadline`:** assembly fails if the way over `table` can take longer than 26 clocks ([bound](docs/03_isa.md#8-static-arming-bound)).
- **12, jumps:** on a register (`jnz`), on a waiting byte (`jrx`), always (`jmp`).
- **13, input:** `BIND01` connects `p0` to the pad `ui_in[7]`.
- **14, edge:** `@fall p0` starts the timer at the start bit, so the receiver follows the sender.
- **15, `push`:** gives the received byte to the host.
- **16, shared word:** one engine writes it with `st`, any engine reads it with `ld`.
- **17, signal flag:** `sset #0` wakes an engine that waits for flag 0 as for a pin.
- **18, data words:** `.word` stores them, `.reserve` keeps other programs away.

Next:

- Write, check and run one: [first program in 15 minutes](template/README.md#first-program-in-15-minutes).
- Language: [instruction set](docs/03_isa.md), [card](docs/03_isa_card.pdf), [assembler](docs/03_isa.md#7-assembler).
- Examples with tests and [wiring schematics](docs/18_wiring.md): [every protocol](docs/07_protocols.md#2-every-protocol).

## Flexibility

**Joybus, added after the design was frozen**

- It is the one-wire bus between an N64 or GameCube and its controllers. It was in none of our protocol lists.
- It took 21 minutes from an empty branch to the pass on the Verilog and in a reference decoder, done by an LLM ([time spent](docs/05_demo_new_protocol.md#9-time-spent)).
- Nothing changed in the chip, the assembler or the simulator. It is [one program of 90 words](docs/spec/programs/joybus_dev.s).
- Simulation only, no console. Repeat it with `./cleo.sh demo-joybus` ([every step](docs/05_demo_new_protocol.md)).

**The trial: five protocols drawn at random**

A public random draw picked them from a pool of 25, after the freeze and with the pass rules fixed before ([rules, pool, results](docs/06_flexibility_trial.md)).

| Protocol | Result | Program | Tests |
|---|---|---|---|
| TDM audio | [pass](docs/06_flexibility_trial.md#81-tdm-pass) | [tdm.s](docs/spec/programs/tdm.s), 59 words | [simulator](sw/tests/test_trial_tdm.py), [RTL](test/test_trial_tdm.py) |
| LPC | [**fail**](docs/06_flexibility_trial.md#82-lpc-fail): sigrok's decoder reads neither of the two required<br>cycles | [lpc.s](docs/spec/programs/lpc.s), 144 words | [simulator](sw/tests/test_trial_lpc.py), [RTL](test/test_trial_lpc.py) |
| EM4100 | [pass](docs/06_flexibility_trial.md#83-em4100-pass), bit time scaled at RTL | [em4100.s](docs/spec/programs/em4100.s), 66 words | [simulator](sw/tests/test_trial_em4100.py), [RTL](test/test_trial_em4100.py) |
| Qi backchannel | [pass](docs/06_flexibility_trial.md#84-qi-pass), bit time scaled at RTL | [qi.s](docs/spec/programs/qi.s), 85 words | [simulator](sw/tests/test_trial_qi.py), [RTL](test/test_trial_qi.py) |
| SEGA Maple | [pass](docs/06_flexibility_trial.md#85-maple-pass) | [maple.s](docs/spec/programs/maple.s), 138 words | [simulator](sw/tests/test_trial_maple.py), [RTL](test/test_trial_maple.py) |

## Protocols

- UART family: [UART, RS-485, LIN, DMX512, Modbus RTU, MIDI, IrDA, ISO 7816, SDI-12, UPDI, Profibus-DP, S.BUS](docs/07_protocols.md#fam-uart)
- SPI family: [SPI controller, target and monitor, 3-wire and dual SPI, quad flash read, Microwire, TI SSI, SD card in SPI mode](docs/07_protocols.md#fam-spi)
- I2C and SMBus: [I2C controller, target and monitor, multi-controller I2C, SMBus with error check, EEPROM and sensor targets](docs/07_protocols.md#fam-i2c)
- Debug: [JTAG, SWD, SWO, SWIM](docs/07_protocols.md#fam-debug)
- Packet and network: [USB low speed](docs/07_protocols.md#fam-usb), [10BASE-T, MDIO and MII](docs/07_protocols.md#fam-eth), [CAN 2.0A/B and a CAN FD monitor](docs/07_protocols.md#fam-can)
- Line codes: [Manchester and Differential Manchester](docs/07_protocols.md#fam-manchester)
- PC peripherals: [PS/2 keyboard and mouse, host side](docs/07_protocols.md#fam-ps2)
- LEDs and motors: [WS2812, SK6812, APA102, DShot, servo PWM, step and direction, quadrature, infrared](docs/07_protocols.md#fam-pulse)
- Sensors and tags: [1-Wire, DHT22, HX711, SENT, PSI5, SSI and BiSS-C encoders, Wiegand](docs/07_protocols.md#fam-sensors), [EM4100, Qi](docs/07_protocols.md#fam-trial)
- Audio and time codes: [I2S, S/PDIF, IRIG-B, SMPTE LTC](docs/07_protocols.md#fam-other), [TDM](docs/07_protocols.md#fam-trial)
- Other buses: [DALI, HDMI-CEC, SAE J1850, SpaceWire, TM1637](docs/07_protocols.md#fam-other), [LPC, SEGA Maple](docs/07_protocols.md#fam-trial)
- Bridges and measurement: [UART to SPI, I2C to UART](docs/07_protocols.md#fam-bridges), [pulse and frequency meters](docs/07_protocols.md#fam-measurement)

Highest rates in simulation, at 50 MHz unless noted ([how they follow from the clock](docs/14_implementation.md#7-clock-and-bit-rate-calculations)):

| Protocol | Rate |
|---|---|
| UART | transmit 4.5 Mbaud, receive 3.3 Mbaud |
| SPI | controller 6.25 MHz, target 4 MHz, monitor 12.5 MHz |
| I2C | controller 0.83 MHz, target 400 kHz |
| CAN 2.0A/B | 1 Mbit/s |
| USB low speed | 1.5 Mbit/s at 48 MHz |
| 10BASE-T | 10 Mbit/s at 40 MHz |
| JTAG, SWD probe | 6.25 MHz, 8.3 MHz |

Several at once share four engines, 512 words of memory, the pads and one clock. `./cleo.sh fit uart_tx uart_rx spi_ctrl` says whether programs fit together and names every clash ([what each program uses](docs/09_budgets.md)).

Programs swapped while others run, one simulated run of 4.1 ms:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/02_applications/hotswap.dark.svg">
  <img alt="Timeline of the hot-swap demo: UART, SPI, I2C and Joybus on three engines, with every load, start and stop" src="diagrams/02_applications/hotswap.light.svg">
</picture>

- Rows are engines; the words and pads each one uses are on the left. Engine 3 stays free.
- UART, SPI target and I2C sensor are loaded one after the other (1, 2, 3). The UART sends during both later loads.
- The UART is stopped when the I2C sensor starts, and goes on at 4, without a second load.
- At 5 the Joybus controller takes the place of the SPI target: same engine, same words from address 8 on.
- While it loads, the lines of the UART and of the I2C sensor continue.
- The test compares every pad in every clock with a run of that program alone ([steps and test](docs/08_demo_hotswap.md)).

## Evidence

| Question | Answer with the numbers | Evidence, and what it leaves open |
|---|---|---|
| Can it run protocols nobody planned for? | Joybus was added after the freeze, and 4 of 5 randomly drawn protocols passed | Simulation: [Joybus](docs/05_demo_new_protocol.md), [trial](docs/06_flexibility_trial.md). Open: LPC failed the decoder check; no real devices |
| Do the programs speak their protocols? | 4 340 assembler and simulator tests pass; sigrok decodes 361 of 373 captures; OpenOCD, Linux USB, Linux ARP and `ping` work | Simulation: [verify runs](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml?query=branch%3Amain+event%3Apush), [interop run](https://github.com/NotCleo/JS-PE/actions/runs/53067001058), [the other captures](docs/10_verification.md#failures-and-their-root-causes). Open: our own bus models check the rest |
| Is the Verilog right? | 217/217 system tests at RTL, all 24 output pad bits equal to the simulator in every clock; 232 formal properties proven over 15 blocks | Simulation: [test run](https://github.com/NotCleo/JS-PE/actions/runs/53067000979). Proof: [results](formal/RESULTS.md), and [planted errors](docs/10_verification.md#11-mutation) that they catch. Open: simulator and Verilog follow one reading of the spec |
| Is the layout that Verilog, and can it be made? | Every output and register is proven equal; all 217 system tests pass on the final netlist; DRC, LVS, antenna and the Tiny Tapeout precheck pass | Proof: [neteq run](https://github.com/NotCleo/JS-PE/actions/runs/52238815277). Simulation: [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151). Layout: [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811), [reports](files/README.md). Open: the inside of the SRAM macro |
| Is 50 MHz safe? | It keeps 2.061 ns of setup slack in the slow corner; no violation in any corner | Layout analysis: [timing](docs/15_timing.md), and [tests with real delays](docs/10_verification.md#13-gate-level-with-real-delays-sdf). Open: no chip was measured |
| Do programs disturb each other? | No: after loads, starts and stops each keeps the pads it has alone, in every clock | Simulation: [hot-swap demo](docs/08_demo_hotswap.md). Open: memory, pads and the CRC unit are shared, so not every mix [fits](docs/09_budgets.md) |
| Does it run on real hardware? | On an FPGA board, as a prototype. Run 1: two demos and the automatic self-test failed, through our test set-up, not the RTL. Run 2: no demo failed, and 11 284 109 recorded clocks equal the simulator | FPGA: [two runs on a board](fpga/README.md#results-on-the-board). Open: keyboard, microSD, display, sound and network traffic; speed, power and pads of the chip |

All methods, with commands: [verification](docs/10_verification.md#2-all-methods-in-one-table). Every test file: [test index](docs/test_index.md). The run behind each number: [log index](docs/24_log_index.md).

## Area, timing and power

IHP SG13 CMOS5L, 130 nm, 8x4 tiles. All tables come from the reports of the [final layout run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811).

### Area

<!-- area:begin -->

- Die: 8x4 tiles, 1 724.16 x 710.64 µm = 1 225 260 µm².
- Core, the part that cells may use: 1 208 170 µm² = 100 % in the table.

| Area | Cells | Area | Share of the core |
|---|---|---|---|
| Logic | 21 456 | 216 494 µm² | 17.9 % |
| Flip-flops | 2 573 | 126 048 µm² | 10.4 % |
| Timing repair buffers | 8 096 | 92 308 µm² | 7.6 % |
| Clock tree | 446 | 11 919 µm² | 1.0 % |
| Inverters, antenna cells | 902 | 4 982 µm² | 0.4 % |
| SRAM macro, 512 x 16 | 1 macro | 45 309 µm² | 3.8 % |
| **Used** | **33 473 + 1 macro** | **497 060 µm²** | **41.1 %** |

<!-- area:end -->

- The design uses 41.1 % of the core. Our own limit was 60 %.
- Flip-flops are mostly the engines: each keeps its waiting instruction, timer and shifter in its own registers.
- The SRAM macro is 9 % of the used area and holds 512 words. In flip-flops, a quarter of the words took 3.6 times that area.
- The timing repair buffers are the third largest part. Part of them fix hold; none fixes setup.
- Full breakdown: [docs/16_area.md](docs/16_area.md), by module and by block.

### Timing

<!-- timing:begin -->

| Timing at 50 MHz (20 ns) | Slow, 1.08 V, 125 °C | Typical, 1.20 V, 25 °C | Fast, 1.32 V, −40 °C |
|---|---|---|---|
| Setup, worst slack | **2.061 ns** | 6.195 ns | 6.046 ns |
| Setup, register to register | 2.061 ns | 8.615 ns | 9.573 ns |
| Hold, worst slack | 0.601 ns | 0.283 ns | **0.102 ns** |
| Clock skew, setup / hold | 0.504 / −0.605 ns | 0.456 / −0.494 ns | 0.425 / −0.430 ns |
| Violations | 0 | 0 | 0 |
| Worst path | flip-flop to the SRAM's inputs | from or to a pin | from or to a pin |

<!-- timing:end -->

- Setup: the slow corner is the worst case. Of each 20 ns clock, 2.061 ns are left.
- Hold: the fast corner is the worst case. A slower clock could not repair a violation, and there is none.
- The longest path ends at the inputs of the SRAM. Every try at a faster clock failed ([runs](docs/25_misc.md#layout-and-prefetcher-experiments)).
- Full breakdown: [docs/15_timing.md](docs/15_timing.md), and the [reports](files/README.md) of each corner.

### Power

<!-- power:begin -->

| Power, simulated activity | Slow, 1.08 V | Typical, 1.20 V | Fast, 1.32 V |
|---|---|---|---|
| Idle, 50 MHz | 8.72 mW, 8.07 mA | 10.78 mW, 8.98 mA | 13.39 mW, 10.14 mA |
| UART and SPI on three engines, 50 MHz | 9.11 mW, 8.44 mA | 11.32 mW, 9.43 mA | 14.07 mW, 10.66 mA |
| 10BASE-T receive, 40 MHz | 7.08 mW, 6.56 mA | 8.76 mW, 7.30 mA | 10.90 mW, 8.26 mA |

| Drop on the supply wires, at 9.05 mA | VPWR | VGND | Both at one cell | Of 1.2 V |
|---|---|---|---|---|
| Fed as on the chip, by Tiny Tapeout's straps | 0.805 mV | 0.595 mV | 1.371 mV | 0.11 % |
| Worst case, fed at one die edge only | 5.909 mV | 4.983 mV | 10.831 mV | 0.90 % |

<!-- power:end -->

- The program changes little: 10.78 mW idle, 11.32 mW with three busy engines. The clock reaches every flip-flop all the time, without clock gating.
- The largest average current of all recorded workloads is 10.66 mA, over 10 000 clocks. Peaks inside a clock were not analysed.
- The supply wires lose less than 1 %, even when fed at one edge only. The power switch and the chip's own grid are not included.
- Full breakdown: [docs/17_power.md](docs/17_power.md), by workload and scenario, with the method.

## Limits

- **No result of the chip.** All results are simulation, proof, layout analysis or the function of the RTL in an [FPGA prototype](fpga/README.md#results-on-the-board). The RP2350 host code has run only against simulations.
- **Shared resources.** 512 words of memory and one CRC unit for all engines, so not every mix of programs fits.
- **Speed.** USB full speed and RMII are out of reach; 10BASE-T reception needs a 40 MHz clock.
- **Programs are tested, not proven,** with one exception. The proofs cover the hardware blocks.

Every limit with its reason: [limits](docs/12_limits.md).

## Get Started

One script, [cleo.sh](cleo.sh), installs the tools and runs every task:

```sh
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
./cleo.sh setup        # finds out what is missing, asks before it installs packages
./cleo.sh check        # every tool runs once
./cleo.sh list         # every task, with its time
./cleo.sh -h           # every task, flag and setting
./cleo.sh run-protocol PROTOCOL=spi_ctrl    # assemble it, then its simulator and RTL tests
```

<img width="100%" alt="Terminal recording: clone, setup, check, list, help and one run-protocol, in a new Ubuntu container" src="docs/images/get_started.svg">

*A new Ubuntu 24.04 container on a CI computer, with its real output. `setup --yes` answers its questions. Waits are shortened; the real time is under each command.*

- Tried on Ubuntu 22.04 and 24.04, Debian 12 and Fedora, each on x86-64 in a clean container ([setup run](https://github.com/NotCleo/JS-PE/actions/runs/53051630777)). Not tried: macOS and ARM64.
- On any other system `./cleo.sh setup --docker` uses the project's image.
- In a browser, without an install: [GitHub Codespaces](https://codespaces.new/NotCleo/JS-PE), or the [simulator](https://notcleo.github.io/cleo/sim/), which also takes your own program ("Add a program").
- Your first program: [15-minute path](template/README.md#first-program-in-15-minutes). Your own protocol: [step by step](template/README.md#6-write-your-own-protocol).

## Repository

The doc check fails if a top-level folder is missing here.

```text
.
├── .claude/        # rules, phase commands and subagents for Claude Code
├── .devcontainer/  # the container for VS Code and GitHub Codespaces
├── .github/        # CI workflows, shared install steps, issue form
├── diagrams/       # 74 numbered diagrams, schematics, wiring guides, their generator
├── docs/           # numbered pages; spec/programs/ has the protocol programs
├── files/          # inputs, scripts and reports of the layout flow
├── fpga/           # prototype on an FPGA board, not the chip
├── formal/         # proofs, properties and planted errors
├── host/           # MicroPython library and demos for the RP2350
├── scenarios/      # runnable test benches, one YAML file each
├── scripts/        # checks, reports and flow helpers
├── src/            # the RTL in Verilog, frozen
├── src_hardcaml/   # the same RTL in Hardcaml, proven equivalent
├── sw/             # assembler, simulator, and their tests in sw/tests/
├── template/       # guide and files for your own protocol
├── test/           # tests of the Verilog with cocotb
├── tools/          # pinned versions, OSS CAD Suite installer, driver bench
└── simulator/      # the chip in the browser, with a program editor
```

Names that are easy to mix up:

| Name | Is | Is not |
|---|---|---|
| `template/` | the guide and example files to copy for your own protocol | the Tiny Tapeout template |
| `docs/spec/programs/` | the protocol programs themselves, `.s` files with a design note each | text about them, that is `docs/07_protocols.md` |
| `scenarios/` | test benches you can run, one YAML file each | `docs/scenarios/`: measured cycles and power of every program option |
| `test/` | tests of the Verilog | `sw/tests/`: tests of assembler, simulator and programs |
| `files/` | inputs, scripts and reports of the chip's layout flow | a download folder |

Code identifiers use the prefix `jspe_`; the name of the chip is Cleo.

## AI use

<!-- ai-use:begin -->

- **Written by Claude:** the RTL, the assembler and simulator, the programs, the tests, the proofs and the documents.
- **Decided by our team:** requirements, rules, the choice of architecture and the merges; [72 logged decisions](docs/20_ai_usage.md#4-decisions-by-our-team) are ours.
- **How we checked it:** spec first, then a simulator, then RTL compared with it in every clock; bus models written apart from the programs; proofs tested with planted errors; outside software ([list](docs/20_ai_usage.md#2-how-the-results-were-checked)).
- **Amount:** 108 sessions, 23 million output tokens, 3 399 million tokens in all, most of them the same context read again (14 Nov to 28 Dec 2026, [by model](docs/20_ai_usage.md#3-tokens)).
- **Where the models failed:** the 25 most significant failures have their cause and fix; six were false claims by a model ([table](docs/20_ai_usage.md#5-where-the-models-failed)).
- **Two examples:** skipped tests reported as passed (F10), and a prefetcher that grew until it broke 50 MHz (F02).
- **Prompts:** [as typed, phase by phase](docs/ai/prompt-list/prompts.md); the rules for the models: [CLAUDE.md](CLAUDE.md).

<!-- ai-use:end -->

## License

Cleo is under the [Apache License 2.0](LICENSE): design, tools, tests and documents. You may use, change and sell it. Copies must include the licence and keep the copyright notices, and changed files must say that they were changed.

Parts with their own licence or author:

| Part | Where | Author | Licence |
|---|---|---|---|
| Process design kit (PDK): technology files,<br>cell netlists, check rules | [files/00_PDK/](files/00_PDK/README.md) | IHP PDK Authors | Apache-2.0 |
| SRAM macro `RM_IHPSG13_1P_512x16_c2_bm_bist`:<br>abstract, netlist, simulation model | [files/00_PDK/](files/00_PDK/README.md),<br>[test/ihp_sram/](test/ihp_sram) | IHP PDK Authors | Apache-2.0 |
| Verilog template: repository structure,<br>testbench frame, workflows | [test/tb.v](test/tb.v),<br>[.github/workflows/](.github/workflows) | Tiny Tapeout | Apache-2.0 |
| Power-grid script, changed for the SRAM | [src/pdn_cfg.tcl](src/pdn_cfg.tcl) | LibreLane<br>Contributors,<br>Efabless | Apache-2.0 |
| Board constraint file, unchanged | [fpga/constr/digilent/](fpga/constr/digilent/README.md) | Digilent | [MIT](fpga/constr/digilent/LICENSE.txt) |
| Three Linux kernel modules of the driver<br>bench | [cleo_glue.c](tools/driver_bench/guest/cleo_glue.c),<br>[cleo_spi.c](tools/driver_bench/guest/cleo_spi.c),<br>[hold_part.c](tools/driver_bench/repro/hold_part.c) | this project | GPL-2.0, as<br>kernel modules |

Tools and Python packages are downloaded at setup and are not part of the repository; each keeps its own licence ([versions](tools/README.md)).

## Tiny Tapeout terms

The parts of the [Tiny Tapeout terms](https://tinytapeout.com/terms/) that concern a submitted design:

| Term | What it asks | In this repository |
|---|---|---|
| 1.2 | the documentation and form that the production run<br>requires | the structure of the Verilog template, a [datasheet](docs/info.md),<br>and a [passing precheck](files/29_TT_PRECHECK/README.md) |
| 1.3 | design and documentation are published, inside the<br>combined design | the repository is public, with its CI runs |
| 4.1 | Apache-2.0 or compatible; third-party terms are<br>respected | the design is Apache-2.0; the table above lists<br>every other part |
| 4.4 | Tiny Tapeout may use, change for integration,<br>manufacture and publish the design | nothing here limits that |

The kernel modules and the FPGA files are tools beside the design and are not in the chip.

## Acknowledgements

- **Jane Street**, for the competition.
- **Tiny Tapeout**, for the template, the layout action, the viewer and the demo board.
- **IHP**, for the open 130 nm process and its SRAM macro.
- **Ken Pettit**, for the walkthrough of the IHP SRAM macro.
- **Layout:** LibreLane, OpenROAD, OpenSTA, Magic, KLayout, Netgen.
- **Verification:** Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb, pytest, sigrok, ngspice, Hardcaml.
- **Partners in the interoperability tests:** OpenOCD, the Linux kernel, QEMU.
- **Anthropic**, for Claude.
