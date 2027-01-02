# Timing

Cleo is rated at 50 MHz: the slow corner keeps 2.061 ns of setup slack, and no corner has a setup or hold violation.

- This page gives the slack per corner, the clock rules (50, 48 and 40 MHz), the reaction times, how timing was closed, and the measured cycle counts of every scenario.
- All numbers are from static timing analysis of the layout and from simulation.

- [1. Slack per corner](#1-slack-per-corner)
- [2. Which clock to use](#2-which-clock-to-use)
  - [2.1 The host link: 16, 8 or 4 clocks per bit](#21-the-host-link-16-8-or-4-clocks-per-bit)
- [3. Reaction times](#3-reaction-times)
- [4. How timing was closed](#4-how-timing-was-closed)
- [5. Cycle counts per scenario](#5-cycle-counts-per-scenario)

## 1. Slack per corner

Static timing analysis after place and route with extracted parasitics (OpenSTA), clock period 20 ns, [final gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811) ([all sign-off numbers](10_verification.md#4-timing-physical-and-power-sign-off)).

<!-- slack:begin -->

| Corner | Setup, worst slack | Setup, register<br>to register | Hold, worst slack | Clock skew, setup<br>/ hold | Violations |
|---|---|---|---|---|---|
| Slow, 1.08 V, 125 °C | 2.061 ns | 2.061 ns | 0.601 ns | 0.504 / −0.605 ns | 0 |
| Typical, 1.20 V,<br>25 °C | 6.195 ns | 8.615 ns | 0.283 ns | 0.456 / −0.494 ns | 0 |
| Fast, 1.32 V, −40 °C | 6.046 ns | 9.573 ns | 0.102 ns | 0.425 / −0.430 ns | 0 |

<!-- slack:end -->

- Constraints: 0.25 ns clock uncertainty, 0.15 ns clock transition, 4 ns input and output delay. Total negative slack, max slew and max capacitance violations are 0 at every corner.
- The critical path in the slow corner starts at a flip-flop and ends at the SRAM macro's inputs.
- Reports per corner and the critical paths: [files/23_STA_POST_PNR](../files/23_STA_POST_PNR/README.md); constraints: [files/05_CONSTRAINTS](../files/05_CONSTRAINTS/README.md).

## 2. Which clock to use

| Clock | Use | Why |
|---|---|---|
| 50 MHz | default, the rated clock | `CLOCK_PERIOD` 20 ns with slack in every corner |
| 48 MHz | most scripts in [host/examples](../host/examples/README.md) | the RP2350's UART reaches the 3 Mbaud host link exactly<br>(16 clocks per bit) |
| 40 MHz | 10BASE-T Ethernet | the receiver takes 8 samples per bit, on both edges, so the<br>clock also needs 50 % duty |
| other, up to 50 MHz | allowed | assemble with `-D CLK_HZ=` equal to the clock you drive: the<br>loader refuses a mismatch |

- The chip has one clock domain and no clock gating.
- The clock comes from the RP2350, and the host link's bit time is a whole number of clocks (16, 8 or 4), so both sides stay exact at any clock.
- Setting the clock on the board: [wiring 7.4](18_wiring.md#74-clock).

### Mixing clocks

The chip has one clock, so all programs of an image run at the same one.

- Most programs take their times from `CLK_HZ`. Two different values in one image are an error of the assembler.
- 40 of the 112 programs have no `CLK_HZ`. 21 of them hold times in clocks, chosen for 50 MHz: `i2c_ctrl.s` with `TLOW` and `THIGH`, for example.
- In an image for 40 MHz such a program would run at 0.8 times its speed. The assembler does not notice it.
- The scenario runner and `scn_load.py check` refuse such an image until every one of these times is set, for example with `-D i2c_ctrl.s:TLOW=58 -D i2c_ctrl.s:THIGH=26`.
- The names are in [image_rules.py](../host/image_rules.py). The other 19 programs follow a clock from outside or only count clocks, so they need nothing.
- An image that you assemble by hand and load yourself is not checked.

### 2.1 The host link: 16, 8 or 4 clocks per bit

The host link is a UART whose bit time is a whole number of chip clocks: 16 after reset, 8 or 4 when the host asks for it.

What the clocks per bit are for:

- A UART line has no clock wire. The receiver finds the start of each byte from the falling edge of the start bit.
- It looks at the line in every clock. With 16 clocks per bit it sees that edge to within 1/16 of a bit. This is oversampling.
- From the edge it counts half a bit, checks that the line is still 0, then takes one sample every bit time, in the middle of each bit.
- It takes one sample per bit, not a vote over several. The extra clocks buy a well-placed sample, not a filter.
- The count starts again at every start bit, so an error cannot add up over more than one byte.

| Clocks per bit | At 50 MHz | At 48 MHz | Data rate at 50 MHz, each way | Host byte to engine |
|---|---|---|---|---|
| 16 (after reset) | 3.125 Mbaud | 3 Mbaud | 312.5 KB/s | 155 clocks |
| 8 | 6.25 Mbaud | 6 Mbaud | 625 KB/s | 79 clocks |
| 4 | 12.5 Mbaud | 12 Mbaud | 1 250 KB/s | 41 clocks |

Why 16 after reset:

- The host has not measured anything yet, so the first contact should work with the widest margin.
- A bit lasts 320 ns at 50 MHz, so slow edges and ringing on the wires are over long before the sample.
- The hardware UART of the RP2350 reaches 3 Mbaud exactly at a chip clock of 48 MHz.

The error budget, with B clocks per bit:

- The edge is seen up to 1 clock late, because the line is sampled by the chip clock.
- The last sample, in the stop bit, comes 9.5 bits after the edge.
- A sender that is too fast ends its stop bit early: the limit is (B / 2 - 1) / 10 B.
- A sender that is too slow is still in its last data bit: the limit is 0.5 / 9.

| Clocks per bit | Sender too fast, limit | Sender too slow, limit | Edge uncertainty |
|---|---|---|---|
| 16 | 4.4 % | 5.6 % | 1/16 bit |
| 8 | 3.8 % | 5.6 % | 1/8 bit |
| 4 | 2.5 % | 5.6 % | 1/4 bit |

- The limits were checked on the simulator with a sender 0.1 % inside and 0.1 % outside each limit: every run inside passed, every run outside failed.
- In normal use the error is 0: the RP2350 makes both the chip clock and its own baud rate from one clock.
- The table therefore is the reserve for edges that arrive late, not for two free-running clocks.

How and when the host changes the speed:

1. It resets the chip and sends `SYNC` at 16 clocks per bit. The answer proves that the link works.
2. It writes 1 (8 clocks) or 2 (4 clocks) to the register LINK, and waits until the chip's line is quiet.
3. It changes its own baud rate and sends `SYNC` again, up to three times. The chip uses the new speed from the next start bit on, in both directions.
4. It loads the program at the new speed. `set_rate()` in [host/jspe.py](../host/jspe.py) does steps 2 and 3.

- Changing the speed pays off for large programs and for protocols that stream data. Loading the UART pair takes 642.5 µs at 16 clocks per bit and 196.2 µs at 4 ([load times](#loading-stage-by-stage)).
- The hardware UART of the RP2350 can do 16 and 8. For 4 the host needs its programmable I/O, and that side ran only in an emulation.
- The link always starts at 16 again after a reset.

Why not fewer than 4:

- At 2 clocks per bit the uncertainty of 1 clock is half a bit, so the formula above leaves no margin at all.
- 3 clocks have no middle clock with equal room on both sides, and would leave 1.7 %.
- 4 clocks already carry 1 250 KB/s, more than the 1 MB/s the project set as its target (D002).

## 3. Reaction times

| Event | Time | At 50 MHz |
|---|---|---|
| Pad edge to pad change, instruction armed | 3 to 4 clocks + pad | 70 to 90 ns |
| The same with the input filter on | 5 to 6 clocks + pad | 110 to 130 ns |
| Pad edge, shift, then pin in follow mode | 4 to 5 clocks + pad | 90 to 110 ns |
| Timer event to pad | exact to the clock, no jitter | - |
| Next instruction after a fire, already prefetched | 1 clock | 20 ns |
| Next instruction, fetch needed | 2 to 5 clocks with four engines, 2 clocks<br>for one engine alone | 40 to 100 ns |

The first row, clock by clock:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/reaction_time.dark.svg">
  <img alt="An input edge passes two flip-flops, fires the guard and changes the output pin 3 to 4 clocks later, with 5 numbered steps" src="../diagrams/01_concepts/reaction_time.light.svg">
</picture>

"Pad" is about 10 ns. The assembler checks the worst case of each path that has a `.deadline` ([instruction set section 8](03_isa.md#8-static-arming-bound)).

## 4. How timing was closed

The clock period in the flow is 20 ns. The sign-off figures are those of [the final gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811):

| Corner | Setup slack | Hold slack |
|---|---|---|
| Slow | 2.061 ns | 0.601 ns |
| Typical | 6.195 ns | 0.283 ns |
| Fast | 6.046 ns | 0.102 ns |

- Rated clock: 50 MHz (D370). No path violates setup or hold, and no net exceeds its slew or capacitance limit.
- The host demos use 48 MHz by default, because 3 Mbaud on the host UART is then exactly 16 clocks per bit.
- 10BASE-T runs at 40 MHz, where the receiver takes 8 samples per bit.
- 60 MHz was a stretch goal (D007) and is not met. The slack gives about 55.7 MHz in the slow corner, an estimate.
- Flow runs with a 16.67 ns period failed setup (D277).
- The path from a pin to the pad register was cut by a register, which adds one clock of pad latency (D081).
- Earlier layout runs and their slack: [notes on layout runs](25_misc.md#layout-runs-before-the-final-one).

## 5. Cycle counts per scenario

<!-- cycles:begin -->

Exact clock counts of the instruction-set simulator (ISS), which the RTL tests compare with the RTL at every clock.

- One row per measure of every scenario in [scenarios.csv](scenarios/scenarios.csv): 303 scenarios, 1221 measures.
- No number is estimated and none comes from hardware.
- To measure again: `python3 scripts/cycles.py record -j $(nproc)`, then `measure -j $(nproc)`, then `doc` ([method](spec/cycles_design.md)).
- Raw values: [cycles.csv](scenarios/cycles.csv), [loading.csv](scenarios/loading.csv). The test behind each scenario: [runs.yaml](scenarios/runs.yaml).
- Time = cycles / clock of the scenario (50 MHz unless the table says otherwise).
- "310 to 312" = least and most in the run. The FIFO is the chip's 4-byte host FIFO: latencies to or from it do not include the byte on the host link (160, 80 or 40 clocks at 16, 8 or 4 clocks per bit).
- "In the run" = the partner model sets this value (clock of an external controller, spacing of its frames); it shows what the chip was fed, not a limit.
- One value = every sample of the run equal; the number of samples is in cycles.csv. A range is what this run showed, not a proven limit; proven limits are in the header of each program.

Contents:

- [Summary](#summary)
- [Start-up and loading](#start-up-and-loading)
- [Brief: UART](#brief-uart)
- [Brief: SPI](#brief-spi)
- [Brief: I2C](#brief-i2c)
- [Brief: Bridges (UART / SPI / I2C)](#brief-bridges-uart--spi--i2c)
- [Stretch: USB low speed](#stretch-usb-low-speed)
- [Stretch: 10BASE-T Ethernet (and its management bits)](#stretch-10base-t-ethernet-and-its-management-bits)
- [Others: CAN](#others-can)
- [Others: Debug and programming](#others-debug-and-programming)
- [Others: PS/2](#others-ps2)
- [Others: Manchester](#others-manchester)
- [Others: Measurement](#others-measurement)
- [Others: Pulse, LED and motor](#others-pulse-led-and-motor)
- [Others: Sensors and encoders](#others-sensors-and-encoders)
- [Others: Other buses and links](#others-other-buses-and-links)
- [Others: Fault injection](#others-fault-injection)
- [Others: Flexibility trial (drawn 17 Dec 2026)](#others-flexibility-trial-drawn-17-dec-2026)
- [Several engines at once](#several-engines-at-once)
- [Load time of every program](#load-time-of-every-program)

### Summary

Per instruction class and path ([architecture section 6](02_architecture.md#6-cycle-timing), [instruction set section 10](03_isa.md#10-worked-timing-example))

| Path | Clocks |
|---|---|
| pad edge → pin action on a pad | 3–4 clk + pad (70–90 ns at 50 MHz) |
| the same with the input filter | 5–6 clk + pad |
| pad edge → shift → pin in follow mode | 4–5 clk + pad |
| timer event → pad | cycle-exact, no jitter |
| any instruction, fire to done | 1 clk (`ld` 2–5, `st` 1–4) |
| next instruction after a fire: prefetched / fetch<br>needed (default map) / solo map | 1 / 2–5 / 2 clk |
| unguarded straight-line code | 1 instruction per slot period: 4 clk default, 2 clk solo |
| unconditional `jmp` in the prefetch buffer | 0 clk (folded) |

Fastest rate per protocol, at 50 MHz unless noted, all from simulation (ISS, RTL, gate level). Clocks per bit are given only where the program header or a decision states them ([protocols](07_protocols.md)).

| Protocol (program) | Clocks per bit | Fastest rate | Note |
|---|---|---|---|
| UART TX ([uart_tx.s](spec/programs/uart_tx.s)) | ≥ 11 | 4.5 Mbaud | 1 Mbaud tested at RTL and gate<br>level |
| UART RX ([uart_rx.s](spec/programs/uart_rx.s)) | - | 3.3 Mbaud 8N1 | 2.6 with parity or 9 bits |
| SPI controller ([spi_ctrl.s](spec/programs/spi_ctrl.s)) | - | 6.25 MHz SCK | 8.3 MHz write-only |
| SPI target ([spi_tgt.s](spec/programs/spi_tgt.s)) | - | 4 MHz | 4.44 MHz passes on the RTL |
| I2C controller ([i2c_ctrl.s](spec/programs/i2c_ctrl.s)) | 60 (D096) | 0.83 MHz | Fm+ timing table met; 100 and<br>400 kHz to the standard |
| I2C target ([i2c_tgt.s](spec/programs/i2c_tgt.s)) | - | 400 kHz | 1 MHz marginal |
| CAN 2.0A/B ([can2b.s](spec/programs/can2b.s)) | - | 1 Mbit/s | 500 kbit/s with a transceiver's<br>loop delay |
| USB 2.0 low speed ([usb_ls.s](spec/programs/usb_ls.s)) | 32 at 48 MHz (D126) | 1.5 Mbit/s | rate fixed by USB LS |
| 10BASE-T ([eth_tx.s](spec/programs/eth_tx.s), RX block) | 4 at 40 MHz | 10 Mbit/s | RX samples on both edges |
| Manchester ([manchester.s](spec/programs/manchester.s)) | - | 2.27 TX / 2.78<br>RX Mbit/s |  |
| SWO, Manchester ([swo_man.s](spec/programs/swo_man.s)) | ≥ 12 | 4.17 Mbit/s |  |
| JTAG probe / SWD probe | - | 6.25 / 8.3 MHz | targets 1.39 MHz / 781 kHz |
| SPI monitor ([spi_mon.s](spec/programs/spi_mon.s)) | - | 12.5 MHz SCK | simulation only |
| Bridge UART → SPI ([bridge_uart_spi.s](spec/programs/bridge_uart_spi.s)) | 14 (UBIT) | 3.57 Mbaud in | no host in the data path |

Start-up and loading, link model without gaps between commands:

| Stage | Clocks | Time at 50 MHz |
|---|---|---|
| Reset release to a link that accepts the first start bit (RTL) | 0 | 0 |
| `SYNC` and ID reply, 16 clocks per bit | 948 | 18.96 µs |
| Change to 4 clocks per bit, `SYNC` again | 1 060 | 21.2 µs |
| UART TX + RX image: write, read back, set up, run at 4 clocks per bit | 7 800 | 156 µs |
| Total for that image | 9 808 | 196.2 µs |
| Total for the longest load (USB low speed, 278 words, 48 MHz) | 60 728 | 1.265 ms |

One line per core protocol, in clocks, 50 MHz unless noted ("to" = least and most in the run; SPI target and I2C target rates are the partner's):

| Protocol, mode | Unit on the wire | Latency in the chip |
|---|---|---|
| UART TX, 8N1, 1 Mbaud ([uart_tx.s](spec/programs/uart_tx.s)) | bit 50, frame 500 | host byte to start bit 50 |
| UART RX, 8N1, 1 Mbaud ([uart_rx.s](spec/programs/uart_rx.s)) | bit 50, frame 500 | start bit to host byte 429 |
| SPI controller, mode 0, 6.25 MHz<br>([spi_ctrl.s](spec/programs/spi_ctrl.s)) | SCK 8, word to word 94 to<br>96 | host byte to CS 20, CS to first SCK edge 32 |
| SPI target, mode 0, 1 MHz ([spi_tgt.s](spec/programs/spi_tgt.s)) | SCK 50 | SCK edge to MISO 4 to 7, CS to MISO driven 3 |
| I2C controller, 400 kHz ([i2c_ctrl.s](spec/programs/i2c_ctrl.s)) | byte with ACK 1 168 to<br>1 212 | last SCL edge to host byte 8 to 12 |
| I2C target, 400 kHz ([i2c_tgt.s](spec/programs/i2c_tgt.s)) | SCL 93 to 126 | SCL fall to SDA 16 to 21, stretch 37 to 42 |
| CAN 2.0A, 500 kbit/s ([can2b.s](spec/programs/can2b.s)) | bit 99 to 101 | host byte to start of frame 14 |
| USB low-speed device, 48 MHz<br>([usb_ls.s](spec/programs/usb_ls.s)) | bit 32 | end of the host's packet to the reply 87 to<br>105 |
| 10BASE-T transmit, 40 MHz ([eth_tx.s](spec/programs/eth_tx.s)) | bit 4 (half bit 2) | end pulse (TP_IDL) 32 to 36 |
| 10BASE-T receive, 40 MHz (hardwired<br>block) | bit 4 | start delimiter to 2 bytes in memory 64 to 65,<br>last bit to status 5 to 6 |

### Start-up and loading

| Stage | Counted | Where |
|---|---|---|
| RP2350 boot, MicroPython start, Tiny Tapeout design select,<br>clock and reset set-up by the demo board | outside the chip, not counted | host |
| rst_n release to idle link, SYNC, link speed, load, RUN | yes, below | chip and host link |
| Gaps between commands that a real host adds | no: the model sends without gaps | host |

### Chip: start-up and load

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `chip-reset` | rst_n release to idle link (H_TX high, H_RDY low) | 0 | 0 ns |
|  | rst_n release to the first start bit the chip accepts | 0 | 0 ns |
| `chip-sync` | SYNC, 2 bytes at 16 clocks per bit | 320 | 6.4 µs |
|  | SYNC start bit to the ID reply (its last stop bit sampled) | 948 | 18.96 µs |
| `chip-link-16` (host: LINK 16) | SYNC start bit to the ID reply, at this speed | 948 | 18.96 µs |
|  | One byte, 10 bits | 160 | 3.2 µs |
| `chip-link-8` (host: LINK 8) | Link speed write, 5 bytes at 16 clocks per bit | 800 | 16 µs |
|  | SYNC start bit to the ID reply, at this speed | 476 | 9.52 µs |
|  | One byte, 10 bits | 80 | 1.6 µs |
| `chip-link-4` (host: LINK 4) | Link speed write, 5 bytes at 16 clocks per bit | 800 | 16 µs |
|  | SYNC start bit to the ID reply, at this speed | 240 | 4.8 µs |
|  | One byte, 10 bits | 40 | 800 ns |
| `chip-stop-rst` | STOP frame, 2 bytes at 16 clocks per bit | 320 | 6.4 µs |
|  | STOP start bit to all engines stopped | 316 | 6.32 µs |
|  | RST frame, 2 bytes at 16 clocks per bit | 320 | 6.4 µs |
|  | RST start bit to all engines stopped | 316 | 6.32 µs |
| `chip-config` | Register write, slot map, 5 bytes at 16 clocks per bit | 800 | 16 µs |
|  | Register write, filter, 5 bytes at 16 clocks per bit | 800 | 16 µs |
|  | Register write, pad, 5 bytes at 16 clocks per bit | 800 | 16 µs |
| `chip-reload-running` ENG=3 | Reload of engine 3 with read-back, 93 bytes for it and 20 UART<br>bytes on the same link | 27 644 | 552.9 µs |
|  | UART bit of engine 1 during the reload | 50 | 1 µs |
|  | UART bytes sent by engine 1 and received by engine 2 without an<br>error | 20 |  |

### Chip: idle

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `idle-reset` | Pad changes in 100 000 clocks | 0 |  |
| `idle-sync` | Pad changes in 100 000 clocks | 0 |  |
| `idle-loaded` | Pad changes in 100 000 clocks, two engines waiting | 0 |  |

### Check against the RTL

Five scenarios on the RTL (`make cycles-rtl`), the image loaded over the host link: pads equal to the ISS on every clock, and the same measures from both. Clocks; [scenarios/rtl_cycles.csv](scenarios/rtl_cycles.csv).

| Scenario | Measure | RTL | ISS |
|---|---|---|---|
| `uart-tx-8n1-1m` | Bit | 50 | 50 |
|  | Frame, start bit to next start bit | 500 | 500 |
| `spi-ctrl-mode0` | SCK period | 8 | 8 |
|  | CS on to first SCK edge | 32 | 32 |
|  | Word to next word | 94 to 96 | 94 to 96 |
|  | Last SCK edge to CS off | 32 | 32 |
|  | CS off to CS on | 24 | 24 |
| `ws2812` | High time of a 0 | 21 | 21 |
|  | High time of a 1 | 42 | 42 |
|  | Bit | 63 | 63 |
|  | One LED, 24 bits | 1 512 | 1 512 |
| `manch-802.3` | Bit | 50 | 50 |
|  | Frame, first to last edge | 1 975 | 1 975 |
| `multi-i2c-pair` | SCL low, inside a byte | 93 to 109 | 93 to 109 |
|  | SCL low, longer ones (after a byte, or stretched) | 153 | 153 |
|  | SCL high | 35 | 35 |
|  | START to SCL low | 33 | 33 |
|  | SCL high to STOP | 36 | 36 |
|  | Byte with ACK | 1 168 to 1 212 | 1 168 to 1 212 |
|  | STOP to START | 204 | 204 |
|  | Target: SCL fall to SDA driven | 17 to 21 | 17 to 21 |

### Loading, stage by stage

Every byte on the wire, escapes included, clocks at 16, 8 and 4 clocks per bit.

ws2812.s (fewest bytes): 9 words, 83 bytes on the wire

| Stage | 16 | 8 | 4 |
|---|---|---|---|
| SYNC and ID reply, 16 clocks per bit | 948 | 948 | 948 |
| Link speed change and new SYNC | 0 | 1 296 | 1 060 |
| RST, feeder off and filters or slot map before the memory | 2 240 | 1 120 | 560 |
| Program memory write (WRMEM) | 3 680 | 1 840 | 920 |
| Memory read-back (RDMEM) | 3 988 | 1 996 | 1 000 |
| Register writes after the memory | 1 600 | 800 | 400 |
| Init words sent to the engines (EXEC) | 3 840 | 1 920 | 960 |
| Pad registers | 800 | 400 | 200 |
| RUN command | 320 | 160 | 80 |
| Total, first start bit to the end of RUN | 17 416 | 10 480 | 6 128 |
| Total as time | 348.3 µs | 209.6 µs | 122.6 µs |

uart_tx.s + uart_rx.s (typical, two engines): 16 words, 159 bytes on the wire

| Stage | 16 | 8 | 4 |
|---|---|---|---|
| SYNC and ID reply, 16 clocks per bit | 948 | 948 | 948 |
| Link speed change and new SYNC | 0 | 1 296 | 1 060 |
| RST, feeder off and filters or slot map before the memory | 2 240 | 1 120 | 560 |
| Program memory write (WRMEM) | 6 720 | 3 360 | 1 680 |
| Memory read-back (RDMEM) | 7 336 | 3 672 | 1 840 |
| Register writes after the memory | 1 600 | 800 | 400 |
| Init words sent to the engines (EXEC) | 12 160 | 6 080 | 3 040 |
| Pad registers | 800 | 400 | 200 |
| RUN command | 320 | 160 | 80 |
| Total, first start bit to the end of RUN | 32 124 | 17 836 | 9 808 |
| Total as time | 642.5 µs | 356.7 µs | 196.2 µs |

spi_ctrl.s : 18 words, 149 bytes on the wire

| Stage | 16 | 8 | 4 |
|---|---|---|---|
| SYNC and ID reply, 16 clocks per bit | 948 | 948 | 948 |
| Link speed change and new SYNC | 0 | 1 296 | 1 060 |
| RST, feeder off and filters or slot map before the memory | 2 240 | 1 120 | 560 |
| Program memory write (WRMEM) | 6 560 | 3 280 | 1 640 |
| Memory read-back (RDMEM) | 6 868 | 3 436 | 1 720 |
| Register writes after the memory | 3 200 | 1 600 | 800 |
| Init words sent to the engines (EXEC) | 8 320 | 4 160 | 2 080 |
| Pad registers | 2 400 | 1 200 | 600 |
| RUN command | 320 | 160 | 80 |
| Total, first start bit to the end of RUN | 30 856 | 17 200 | 9 488 |
| Total as time | 617.1 µs | 344 µs | 189.8 µs |

i2c_ctrl.s : 42 words, 239 bytes on the wire

| Stage | 16 | 8 | 4 |
|---|---|---|---|
| SYNC and ID reply, 16 clocks per bit | 948 | 948 | 948 |
| Link speed change and new SYNC | 0 | 1 296 | 1 060 |
| RST, feeder off and filters or slot map before the memory | 2 240 | 1 120 | 560 |
| Program memory write (WRMEM) | 14 240 | 7 120 | 3 560 |
| Memory read-back (RDMEM) | 14 548 | 7 276 | 3 640 |
| Register writes after the memory | 2 400 | 1 200 | 600 |
| Init words sent to the engines (EXEC) | 16 640 | 8 320 | 4 160 |
| Pad registers | 1 600 | 800 | 400 |
| RUN command | 320 | 160 | 80 |
| Total, first start bit to the end of RUN | 52 936 | 28 240 | 15 008 |
| Total as time | 1.059 ms | 564.8 µs | 300.2 µs |

usb_ls.s (most bytes): 278 words, 906 bytes on the wire, 48 MHz

| Stage | 16 | 8 | 4 |
|---|---|---|---|
| SYNC and ID reply, 16 clocks per bit | 948 | 948 | 948 |
| Link speed change and new SYNC | 0 | 1 296 | 1 060 |
| RST, feeder off and filters or slot map before the memory | 3 040 | 1 520 | 760 |
| Program memory write (WRMEM) | 91 360 | 45 680 | 22 840 |
| Memory read-back (RDMEM) | 92 284 | 46 148 | 23 080 |
| Register writes after the memory | 3 200 | 1 600 | 800 |
| Init words sent to the engines (EXEC) | 42 240 | 21 120 | 10 560 |
| Pad registers | 2 400 | 1 200 | 600 |
| RUN command | 320 | 160 | 80 |
| Total, first start bit to the end of RUN | 235 792 | 119 672 | 60 728 |
| Total as time | 4.912 ms | 2.493 ms | 1.265 ms |

### RUN to the first pad change

Engines run 1 to 2 clocks after the end of the RUN frame. Most programs then wait for the host or the partner: no pad changes in the 3 000 clocks after RUN; from the host byte on, see "Host byte in the FIFO to ..." in the tables below. These programs drive a pad without being asked, clocks after the end of RUN at 16, 8 and 4 clocks per bit:

| Program | 16 | 8 | 4 |
|---|---|---|---|
| lp_tx.s | 563 | 1 847 | 2 489 |
| lpc.s | 33 | 37 | 39 |
| lp_tx.s + lp_rx.s + crc32.s | 1 008 | 507 | 1 819 |

### Brief: UART

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `uart-tx-8n1-1m` | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 500 | 10 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-8n1-115200` BAUD=115200 | Bit | 434 | 8.68 µs |
|  | Frame, start bit to next start bit | 4 340 | 86.8 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 434 | 8.68 µs |
| `uart-tx-8n1-921600` BAUD=921600 | Bit | 54 to 55 | 1.08 to 1.1 µs |
|  | Frame, start bit to next start bit | 542 to 543 | 10.84 to 10.86 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 54 | 1.08 µs |
| `uart-tx-8n1-300` BAUD=300 | Bit | 166 656 to 166 672 | 3.333 to 3.333 ms |
|  | Frame, start bit to next start bit | 1 666 656 | 33.33 ms |
|  | Host byte in the FIFO to start bit, line<br>idle | 166 658 | 3.333 ms |
| `uart-tx-8n1-4m5` BAUD=4500000 | Bit | 11 to 12 | 220 to 240 ns |
|  | Frame, start bit to next start bit | 111 | 2.22 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 11 | 220 ns |
| `uart-tx-5bit` DBITS=5 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 350 | 7 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-6bit` DBITS=6 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 400 | 8 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-7bit` DBITS=7 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 450 | 9 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-9bit` DBITS=9 | Bit | 50 to 64 | 1 to 1.28 µs |
|  | Frame, start bit to next start bit | 564 | 11.28 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 54 | 1.08 µs |
| `uart-tx-even` PARITY=1 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 550 | 11 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-odd` PARITY=2 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 550 | 11 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-mark` PARITY=3 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 550 | 11 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-space` PARITY=4 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 550 | 11 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-stop1.5` STOP15=1 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 525 | 10.5 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-stop2` STOP2=1 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 550 | 11 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-inv` INV=1 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 500 | 10 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-msb` MSB=1 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 500 | 10 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `uart-tx-cts` CTS=1 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 500 | 10 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 45 to 48 | 900 to 960 ns |
|  | CTS low to start bit | 54 | 1.08 µs |
| `uart-rx-8n1-1m` | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 500 | 10 µs |
|  | Start bit to byte in the host FIFO | 429 | 8.58 µs |
| `uart-rx-8n1-115200` BAUD=115200 | Bit | 434 | 8.68 µs |
|  | Frame spacing in the run | 4 340 | 86.8 µs |
|  | Start bit to byte in the host FIFO | 3 693 | 73.86 µs |
| `uart-rx-8n1-921600` BAUD=921600 | Bit | 54 to 55 | 1.08 to 1.1 µs |
|  | Frame spacing in the run | 542 to 543 | 10.84 to 10.86 µs |
|  | Start bit to byte in the host FIFO | 465 | 9.3 µs |
| `uart-rx-8n1-3m` BAUD=3000000 | Bit | 16 to 17 | 320 to 340 ns |
|  | Frame spacing in the run | 166 to 167 | 3.32 to 3.34 µs |
|  | Start bit to byte in the host FIFO | 145 | 2.9 µs |
| `uart-rx-5bit` DBITS=5 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 350 | 7 µs |
|  | Start bit to byte in the host FIFO | 279 | 5.58 µs |
| `uart-rx-6bit` DBITS=6 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 400 | 8 µs |
|  | Start bit to byte in the host FIFO | 329 | 6.58 µs |
| `uart-rx-7bit` DBITS=7 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 450 | 9 µs |
|  | Start bit to byte in the host FIFO | 379 | 7.58 µs |
| `uart-rx-9bit` DBITS=9 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 550 | 11 µs |
|  | Start bit to byte in the host FIFO | 479 | 9.58 µs |
| `uart-rx-even` PARITY=1 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 550 | 11 µs |
|  | Start bit to byte in the host FIFO | 479 | 9.58 µs |
| `uart-rx-odd` PARITY=2 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 550 | 11 µs |
|  | Start bit to byte in the host FIFO | 479 | 9.58 µs |
| `uart-rx-mark` PARITY=3 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 550 | 11 µs |
|  | Start bit to byte in the host FIFO | 429 | 8.58 µs |
| `uart-rx-space` PARITY=4 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 550 | 11 µs |
|  | Start bit to byte in the host FIFO | 429 | 8.58 µs |
| `uart-rx-inv` INV=1 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 500 | 10 µs |
|  | Start bit to byte in the host FIFO | 429 | 8.58 µs |
| `uart-rx-msb` MSB=1 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 500 | 10 µs |
|  | Start bit to byte in the host FIFO | 429 | 8.58 µs |
| `uart-rx-rts` RTS=1 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 500 to 501 | 10 to 10.02 µs |
|  | Start bit to byte in the host FIFO | 429 to 434 | 8.58 to 8.68 µs |
|  | RTS high (host FIFO nearly full) | 4 075 | 81.5 µs |
| `uart-rx-stop2` | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 550 | 11 µs |
|  | Start bit to byte in the host FIFO | 429 | 8.58 µs |
| `autobaud-9600` | Bit in the run | 5 208 to 5 608 | 104.2 to 112.2 µs |
|  | Sync character start to first lock byte | 41 784 | 835.7 µs |
|  | Lock record of 4 bytes | 12 | 240 ns |
|  | Start bit to first data byte | 44 274 | 885.5 µs |
| `autobaud-115200` | Bit in the run | 434 | 8.68 µs |
|  | Sync character start to first lock byte | 3 592 | 71.84 µs |
|  | Lock record of 4 bytes | 12 | 240 ns |
|  | Start bit to first data byte | 3 693 | 73.86 µs |
| `autobaud-1000000` | Bit in the run | 50 | 1 µs |
|  | Sync character start to first lock byte | 520 | 10.4 µs |
|  | Lock record of 4 bytes | 12 | 240 ns |
|  | Start bit to first data byte | 429 | 8.58 µs |
| `uart-mon-ts0` | Bit, line A | 434 | 8.68 µs |
|  | Start bit to first host byte, line A | 3 693 | 73.86 µs |
|  | Bit, line B | 434 | 8.68 µs |
|  | Start bit to first host byte, line B | 3 693 | 73.86 µs |
| `uart-mon-ts1` TS=1 | Bit, line A | 434 to 435 | 8.68 to 8.7 µs |
|  | Start bit to first host byte, line A | 4 161 to 4 164 | 83.22 to 83.28 µs |
|  | Bit, line B | 434 to 435 | 8.68 to 8.7 µs |
|  | Start bit to first host byte, line B | 4 161 to 4 164 | 83.22 to 83.28 µs |
| `uart-mon-ts2` TS=2 | Bit, line A | 434 | 8.68 µs |
|  | Start bit to first host byte, line A | 689 to 692 | 13.78 to 13.84 µs |
|  | Bit, line B | 434 | 8.68 µs |
|  | Start bit to first host byte, line B | 690 to 692 | 13.8 to 13.84 µs |
| `rs485-tx` BAUD=1000000 LEAD=2<br>TAIL=1 | Bit | 50 | 1 µs |
|  | Driver enable to first start bit | 96 | 1.92 µs |
|  | Last start bit to driver off | 560 | 11.2 µs |
|  | Start bit to next start bit | 500 | 10 µs |
| `uart-gap-idle` BAUD=1000000<br>IDLEB=20 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 500 to 525 | 10 to 10.5 µs |
|  | Start bit to byte in the host FIFO | 429 | 8.58 µs |
|  | Last start bit to event | 1 489 to 1 492 | 29.78 to 29.84 µs |
| `uart-gap-modbus` BAUD=1000000<br>MODBUS=1 | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 500 | 10 µs |
|  | Start bit to byte in the host FIFO | 429 | 8.58 µs |
|  | Last start bit to event | 88 028 | 1.761 ms |
| `uart-brk` BAUD=250000 | Bit | 200 | 4 µs |
|  | Frame spacing in the run | 2 000 to 2 400 | 40 to 48 µs |
|  | Start bit to byte in the host FIFO | 1 904 | 38.08 µs |
|  | Last start bit to event | 4 316 | 86.32 µs |
| `uart-brk-even` BAUD=250000<br>PARITY=1 | Bit | 200 | 4 µs |
|  | Frame spacing in the run | 2 200 to 2 600 | 44 to 52 µs |
|  | Start bit to byte in the host FIFO | 2 104 | 42.08 µs |
|  | Last start bit to event | 4 316 | 86.32 µs |
| `multidrop-rx` | Bit | 50 | 1 µs |
|  | Frame spacing in the run | 550 | 11 µs |
|  | Start bit to byte in the host FIFO | 498 to 512 | 9.96 to 10.24 µs |
|  | Last start bit to event | 498 to 508 | 9.96 to 10.16 µs |
| `uart-maj-500k` BAUD=500000 | Bit | 100 | 2 µs |
|  | Frame spacing in the run | 1 000 | 20 µs |
|  | Start bit to byte in the host FIFO | 904 to 908 | 18.08 to 18.16 µs |
| `uart-maj-even` BAUD=500000<br>PARITY=1 | Bit | 100 | 2 µs |
|  | Frame spacing in the run | 1 100 | 22 µs |
|  | Start bit to byte in the host FIFO | 1 008 | 20.16 µs |
| `uart-hd-1m` BAUD=1000000<br>PARITY=1 | Bit | 49 to 51 | 980 ns to 1.02 µs |
|  | Start bit to next start bit | 550 to 558 | 11 to 11.16 µs |
|  | Start bit to byte in the host FIFO | 479 | 9.58 µs |
|  | Start bit to event | 551 | 11.02 µs |
| `irda-tx-9600` BAUD=9600 | Pulse | 977 to 978 | 19.54 to 19.56 µs |
|  | Bit, pulse to next pulse | 5 208 to 5 209 | 104.2 to 104.2 µs |
|  | Host byte in the FIFO to first pulse | 5 206 | 104.1 µs |
| `irda-rx-9600` BAUD=9600 | Bit, pulse to next pulse | 4 816 to 5 620 | 96.32 to 112.4 µs |
|  | Start pulse to byte in the host FIFO | 49 482 to 49 514 | 989.6 to 990.3 µs |
| `irda-tx-115200` BAUD=115200 | Pulse | 81 to 82 | 1.62 to 1.64 µs |
|  | Bit, pulse to next pulse | 434 to 435 | 8.68 to 8.7 µs |
|  | Host byte in the FIFO to first pulse | 431 | 8.62 µs |
| `irda-rx-115200` BAUD=115200 | Bit, pulse to next pulse | 397 to 476 | 7.94 to 9.52 µs |
|  | Start pulse to byte in the host FIFO | 4 127 to 4 160 | 82.54 to 83.2 µs |
| `lin-resp-19200` BAUD=19200 | Bit | 2 604 to 2 605 | 52.08 to 52.1 µs |
|  | Identifier start bit to response start<br>bit | 29 984 to 30 024 | 599.7 to 600.5 µs |
|  | Response, first to last start bit | 26 041 to 208 333 | 520.8 µs to<br>4.167 ms |
| `lin-resp-125000` BAUD=125000 | Bit | 400 | 8 µs |
|  | Identifier start bit to response start<br>bit | 4 636 to 4 656 | 92.72 to 93.12 µs |
|  | Response, first to last start bit | 4 000 to 20 000 | 80 to 400 µs |
| `iso7816-direct` BAUD=500000 | Bit | 100 | 2 µs |
|  | Character spacing in the run | 1 200 to 1 400 | 24 to 28 µs |
|  | Start bit to byte at the host | 956 to 957 | 19.12 to 19.14 µs |
|  | Start bit to the chip's error signal | 1 053 | 21.06 µs |
|  | Error signal | 150 | 3 µs |
| `iso7816-inverse` BAUD=500000<br>INVC=1 | Bit | 100 | 2 µs |
|  | Character spacing in the run | 1 200 to 1 400 | 24 to 28 µs |
|  | Start bit to byte at the host | 956 to 957 | 19.12 to 19.14 µs |
|  | Start bit to the chip's error signal | 1 053 | 21.06 µs |
|  | Error signal | 150 | 3 µs |
| `dmx512` uart_frm.s:BAUD=250000<br>uart_frm.s:STOP2=1<br>uart_frm.s:MAB=3<br>uart_brk.s:BAUD=250000<br>uart_brk.s:ENG=1 | Bit | 200 | 4 µs |
|  | Break | 5 000 | 100 µs |
|  | Mark after break | 600 | 12 µs |
|  | Slot, start bit to next start bit | 2 200 to 2 424 | 44 to 48.48 µs |
|  | Slot start bit to byte in the host FIFO | 1 905 | 38.1 µs |
| `modbus-rtu` BAUD=1000000 CRC=1<br>PARITY=1 GAP=1751 | Bit | 50 | 1 µs |
|  | Driver on to first start bit | 46 | 920 ns |
|  | Character, start bit to next start bit | 550 | 11 µs |
|  | Last start bit to driver off | 551 | 11.02 µs |
|  | Silence, last start bit to next frame | 88 190 | 1.764 ms |
|  | Last start bit to frame-sent event | 88 108 | 1.762 ms |
| `lin-ctrl` | Bit | 2 604 to 2 605 | 52.08 to 52.1 µs |
|  | Break | 33 854 | 677.1 µs |
|  | Break end to sync start bit | 2 604 | 52.08 µs |
|  | Header and data, break to last start bit | 140 624 | 2.812 ms |
| `sdi12-1200` BAUD=1200 DBITS=7<br>PARITY=1 INV=1 OD=0 MARKB=10 | Bit | 41 666 to 41 667 | 833.3 to 833.3 µs |
|  | Break | 624 999 | 12.5 ms |
|  | Host byte in the FIFO to line change | 41 674 | 833.5 µs |
| `midi` uart_tx.s:BAUD=31250<br>uart_rx.s:BAUD=31250 | Bit | 1 600 | 32 µs |
|  | Frame, start bit to next start bit | 16 000 | 320 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 1 601 | 32.02 µs |
|  | Start bit to byte in the host FIFO | 13 605 | 272.1 µs |
| `profibus`<br>uart_frm.s:BAUD=1500000<br>uart_frm.s:PARITY=1<br>uart_frm.s:LEAD=34<br>uart_gap.s:BAUD=1500000<br>uart_gap.s:PARITY=1<br>uart_gap.s:MODBUS=1<br>uart_gap.s:C15=99<br>uart_gap.s:C35=990<br>uart_gap.s:ENG=1 | Bit | 33 to 34 | 660 to 680 ns |
|  | Driver on to first start bit | 1 128 | 22.56 µs |
|  | Character, start bit to next start bit | 366 to 367 | 7.32 to 7.34 µs |
|  | Last start bit to driver off | 368 | 7.36 µs |
|  | Silence, last start bit to next frame | 11 600 | 232 µs |
|  | Last start bit to frame-sent event | 372 | 7.44 µs |
|  | Start bit received to byte in the host<br>FIFO | 319 | 6.38 µs |
|  | Last start bit received to<br>end-of-telegram event | 1 388 | 27.76 µs |
| `updi-225k` BAUD=225000 PARITY=1<br>STOP2=1 BRKU=22 | Bit | 221 to 224 | 4.42 to 4.48 µs |
|  | Start bit to next start bit | 2 666 to 2 667 | 53.32 to 53.34 µs |
|  | Start bit to byte in the host FIFO | 2 114 | 42.28 µs |
|  | Start bit to event | 2 667 to 5 112 | 53.34 to 102.2 µs |
| `sbus` uart_tx.s:BAUD=100000<br>uart_tx.s:PARITY=1<br>uart_tx.s:STOP2=1<br>uart_tx.s:INV=1<br>uart_gap.s:BAUD=100000<br>uart_gap.s:PARITY=1<br>uart_gap.s:STOP2=1<br>uart_gap.s:INV=1<br>uart_gap.s:IDLEB=20<br>uart_gap.s:ENG=1 | Bit | 500 | 10 µs |
|  | Frame, start bit to next start bit | 6 000 | 120 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 496 | 9.92 µs |
|  | Start bit to byte in the host FIFO | 4 755 | 95.1 µs |
|  | Last start bit to end-of-frame event | 15 265 | 305.3 µs |

### Brief: SPI

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `spi-ctrl-mode0` | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 32 | 640 ns |
|  | Word to next word | 94 to 96 | 1.88 to 1.92 µs |
|  | Last SCK edge to CS off | 30 to 32 | 600 to 640 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 2 to 4 | 40 to 80 ns |
| `spi-ctrl-mode1` CPHA=1 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 26 | 520 ns |
|  | Word to next word | 90 to 92 | 1.8 to 1.84 µs |
|  | Last SCK edge to CS off | 30 | 600 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 1 | 20 ns |
| `spi-ctrl-mode2` CPOL=1 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 32 | 640 ns |
|  | Word to next word | 94 to 96 | 1.88 to 1.92 µs |
|  | Last SCK edge to CS off | 30 to 32 | 600 to 640 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 2 to 4 | 40 to 80 ns |
| `spi-ctrl-mode3` CPHA=1 CPOL=1 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 26 | 520 ns |
|  | Word to next word | 90 to 92 | 1.8 to 1.84 µs |
|  | Last SCK edge to CS off | 30 | 600 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 1 | 20 ns |
| `spi-ctrl-5m` BIT=10 | SCK period | 10 | 200 ns |
|  | CS on to first SCK edge | 34 | 680 ns |
|  | Word to next word | 110 to 112 | 2.2 to 2.24 µs |
|  | Last SCK edge to CS off | 30 | 600 ns |
|  | Host byte in the FIFO to CS on, idle | 28 | 560 ns |
|  | Last SCK edge of a word to host byte | 1 to 2 | 20 to 40 ns |
| `spi-ctrl-1m` BIT=50 | SCK period | 50 | 1 µs |
|  | CS on to first SCK edge | 74 | 1.48 µs |
|  | Word to next word | 470 to 472 | 9.4 to 9.44 µs |
|  | Last SCK edge to CS off | 30 | 600 ns |
|  | Host byte in the FIFO to CS on, idle | 28 | 560 ns |
|  | Last SCK edge of a word to host byte | 1 | 20 ns |
| `spi-ctrl-lsb` LSB=1 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 32 | 640 ns |
|  | Word to next word | 94 to 96 | 1.88 to 1.92 µs |
|  | Last SCK edge to CS off | 30 to 32 | 600 to 640 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 2 to 4 | 40 to 80 ns |
| `spi-ctrl-wl4` WL=4 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 32 | 640 ns |
|  | Word to next word | 62 to 64 | 1.24 to 1.28 µs |
|  | Last SCK edge to CS off | 30 to 32 | 600 to 640 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 2 to 4 | 40 to 80 ns |
| `spi-ctrl-wl16` WL=16 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 32 | 640 ns |
|  | Word to next word | 166 | 3.32 µs |
|  | Last SCK edge to CS off | 36 | 720 ns |
|  | CS off to CS on | 28 | 560 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 2 to 8 | 40 to 160 ns |
| `spi-ctrl-cshi` CSHI=1 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 32 | 640 ns |
|  | Word to next word | 94 to 96 | 1.88 to 1.92 µs |
|  | Last SCK edge to CS off | 30 to 32 | 600 to 640 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 2 to 4 | 40 to 80 ns |
| `spi-ctrl-ncs2` NCS=2 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 39 | 780 ns |
|  | Word to next word | 95 | 1.9 µs |
|  | Last SCK edge to CS off | 31 to 32 | 620 to 640 ns |
|  | Host byte in the FIFO to CS on, idle | 32 | 640 ns |
|  | Last SCK edge of a word to host byte | 3 to 4 | 60 to 80 ns |
| `spi-ctrl-ncs4` NCS=4 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 39 | 780 ns |
|  | Word to next word | 95 | 1.9 µs |
|  | Last SCK edge to CS off | 32 to 33 | 640 to 660 ns |
|  | Host byte in the FIFO to CS on, idle | 32 | 640 ns |
|  | Last SCK edge of a word to host byte | 3 to 4 | 60 to 80 ns |
| `spi-tgt-mode0` | SCK period in the run | 50 | 1 µs |
|  | SCK edge to MISO change | 4 to 7 | 80 to 140 ns |
|  | CS on to MISO driven | 3 | 60 ns |
|  | CS off to MISO released | 5 to 8 | 100 to 160 ns |
| `spi-tgt-mode1` MODE12=1 | SCK period in the run | 50 | 1 µs |
|  | SCK edge to MISO change | 4 to 9 | 80 to 180 ns |
|  | CS on to MISO driven | 3 | 60 ns |
|  | CS off to MISO released | 7 | 140 ns |
| `spi-tgt-mode2` MODE12=1 | SCK period in the run | 50 | 1 µs |
|  | SCK edge to MISO change | 4 to 7 | 80 to 140 ns |
|  | CS on to MISO driven | 3 | 60 ns |
|  | CS off to MISO released | 5 to 8 | 100 to 160 ns |
| `spi-tgt-mode3` | SCK period in the run | 50 | 1 µs |
|  | SCK edge to MISO change | 4 to 9 | 80 to 180 ns |
|  | CS on to MISO driven | 3 | 60 ns |
|  | CS off to MISO released | 7 | 140 ns |
| `spi-tgt-cshi` CSHI=1 | SCK period in the run | 25 | 500 ns |
|  | SCK edge to MISO change | 4 to 7 | 80 to 140 ns |
|  | CS on to MISO driven | 3 | 60 ns |
|  | CS off to MISO released | 6 to 8 | 120 to 160 ns |
| `spi-mon-mode0` | SCK period in the run | 12 to 13 | 240 to 260 ns |
|  | Last SCK edge to host byte | 3 | 60 ns |
|  | CS edge to event | 3 to 15 | 60 to 300 ns |
| `spi-mon-mode1` MODE12=1 | SCK period in the run | 12 to 13 | 240 to 260 ns |
|  | Last SCK edge to host byte | 3 | 60 ns |
|  | CS edge to event | 3 to 14 | 60 to 280 ns |
| `spi-mon-mode2` MODE12=1 | SCK period in the run | 12 to 13 | 240 to 260 ns |
|  | Last SCK edge to host byte | 3 | 60 ns |
|  | CS edge to event | 3 to 15 | 60 to 300 ns |
| `spi-mon-mode3` | SCK period in the run | 12 to 13 | 240 to 260 ns |
|  | Last SCK edge to host byte | 3 | 60 ns |
|  | CS edge to event | 3 to 14 | 60 to 280 ns |
| `spi-mon-ts` TS=1 | SCK period in the run | 28 | 560 ns |
|  | Last SCK edge to host byte | 3 | 60 ns |
|  | CS edge to event | 3 to 14 | 60 to 280 ns |
| `spi-hd-mode0` | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 34 | 680 ns |
|  | Word to next word | 88 to 100 | 1.76 to 2 µs |
|  | Last SCK edge to CS off | 28 to 32 | 560 to 640 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 4 | 80 ns |
|  | Data line released to next SCK edge | 12 | 240 ns |
| `spi-hd-mode1` CPHA=1 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 28 | 560 ns |
|  | Word to next word | 84 to 92 | 1.68 to 1.84 µs |
|  | Last SCK edge to CS off | 30 to 38 | 600 to 760 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 1 | 20 ns |
|  | Data line released to next SCK edge | 24 | 480 ns |
| `spi-hd-mode2` CPOL=1 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 34 | 680 ns |
|  | Word to next word | 88 to 100 | 1.76 to 2 µs |
|  | Last SCK edge to CS off | 28 to 32 | 560 to 640 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 4 | 80 ns |
|  | Data line released to next SCK edge | 12 | 240 ns |
| `spi-hd-mode3` CPHA=1 CPOL=1 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 28 | 560 ns |
|  | Word to next word | 84 to 92 | 1.68 to 1.84 µs |
|  | Last SCK edge to CS off | 30 | 600 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 1 | 20 ns |
|  | Data line released to next SCK edge | 24 | 480 ns |
| `spi-hd-ta2` TA=2 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 34 | 680 ns |
|  | Word to next word | 88 to 96 | 1.76 to 1.92 µs |
|  | Last SCK edge to CS off | 28 to 32 | 560 to 640 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 4 | 80 ns |
|  | Data line released to next SCK edge | 12 | 240 ns |
| `spi-dual-read`<br>spi_hd.s:DUAL=1<br>spi_dsmp.s:ENG=1 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 34 | 680 ns |
|  | Word to next word | 92 to 205 | 1.84 to 4.1 µs |
|  | Last SCK edge to CS off | 28 to 40 | 560 to 800 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 4 | 80 ns |
|  | Data line released to next SCK edge | 12 | 240 ns |
| `spi-3wt` | SCK period in the run | 27 | 540 ns |
|  | SCK edge to data out | 3 to 9 | 60 to 180 ns |
|  | SCK edge to output driven | 9 | 180 ns |
|  | CS off to output released | 8 | 160 ns |
| `spi-3wt-nsm` NSM=1 | SCK period in the run | 50 | 1 µs |
|  | SCK edge to data out | 3 | 60 ns |
|  | SCK edge to output driven | 3 | 60 ns |
|  | CS off to output released | 7 | 140 ns |
| `microwire-93c46` | SK period | 50 | 1 µs |
|  | CS on to first SK edge | 81 | 1.62 µs |
|  | Last SK edge to CS off | 40 to 4 094 | 800 ns to 81.88 µs |
|  | CS on, one instruction | 560 to 4 000 | 11.2 to 80 µs |
|  | Host byte in the FIFO to CS on, idle | 33 | 660 ns |
| `microwire-nsm` NSM=1 | SK period | 50 to 76 | 1 to 1.52 µs |
|  | CS on to first SK edge | 81 | 1.62 µs |
|  | Last SK edge to CS off | 40 to 44 | 800 to 880 ns |
|  | CS on, one instruction | 1 432 to 3 112 | 28.64 to 62.24 µs |
|  | Host byte in the FIFO to CS on, idle | 33 | 660 ns |
| `microwire-tgt` | SCK period in the run | 40 | 800 ns |
|  | SCK edge to data out | 3 to 4 | 60 to 80 ns |
|  | SCK edge to output driven | 4 | 80 ns |
|  | CS off to output released | 7 | 140 ns |
| `ti-ssi-ctrl-wl8` WL=8 | SCK period | 8 | 160 ns |
|  | Frame pulse | 15 to 28 | 300 to 560 ns |
|  | Word to next word | 112 to 172 | 2.24 to 3.44 µs |
|  | Last SCK edge to host byte | 1 | 20 ns |
| `ti-ssi-ctrl-wl16` WL=16 | SCK period | 8 | 160 ns |
|  | Frame pulse | 15 to 36 | 300 to 720 ns |
|  | Word to next word | 176 to 252 | 3.52 to 5.04 µs |
|  | Last SCK edge to host byte | 1 to 6 | 20 to 120 ns |
| `ti-ssi-tgt` | SCK period | 25 | 500 ns |
|  | Frame pulse | 25 | 500 ns |
|  | Word to next word | 200 to 325 | 4 to 6.5 µs |
|  | SCK edge to data out | 3 to 11 | 60 to 220 ns |
|  | Last SCK edge to host byte | 6 to 13 | 120 to 260 ns |
| `ti-ssi-tgt-rx` TX=0 | SCK period | 40 | 800 ns |
|  | Frame pulse | 360 | 7.2 µs |
|  | Word to next word | 1 440 | 28.8 µs |
|  | Last SCK edge to host byte | 7 | 140 ns |
| `spi-chain` | SCK period in the run | 25 | 500 ns |
|  | SCK edge to data out | 3 | 60 ns |
|  | CS off to output released | 5 to 8 | 100 to 160 ns |
|  | Last SCK edge to host byte | 42 to 45 | 840 to 900 ns |
| `spi-word-24` BITS=24 | SCK period in the run | 12 | 240 ns |
|  | SCK edge to data out | 1 to 4 | 20 to 80 ns |
|  | CS off to output released | 3 to 6 | 60 to 120 ns |
|  | Last SCK edge to host byte | 16 to 28 | 320 to 560 ns |
| `spi-word-32` BITS=32 | SCK period in the run | 10 | 200 ns |
|  | SCK edge to data out | 4 | 80 ns |
|  | CS off to output released | 3 | 60 ns |
|  | Last SCK edge to host byte | 14 to 27 | 280 to 540 ns |
| `spi-flash` | SCK period in the run | 40 | 800 ns |
|  | SCK edge to data out | 4 to 14 | 80 to 280 ns |
|  | SCK edge to output driven | 14 to 20 | 280 to 400 ns |
|  | CS off to output released | 6 to 8 | 120 to 160 ns |
| `spi-flash-dual` DUAL=1 | SCK period in the run | 32 | 640 ns |
|  | SCK edge to data out | 3 to 9 | 60 to 180 ns |
|  | SCK edge to output driven | 3 to 16 | 60 to 320 ns |
|  | CS off to output released | 8 | 160 ns |
| `qspi-read` spi_hd.s:DUAL=1 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 34 | 680 ns |
|  | Word to next word | 92 to 120 | 1.84 to 2.4 µs |
|  | Last SCK edge to CS off | 28 to 64 | 560 ns to 1.28 µs |
|  | CS off to CS on | 164 to 360 | 3.28 to 7.2 µs |
|  | Host byte in the FIFO to CS on, idle | 18 to 28 | 360 to 560 ns |
|  | Last SCK edge of a word to host byte | 4 | 80 ns |
|  | Data line released to next SCK edge | 12 | 240 ns |
| `sd-spi` | SCK period, fast phase | 8 | 160 ns |
|  | Longest SCK burst (512-byte block) | 51 880 | 1.038 ms |
|  | Host byte in the FIFO to first SCK edge, idle | 22 to 299 | 440 ns to 5.98 µs |
|  | Last SCK edge to host byte | 3 to 16 | 60 to 320 ns |
| `max7219` WL=16 | SCK period | 8 | 160 ns |
|  | CS on to first SCK edge | 32 | 640 ns |
|  | Word to next word | 166 | 3.32 µs |
|  | Last SCK edge to CS off | 36 | 720 ns |
|  | CS off to CS on | 28 | 560 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 2 to 8 | 40 to 160 ns |

### Brief: I2C

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `i2c-ctrl-400k` | SCL low, inside a byte | 93 to 109 | 1.86 to 2.18 µs |
|  | SCL low, longer ones (after a byte,<br>or stretched) | 153 | 3.06 µs |
|  | SCL high | 35 | 700 ns |
|  | START to SCL low | 33 | 660 ns |
|  | SCL high to STOP | 36 | 720 ns |
|  | Byte with ACK | 1 168 to 1 212 | 23.36 to 24.24 µs |
|  | STOP to START | 204 | 4.08 µs |
|  | Last SCL edge to host byte | 8 to 12 | 160 to 240 ns |
| `i2c-ctrl-100k` TLOW=242 THIGH=240 | SCL low, inside a byte | 313 to 373 | 6.26 to 7.46 µs |
|  | SCL high | 243 | 4.86 µs |
|  | START to SCL low | 241 | 4.82 µs |
|  | SCL high to STOP | 294 | 5.88 µs |
|  | Byte with ACK | 5 020 to 5 064 | 100.4 to 101.3 µs |
|  | STOP to START | 704 | 14.08 µs |
|  | Last SCL edge to host byte | 8 to 12 | 160 to 240 ns |
| `i2c-ctrl-10bit` | SCL low, inside a byte | 109 to 145 | 2.18 to 2.9 µs |
|  | SCL low, longer ones (after a byte,<br>or stretched) | 169 | 3.38 µs |
|  | SCL high | 35 | 700 ns |
|  | START to SCL low | 33 | 660 ns |
|  | SCL high to STOP | 51 | 1.02 µs |
|  | Byte with ACK | 1 312 to 1 356 | 26.24 to 27.12 µs |
|  | STOP to START | 190 | 3.8 µs |
|  | Last SCL edge to host byte | 9 to 13 | 180 to 260 ns |
| `i2c-ctrl-stretch` | SCL low, inside a byte | 92 to 109 | 1.84 to 2.18 µs |
|  | SCL low, longer ones (after a byte,<br>or stretched) | 152 to 402 | 3.04 to 8.04 µs |
|  | SCL high | 35 | 700 ns |
|  | START to SCL low | 33 | 660 ns |
|  | SCL high to STOP | 36 | 720 ns |
|  | Byte with ACK | 1 176 to 1 520 | 23.52 to 30.4 µs |
|  | Partner releases SCL to next SCL fall | 35 to 173 | 700 ns to 3.46 µs |
|  | Last SCL edge to host byte | 7 to 12 | 140 to 240 ns |
| `i2c-ctrl-recov` RECOV=1 | SCL low, inside a byte | 96 to 108 | 1.92 to 2.16 µs |
|  | SCL high | 40 | 800 ns |
|  | SCL high to STOP | 51 | 1.02 µs |
|  | Last SCL edge to host byte | 112 | 2.24 µs |
| `i2c-tgt-400k` | SCL period in the run | 93 to 126 | 1.86 to 2.52 µs |
|  | SCL fall to SDA driven or released | 16 to 21 | 320 to 420 ns |
|  | SCL held low by the chip | 37 to 42 | 740 to 840 ns |
|  | SCL edge to host byte | 17 | 340 ns |
| `i2c-tgt-ten` TEN=1 | SCL period in the run | 93 to 126 | 1.86 to 2.52 µs |
|  | SCL fall to SDA driven or released | 16 to 19 | 320 to 380 ns |
|  | SCL held low by the chip | 34 to 53 | 680 ns to 1.06 µs |
|  | SCL edge to host byte | 17 to 32 | 340 to 640 ns |
| `i2c-tgt-gc` GC=1 | SCL period in the run | 93 to 126 | 1.86 to 2.52 µs |
|  | SCL fall to SDA driven or released | 16 | 320 ns |
|  | SCL held low by the chip | 36 to 39 | 720 to 780 ns |
|  | SCL edge to host byte | 17 | 340 ns |
| `i2c-tgt-pec` PEC=1 | SCL period in the run | 93 to 132 | 1.86 to 2.64 µs |
|  | SCL fall to SDA driven or released | 16 | 320 ns |
|  | SCL held low by the chip | 37 to 93 | 740 ns to 1.86 µs |
|  | SCL edge to host byte | 17 | 340 ns |
|  | SCL or SDA edge to event | 29 to 31 | 580 to 620 ns |
| `i2c-tgt-100k` | SCL period in the run | 371 to 501 | 7.42 to 10.02 µs |
|  | SCL fall to SDA driven or released | 16 to 19 | 320 to 380 ns |
|  | SCL held low by the chip | 38 to 41 | 760 to 820 ns |
|  | SCL edge to host byte | 17 | 340 ns |
| `i2c-mon-100k` RATE=100000 | SCL period in the run | 371 to 501 | 7.42 to 10.02 µs |
|  | START to host record | 17 to 20 | 340 to 400 ns |
|  | Ninth SCL rise to host byte | 4 | 80 ns |
|  | STOP to host record | 9 to 11 | 180 to 220 ns |
| `i2c-mon-400k` RATE=400000 | SCL period in the run | 121 to 126 | 2.42 to 2.52 µs |
|  | START to host record | 20 | 400 ns |
|  | Ninth SCL rise to host byte | 4 | 80 ns |
|  | STOP to host record | 10 to 12 | 200 to 240 ns |
| `i2c-mon-1000k` RATE=1000000 | SCL period in the run | 26 to 39 | 520 to 780 ns |
|  | START to host record | 17 to 19 | 340 to 380 ns |
|  | Ninth SCL rise to host byte | 4 | 80 ns |
|  | STOP to host record | 9 to 10 | 180 to 200 ns |
| `i2c-mc-400k` i2c_busw.s:ENG=3 | SCL low, inside a byte | 80 to 109 | 1.6 to 2.18 µs |
|  | SCL low, longer ones (after a byte,<br>or stretched) | 128 to 202 | 2.56 to 4.04 µs |
|  | SCL high | 39 to 51 | 780 ns to 1.02 µs |
|  | START to SCL low | 36 to 45 | 720 to 900 ns |
|  | SCL high to STOP | 51 to 61 | 1.02 to 1.22 µs |
|  | Byte with ACK | 1 134 to 1 432 | 22.68 to 28.64 µs |
|  | STOP to START | 65 | 1.3 µs |
|  | Host byte in the FIFO to START, idle | 114 | 2.28 µs |
|  | Last SCL edge to host byte | 12 to 60 | 240 ns to 1.2 µs |
| `i2c-mc-100k` i2c_mc.s:TLOW=242<br>i2c_mc.s:THIGH=240 i2c_busw.s:ENG=3 | SCL low, inside a byte | 290 to 417 | 5.8 to 8.34 µs |
|  | SCL high | 231 to 258 | 4.62 to 5.16 µs |
|  | START to SCL low | 230 to 237 | 4.6 to 4.74 µs |
|  | SCL high to STOP | 281 to 294 | 5.62 to 5.88 µs |
|  | Byte with ACK | 4 689 to 5 160 | 93.78 to 103.2 µs |
|  | STOP to START | 240 | 4.8 µs |
|  | Host byte in the FIFO to START, idle | 286 | 5.72 µs |
|  | Last SCL edge to host byte | 12 to 303 | 240 ns to 6.06 µs |
| `smbus-pec-100k` | SCL low, inside a byte | 317 to 433 | 6.34 to 8.66 µs |
|  | SCL high | 243 | 4.86 µs |
|  | START to SCL low | 241 | 4.82 µs |
|  | SCL high to STOP | 294 | 5.88 µs |
|  | Byte with ACK | 5 060 to 5 156 | 101.2 to 103.1 µs |
|  | STOP to START | 716 | 14.32 µs |
|  | Last SCL edge to host byte | 4 to 48 | 80 to 960 ns |
| `smbus-pec-400k` TLOW=72 THIGH=32 | SCL low, inside a byte | 97 to 123 | 1.94 to 2.46 µs |
|  | SCL low, longer ones (after a byte,<br>or stretched) | 177 to 213 | 3.54 to 4.26 µs |
|  | SCL high | 35 | 700 ns |
|  | START to SCL low | 33 | 660 ns |
|  | SCL high to STOP | 36 | 720 ns |
|  | Byte with ACK | 1 208 to 1 304 | 24.16 to 26.08 µs |
|  | Host byte in the FIFO to START, idle | 123 | 2.46 µs |
|  | Last SCL edge to host byte | 4 to 16 | 80 to 320 ns |
| `i2c-eeprom` | SCL period in the run | 78 to 111 | 1.56 to 2.22 µs |
|  | SCL fall to SDA driven or released | 16 | 320 ns |
|  | SCL held low by the chip | 38 to 47 | 760 to 940 ns |
| `i2c-regs` | SCL period in the run | 111 to 176 | 2.22 to 3.52 µs |
|  | SCL fall to SDA driven or released | 16 | 320 ns |
|  | SCL held low by the chip | 34 to 83 | 680 ns to 1.66 µs |
|  | SCL edge to host byte | 45 to 50 | 900 ns to 1 µs |

### Brief: Bridges (UART / SPI / I2C)

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `bridge-uart-spi-14` UBIT=14 BIT=6 | UART byte spacing in the run | 140 | 2.8 µs |
|  | UART start bit to CS on | 40 | 800 ns |
|  | SCK period | 6 | 120 ns |
|  | CS on, one byte | 92 | 1.84 µs |
| `bridge-uart-spi-50` UBIT=50 BIT=8 | UART byte spacing in the run | 500 | 10 µs |
|  | UART start bit to CS on | 484 | 9.68 µs |
|  | SCK period | 8 | 160 ns |
|  | CS on, one byte | 108 | 2.16 µs |
| `bridge-uart-spi-434` UBIT=434 BIT=30 | UART byte spacing in the run | 4 340 | 86.8 µs |
|  | UART start bit to CS on | 3 750 | 75 µs |
|  | SCK period | 30 | 600 ns |
|  | CS on, one byte | 308 | 6.16 µs |
| `bridge-i2c-uart-50` UBIT=50 | SCL period in the run | 126 to 186 | 2.52 to 3.72 µs |
|  | SCL edge to UART start bit | 15 to 17 | 300 to 340 ns |
|  | SCL held low by the chip | 34 to 51 | 680 ns to 1.02 µs |
| `bridge-i2c-uart-434` UBIT=434 | SCL period in the run | 93 to 126 | 1.86 to 2.52 µs |
|  | SCL edge to UART start bit | 10 to 256 | 200 ns to 5.12 µs |
|  | UART start bit to next start bit | 4 343 to 4 344 | 86.86 to 86.88 µs |
|  | SCL held low by the chip | 34 to 1 826 | 680 ns to 36.52 µs |

### Stretch: USB low speed

Clock 48 MHz:

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `usb-dev-in` | Bit | 32 | 666.7 ns |
|  | Packet sent by the chip, pads driven | 576 to 3 136 | 12 to 65.33 µs |
|  | End of the partner's packet (SE0 end) to the chip's packet | 87 to 105 | 1.812 to 2.188 µs |
| `usb-dev-out` | Bit | 32 | 666.7 ns |
|  | Packet sent by the chip, pads driven | 576 | 12 µs |
|  | End of the partner's packet (SE0 end) to the chip's packet | 87 | 1.812 µs |
|  | End of the partner's packet to host byte or event | 666 | 13.88 µs |
| `usb-dev-setup` | Bit | 32 | 666.7 ns |
|  | Packet sent by the chip, pads driven | 576 | 12 µs |
|  | End of the partner's packet (SE0 end) to the chip's packet | 87 | 1.812 µs |
|  | End of the partner's packet to host byte or event | 666 | 13.88 µs |
| `usb-dev-opts`<br>CRC5=1 RSTDET=1<br>PWR=1 | Bit | 32 | 666.7 ns |
|  | Packet sent by the chip, pads driven | 576 to 3 200 | 12 to 66.67 µs |
|  | End of the partner's packet (SE0 end) to the chip's packet | 87 to 111 | 1.812 to 2.312 µs |
|  | End of the partner's packet to host byte or event | 664 | 13.83 µs |
| `usb-host-in` | Bit | 32 | 666.7 ns |
|  | Packet sent by the chip, pads driven | 576 to 1 088 | 12 to 22.67 µs |
|  | End of the partner's packet (SE0 end) to the chip's packet | 87 to 1 013 | 1.812 to 21.1 µs |
|  | End of the partner's packet to host byte or event | 6 | 125 ns |
| `usb-host-out` | Bit | 32 | 666.7 ns |
|  | Packet sent by the chip, pads driven | 1 088 to 3 520 | 22.67 to 73.33 µs |
|  | End of the partner's packet (SE0 end) to the chip's packet | 991 | 20.65 µs |
|  | Chip's packet to its next packet | 126 | 2.625 µs |
| `usb-host-setup` | Bit | 32 | 666.7 ns |
|  | Packet sent by the chip, pads driven | 1 088 to 3 520 | 22.67 to 73.33 µs |
|  | End of the partner's packet (SE0 end) to the chip's packet | 991 | 20.65 µs |
|  | Chip's packet to its next packet | 126 | 2.625 µs |
| `usb-sniff` | Bit in the run | 32 | 666.7 ns |
|  | End of packet (SE0 end) to verdict event | 11 | 229.2 ns |

### Stretch: 10BASE-T Ethernet (and its management bits)

Clock 40 MHz:

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `eth-tx-40m` CLK_HZ=40000000 | Half bit | 2 | 50 ns |
|  | Frame with preamble and end pulse | 2 336 to 2 432 | 58.4 to 60.8 µs |
|  | End pulse (TP_IDL) | 32 to 36 | 800 to 900 ns |
|  | Frame end to next frame | 2 544 | 63.6 µs |
| `eth-rx` (host: Ethernet RX block on) | Last edge of the start delimiter to the<br>frame start in the chip | 1 | 25 ns |
|  | End of the start delimiter to the first<br>2 bytes in memory | 64 to 65 | 1.6 to 1.625 µs |
|  | End of the last data bit to the status word<br>in memory | 5 to 6 | 125 to 150 ns |
| `arp-udp-tx` CLK_HZ=40000000 | Half bit | 2 | 50 ns |
|  | Frame with preamble and end pulse | 2 336 | 58.4 µs |
|  | End pulse (TP_IDL) | 32 | 800 ns |

Clock 20 MHz:

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `eth-tx-20m` | Half bit | 1 | 50 ns |
|  | Frame with preamble and end pulse | 1 160 | 58 µs |
|  | End pulse (TP_IDL) | 8 | 400 ns |

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `eth-nlp` | Link pulse | 5 | 100 ns |
|  | Pulse to next pulse | 800 000 | 16 ms |
| `eth-flp` | Link pulse | 5 | 100 ns |
|  | Pulse spacing in a burst | 3 125 to 6 250 | 62.5 to 125 µs |
|  | Burst, first to last pulse | 100 000 | 2 ms |
|  | Host word in the FIFO to first pulse | 3 121 | 62.42 µs |
| `eth-lp-rx` | Pulse spacing in the run | 3 125 to 6 250 | 62.5 to 125 µs |
|  | Last pulse of the burst to code word | 10 528 | 210.6 µs |
| `mii-tx` | TX_CLK period in the run | 20 | 400 ns |
|  | TX_CLK edge to data | 3 to 4 | 60 to 80 ns |
|  | TX_EN high, one frame | 2 880 | 57.6 µs |
|  | Frame end to next frame | 560 | 11.2 µs |
| `crc32` | Byte to next byte, FIFO full | 4 to 2 828 | 80 ns to 56.56 µs |
|  | Last byte in the FIFO to first result byte | 2 810 | 56.2 µs |
|  | First byte to last result byte | 3 003 | 60.06 µs |
| `mdio-ctrl-c22` | MDC period | 20 | 400 ns |
|  | MDC edge to MDIO change | 10 to 58 | 200 ns to 1.16 µs |
|  | Frame of 64 MDC clocks | 1 489 to 1 504 | 29.78 to 30.08 µs |
|  | Last MDC edge to host byte | 6 to 10 | 120 to 200 ns |
| `mdio-ctrl-c45` | MDC period | 20 | 400 ns |
|  | MDC edge to MDIO change | 10 to 46 | 200 to 920 ns |
|  | Frame of 64 MDC clocks | 1 489 to 1 512 | 29.78 to 30.24 µs |
|  | Last MDC edge to host byte | 6 to 10 | 120 to 200 ns |
| `mdio-phy-c22` | MDC period | 12 | 240 ns |
|  | MDC edge to MDIO driven | 4 | 80 ns |
|  | MDC rise to MDIO change | 3 | 60 ns |
|  | Last MDC edge to host byte | 2 to 6 | 40 to 120 ns |
| `mdio-phy-c45` C45=1 | MDC period | 20 | 400 ns |
|  | MDC edge to MDIO driven | 3 to 9 | 60 to 180 ns |
|  | MDC rise to MDIO change | 3 | 60 ns |
|  | Last MDC edge to host byte | 1 to 7 | 20 to 140 ns |

### Others: CAN

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `can-legacy` | Bit | 99 to 113 | 1.98 to 2.26 µs |
|  | Frame, start of frame to last edge | 10 805 to 11 523 | 216.1 to 230.5 µs |
|  | Start of frame to next start of frame | 15 014 | 300.3 µs |
|  | Host byte in the FIFO to start of frame, bus idle | 18 | 360 ns |
|  | Last edge to event | 82 to 188 | 1.64 to 3.76 µs |
| `can-2a-500k` | Bit | 99 to 101 | 1.98 to 2.02 µs |
|  | Frame, start of frame to last edge | 6 303 | 126.1 µs |
|  | Host byte in the FIFO to start of frame, bus idle | 14 | 280 ns |
|  | Last edge to event | 678 to 781 | 13.56 to 15.62 µs |
| `can-2b-500k` | Bit | 99 to 101 | 1.98 to 2.02 µs |
|  | Frame, start of frame to last edge | 7 703 | 154.1 µs |
|  | Host byte in the FIFO to start of frame, bus idle | 20 | 400 ns |
|  | Last edge to event | 678 to 781 | 13.56 to 15.62 µs |
| `can-1m` BIT=50 | Bit | 43 to 59 | 860 ns to 1.18 µs |
|  | Frame, start of frame to last edge | 2 304 to 4 254 | 46.08 to 85.08 µs |
|  | Start of frame to next start of frame | 5 750 to 14 250 | 115 to 285 µs |
|  | Host byte in the FIFO to start of frame, bus idle | 14 to 20 | 280 to 400 ns |
|  | Last edge to event | 37 to 396 | 740 ns to 7.92 µs |
| `can-sjw` SJW=12 | Bit | 98 to 108 | 1.96 to 2.16 µs |
|  | Frame, start of frame to last edge | 4 511 to 6 803 | 90.22 to 136.1 µs |
|  | Start of frame to next start of frame | 23 800 | 476 µs |
|  | Host byte in the FIFO to start of frame, bus idle | 20 | 400 ns |
|  | Last edge to event | 90 to 785 | 1.8 to 15.7 µs |
| `can-triple` TRIPLE=1 | Bit | 98 to 108 | 1.96 to 2.16 µs |
|  | Frame, start of frame to last edge | 4 511 to 6 803 | 90.22 to 136.1 µs |
|  | Start of frame to next start of frame | 23 800 | 476 µs |
|  | Host byte in the FIFO to start of frame, bus idle | 20 | 400 ns |
|  | Last edge to event | 92 to 785 | 1.84 to 15.7 µs |
| `can-xcvr` XCVR=1 | Bit | 98 to 100 | 1.96 to 2 µs |
|  | Frame, start of frame to last edge | 98 to 8 302 | 1.96 to 166 µs |
|  | Start of frame to next start of frame | 4 632 to 23 868 | 92.64 to 477.4 µs |
|  | Host byte in the FIFO to start of frame, bus idle | 17 to 20 | 340 to 400 ns |
|  | Last edge to event | 90 to 1 082 | 1.8 to 21.64 µs |
| `can-listen` LISTEN=1 | Bit | 100 | 2 µs |
|  | Frame, start of frame to last edge | 3 700 to 7 700 | 74 to 154 µs |
|  | Start of frame to next start of frame | 8 498 to 12 901 | 170 to 258 µs |
|  | Last edge to event | 678 to 679 | 13.56 to 13.58 µs |
| `can-fd-listen` LISTEN=1<br>FD=1 | Bit | 100 | 2 µs |
|  | Frame, start of frame to last edge | 8 700 to 14 200 | 174 to 284 µs |
|  | Start of frame to next start of frame | 13 320 | 266.4 µs |
|  | Last edge to event | 89 to 679 | 1.78 to 13.58 µs |

### Others: Debug and programming

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `jtag-ctrl-6m25` BIT=8 SMP=6 | TCK period | 8 | 160 ns |
|  | TCK edge to TMS or TDI change | 2 to 60 | 40 ns to 1.2 µs |
|  | TCK burst of 32 clocks | 488 to 780 | 9.76 to 15.6 µs |
|  | Last TCK edge to host byte | 4 | 80 ns |
| `jtag-ctrl-4m17` BIT=12 SMP=6 | TCK period | 12 | 240 ns |
|  | TCK edge to TMS or TDI change | 6 to 60 | 120 ns to 1.2 µs |
|  | TCK burst of 32 clocks | 612 to 904 | 12.24 to 18.08 µs |
|  | Last TCK edge to host byte | 1 | 20 ns |
| `jtag-tap` | TCK period | 50 | 1 µs |
|  | TCK rise to TDO change | 4 | 80 ns |
| `swd-host` | SWCLK period | 10 | 200 ns |
|  | SWDIO released to first SWCLK edge | 5 | 100 ns |
|  | Last SWCLK edge to host byte | 3 to 7 | 60 to 140 ns |
| `swd-host-8m3` BIT=6 SMP=3 | SWCLK period | 6 | 120 ns |
|  | SWDIO released to first SWCLK edge | 3 | 60 ns |
|  | Host byte in the FIFO to first SWCLK edge, idle | 34 | 680 ns |
|  | Last SWCLK edge to host byte | 5 to 9 | 100 to 180 ns |
| `swd-dp` | SWCLK period | 48 | 960 ns |
|  | SWCLK edge to SWDIO driven (ACK) | 3 | 60 ns |
|  | SWCLK rise to SWDIO change | 3 | 60 ns |
|  | ACK driven, answer without data or with 32 bits | 144 to 1 728 | 2.88 to 34.56 µs |
| `swd-dp-mdrop` MDROP=1 | SWCLK period | 100 to 110 | 2 to 2.2 µs |
|  | SWCLK edge to SWDIO driven (ACK) | 3 | 60 ns |
|  | SWCLK rise to SWDIO change | 3 | 60 ns |
|  | ACK driven, answer without data or with 32 bits | 300 to 3 600 | 6 to 72 µs |
| `swo-man` | Bit in the run | 45 to 49 | 900 to 980 ns |
|  | Frame in the run | 2 850 | 57 µs |
|  | Host byte to next host byte | 486 to 487 | 9.72 to 9.74 µs |
|  | Last line edge to last host byte | 40 | 800 ns |
| `swo-man-pol` POL=1 | Bit in the run | 50 | 1 µs |
|  | Frame in the run | 400 to 1 200 | 8 to 24 µs |
|  | Host byte to next host byte | 400 | 8 µs |
|  | Last line edge to last host byte | 15 | 300 ns |
| `swo-nrz` BAUD=3125000 | Bit | 16 to 17 | 320 to 340 ns |
|  | Frame spacing in the run | 163 to 164 | 3.26 to 3.28 µs |
|  | Start bit to byte in the host FIFO | 140 | 2.8 µs |
| `swim-low` | Low of a 1 bit, chip sends | 12 to 13 | 240 to 260 ns |
|  | Low of a 0 bit, chip sends | 125 to 126 | 2.5 to 2.52 µs |
|  | Bit, chip sends | 137 to 138 | 2.74 to 2.76 µs |
| `swim-high` HS=1 | Low of a 1 bit, chip sends | 12 to 51 | 240 ns to 1.02 µs |
|  | Bit, chip sends | 62 to 63 | 1.24 to 1.26 µs |
|  | Last line edge to host byte | 28 to 40 | 560 to 800 ns |

### Others: PS/2

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `ps2-dev` | Clock period | 4 000 to 4 001 | 80 to 80.02 µs |
|  | Frame, first to last clock fall | 40 000 to 40 001 | 800 to 800 µs |
|  | Data change to clock fall | 996 to 1 000 | 19.92 to 20 µs |
|  | Last clock edge to host byte | 1 007 | 20.14 µs |
| `ps2-host` | Clock period | 4 000 | 80 µs |
|  | Frame, first to last clock fall | 40 000 | 800 µs |
|  | Clock held low before a command | 22 to 10 040 | 440 ns to 200.8 µs |
|  | Last clock edge to host byte | 27 to 29 | 540 to 580 ns |

### Others: Manchester

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `manch-802.3` | Bit | 50 | 1 µs |
|  | Frame, first to last edge | 1 975 | 39.5 µs |
|  | Host byte in the FIFO to first edge, idle | 47 | 940 ns |
|  | Byte to next byte at the host | 400 | 8 µs |
|  | Last line edge to event | 70 | 1.4 µs |
| `manch-inv` (host: inv on the TX<br>pad and the RX bind) | Bit | 50 | 1 µs |
|  | Frame, first to last edge | 1 975 | 39.5 µs |
|  | Byte to next byte at the host | 400 | 8 µs |
|  | Last line edge to event | 70 | 1.4 µs |
| `manch-cvchk` CVCHK=1 | Bit | 50 | 1 µs |
|  | Frame, first to last edge | 1 200 to 1 600 | 24 to 32 µs |
|  | Byte to next byte at the host | 400 | 8 µs |
|  | Last line edge to event | 43 to 45 | 860 to 900 ns |
| `dman-tx-one0` ONE=0 | Half bit | 25 | 500 ns |
|  | Frame, first to last edge | 400 to 3 600 | 8 to 72 µs |
|  | Last edge to first edge of the next frame | 282 to 290 | 5.64 to 5.8 µs |
|  | Host byte in the FIFO to first edge, idle | 61 | 1.22 µs |
| `dman-rx-one0` ONE=0 | Half bit | 25 | 500 ns |
|  | Frame, first to last edge | 800 | 16 µs |
|  | Last edge to first edge of the next frame | 170 | 3.4 µs |
|  | Last edge to last host entry of the frame | 80 to 82 | 1.6 to 1.64 µs |
| `dman-tx-one1` ONE=1 | Half bit | 25 | 500 ns |
|  | Frame, first to last edge | 400 to 3 600 | 8 to 72 µs |
|  | Last edge to first edge of the next frame | 284 to 290 | 5.68 to 5.8 µs |
|  | Host byte in the FIFO to first edge, idle | 59 | 1.18 µs |
| `dman-rx-one1` ONE=1 | Half bit | 25 | 500 ns |
|  | Frame, first to last edge | 800 | 16 µs |
|  | Last edge to first edge of the next frame | 225 | 4.5 µs |
|  | Last edge to last host entry of the frame | 82 to 83 | 1.64 to 1.66 µs |

### Others: Measurement

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `meter-pre0` PRE=0 | Shortest phase in the run | 25 | 500 ns |
|  | Input edge to first record byte | 4 | 80 ns |
|  | Record of 2 bytes | 2 to 5 | 40 to 100 ns |
| `meter-pre1` PRE=1 | Shortest phase in the run | 300 | 6 µs |
|  | Input edge to first record byte | 4 | 80 ns |
|  | Record of 2 bytes | 2 to 4 | 40 to 80 ns |
| `meter-ext` EXT=1 | Shortest phase in the run | 300 | 6 µs |
|  | Input edge to first record byte | 4 | 80 ns |
|  | Record of 2 bytes | 4 | 80 ns |
| `freq` | Gate window to next window | 50 048 | 1.001 ms |
|  | Record of 4 bytes | 12 | 240 ns |
| `nec-rx` | Shortest segment in the run | 25 349 | 507 µs |
|  | Frame in the run, first to last edge | 3 366 304 | 67.33 ms |
|  | Last edge to last host entry | 42 253 | 845.1 µs |

### Others: Pulse, LED and motor

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `ws2812` | High time of a 0 | 21 | 420 ns |
|  | High time of a 1 | 42 | 840 ns |
|  | Bit | 63 | 1.26 µs |
|  | One LED, 24 bits | 1 512 | 30.24 µs |
|  | Host byte in the FIFO to first rise, idle | 18 | 360 ns |
| `sk6812` QUAD=1 | High time of a 0 | 15 | 300 ns |
|  | High time of a 1 | 30 | 600 ns |
|  | Bit | 60 | 1.2 µs |
|  | One LED, 32 bits | 1 920 | 38.4 µs |
|  | Host byte in the FIFO to first rise, idle | 11 | 220 ns |
| `apa102` | Clock period | 12 | 240 ns |
|  | One LED, 32 clocks | 424 to 444 | 8.48 to 8.88 µs |
|  | Data change to clock rise | 6 | 120 ns |
|  | Host byte in the FIFO to first clock, idle | 24 | 480 ns |
| `dshot150` RATE=150 | High time of a 0 | 124 to 125 | 2.48 to 2.5 µs |
|  | High time of a 1 | 249 to 250 | 4.98 to 5 µs |
|  | Bit | 333 to 334 | 6.66 to 6.68 µs |
|  | Frame of 16 bits, first to last rise | 4 999 | 99.98 µs |
|  | Frame to next frame | 6 060 | 121.2 µs |
|  | Host byte in the FIFO to first rise, idle | 389 | 7.78 µs |
| `dshot300` RATE=300 | High time of a 0 | 62 to 63 | 1.24 to 1.26 µs |
|  | High time of a 1 | 124 to 125 | 2.48 to 2.5 µs |
|  | Bit | 166 to 167 | 3.32 to 3.34 µs |
|  | Frame of 16 bits, first to last rise | 2 499 | 49.98 µs |
|  | Frame to next frame | 3 060 | 61.2 µs |
|  | Host byte in the FIFO to first rise, idle | 222 | 4.44 µs |
| `dshot600` RATE=600 | High time of a 0 | 31 to 32 | 620 to 640 ns |
|  | High time of a 1 | 62 to 63 | 1.24 to 1.26 µs |
|  | Bit | 83 to 84 | 1.66 to 1.68 µs |
|  | Frame of 16 bits, first to last rise | 1 249 | 24.98 µs |
|  | Frame to next frame | 1 560 | 31.2 µs |
|  | Host byte in the FIFO to first rise, idle | 139 | 2.78 µs |
| `pwm-50k` | Period, rise to rise | 1 000 to 12 000 | 20 to 240 µs |
|  | High time | 100 to 11 100 | 2 to 222 µs |
|  | Host word in the FIFO to first rise | 1 997 | 39.94 µs |
| `servo` PRE=1 PERIOD=62500 | Period, rise to rise | 1 000 000 | 20 ms |
|  | High time | 75 008 | 1.5 ms |
|  | Host word in the FIFO to first rise | 1 999 896 | 40 ms |
| `ppm` | Period, rise to rise | 50 012 to 519 500 | 1 to 10.39 ms |
|  | High time | 14 996 | 299.9 µs |
|  | Host word in the FIFO to first rise | 15 | 300 ns |
| `quad-dec` | Input edge spacing in the run | 60 | 1.2 µs |
|  | Host query to count, 2 bytes | 35 | 700 ns |
| `quad-gen` | Edge to next edge | 100 | 2 µs |
|  | Host command in the FIFO to first edge | 136 | 2.72 µs |
| `stepdir-pre0` PRE=0<br>PULSE_NS=1000 | STEP pulse | 50 | 1 µs |
|  | STEP period | 64 to 1 392 | 1.28 to 27.84 µs |
|  | DIR change to STEP | 326 to 910 | 6.52 to 18.2 µs |
|  | Host command in the FIFO to first STEP | 616 | 12.32 µs |
| `stepdir-pre1` PRE=1 | STEP pulse | 111 | 2.22 µs |
|  | STEP period | 128 to 1 760 | 2.56 to 35.2 µs |
|  | DIR change to STEP | 409 to 1 065 | 8.18 to 21.3 µs |
|  | Host command in the FIFO to first STEP | 718 | 14.36 µs |
| `stepdir-pre2` PRE=2<br>PULSE_NS=20000 | STEP pulse | 1 023 | 20.46 µs |
|  | STEP period | 1 280 to 7 776 | 25.6 to 155.5 µs |
|  | DIR change to STEP | 1 801 to 4 361 | 36.02 to 87.22 µs |
|  | Host command in the FIFO to first STEP | 2 352 | 47.04 µs |
| `ir-tx-36k` CARRIER=36000 | Carrier period | 1 384 to 1 389 | 27.68 to 27.78 µs |
|  | Carrier high time | 458 to 463 | 9.16 to 9.26 µs |
|  | Leader mark, first to last carrier pulse | 448 605 | 8.972 ms |
|  | Leader start to next mark | 675 020 | 13.5 ms |
|  | Host word in the FIFO to first carrier pulse | 8 | 160 ns |
| `ir-tx-38k` CARRIER=38000 | Carrier period | 1 311 to 1 316 | 26.22 to 26.32 µs |
|  | Carrier high time | 434 to 439 | 8.68 to 8.78 µs |
|  | Leader mark, first to last carrier pulse | 118 416 | 2.368 ms |
|  | Leader start to next mark | 150 020 | 3 ms |
|  | Host word in the FIFO to first carrier pulse | 8 | 160 ns |
| `ir-tx-40k` CARRIER=40000 | Carrier period | 1 246 to 1 250 | 24.92 to 25 µs |
|  | Carrier high time | 412 to 416 | 8.24 to 8.32 µs |
|  | Leader mark, first to last carrier pulse | 448 746 | 8.975 ms |
|  | Leader start to next mark | 675 020 | 13.5 ms |
|  | Host word in the FIFO to first carrier pulse | 8 | 160 ns |
| `ir-rx-nec` | Shortest segment in the run | 28 125 | 562.5 µs |
|  | Frame in the run, first to last edge | 3 403 125 | 68.06 ms |
|  | Edge to host byte | 4 | 80 ns |
|  | Last edge to last host entry | 600 077 | 12 ms |
| `ir-rx-rc5` | Shortest segment in the run | 44 450 | 889 µs |
|  | Frame in the run, first to last edge | 1 155 700 | 23.11 ms |
|  | Edge to host byte | 4 | 80 ns |
|  | Last edge to last host entry | 600 078 | 12 ms |
| `ir-rx-rc6` | Shortest segment in the run | 22 220 | 444.4 µs |
|  | Frame in the run, first to last edge | 1 155 440 | 23.11 ms |
|  | Edge to host byte | 4 | 80 ns |
|  | Last edge to last host entry | 600 078 | 12 ms |
| `ir-rx-sony` | Shortest segment in the run | 30 000 | 600 µs |
|  | Frame in the run, first to last edge | 960 000 | 19.2 ms |
|  | Edge to host byte | 4 | 80 ns |
|  | Last edge to last host entry | 600 078 | 12 ms |
| `hcsr04` | Trigger pulse | 516 | 10.32 µs |
|  | Host command in the FIFO to trigger | 12 to 16 | 240 to 320 ns |
|  | Echo in the run | 29 000 to 580 000 | 580 µs to 11.6 ms |
|  | Echo end to host record | 15 | 300 ns |
| `hcsr04-dev` | Trigger end to echo | 22 310 | 446.2 µs |
|  | Echo (1160 us asked) | 58 116 | 1.162 ms |

### Others: Sensors and encoders

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `onewire-std` | Reset low | 24 005 | 480.1 µs |
|  | Bit slot | 3 512 to 3 768 | 70.24 to 75.36 µs |
|  | Low of a 1 or a read slot | 305 | 6.1 µs |
|  | Low of a 0 | 3 107 | 62.14 µs |
| `onewire-od` | Reset low | 3 505 | 70.1 µs |
|  | Bit slot | 432 to 472 | 8.64 to 9.44 µs |
|  | Low of a 1 or a read slot | 55 | 1.1 µs |
|  | Low of a 0 | 382 | 7.64 µs |
| `onewire-dev` | Reset end to presence | 1 505 | 30.1 µs |
|  | Presence low | 6 002 | 120 µs |
|  | Slot start to the chip's low, read 0 | 3 to 16 | 60 to 320 ns |
|  | Low held for a 0 | 1 503 to 1 510 | 30.06 to 30.2 µs |
| `dht22` | Start pulse | 55 005 | 1.1 ms |
|  | Answer and 40 bits, first to last fall | 211 450 | 4.229 ms |
|  | Last edge to last host byte | 28 | 560 ns |
| `dht22-dev` | Start pulse end to answer | 1 521 | 30.42 µs |
|  | Answer low | 4 002 | 80.04 µs |
|  | Low before each bit | 2 502 to 2 506 | 50.04 to 50.12 µs |
|  | Answer and 40 bits | 192 672 | 3.853 ms |
| `hx711` | SCK period | 100 to 108 | 2 to 2.16 µs |
|  | Read of 25 to 27 clocks | 2 408 to 2 608 | 48.16 to 52.16 µs |
|  | Data ready to first SCK | 71 | 1.42 µs |
|  | Last SCK edge to last host entry | 64 | 1.28 µs |
| `hx711-dev` | SCK period in the run | 20 | 400 ns |
|  | SCK rise to DOUT | 3 | 60 ns |
| `ssi-enc-ctrl` | MA period | 50 | 1 µs |
|  | Read, first to last MA fall | 650 | 13 µs |
|  | Host command in the FIFO to first MA edge | 83 to 92 | 1.66 to 1.84 µs |
|  | Last MA edge to last host entry | 1 028 | 20.56 µs |
| `ssi-enc-dev` | MA period in the run | 50 | 1 µs |
|  | MA rise to data | 3 | 60 ns |
| `sent-rx-3us` TICK_NS=3000 | Low pulse | 750 | 15 µs |
|  | Sync, 56 ticks | 8 400 | 168 µs |
|  | Data nibble, 12 to 27 ticks | 1 800 to 4 050 | 36 to 81 µs |
|  | Fall to host entry | 280 to 600 | 5.6 to 12 µs |
| `sent-tx-3us` TICK_NS=3000 | Low pulse | 750 | 15 µs |
|  | Sync, 56 ticks | 8 400 | 168 µs |
|  | Data nibble, 12 to 27 ticks | 1 800 to 4 050 | 36 to 81 µs |
|  | Host byte in the FIFO to first fall | 173 | 3.46 µs |
| `sent-rx-90us` TICK_NS=90000 | Low pulse | 22 500 | 450 µs |
|  | Sync, 56 ticks | 252 000 | 5.04 ms |
|  | Data nibble, 12 to 27 ticks | 54 000 to 121 500 | 1.08 to 2.43 ms |
|  | Fall to host entry | 278 to 518 | 5.56 to 10.36 µs |
| `sent-tx-90us` TICK_NS=90000 | Low pulse | 22 500 | 450 µs |
|  | Sync, 56 ticks | 252 000 | 5.04 ms |
|  | Data nibble, 12 to 27 ticks | 63 000 to 121 500 | 1.26 to 2.43 ms |
|  | Host byte in the FIFO to first fall | 4 523 | 90.46 µs |
| `psi5-tx-125k` BAUD=125000 | Half bit | 200 | 4 µs |
|  | Frame, first to last edge | 4 800 to 5 000 | 96 to 100 µs |
|  | Last edge to first edge of the next frame | 808 | 16.16 µs |
|  | Host byte in the FIFO to first edge, idle | 186 | 3.72 µs |
| `psi5-rx-125k` BAUD=125000 | Half bit | 200 | 4 µs |
|  | Frame, first to last edge | 4 800 to 5 000 | 96 to 100 µs |
|  | Last edge to first edge of the next frame | 620 to 820 | 12.4 to 16.4 µs |
|  | Last edge to last host entry of the frame | 308 to 508 | 6.16 to 10.16 µs |
| `psi5-tx-189k` BAUD=189000 | Half bit | 132 to 133 | 2.64 to 2.66 µs |
|  | Frame, first to last edge | 3 174 to 3 306 | 63.48 to 66.12 µs |
|  | Last edge to first edge of the next frame | 538 to 670 | 10.76 to 13.4 µs |
|  | Host byte in the FIFO to first edge, idle | 118 | 2.36 µs |
| `psi5-rx-189k` BAUD=189000 | Half bit | 132 to 133 | 2.64 to 2.66 µs |
|  | Frame, first to last edge | 3 174 to 3 307 | 63.48 to 66.14 µs |
|  | Last edge to first edge of the next frame | 410 to 543 | 8.2 to 10.86 µs |
|  | Last edge to last host entry of the frame | 206 to 341 | 4.12 to 6.82 µs |
| `psi5-tx-sync` SYNC=1 | Half bit | 200 | 4 µs |
|  | Frame, first to last edge | 4 800 | 96 µs |
|  | Last edge to first edge of the next frame | 15 200 to 35 200 | 304 to 704 µs |
|  | Sync pulse end to first edge | 2 407 | 48.14 µs |
| `wiegand-tx` | Pulse | 2 512 | 50.24 µs |
|  | Bit interval | 99 999 to 100 001 | 2 to 2 ms |
|  | Frame of 26 bits, first to last pulse | 2 500 001 | 50 ms |
|  | Host byte in the FIFO to first pulse | 100 011 | 2 ms |
| `wiegand-rx` | Pulse | 2 500 | 50 µs |
|  | Bit interval | 100 000 | 2 ms |
|  | Frame of 26 bits, first to last pulse | 2 500 000 | 50 ms |
|  | Last pulse to frame record | 250 071 | 5.001 ms |

### Others: Other buses and links

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `dali` | Half bit sent | 20 832 to 20 895 | 416.6 to 417.9 µs |
|  | Forward frame sent, first to last edge | 729 215 | 14.58 ms |
|  | Last bus edge to last host entry | 31 255 | 625.1 µs |
| `dali-gear` | Half bit sent | 20 832 | 416.6 µs |
|  | Backward frame sent, first to last edge | 374 992 | 7.5 ms |
|  | Host byte in the FIFO to first edge | 83 376 | 1.668 ms |
|  | Last bus edge to last host entry | 31 259 | 625.2 µs |
| `cec-init` | Start bit low | 185 004 | 3.7 ms |
|  | Start bit | 225 016 | 4.5 ms |
|  | Bit | 120 016 to 120 052 | 2.4 to 2.401 ms |
|  | Host byte in the FIFO to start bit | 840 067 | 16.8 ms |
| `cec-fol` | Bit in the run | 120 000 | 2.4 ms |
|  | Fall of the ACK bit to the chip's low | 3 | 60 ns |
|  | ACK low held | 74 998 | 1.5 ms |
|  | Fall to host byte | 52 509 to 52 513 | 1.05 to 1.05 ms |
| `j1850-vpw` | Start of frame | 10 021 | 200.4 µs |
|  | Shortest symbol sent | 3 221 | 64.42 µs |
|  | Frame sent, first to last edge | 38 645 to 132 293 | 772.9 µs to 2.646 ms |
|  | Host byte in the FIFO to start of frame | 28 to 33 798 | 560 ns to 676 µs |
|  | Last edge to host event | 10 to 9 327 | 200 ns to 186.5 µs |
| `j1850-pwm` | Start of frame | 1 605 | 32.1 µs |
|  | Shortest symbol sent | 398 | 7.96 µs |
|  | Frame sent, first to last edge | 5 218 to 59 263 | 104.4 µs to 1.185 ms |
|  | Host byte in the FIFO to start of frame | 27 to 31 195 | 540 ns to 623.9 µs |
|  | Last edge to host event | 20 to 1 497 | 400 ns to 29.94 µs |
| `i2s-tx` | Bit clock period | 32 to 33 | 640 to 660 ns |
|  | Word select or frame sync, rise to rise | 1 036 to 1 044 | 20.72 to 20.88 µs |
|  | Bit clock fall to data | 0 | 0 ns |
| `i2s-duplex` DUPLEX=1 | Bit clock period | 32 to 33 | 640 to 660 ns |
|  | Word select or frame sync, rise to rise | 1 032 to 1 044 | 20.64 to 20.88 µs |
|  | Bit clock fall to data | 0 | 0 ns |
|  | Host byte to next host byte | 2 to 519 | 40 ns to 10.38 µs |
| `spdif-tx-32000` FS=32000 | Unit interval | 12 to 13 | 240 to 260 ns |
|  | Subframe, preamble to preamble | 781 to 782 | 15.62 to 15.64 µs |
|  | Frame of 2 subframes | 1 562 to 1 563 | 31.24 to 31.26 µs |
| `spdif-rx-32000` FS=32000 | Unit interval | 12 to 13 | 240 to 260 ns |
|  | Subframe, preamble to preamble | 781 to 782 | 15.62 to 15.64 µs |
|  | First edge to first host byte | 493 | 9.86 µs |
| `spdif-tx-44100` FS=44100 | Unit interval | 8 to 9 | 160 to 180 ns |
|  | Subframe, preamble to preamble | 567 | 11.34 µs |
|  | Frame of 2 subframes | 1 134 | 22.68 µs |
| `spdif-rx-44100` FS=44100 | Unit interval | 8 to 9 | 160 to 180 ns |
|  | Subframe, preamble to preamble | 566 to 567 | 11.32 to 11.34 µs |
|  | First edge to first host byte | 140 | 2.8 µs |
| `spdif-tx-48000` FS=48000 | Unit interval | 8 to 9 | 160 to 180 ns |
|  | Subframe, preamble to preamble | 520 to 521 | 10.4 to 10.42 µs |
|  | Frame of 2 subframes | 1 041 to 1 042 | 20.82 to 20.84 µs |
| `spdif-rx-48000` FS=48000 | Unit interval | 8 to 9 | 160 to 180 ns |
|  | Subframe, preamble to preamble | 520 to 521 | 10.4 to 10.42 µs |
|  | First edge to first host byte | 130 | 2.6 µs |
| `tm1637` | Clock period | 500 to 784 | 10 to 15.68 µs |
|  | Byte with ACK, 9 clocks | 4 500 | 90 µs |
|  | Host byte in the FIFO to first edge, idle | 254 | 5.08 µs |
|  | Last clock edge to host entry | 129 to 131 | 2.58 to 2.62 µs |
| `irig-tx` | Element, rise to rise | 500 000 | 10 ms |
|  | Pulses | 100 000 to 400 000 | 2 to 8 ms |
|  | Host byte in the FIFO to first pulse | 215 | 4.3 µs |
| `irig-rx` | Element, rise to rise | 500 000 | 10 ms |
|  | Pulses | 100 000 to 400 000 | 2 to 8 ms |
|  | Edge to host entry | 80 to 88 | 1.6 to 1.76 µs |
| `ltc-tx-24` FPS=24 NTSC=0 | Bit | 26 041 to 26 042 | 520.8 to 520.8 µs |
|  | Half bit | 13 020 to 13 021 | 260.4 to 260.4 µs |
|  | Host byte in the FIFO to first edge | 13 031 | 260.6 µs |
| `ltc-rx-24` FPS=24 NTSC=0 | Bit | 26 041 to 26 042 | 520.8 to 520.8 µs |
|  | Half bit | 13 020 to 13 021 | 260.4 to 260.4 µs |
|  | Line edge to first host entry | 6 514 | 130.3 µs |
|  | Host byte to next host byte | 2 to 5 | 40 to 100 ns |
| `ltc-tx-25` FPS=25 NTSC=0 | Bit | 25 000 | 500 µs |
|  | Half bit | 12 500 | 250 µs |
|  | Host byte in the FIFO to first edge | 12 511 | 250.2 µs |
| `ltc-rx-25` FPS=25 NTSC=0 | Bit | 25 000 | 500 µs |
|  | Half bit | 12 500 | 250 µs |
|  | Line edge to first host entry | 18 754 | 375.1 µs |
|  | Host byte to next host byte | 2 | 40 ns |
| `ltc-tx-30` FPS=30 NTSC=0 | Bit | 20 833 to 20 834 | 416.7 to 416.7 µs |
|  | Half bit | 10 416 to 10 417 | 208.3 to 208.3 µs |
|  | Host byte in the FIFO to first edge | 10 427 | 208.5 µs |
| `ltc-rx-30` FPS=30 NTSC=0 | Bit | 20 833 to 20 834 | 416.7 to 416.7 µs |
|  | Half bit | 10 416 to 10 417 | 208.3 to 208.3 µs |
|  | Line edge to first host entry | 15 628 | 312.6 µs |
|  | Host byte to next host byte | 2 to 4 | 40 to 80 ns |
| `ltc-tx-30df` FPS=30 NTSC=1 | Bit | 20 854 to 20 855 | 417.1 to 417.1 µs |
|  | Half bit | 10 427 to 10 428 | 208.5 to 208.6 µs |
|  | Host byte in the FIFO to first edge | 10 438 | 208.8 µs |
| `ltc-rx-30df` FPS=30 NTSC=1 | Bit | 20 854 to 20 855 | 417.1 to 417.1 µs |
|  | Half bit | 10 427 to 10 428 | 208.5 to 208.6 µs |
|  | Line edge to first host entry | 15 644 | 312.9 µs |
|  | Host byte to next host byte | 3 to 5 | 60 to 100 ns |
| `spw-tx-10m` | Bit | 4 to 5 | 80 to 100 ns |
|  | Burst, first to last edge | 115 to 395 | 2.3 to 7.9 µs |
|  | Last edge to event | 1 to 5 | 20 to 100 ns |
| `spw-tx-25m` BIT=2 | Bit | 1 | 20 ns |
|  | Burst, first to last edge | 1 310 | 26.2 µs |
|  | Last edge to event | 1 | 20 ns |
| `spw-rx` | Bit | 2 | 40 ns |
|  | Host byte to next host byte | 16 | 320 ns |
|  | Line edge to host byte | 1 | 20 ns |

### Others: Fault injection

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `fault-uart-tx` FAULTS=1 | Bit or fault pulse, shortest | 50 | 1 µs |
|  | Host byte in the FIFO to start bit, line idle | 53 | 1.06 µs |
| `fault-spi-tgt` FAULTS=1 | SCK edge to MISO change | 1 to 4 | 20 to 80 ns |
|  | SCK period in the run | 50 | 1 µs |
| `fault-i2c-tgt` FAULTS=1 | SCL period in the run | 126 to 186 | 2.52 to 3.72 µs |
|  | SCL fall to SDA driven or released | 16 to 50 | 320 ns to 1 µs |
|  | SCL held low by the chip | 71 to 75 | 1.42 to 1.5 µs |
|  | SCL edge to host byte | 50 to 54 | 1 to 1.08 µs |
| `fault-can` FAULTS=1 | Bit | 99 to 101 | 1.98 to 2.02 µs |
|  | Frame, start of frame to last edge | 5 505 to 6 305 | 110.1 to 126.1 µs |
|  | Start of frame to next start of frame | 10 980 to 11 020 | 219.6 to 220.4 µs |
|  | Host byte in the FIFO to start of frame, bus idle | 20 | 400 ns |
|  | Last edge to event | 82 to 583 | 1.64 to 11.66 µs |

### Others: Flexibility trial (drawn 17 Dec 2026)

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `tdm` | Bit clock period | 48 to 59 | 960 ns to 1.18 µs |
|  | Word select or frame sync, rise to rise | 6 250 | 125 µs |
|  | Bit clock fall to data | 0 to 1 | 0 to 20 ns |
|  | Host byte to next host byte | 390 to 391 | 7.8 to 7.82 µs |
| `lpc` | LCLK period in the run | 64 | 1.28 µs |
|  | LFRAME# low | 64 | 1.28 µs |
|  | LCLK rise to LAD change | 4 to 9 | 80 to 180 ns |
|  | Host byte in the FIFO to LFRAME# | 109 to 1 005 | 2.18 to 20.1 µs |
|  | Last LAD change to host entry | 19 to 203 | 380 ns to 4.06 µs |
| `em4100` | Shortest half bit | 12 800 | 256 µs |
|  | Longest interval between edges | 25 600 | 512 µs |
|  | Frame or packet, first to last edge | 3 276 800 | 65.54 ms |
|  | Last edge to host entry | 6 420 to 19 220 | 128.4 to 384.4 µs |
| `em4100-inv` INV=1 | Shortest half bit | 12 800 | 256 µs |
|  | Longest interval between edges | 25 600 | 512 µs |
|  | Frame or packet, first to last edge | 3 276 800 | 65.54 ms |
|  | Last edge to host entry | 6 420 to 19 220 | 128.4 to 384.4 µs |
| `qi` | Shortest half bit | 12 500 | 250 µs |
|  | Longest interval between edges | 25 000 | 500 µs |
|  | Frame or packet, first to last edge | 1 175 000 | 23.5 ms |
|  | Last edge to host entry | 6 264 to 31 276 | 125.3 to 625.5 µs |
| `maple` | Shortest clock phase | 25 | 500 ns |
|  | Request, pads driven | 2 429 | 48.58 µs |
|  | Host byte in the FIFO to pads driven | 56 | 1.12 µs |
|  | Line edge to host byte | 6 | 120 ns |

### Several engines at once

| Scenario | Measure | Cycles | Time |
|---|---|---|---|
| `multi-uart-echo`<br>uart_rx.s:RXPIN=1 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 500 | 10 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 53 | 1.06 µs |
|  | Start bit received to byte in the host FIFO | 429 | 8.58 µs |
|  | Start bit received to start bit sent | 483 | 9.66 µs |
| `multi-uart-spi`<br>spi_ctrl.s:ENG=2 | UART: Bit | 50 | 1 µs |
|  | UART: Frame, start bit to next start bit | 500 | 10 µs |
|  | UART: Host byte in the FIFO to start bit,<br>line idle | 50 | 1 µs |
|  | SPI: SCK period | 8 | 160 ns |
|  | SPI: CS on to first SCK edge | 32 | 640 ns |
|  | SPI: Word to next word | 94 to 96 | 1.88 to 1.92 µs |
|  | SPI: Last SCK edge to CS off | 32 | 640 ns |
|  | SPI: CS off to CS on | 24 | 480 ns |
|  | SPI: Host byte in the FIFO to CS on, idle | 16 | 320 ns |
|  | SPI: Last SCK edge of a word to host byte | 2 to 4 | 40 to 80 ns |
| `multi-c2-full` i2c_tgt.s:ENG=0<br>uart_tx.s:ENG=1<br>uart_rx.s:ENG=2<br>spi_tgt.s:ENG=3 | UART: Bit | 50 | 1 µs |
|  | UART: Frame, start bit to next start bit | 500 | 10 µs |
|  | UART: Host byte in the FIFO to start bit,<br>line idle | 46 | 920 ns |
|  | SPI: SCK edge to MISO change | 4 to 9 | 80 to 180 ns |
|  | I2C: SCL fall to SDA driven or released | 16 | 320 ns |
| `multi-can-uart` uart_tx.s:ENG=2<br>uart_rx.s:ENG=3 | UART: Bit | 50 | 1 µs |
|  | UART: Frame, start bit to next start bit | 500 | 10 µs |
|  | UART: Host byte in the FIFO to start bit,<br>line idle | 48 | 960 ns |
|  | CAN: Bit | 99 to 113 | 1.98 to 2.26 µs |
|  | CAN: Frame, start of frame to last edge | 10 805 to 11 523 | 216.1 to 230.5 µs |
|  | CAN: Start of frame to next start of frame | 15 014 | 300.3 µs |
|  | CAN: Host byte in the FIFO to start of<br>frame, bus idle | 18 to 28 | 360 to 560 ns |
|  | CAN: Last edge to event | 82 to 188 | 1.64 to 3.76 µs |
| `multi-can2b-uart`<br>can2b.s:SLOTS=0<br>uart_tx.s:ENG=2<br>uart_tx.s:ORG=384<br>uart_rx.s:ENG=3<br>uart_rx.s:ORG=400 | UART: Bit | 50 | 1 µs |
|  | UART: Frame, start bit to next start bit | 500 | 10 µs |
|  | UART: Host byte in the FIFO to start bit,<br>line idle | 48 | 960 ns |
|  | CAN: Bit | 99 to 110 | 1.98 to 2.2 µs |
|  | CAN: Frame, start of frame to last edge | 7 611 to 9 405 | 152.2 to 188.1 µs |
|  | CAN: Start of frame to next start of frame | 12 654 | 253.1 µs |
|  | CAN: Host byte in the FIFO to start of<br>frame, bus idle | 40 | 800 ns |
|  | CAN: Last edge to event | 672 to 783 | 13.44 to 15.66 µs |
| `multi-listen-uart`<br>can2b.s:LISTEN=1<br>can2b.s:SLOTS=0<br>uart_tx.s:ENG=2<br>uart_tx.s:ORG=384<br>uart_rx.s:ENG=3<br>uart_rx.s:ORG=400 | UART: Bit | 50 | 1 µs |
|  | UART: Frame, start bit to next start bit | 500 | 10 µs |
|  | UART: Host byte in the FIFO to start bit,<br>line idle | 48 | 960 ns |
|  | CAN: Bit | 100 | 2 µs |
|  | CAN: Frame, start of frame to last edge | 11 500 to 12 300 | 230 to 246 µs |
|  | CAN: Start of frame to next start of frame | 18 500 | 370 µs |
|  | CAN: Last edge to event | 683 | 13.66 µs |
| `multi-spi-pair-mon`<br>spi_ctrl.s:BIT=16<br>spi_tgt.s:ENG=1<br>spi_mon.s:ENG_MOSI=2<br>spi_mon.s:ENG_MISO=3 | SCK period | 16 | 320 ns |
|  | CS on to first SCK edge | 40 | 800 ns |
|  | Word to next word | 164 to 166 | 3.28 to 3.32 µs |
|  | Last SCK edge to CS off | 28 | 560 ns |
|  | CS off to CS on | 24 | 480 ns |
|  | Host byte in the FIFO to CS on, idle | 20 | 400 ns |
|  | Last SCK edge of a word to host byte | 1 | 20 ns |
|  | Target: SCK edge to MISO change | 5 to 9 | 100 to 180 ns |
|  | Monitor: last SCK edge to host byte | 4 | 80 ns |
| `multi-uart-mon`<br>uart_rx.s:RXPIN=0<br>uart_mon.s:ENG_A=2<br>uart_mon.s:ENG_B=3 | Bit | 50 | 1 µs |
|  | Frame, start bit to next start bit | 500 | 10 µs |
|  | Host byte in the FIFO to start bit, line<br>idle | 50 | 1 µs |
| `multi-i2c-mon` i2c_mon.s:ENG=1 | SCL low, inside a byte | 93 to 129 | 1.86 to 2.58 µs |
|  | SCL low, longer ones (after a byte, or<br>stretched) | 153 | 3.06 µs |
|  | SCL high | 35 | 700 ns |
|  | START to SCL low | 33 | 660 ns |
|  | SCL high to STOP | 36 | 720 ns |
|  | Byte with ACK | 1 168 to 1 212 | 23.36 to 24.24 µs |
|  | STOP to START | 204 | 4.08 µs |
|  | Monitor: ninth SCL rise to host byte | 4 | 80 ns |
| `multi-i2c-pair` i2c_tgt.s:ENG=1<br>(pads: i2c_tgt.s uio6=uio2<br>uio5=uio1) | SCL low, inside a byte | 93 to 109 | 1.86 to 2.18 µs |
|  | SCL low, longer ones (after a byte, or<br>stretched) | 153 | 3.06 µs |
|  | SCL high | 35 | 700 ns |
|  | START to SCL low | 33 | 660 ns |
|  | SCL high to STOP | 36 | 720 ns |
|  | Byte with ACK | 1 168 to 1 212 | 23.36 to 24.24 µs |
|  | STOP to START | 204 | 4.08 µs |
|  | Target: SCL fall to SDA driven | 17 to 21 | 340 to 420 ns |
| `multi-meter-freq` freq.s:ENG=1<br>freq.s:ORG=40 | Meter: record of 2 bytes | 3 to 4 | 60 to 80 ns |
|  | Counter: window to next window | 50 048 | 1.001 ms |
| `multi-jtag-pair`<br>jtag_ctrl.s:BIT=50<br>jtag_ctrl.s:SMP=25<br>jtag_tap.s:ENG=1 | TCK period | 50 | 1 µs |
|  | TCK edge to TMS or TDI change | 24 to 25 | 480 to 500 ns |
|  | TCK burst of 32 clocks | 2 044 | 40.88 µs |
|  | Last TCK edge to host byte | 1 | 20 ns |
|  | TAP: TCK rise to TDO change | 5 to 15 | 100 to 300 ns |
| `multi-swd-pair`<br>swd_host.s:BIT=64<br>swd_dp.s:ENG=1 swd_dp.s:DIO=4 | SWCLK period | 64 to 92 | 1.28 to 1.84 µs |
|  | Target: SWCLK edge to SWDIO driven (ACK) | 4 | 80 ns |
|  | Last SWCLK edge to host byte | 3 to 7 | 60 to 140 ns |
| `multi-ps2-pair` ps2_dev.s:ENG=1<br>ps2_dev.s:PINS2=1 | Clock period | 4 000 to 4 001 | 80 to 80.02 µs |
|  | Last clock edge to host byte | 29 | 580 ns |
| `multi-mdio-pair`<br>mdio_phy.s:ENG=1<br>mdio_phy.s:C45=1<br>mdio_phy.s:PINS2=1 | MDC period | 20 | 400 ns |
|  | MDC rise to MDIO change | 10 to 58 | 200 ns to 1.16 µs |
|  | Last MDC edge to host byte | 6 to 19 | 120 to 380 ns |
|  | PHY: MDC edge to MDIO driven | 3 | 60 ns |
| `multi-lp-crc` lp_rx.s:ENG=1<br>crc32.s:ENG=2 | Link pulse | 5 | 100 ns |
|  | Pulse spacing | 3 125 to 6 250 | 62.5 to 125 µs |
|  | Pulse to host entry of the receiver | 10 527 to 10 535 | 210.5 to 210.7 µs |
|  | CRC: byte to next byte | 1 to 20 | 20 to 400 ns |

### Load time of every program

SYNC to the end of RUN with read-back of every memory word, in clocks. Scenarios with the same image share a row.

**Brief: UART**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `uart-tx-8n1-1m`, `uart-tx-5bit`, `uart-tx-6bit`, `uart-tx-7bit`, `uart-tx-inv`, `uart-tx-msb` (89) | 18 056 | 10 800 | 6 288 |
| `uart-tx-8n1-115200` (101) | 19 976 | 11 760 | 6 768 |
| `uart-tx-8n1-921600`, `uart-tx-8n1-4m5` (97) | 19 336 | 11 440 | 6 608 |
| `uart-tx-8n1-300` (105) | 20 616 | 12 080 | 6 928 |
| `uart-tx-9bit` (93) | 19 336 | 11 440 | 6 608 |
| `uart-tx-even`, `uart-tx-odd`, `uart-tx-mark`, `uart-tx-space`, `uart-tx-stop2` (91) | 18 696 | 11 120 | 6 448 |
| `uart-tx-stop1.5` (99) | 19 976 | 11 760 | 6 768 |
| `uart-tx-cts` (125) | 24 456 | 14 000 | 7 888 |
| `uart-rx-8n1-1m`, `uart-rx-5bit`, `uart-rx-6bit`, `uart-rx-7bit`, `uart-rx-inv`, `uart-rx-msb`,<br>`uart-rx-stop2` (91) | 18 376 | 10 960 | 6 368 |
| `uart-rx-8n1-115200` (103) | 20 296 | 11 920 | 6 848 |
| `uart-rx-8n1-921600`, `uart-rx-8n1-3m` (99) | 19 656 | 11 600 | 6 688 |
| `uart-rx-9bit` (93) | 19 016 | 11 280 | 6 528 |
| `uart-rx-even`, `uart-rx-odd` (99) | 20 936 | 12 240 | 7 008 |
| `uart-rx-mark`, `uart-rx-space` (97) | 20 296 | 11 920 | 6 848 |
| `uart-rx-rts` (167) | 37 256 | 20 400 | 11 088 |
| `autobaud-9600`, `autobaud-115200`, `autobaud-1000000` (221) | 60 616 | 32 080 | 16 928 |
| `uart-mon-ts0` (151) | 29 256 | 16 400 | 9 088 |
| `uart-mon-ts1` (269) | 54 216 | 28 880 | 15 328 |
| `uart-mon-ts2` (307) | 66 376 | 34 960 | 18 368 |
| `rs485-tx` (161) | 38 856 | 21 200 | 11 488 |
| `uart-gap-idle` (149) | 31 816 | 17 680 | 9 728 |
| `uart-gap-modbus` (239) | 54 216 | 28 880 | 15 328 |
| `uart-brk` (117) | 26 696 | 15 120 | 8 448 |
| `uart-brk-even` (125) | 29 256 | 16 400 | 9 088 |
| `multidrop-rx` (139) | 31 176 | 17 360 | 9 568 |
| `uart-maj-500k` (163) | 38 216 | 20 880 | 11 328 |
| `uart-maj-even` (169) | 40 136 | 21 840 | 11 808 |
| `uart-hd-1m` (233) | 58 376 | 30 960 | 16 368 |
| `irda-tx-9600`, `irda-tx-115200` (109) | 21 896 | 12 720 | 7 248 |
| `irda-rx-9600` (157) | 32 456 | 18 000 | 9 888 |
| `irda-rx-115200` (153) | 31 816 | 17 680 | 9 728 |
| `lin-resp-19200` (301) | 75 608 | 39 584 | 20 688 |
| `lin-resp-125000` (289) | 73 688 | 38 624 | 20 208 |
| `iso7816-direct`, `iso7816-inverse` (245) | 60 936 | 32 240 | 17 008 |
| `dmx512` (251) | 59 324 | 31 436 | 16 608 |
| `modbus-rtu` (433) | 100 924 | 52 236 | 27 008 |
| `lin-ctrl` (157) | 35 656 | 19 600 | 10 688 |
| `sdi12-1200` (257) | 63 496 | 33 520 | 17 648 |
| `midi` (171) | 34 044 | 18 796 | 10 288 |
| `profibus` (395) | 91 964 | 47 756 | 24 768 |
| `updi-225k` (249) | 62 216 | 32 880 | 17 328 |
| `sbus` (237) | 50 684 | 27 116 | 14 448 |

**Brief: SPI**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `spi-ctrl-mode0`, `spi-ctrl-mode2`, `spi-ctrl-5m`, `spi-ctrl-1m`, `spi-ctrl-lsb`, `spi-ctrl-wl4`,<br>`spi-ctrl-cshi` (149) | 30 856 | 17 200 | 9 488 |
| `spi-ctrl-mode1`, `spi-ctrl-mode3` (147) | 30 216 | 16 880 | 9 328 |
| `spi-ctrl-wl16`, `max7219` (155) | 32 776 | 18 160 | 9 968 |
| `spi-ctrl-ncs2` (177) | 37 576 | 20 560 | 11 168 |
| `spi-ctrl-ncs4` (213) | 45 896 | 24 720 | 13 248 |
| `spi-tgt-mode0`, `spi-tgt-mode1`, `spi-tgt-mode2`, `spi-tgt-mode3`, `spi-tgt-cshi` (149) | 31 496 | 17 520 | 9 648 |
| `spi-mon-mode0`, `spi-mon-mode1`, `spi-mon-mode2`, `spi-mon-mode3` (187) | 35 656 | 19 600 | 10 688 |
| `spi-mon-ts` (343) | 71 496 | 37 520 | 19 648 |
| `spi-hd-mode0`, `spi-hd-mode2` (173) | 38 536 | 21 040 | 11 408 |
| `spi-hd-mode1`, `spi-hd-mode3` (165) | 35 976 | 19 760 | 10 768 |
| `spi-hd-ta2` (185) | 42 376 | 22 960 | 12 368 |
| `spi-dual-read` (347) | 78 524 | 41 036 | 21 408 |
| `spi-3wt` (217) | 50 056 | 26 800 | 14 288 |
| `spi-3wt-nsm` (195) | 43 016 | 23 280 | 12 528 |
| `microwire-93c46` (233) | 57 096 | 30 320 | 16 048 |
| `microwire-nsm` (201) | 46 856 | 25 200 | 13 488 |
| `microwire-tgt` (333) | 87 816 | 45 680 | 23 728 |
| `ti-ssi-ctrl-wl8` (177) | 40 456 | 22 000 | 11 888 |
| `ti-ssi-ctrl-wl16` (185) | 43 016 | 23 280 | 12 528 |
| `ti-ssi-tgt` (113) | 25 096 | 14 320 | 8 048 |
| `ti-ssi-tgt-rx` (85) | 17 736 | 10 640 | 6 208 |
| `spi-chain` (157) | 33 416 | 18 480 | 10 128 |
| `spi-word-24`, `spi-word-32` (175) | 38 536 | 21 040 | 11 408 |
| `spi-flash` (553) | 151 176 | 77 360 | 39 568 |
| `spi-flash-dual` (595) | 163 016 | 83 280 | 42 528 |
| `qspi-read` (509) | 110 524 | 57 036 | 29 408 |
| `sd-spi` (427) | 115 336 | 59 440 | 30 608 |

**Brief: I2C**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `i2c-ctrl-400k`, `i2c-ctrl-100k`, `i2c-ctrl-10bit`, `i2c-ctrl-stretch` (239) | 52 936 | 28 240 | 15 008 |
| `i2c-ctrl-recov` (295) | 70 856 | 37 200 | 19 488 |
| `i2c-tgt-400k`, `i2c-tgt-100k` (219) | 46 536 | 25 040 | 13 408 |
| `i2c-tgt-ten` (273) | 61 896 | 32 720 | 17 248 |
| `i2c-tgt-gc` (223) | 47 816 | 25 680 | 13 728 |
| `i2c-tgt-pec` (343) | 79 176 | 41 360 | 21 568 |
| `i2c-mon-100k`, `i2c-mon-400k`, `i2c-mon-1000k` (225) | 49 736 | 26 640 | 14 208 |
| `i2c-mc-400k`, `i2c-mc-100k` (517) | 120 124 | 61 836 | 31 808 |
| `smbus-pec-100k`, `smbus-pec-400k` (347) | 81 096 | 42 320 | 22 048 |
| `i2c-eeprom` (351) | 88 776 | 46 160 | 23 968 |
| `i2c-regs` (267) | 61 896 | 32 720 | 17 248 |

**Brief: Bridges (UART / SPI / I2C)**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `bridge-uart-spi-14`, `bridge-uart-spi-50` (361) | 84 604 | 44 076 | 22 928 |
| `bridge-uart-spi-434` (365) | 85 244 | 44 396 | 23 088 |
| `bridge-i2c-uart-50` (313) | 61 564 | 32 556 | 17 168 |
| `bridge-i2c-uart-434` (317) | 62 204 | 32 876 | 17 328 |

**Stretch: USB low speed**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `usb-dev-in`, `usb-dev-out`, `usb-dev-setup` (630) | 149 404 | 76 476 | 39 128 |
| `usb-dev-opts` (906) | 235 792 | 119 672 | 60 728 |
| `usb-host-in`, `usb-host-out`, `usb-host-setup` (634) | 153 564 | 78 556 | 40 168 |
| `usb-sniff` (328) | 77 416 | 40 480 | 21 128 |

**Stretch: 10BASE-T Ethernet (and its management bits)**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `eth-tx-40m`, `arp-udp-tx` (165) | 37 576 | 20 560 | 11 168 |
| `eth-tx-20m` (139) | 29 256 | 16 400 | 9 088 |
| `eth-nlp`, `eth-flp` (159) | 35 656 | 19 600 | 10 688 |
| `eth-lp-rx` (263) | 61 576 | 32 560 | 17 168 |
| `mii-tx` (330) | 79 656 | 41 600 | 21 688 |
| `crc32` (129) | 27 976 | 15 760 | 8 768 |
| `mdio-ctrl-c22`, `mdio-ctrl-c45` (187) | 46 536 | 25 040 | 13 408 |
| `mdio-phy-c22` (167) | 42 376 | 22 960 | 12 368 |
| `mdio-phy-c45` (209) | 55 816 | 29 680 | 15 728 |

**Others: CAN**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `can-legacy` (531) | 127 484 | 65 516 | 33 648 |
| `can-2a-500k`, `can-2b-500k`, `can-1m`, `can-xcvr` (722) | 185 884 | 94 716 | 48 248 |
| `can-sjw` (888) | 237 084 | 120 316 | 61 048 |
| `can-triple` (800) | 210 844 | 107 196 | 54 488 |
| `can-listen` (368) | 94 056 | 48 800 | 25 288 |
| `can-fd-listen` (528) | 145 256 | 74 400 | 38 088 |

**Others: Debug and programming**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `jtag-ctrl-6m25`, `jtag-ctrl-4m17` (151) | 32 776 | 18 160 | 9 968 |
| `jtag-tap` (293) | 78 216 | 40 880 | 21 328 |
| `swd-host`, `swd-host-8m3` (227) | 59 336 | 31 440 | 16 608 |
| `swd-dp` (541) | 160 764 | 82 156 | 41 968 |
| `swd-dp-mdrop` (585) | 174 844 | 89 196 | 45 488 |
| `swo-man`, `swo-man-pol` (131) | 24 136 | 13 840 | 7 808 |
| `swo-nrz` (91) | 18 376 | 10 960 | 6 368 |
| `swim-low`, `swim-high` (395) | 112 776 | 58 160 | 29 968 |

**Others: PS/2**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `ps2-dev` (299) | 71 496 | 37 520 | 19 648 |
| `ps2-host` (297) | 67 016 | 35 280 | 18 528 |

**Others: Manchester**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `manch-802.3`, `manch-inv`, `manch-cvchk` (225) | 44 924 | 24 236 | 13 008 |
| `dman-tx-one0`, `dman-tx-one1` (107) | 23 176 | 13 360 | 7 568 |
| `dman-rx-one0`, `dman-rx-one1` (171) | 37 576 | 20 560 | 11 168 |

**Others: Measurement**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `meter-pre0`, `meter-pre1` (93) | 18 376 | 10 960 | 6 368 |
| `meter-ext` (121) | 23 496 | 13 520 | 7 648 |
| `freq` (153) | 31 176 | 17 360 | 9 568 |
| `nec-rx` (183) | 40 136 | 21 840 | 11 808 |

**Others: Pulse, LED and motor**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `ws2812` (83) | 17 416 | 10 480 | 6 128 |
| `sk6812` (85) | 18 056 | 10 800 | 6 288 |
| `apa102` (147) | 35 656 | 19 600 | 10 688 |
| `dshot150` (165) | 34 696 | 19 120 | 10 448 |
| `dshot300`, `dshot600` (161) | 34 056 | 18 800 | 10 288 |
| `pwm-50k` (119) | 26 376 | 14 960 | 8 368 |
| `servo` (123) | 27 016 | 15 280 | 8 528 |
| `ppm` (85) | 17 416 | 10 480 | 6 128 |
| `quad-dec` (181) | 42 696 | 23 120 | 12 448 |
| `quad-gen` (113) | 26 056 | 14 800 | 8 288 |
| `stepdir-pre0` (169) | 39 496 | 21 520 | 11 648 |
| `stepdir-pre1`, `stepdir-pre2` (173) | 40 136 | 21 840 | 11 808 |
| `ir-tx-36k`, `ir-tx-38k`, `ir-tx-40k` (111) | 23 816 | 13 680 | 7 728 |
| `ir-rx-nec`, `ir-rx-rc5`, `ir-rx-rc6`, `ir-rx-sony` (117) | 24 776 | 14 160 | 7 968 |
| `hcsr04` (157) | 33 416 | 18 480 | 10 128 |
| `hcsr04-dev` (121) | 25 096 | 14 320 | 8 048 |

**Others: Sensors and encoders**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `onewire-std`, `onewire-od` (261) | 60 936 | 32 240 | 17 008 |
| `onewire-dev` (201) | 43 016 | 23 280 | 12 528 |
| `dht22` (195) | 46 856 | 25 200 | 13 488 |
| `dht22-dev` (183) | 44 296 | 23 920 | 12 848 |
| `hx711` (201) | 48 136 | 25 840 | 13 808 |
| `hx711-dev` (185) | 43 016 | 23 280 | 12 528 |
| `ssi-enc-ctrl` (239) | 61 576 | 32 560 | 17 168 |
| `ssi-enc-dev` (169) | 34 056 | 18 800 | 10 288 |
| `sent-rx-3us` (265) | 68 296 | 35 920 | 18 848 |
| `sent-tx-3us` (217) | 54 536 | 29 040 | 15 408 |
| `sent-rx-90us` (269) | 68 936 | 36 240 | 19 008 |
| `sent-tx-90us` (221) | 55 176 | 29 360 | 15 568 |
| `psi5-tx-125k`, `psi5-tx-189k` (123) | 28 936 | 16 240 | 9 008 |
| `psi5-rx-125k`, `psi5-rx-189k` (185) | 42 696 | 23 120 | 12 448 |
| `psi5-tx-sync` (149) | 34 056 | 18 800 | 10 288 |
| `wiegand-tx` (153) | 31 816 | 17 680 | 9 728 |
| `wiegand-rx` (197) | 47 176 | 25 360 | 13 568 |

**Others: Other buses and links**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `dali` (237) | 56 456 | 30 000 | 15 888 |
| `dali-gear` (245) | 59 016 | 31 280 | 16 528 |
| `cec-init` (263) | 66 696 | 35 120 | 18 448 |
| `cec-fol` (217) | 51 976 | 27 760 | 14 768 |
| `j1850-vpw` (621) | 155 644 | 79 596 | 40 688 |
| `j1850-pwm` (523) | 133 244 | 68 396 | 35 088 |
| `i2s-tx` (171) | 37 256 | 20 400 | 11 088 |
| `i2s-duplex` (179) | 39 816 | 21 680 | 11 728 |
| `spdif-tx-32000`, `spdif-tx-44100`, `spdif-tx-48000` (174) | 39 976 | 21 760 | 11 768 |
| `spdif-rx-32000`, `spdif-rx-44100`, `spdif-rx-48000` (159) | 38 856 | 21 200 | 11 488 |
| `tm1637` (215) | 55 496 | 29 520 | 15 648 |
| `irig-tx` (153) | 34 696 | 19 120 | 10 448 |
| `irig-rx` (249) | 64 776 | 34 160 | 17 968 |
| `ltc-tx-24`, `ltc-tx-25`, `ltc-tx-30`, `ltc-tx-30df` (93) | 18 056 | 10 800 | 6 288 |
| `ltc-rx-24`, `ltc-rx-25`, `ltc-rx-30`, `ltc-rx-30df` (161) | 33 736 | 18 640 | 10 208 |
| `spw-tx-10m`, `spw-tx-25m` (119) | 22 856 | 13 200 | 7 488 |
| `spw-rx` (91) | 17 096 | 10 320 | 6 048 |

**Others: Fault injection**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `fault-uart-tx` (155) | 35 964 | 19 756 | 10 768 |
| `fault-spi-tgt` (279) | 71 164 | 37 356 | 19 568 |
| `fault-i2c-tgt` (389) | 99 644 | 51 596 | 26 688 |
| `fault-can` (587) | 144 112 | 73 832 | 37 808 |

**Others: Flexibility trial (drawn 17 Dec 2026)**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `tdm` (285) | 66 044 | 34 796 | 18 288 |
| `lpc` (494) | 126 684 | 65 116 | 33 448 |
| `em4100`, `em4100-inv` (307) | 71 804 | 37 676 | 19 728 |
| `qi` (353) | 85 244 | 44 396 | 23 088 |
| `maple` (375) | 105 416 | 54 480 | 28 128 |

**Several engines at once**

| Scenario (bytes on the wire) | 16 | 8 | 4 |
|---|---|---|---|
| `multi-uart-echo` (159) | 32 124 | 17 836 | 9 808 |
| `multi-uart-spi` (287) | 58 672 | 31 112 | 16 448 |
| `multi-c2-full` (485) | 101 540 | 52 548 | 27 168 |
| `multi-can-uart` (669) | 155 300 | 79 428 | 40 608 |
| `multi-can2b-uart` (855) | 212 900 | 108 228 | 55 008 |
| `multi-listen-uart` (501) | 121 072 | 62 312 | 32 048 |
| `multi-spi-pair-mon` (443) | 89 392 | 46 472 | 24 128 |
| `multi-uart-mon` (289) | 57 072 | 30 312 | 16 048 |
| `multi-i2c-mon` (443) | 98 364 | 50 956 | 26 368 |
| `multi-i2c-pair` (437) | 95 164 | 49 356 | 25 568 |
| `multi-meter-freq` (225) | 45 244 | 24 396 | 13 088 |
| `multi-jtag-pair` (423) | 106 684 | 55 116 | 28 448 |
| `multi-swd-pair` (747) | 215 792 | 109 672 | 55 728 |
| `multi-ps2-pair` (565) | 132 296 | 67 920 | 34 848 |
| `multi-mdio-pair` (365) | 96 136 | 49 840 | 25 808 |
| `multi-lp-crc` (509) | 116 592 | 60 072 | 30 928 |

<!-- cycles:end -->
