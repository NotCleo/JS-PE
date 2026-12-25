# Repository map

What Cleo hands over, where every file is, and the tools behind it.

## 1. What we hand over

| Deliverable | Where |
|---|---|
| RTL: 19 Verilog-2005 modules, one per file | [src/](../src); encodings generated from [isa.yaml](spec/isa.yaml) |
| Constraints | [src/config.json](../src/config.json) (clock, die, macro, repair margins); resolved SDC (LibreLane's default, no hand-written SDC) in [files/05_CONSTRAINTS](../files/05_CONSTRAINTS/README.md) |
| Gate-level netlist, GDS, LEF, OAS | artifacts `tt_submission` and `GDS_logs` of [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Flow reports, every step | [files/](../files/README.md): one folder per flow step, from the PDK to the TT precheck, each listing its files |
| Datasheet | [docs/info.md](info.md), [info.yaml](../info.yaml) |
| Spec | [docs/spec/](spec): REQUIREMENTS, ARCH, ISA + isa.yaml, PINS, HOSTIF, VERIF_PLAN |
| Tests and proofs | [test/](../test) (cocotb system and block tests), [sw/tests/](../sw/tests) (ISS, assembler, bus models), [formal/](../formal/RESULTS.md) |
| Toolchain | [sw/jspe_asm.py](../sw/jspe_asm.py) assembler, [sw/jspe_iss.py](../sw/jspe_iss.py) cycle-accurate simulator, [sw/gen_isa.py](../sw/gen_isa.py), [host/jspe.py](../host/jspe.py) MicroPython host library |
| Programs | [docs/spec/programs/](spec/programs), indexed in [PROGRAMS_BY_PROTOCOL](PROGRAMS_BY_PROTOCOL.md) (130 rows) |
| Hardcaml translation | [src_hardcaml/](../src_hardcaml/README.md): all 19 modules proven equivalent to `src/` |
| Documents | [WRITEUP](WRITEUP.md), [VERIFICATION](VERIFICATION.md), [LIMITS](LIMITS.md), [DECISIONS](DECISIONS.md), [LOG_INDEX](LOG_INDEX.md) (every CI run behind a number) |
| Diagrams | [diagrams/](../diagrams/DIAGRAMS.md) (63, light and dark SVG, each with its steps as a table; plus schematics and wiring guides), [labelled layout](../diagrams/layout/layout_map.png) |

## 2. File tree

Written by [scripts/repo_tree.py](../scripts/repo_tree.py); doc_lint fails if a tracked file has no line here.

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
├── docs/                         reader documents, one topic per file
│   ├── spec/                     the spec; programs/ = every protocol program and its design note
│   ├── *.md, *.pdf               datasheet, write-up, verification, interfaces, decisions, limits
│   ├── images/                   pictures for the README and the datasheet
│   ├── slides/                   walkthrough slides
│   ├── ai/, history/             process records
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

## 3. Languages, tools and libraries

| Area | Used |
|---|---|
| Languages | Verilog-2005 (RTL), Python 3.11 (assembler, ISS, tests, scripts), MicroPython (RP2350 host), Cleo assembly (programs), OCaml with Hardcaml (translation), Tcl (flow and power scripts), YAML (ISA, scenarios, CI) |
| ASIC flow | Tiny Tapeout IHP template, LibreLane 3.1.0rc1 with OpenROAD and OpenSTA, KLayout, Netgen, IHP SG13 PDK, IHP 512 x 16 SRAM macro |
| Verification | cocotb, Icarus Verilog, Verilator, Yosys, SymbiYosys, pytest, sigrok-cli 0.7.2, OpenOCD 0.12.0+dev, Linux USB/IP and TAP devices, rp2040-pio-emulator (reference only) |
| AI | Claude Code with Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5; a claude.ai chat for the plan |
