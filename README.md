![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/verify/badge.svg) ![](../../workflows/fpga/badge.svg)

# Cleo: a programmable protocol emulator ASIC

## 1. Summary

- **A protocol is a program, not a block.** Cleo is a Tiny Tapeout chip (IHP SG13 130 nm, 8x4 tiles, rated 50 MHz). Four engines each hold one `guard : operation` instruction and act in the clock its event arrives, so a pin edge becomes a pin change 3–4 clocks later.
- **It runs protocols nobody designed in.** 131 program rows in 16 families, from UART, SPI and I2C to CAN, USB low speed and 10BASE-T. After the RTL was frozen, five protocols were drawn at random, and 4 of the 5 passed on the unchanged chip.
- **Signed off as a hand-off would be.** Setup and hold are met in all three corners, and DRC, LVS, antenna and the TT precheck are clean. All 191 system tests pass on the post-layout netlist, and the netlist is proven equivalent to the RTL. The frozen RTL has run on an Arty S7-25 FPGA board. There is no silicon yet.

![Cleo's layout in the Tiny Tapeout GDS viewer](docs/images/floorplan.jpeg)

*Cleo's layout in the Tiny Tapeout GDS viewer, in its colours: the 512 x 16 SRAM is at bottom left, logic in the middle and fill cells on the right. GDS of run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (`src/` = tag `rtl-freeze`). The final run [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) on 50c9b86 has the same `src/` and the same sign-off numbers.*

[Open the layout in 3D: Tiny Tapeout GDS viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas)

**Diagram gallery: https://notcleo.github.io/cleo-gallery/**: 60 numbered flow diagrams, plus a [highlights video](https://notcleo.github.io/cleo-gallery/video/cleo_diagrams.mp4) of 15 of them (150 s). The same diagrams are in [diagrams/](diagrams/DIAGRAMS.md), with the steps of each diagram as a table.

Counts as of `f3e8061` (main, 2026-12-20; `src/` is the same as in 7d1918a), all passing: 4 062 assembler and simulator tests, 232 formal properties and 329 covers in [verify run 50590445578](https://github.com/NotCleo/JS-PE/actions/runs/50590445578); 191 system tests at RTL (15 of them trial tests) and 65 block tests in [test run 50590445576](https://github.com/NotCleo/JS-PE/actions/runs/50590445576); gate level 191/191 ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214), 7d1918a). Any other count below belongs to the older run named with it.

The long version is the [write-up](docs/WRITEUP.md). Everything not claimed is listed in [LIMITS](docs/LIMITS.md).

## 2. The challenge

From the [Jane Street post](https://blog.janestreet.com/protocol-emulator-asic-competition/) and the [Tiny Tapeout competition page](https://tinytapeout.com/competitions/jane-street-tt-protocol-emulator/):

1. Build an open-source, reprogrammable protocol-emulator ASIC on IHP 130 nm through Tiny Tapeout, in at most 8x4 tiles. UART, SPI and I2C come first; low-speed USB and 10 Mbit Ethernet are stretch goals. AI tools are allowed if the write-up describes how they were used.
2. Deliver a public repository with RTL, tests, a passing GDS and precheck, architecture and ISA documents, an assembler with example programs for each protocol, and a verification write-up. Gate-level simulation is strongly recommended.
3. The judging has no fixed weights, but flexibility comes first: "can the chip be reprogrammed to support protocols it wasn't designed for?" Then come the protocols shown, unique capabilities, and the design and verification approach. The write-up is "weighed heavily", including how easy it is to read.

## 3. README map

| Section | What it covers |
|---|---|
| [4. Deliverables](#4-deliverables) | sign-off tables with run links, what is handed over and where, how to try it on the demo board or an FPGA, extra hardware, the Hardcaml copy, repository map |
| [5. Architecture and ISA](#5-architecture-and-isa) | block diagram, RTL files, ISA reference card, design choices, strengths and limits, flexibility after the freeze, cycle counts |
| [6. Verification and sign-off](#6-verification-and-sign-off) | every method with its tool, what it proves and its result; what each method catches that the others miss |
| [7. Protocols](#7-protocols) | how a protocol runs, every family with its programs, application diagrams, pins, writing your own protocol |
| [8. AI usage](#8-ai-usage) | stages and models, where the AI went wrong, tools used, what we changed after the AI's first version |
| [9. Reproduce, licence and credits](#9-reproduce-licence-and-credits) | commands for a fresh clone, demo-board steps, licence, credits, [glossary](#94-glossary) |

Terms used throughout (engine, guard, slot map, arming bound, host link, ISS, lockstep, GL) are explained in the [glossary](#94-glossary).

