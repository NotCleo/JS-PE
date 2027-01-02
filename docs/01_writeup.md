# Cleo: the write-up

The whole project in about 15 minutes: the idea, the reasons, the evidence and the limits. Every result says whether it comes from simulation, formal proof or layout analysis.

- [What Cleo is](#what-cleo-is)
- [Why this architecture](#why-this-architecture)
- [What this architecture makes possible](#what-this-architecture-makes-possible)
- [Adding a new protocol](#adding-a-new-protocol)
- [The flexibility trial](#the-flexibility-trial)
- [Our design and verification flows](#our-design-and-verification-flows)
- [Verification evidence](#verification-evidence)
- [Implementation](#implementation)
- [Limits](#limits)
- [AI use](#ai-use)

## What Cleo is

The competition asks for an open-source chip that stands in for UART, SPI and I2C devices, and it puts one question first: can the chip be reprogrammed for protocols it was not designed for? Cleo is our answer.

- **What it is.** A small chip design for IHP's 130 nm process, laid out with the Tiny Tapeout flow, whose protocols are programs.
- **Four identical engines share one memory of 512 words.** Each engine holds one instruction of the form `guard : operation`.
- **An instruction waits for its event**, such as a pin edge, a timer tick or a byte from the host, and does the whole operation in the clock in which the event arrives.
- **Reaction time.** The output pad follows an input edge after 3 to 4 clocks plus the pads, which is 70 to 90 ns at 50 MHz ([how it is counted](15_timing.md#3-reaction-times)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/03_protocols/how_a_protocol_runs.dark.svg">
  <img alt="How a protocol runs on Cleo: the program, the engine, the pins and the host, with numbered steps" src="../diagrams/03_protocols/how_a_protocol_runs.light.svg">
</picture>

This is the complete default UART transmitter, 8 words ([uart_tx.s](spec/programs/uart_tx.s)):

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

| Part | Job |
|---|---|
| Chip | bits, timing, sampling, acknowledges |
| Host, the RP2350 on the Tiny Tapeout demo board | loads the programs over a three-pin link; bytes and higher<br>layers, such as USB descriptors |
| PC | assembles the programs and runs the tests |

## Why this architecture

We wrote down four ways to build such a chip and compared them on paper before any RTL ([candidates and scores](history/arch_candidates.md)). The heaviest criterion was how a protocol behaves that nobody planned for.

| Candidate | Strength | Weakness |
|---|---|---|
| Fixed blocks or bit<br>lanes: hardware that<br>moves whole fields, with<br>switches for line codes,<br>bit stuffing and CRC | fast and small for what somebody<br>anticipated | any other bit behaviour falls back to<br>single-bit fields at several instructions per<br>bit |
| A single event CPU with<br>timed pin channels | can compute anything | each reaction depends on the length of the<br>other handlers, so a second protocol can break<br>the first; USB low speed was out of reach on<br>paper |
| An embedded FPGA | runs any logic | in our area [about 160 LUT sites by estimate](history/arch_candidates.md#4-rejected-early-efpga-fabric),<br>enough for one small protocol at a time |
| **Guarded engines, our<br>choice** | the waiting instruction is itself the<br>armed response, so the reaction needs<br>no fetch and no polling loop,<br>whatever the protocol is | 512 words for all programs together, and one<br>shared CRC unit |

Three rules make the engines dependable:

- **Fixed memory slots.** An engine's fetch time depends on a slot map set at load time, never on what the other engines do.
- **Stored events.** An edge that arrives while an engine is busy is answered late instead of lost, and a second one sets an overrun flag.
- **One owner per pad.** Each output pad belongs to one engine pin, and only the host can enable it.

Every later choice, with what it replaced: [architecture 11](02_architecture.md#11-why-this-design).

## What this architecture makes possible

These are uses of the design we built. The other candidates were compared with it only on paper, on harder protocol cases ([stress-case matrix](history/arch_candidates.md#5-stress-case-matrix)). The test beside each use runs on the RTL in step with the simulator.

| Capability | How it works | Test |
|---|---|---|
| Several protocols at<br>once, without timing<br>coupling | each engine has its own timer, shifter and<br>memory slot; a proof bounds the wait for a<br>slot ([fv_arb.v](../formal/fv_arb.v), `a_wait`) | CAN and UART from one image:<br>[test_concurrent.py](../test/test_concurrent.py) |
| Bridges with no host<br>in the path | one engine writes a byte into the shared<br>memory, another sends it on | UART to SPI, I2C to UART: [test_bridge.py](../test/test_bridge.py) |
| Monitors that cannot<br>drive a pad | a pad whose enable is 0 drives nothing,<br>proven for every program ([fv_pins.v](../formal/fv_pins.v), `a_mon`) | SPI at 12.5 MHz: [test_monitor.py](../test/test_monitor.py) |
| A fault on one chosen<br>transaction | the host writes one word that names the<br>byte and the fault; the program uses it<br>once | only read 3 of 4 is stretched:<br>`test_a1_sensor_stretches_one_read` in<br>[test_usecases.py](../test/test_usecases.py) |
| Reloading one engine<br>while others stream | the loader stops only that engine and reads<br>back in short pieces | an SPI target becomes an LED driver while a<br>UART runs both ways at 1 Mbaud:<br>`test_c2_reload_while_streaming` in<br>[test_uart.py](../test/test_uart.py) |
| Little hardware for<br>special cases | parity, run length, differential code and<br>CRC are taps on the shifter; a feeder<br>streams memory to an engine | feeder with 10BASE-T transmit:<br>`test_eth_f1_feeder_tx` in [test_eth.py](../test/test_eth.py) |

One protocol part is fixed hardware. At 10 Mbit/s and 40 MHz a bit lasts 4 clocks, too short for a program to receive, so [10BASE-T reception](spec/eth_rx.md) has its own block. Transmission is a program, and with the receiver off the RTL is proven equal to the RTL before it.

## Adding a new protocol

One command, `./cleo.sh new-protocol NEW=demo`, goes from a name to a program that runs on the RTL. These are its steps, after `./cleo.sh setup`. The template starts as a working transmitter, so every step passes before you change a line ([guide, section 6](../template/README.md#6-write-your-own-protocol)). A first program without any of this: [15 minutes](../template/README.md#first-program-in-15-minutes).

```sh
. .venv/bin/activate
python3 sw/trial/new_protocol.py --dry demo
mkdir -p build && python3 sw/jspe_asm.py docs/spec/programs/demo.s -o build/demo
JSPE_LINT=error python3 -m pytest -q sw/tests/test_trial_demo.py
make test-par M=test_trial_demo J=1
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/05_software/s03_new_protocol.dark.svg">
  <img alt="New protocol: template, your files, assembler, simulator test, RTL test, make check, gate level, demo board, with the way back after a failure" src="../diagrams/05_software/s03_new_protocol.light.svg">
</picture>

They write the program with a design note and two tests, assemble it with the deadline check, run it on the simulator, and run it on the RTL. On the untouched template the last three end with the assembler's `ok` for 8 words, 1 engine and 1 deadline, then `1 passed`, then `PASS: PASS 1, FAIL 0, SKIP 0 of 1`. The work is in the program and in a model of the partner; the RTL does not change.

### What a deadline proves

An engine is only on time if its next instruction is already waiting when the event comes. For each path between two guards the assembler computes the longest time until that is so, from the slot map alone. `.deadline n` in the source turns the bound into a rule: a path that can take more than `n` clocks stops the build.

The transmitter above has one such line, after the stop bit. Its listing, `build/demo.lst`, says the following; the original, [uart_tx.s](spec/programs/uart_tx.s), gives the same bound:

```text
deadline demo.s:33  n=10 bound=10 path=tx
assume 005 armed >= 45 clk before it fires
```

- **What it proves.** At most 10 clocks after the stop bit starts, the instruction for the next start bit is waiting, in every phase of the memory slots and whatever the other engines do.
- **What it assumes.** The stop instruction itself had waited 45 clocks or more. The source states this, and the simulator tests check it.
- **Headroom.** At 1 Mbaud a bit lasts 50 clocks, so 40 clocks (800 ns) are left. At 4.5 Mbaud a bit lasts 11 clocks and one is left, which is the rated maximum of this program.
- **What it does not prove.** `n` is the author's number. At 5 Mbaud a bit lasts 10 clocks and the program still assembles, because 10 is still met, but the next start bit may be late. The header therefore asks for 11 clocks or more.

In a sweep over 4 slot maps and 4 phases the simulated time never exceeded the bound ([test_bounds.py](../sw/tests/test_bounds.py)). 44 of the 112 programs carry 118 such checks; [limits](12_limits.md#firmware-and-toolchain) says what the others rely on.

## The flexibility trial

Our own choice of examples proves little about protocols nobody planned for. So we let chance choose, after the RTL was frozen, and fixed the rules first ([rules, pool and results](06_flexibility_trial.md)).

| Step | What we did |
|---|---|
| Before the draw | published a pool of 25 protocols that the repository did not contain, with the required role,<br>content and rate of each, and six pass criteria: a clean build, the simulator, the RTL, the<br>gate-level netlist, an independent decoder, and no change to the chip or the tools. There is no<br>partial pass and no second draw. |
| The draw | the public random beacon drand published its value for a round we had named on 8 December<br>([commit 87655f5](https://github.com/NotCleo/JS-PE/commit/87655f5)), nine days earlier. [draw.py](../sw/trial/draw.py) sorts the pool by a hash of that value and takes<br>the first five, so anyone can repeat it. |
| The work | 72 hours for each protocol; the five programs took about 3 h 50 min, including a review, and no<br>frozen file changed. |
| The result | TDM audio, EM4100, Qi backchannel and SEGA Maple passed; **LPC failed**. |

- EM4100 and Qi ran on the RTL and the netlist with scaled bit times, which the rules allow below 10 kbit/s. All partners were models.
- **Why LPC is a FAIL.** Criterion 5 asks that sigrok's decoder reads the waveform. The pool asked for an I/O write and an I/O read with wait states, and that decoder supports neither, so even ideal waveforms made without the chip fail.
- The rule says that a decoder limitation does not turn a FAIL into a PASS, and we kept to it.
- LPC did pass the other five criteria: the clean build, 36 simulator tests, 3 of 3 tests at RTL and at gate level, and an unchanged chip. A reference decoder of our own also reads both cycles, but it does not count under the rule.
- Our mistake was not to try the decoders before we fixed the pool.

## Our design and verification flows

These are the parts of the process we built for this project, or that go beyond the standard flow. The full list of methods with commands is in [verification 2](10_verification.md#2-all-methods-in-one-table).

| Part | What it does |
|---|---|
| **One source for the<br>instruction set** | [isa.yaml](spec/isa.yaml) generates the tables of the assembler and the simulator, the Verilog header,<br>and a predicate for the formal tool. A proof then shows that the RTL decoder agrees<br>with that file on every 16-bit word ([fv_seq_dec.v](../formal/fv_seq_dec.v)). |
| **Simulator before RTL** | A clock-exact simulator was written from the specification first, and programs were<br>proven on it against bus models that share no code with it. While a program runs, a<br>[lint](../sw/jspe_lint.py) follows every bit without a reset and reports a read before the first write, so<br>nothing passes by a lucky power-up value. |
| **Comparison in every<br>clock** | The RTL runs beside the simulator, and all 24 output pad bits are compared in every<br>clock. A protocol test forgives a shift of one clock; this does not. |
| **Proofs that are tested** | Each block has properties proven for all inputs. Of 332 errors planted in the RTL, the<br>proofs catch 327; the other 5 do not change the behaviour ([mutation](10_verification.md#11-mutation)). |
| **A second RTL in<br>Hardcaml** | All 19 modules were translated by hand and [proven equal](10_verification.md#17-hardcaml-equivalence) to the Verilog, register by<br>register, in both memory builds. The same script found 57 of 57 planted errors. The<br>layout is made from the Verilog. |
| **Netlist against RTL** | After routing, [neteq.py](../scripts/neteq.py) proves that every output and every register of the final<br>netlist computes the same function as in the RTL. It also pairs the four state machines<br>that synthesis had re-encoded ([details](10_verification.md#12-netlist-equivalence)). |
| **Timing checks for an<br>open simulator** | Icarus Verilog applies layout delays but ignores the timing checks in the same file.<br>[sdf_prep.py](../scripts/sdf_prep.py) turns each check into a small checker module, 2 617 for setup and hold and<br>2 574 for pulse width ([details](10_verification.md#13-gate-level-with-real-delays-sdf)). |
| **Power straps for the<br>SRAM** | The stock power grid stops at the edge of the memory macro and leaves its supply pins<br>open. [pdn_cfg.tcl](../src/pdn_cfg.tcl) draws a strap over each of the 40 supply columns ([details](14_implementation.md#4-sram-power-straps)). |
| **Circuits with the real<br>pad** | 40 circuits for the external parts run in ngspice in CI, each value against its hand<br>calculation. The pad model, 53 Ω at the typical corner, comes from the pad cell that<br>Tiny Tapeout uses ([circuits](18_wiring.md#11-circuit-files-and-component-choices)). |
| **Documents that check<br>themselves** | [doc_lint.py](../scripts/doc_lint.py) compares the counts on these pages with the tests and proof results,<br>follows every link and requires a log entry for every cited run. It runs on every push. |

## Verification evidence

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v24_overview.dark.svg">
  <img alt="24 · Every method, by the layer it checks" src="../diagrams/04_verification/v24_overview.light.svg">
</picture>

| Layer | Result | Source |
|---|---|---|
| Assembler and simulator tests | 4 340 pass | [verify runs](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml?query=branch%3Amain+event%3Apush) |
| Slow tests, 716 in the last full run | all pass | [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151) |
| RTL system tests against the simulator | 217 pass | [test run](https://github.com/NotCleo/JS-PE/actions/runs/53067000979) |
| RTL block tests | 65 pass | [test runs](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml?query=branch%3Amain+event%3Apush) |
| Random programs on the whole chip | 200 seeds, 27.9 million clocks, no difference | [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151) |
| Formal, 15 blocks | 232 properties proven | [verify runs](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml?query=branch%3Amain+event%3Apush) |
| All system tests on the final netlist | 217 pass | [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151) on the netlist of the [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811) |
| Netlist against RTL | 2 691 + 18 functions proven equal | [neteq run](https://github.com/NotCleo/JS-PE/actions/runs/52238815277) |
| Slow-corner delays | 10 of 10 tests, no violation | [sdf run](https://github.com/NotCleo/JS-PE/actions/runs/52238810741) |
| OpenOCD over JTAG and SWD, Linux ARP and `ping` over 10BASE-T | pass, on the RTL; `ping` since 30 December, after the tag | [interop run](https://github.com/NotCleo/JS-PE/actions/runs/53067001058) |
| Linux USB low speed | keyboard listed, on the simulator only | [interop run](https://github.com/NotCleo/JS-PE/actions/runs/53067001058) |

- **The weak point is shared.** Simulator and RTL come from the same reading of the specification. Bus models written apart, properties written from the specification and partners that nobody here wrote are the counterweight.
- sigrok decodes 361 of 373 captures, and [the other 12 are explained](10_verification.md#failures-and-their-root-causes).
- On the netlist, all 217 tests also pass from three sets of random power-up values. From unknown (X) values 214 pass and 3 fail, because the cell models keep an X that a real flip-flop does not have ([gate level](10_verification.md#8-gate-level-run)).

## Implementation

- The design is 19 Verilog modules with one clock, no latches and no gated clocks. It fills 41.1 % of the core of 8x4 tiles, the SRAM included, and is rated at 50 MHz with 2.061 ns of setup slack at the slow corner.
- DRC, LVS, antenna checks and the Tiny Tapeout precheck pass. The RTL is frozen: a CI job fails if it differs from the tag `rtl-freeze`.
- The layout is made only in CI by the unchanged Tiny Tapeout action; our changes are two files, [the settings and the power script](14_implementation.md#5-flow-changes-that-tiny-tapeout-should-know-about).
- Figures by corner, workload and block: [timing](15_timing.md), [power](17_power.md) and [area](16_area.md).
- We tried a faster clock, a longer prefetcher and a central memory macro, and none of them passed every check. The prefetcher made the ordinary 50 MHz result depend on placement, so we removed it and kept the one-word prefetch ([runs and slack](25_misc.md#layout-and-prefetcher-experiments)).

## Limits

- **No result of the chip.** What we have is simulation, proof, layout analysis and the function of the RTL in an [FPGA prototype](../fpga/README.md#results-on-the-board). The RP2350 code has run only against simulations.
- **Shared resources.** All engines share 512 words of memory and one CRC unit, so not every mix of programs fits.
- **Speed.** USB full speed and RMII are out of reach, and 10BASE-T reception needs a 40 MHz clock.
- **Programs are tested, not proven.** The proofs cover the hardware blocks. 68 programs have no `.deadline`.
- **Memory macro.** It is a black box in the equivalence proofs; we rely on the model from the PDK.

Every limit with its reason, and what could still be fixed: [limits](12_limits.md).

## AI use

Claude wrote the RTL, the tools, the tests, the proofs and the documents. Our team set the requirements and rules, chose the architecture, made 72 logged decisions and approved every merge; we read test results and reviews, not every line of RTL.

We therefore built the checks so that they do not rely on the model: the specification came first, bus models were written apart from the programs, proofs were tested with planted errors, and outside software served as a partner. The models still failed in ways that matter. One wrong diagnosis of the memory macro kept us on a quarter of the memory for nine days.

Who did what, tokens per model and 25 failures with cause and fix: [AI usage](20_ai_usage.md). The prompts as typed: [prompt list](ai/prompt-list/prompts.md).
