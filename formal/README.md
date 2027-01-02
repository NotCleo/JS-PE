# formal: proofs of the RTL blocks

[Root README](../README.md) · [Results](RESULTS.md) · [Plan](PLAN.md) · [Verification 3](../docs/10_verification.md#3-formal-results-per-block)

- A simulation tries some inputs. A proof covers every input sequence a block can receive.
- Each block of [src/](../src) has a list of properties, and SymbiYosys looks for an input that breaks one.
- The RTL is used unchanged. The property files only watch it.
- The mutants test the properties: each one plants an error in the RTL, and a proof must fail because of it.

## Proof blocks

One row per block of the chip, and one for a whole protocol program.

- Job: the SymbiYosys file that starts the proofs. Properties: what must always hold. Mutants: planted errors; a proof must fail for each.
- An "equivalent" mutant changes the text of the RTL but not what it does, so no proof can fail. The reason is in its file.
- Run one block: `make formal B=alu`, its mutants: `make mutate B=alu`. All blocks: `./cleo.sh formal BLOCK=all`.

<!-- formal-blocks:begin -->

| Block | What it proves | Job | Property files | Mutants | Result |
|---|---|---|---|---|---|
| `alu` | every arithmetic<br>instruction gives the<br>result and the flags of<br>the instruction set | [alu.sby](alu.sby) | [fv_alu.v](fv_alu.v) | [alu.yaml](mutants/alu.yaml) | [PASS](RESULTS.md#alu-2026-11-30): 11 properties,<br>36 covers; 18 of 18<br>mutants caught |
| `arb` | one reader of the program<br>memory at a time; an<br>engine waits at most until<br>its next slot | [arb.sby](arb.sby) | [fv_arb.v](fv_arb.v) | [arb.yaml](mutants/arb.yaml) | [PASS](RESULTS.md#arb-2026-11-19): 15 properties,<br>20 covers; 6 of 6<br>mutants caught |
| `epins` | an engine sees the pin it<br>asked for, and every edge<br>once | [epins.sby](epins.sby) | [fv_epins.v](fv_epins.v) | [epins.yaml](mutants/epins.yaml) | [PASS](RESULTS.md#epins-2026-11-19): 9 properties,<br>17 covers; 26 of 26<br>mutants caught |
| `eth_rx` | a received Ethernet frame<br>is stored complete and in<br>order, and is marked good<br>only if it is | [eth_rx.sby](eth_rx.sby) | [fv_eth_rx.v](fv_eth_rx.v) | [eth_rx.yaml](mutants/eth_rx.yaml) | [PASS](RESULTS.md#eth_rx-2026-12-18): 43 properties,<br>48 covers; 43 of 44<br>mutants caught, 1<br>equivalent |
| `feed` | bytes from memory reach an<br>engine once, in order, and<br>none is lost | [feed.sby](feed.sby) | [fv_feed.v](fv_feed.v) | [feed.yaml](mutants/feed.yaml) | [PASS](RESULTS.md#feed-2026-12-01): 19 properties,<br>20 covers; 27 of 28<br>mutants caught, 1<br>equivalent |
| `fifo` | no byte between host and<br>engine is lost, repeated<br>or reordered | [fifo.sby](fifo.sby) | [fv_fifo.v](fv_fifo.v) | [fifo.yaml](mutants/fifo.yaml) | [PASS](RESULTS.md#fifo-2026-11-19): 8 properties,<br>10 covers; 14 of 14<br>mutants caught |
| `lfsr` | each checksum step is<br>right, and two engines do<br>not disturb each other | [lfsr.sby](lfsr.sby) | [fv_lfsr.v](fv_lfsr.v) | [lfsr.yaml](mutants/lfsr.yaml) | [PASS](RESULTS.md#lfsr-2026-11-19): 5 properties,<br>6 covers; 11 of 11<br>mutants caught |
| `link` | no host bytes, in any<br>order or timing, put the<br>chip in a forbidden state | [link.sby](link.sby) | [fv_link.v](fv_link.v) | [link.yaml](mutants/link.yaml) | [PASS](RESULTS.md#link-2026-12-18): 23 properties,<br>34 covers; 44 of 44<br>mutants caught |
| `mem` | a read returns the last<br>word written | [mem.sby](mem.sby) | [fv_mem.v](fv_mem.v) | [mem.yaml](mutants/mem.yaml) | [PASS](RESULTS.md#mem-2026-11-30): 1 property, 2<br>covers; 9 of 10<br>mutants caught, 1<br>equivalent |
| `pins` | only the owner of a pad<br>drives it | [pins.sby](pins.sby) | [fv_pins.v](fv_pins.v) | [pins.yaml](mutants/pins.yaml) | [PASS](RESULTS.md#pins-2026-11-19): 10 properties,<br>15 covers; 20 of 20<br>mutants caught |
| `seq` | no event is lost, each<br>instruction is ready in<br>time, and each word is<br>decoded as [isa.yaml](../docs/spec/isa.yaml) says | [seq.sby](seq.sby) | [fv_seq_dec.v](fv_seq_dec.v):<br>decoder<br>[fv_seq_evt.v](fv_seq_evt.v):<br>events<br>[fv_seq_fetch.v](fv_seq_fetch.v):<br>fetch<br>[fv_seq_wch.v](fv_seq_wch.v):<br>watchers, trap,<br>halt | [seq.yaml](mutants/seq.yaml) | [PASS](RESULTS.md#seq-2026-11-25): 56 properties,<br>83 covers; 47 of 49<br>mutants caught, 2<br>equivalent |
| `shift` | each bit is shifted once<br>and counted once | [shift.sby](shift.sby) | [fv_shift.v](fv_shift.v) | [shift.yaml](mutants/shift.yaml) | [PASS](RESULTS.md#shift-2026-11-19): 7 properties,<br>8 covers; 21 of 21<br>mutants caught |
| `sig` | a shared flag changes only<br>by a set or a clear | [sig.sby](sig.sby) | [fv_sig.v](fv_sig.v) | [sig.yaml](mutants/sig.yaml) | [PASS](RESULTS.md#sig-2026-12-08): 6 properties,<br>6 covers; 10 of 10<br>mutants caught |
| `timer` | every tick comes in its<br>clock, and a bit rate does<br>not drift | [timer.sby](timer.sby) | [fv_timer.v](fv_timer.v) | [timer.yaml](mutants/timer.yaml) | [PASS](RESULTS.md#timer-2026-11-30): 12 properties,<br>16 covers; 20 of 20<br>mutants caught |
| `top` | after reset no pad drives<br>before the host enables<br>it, from any state at<br>power-up | [top.sby](top.sby) | [fv_top.v](fv_top.v) | [top.yaml](mutants/top.yaml) | [PASS](RESULTS.md#top-2026-12-18): 7 properties,<br>8 covers; 11 of 11<br>mutants caught |
| `uart_tx`, a program | every byte leaves the<br>program [uart_tx.s](../docs/spec/programs/uart_tx.s) with the<br>right bits, bit times and<br>no gap (8N1, 11 clocks per<br>bit) | [uart_tx.sby](uart_tx.sby) | [fv_uart_tx.v](fv_uart_tx.v) | [uart_tx.yaml](mutants/uart_tx.yaml) | [PASS](RESULTS.md#uart_tx-2026-12-30): 15 properties,<br>15 covers; 25 of 26<br>mutants caught, 1<br>equivalent |

<!-- formal-blocks:end -->

- The sequencer `seq` is the largest block, so its properties are in four files.
- `uart_tx` runs the real program on the whole engine. Its [words](uart_tx_prog.vh) come from the assembler ([formal_prog.py](../scripts/formal_prog.py)). What it shows and assumes: [verification 3](../docs/10_verification.md#one-program-proven-uart_txs).

## Shared helper files

| File | What it is | Why it exists |
|---|---|---|
| [fv_gap.vh](fv_gap.vh) | function | largest distance between two memory slots of an engine |
| [fv_link_env.vh](fv_link_env.vh) | assumptions | what the sequencer may expect of the link; the link proof shows it |
| [fv_seq_dut.vh](fv_seq_dut.vh) | wiring | connects the sequencer in the same way in all four files |
| [fv_sram.v](fv_sram.v) | memory model | the SRAM model without the timing block that Yosys cannot read |
| [jspe_fv_isa.vh](jspe_fv_isa.vh) | generated by [gen_isa.py](../sw/gen_isa.py) | the instruction formats of isa.yaml as Verilog functions |

## Equivalence of two RTL versions

`make equiv` shows that the working RTL behaves like an earlier version, clock for clock. The main proof is in [equiv.py](../scripts/equiv.py).

| File | What it is | Why it exists |
|---|---|---|
| [equiv.sby](equiv.sby) | job | compares both versions from reset for 40 clocks |
| [fv_equiv.v](fv_equiv.v) | comparison bench | gives both versions the same inputs and compares every output |
| [equiv_ties.txt](equiv_ties.txt) | list of signals | registers that keep their reset value until the host uses a new function |

## Plan and results

| File | What it is | Why it exists |
|---|---|---|
| [PLAN.md](PLAN.md) | plan | the properties of each block in detail, and the proof method |
| [RESULTS.md](RESULTS.md) | generated | each property with its result, depth and assumptions, and the mutants per block |
