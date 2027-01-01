# sw/indep: a second model of the chip, written from the documents only

[Folder sw](../README.md) · [Verification 20](../../docs/08_verification.md#20-independent-reference-model) · [Instruction set 18](../../docs/04_isa.md#18-fine-points)

- The simulator and the RTL follow one reading of the specification. If that reading is wrong, both are wrong in the same way.
- `cleo_ref.py` is a second reading: one chip, clock by clock, written without opening the simulator, the RTL, their tests or the proofs.
- `diff_test.py` runs random programs on both and compares all 24 output pad bits after every clock.

## Files

| File | What it is |
|---|---|
| [cleo_ref.py](cleo_ref.py) | the model: four engines, memory slots, guards, shifter, timer, LFSR, pads, FIFOs, host link; plain Python, no imports |
| [diff_test.py](diff_test.py) | makes programs, pin inputs and host traffic from a seed, runs both models, reports the first clock that differs |
| [plant.py](plant.py) | plants the faults of `faults.txt` in the model, one at a time, and looks whether the comparison notices |
| [faults.txt](faults.txt) | the faults: name, text in `cleo_ref.py`, replacement |
| [test_indep.py](test_indep.py) | fixed seeds for CI, about a minute |

## Run it

| Command | What it does |
|---|---|
| `python3 -m pytest -q sw/indep` | the fixed seeds of CI |
| `python3 sw/indep/diff_test.py single short long chip link --n 40 --seed 1` | 40 seeds of every random level |
| `python3 sw/indep/diff_test.py directed --n 70` | the directed programs |
| `python3 sw/indep/diff_test.py programs --n 1` | every program of [docs/spec/programs/](../../docs/spec/programs) with random pins |
| `python3 sw/indep/diff_test.py chip --n 1 --seed 47` | one case again |
| `python3 sw/indep/plant.py --n 8` | all planted faults |
| `./cleo.sh indep-model SEED=1` | random levels and all programs |

| Level | Program |
|---|---|
| `single` | each instruction of `isa.yaml` in turn, then all registers sent to the host |
| `short`, `long` | 3 to 60 random instructions on one engine, with host traffic |
| `chip` | four engines that share memory, flags, LFSR and link |
| `link` | the same with framing errors, breaks, refused and unknown commands |
| `directed` | 70 small programs for states that random ones hardly ever bring to a pad |

## Independence rules

- Allowed: the instruction set, architecture, memory, pin and host link documents, `isa.yaml` for encodings, the instruction card, and the simulator's public interface.
- Not allowed: the simulator, the generated tables, the RTL, its Hardcaml copy, the tests, the proofs.
- The first version was committed before the first comparison.
- `diff_test.py` imports the simulator as a black box. The assembler runs as a program.
- For each difference we decided first which side is wrong, from the documents. The simulator's source was searched once, for the PINS register, [after the decision](#where-the-chip-differs-from-the-documents). The search also printed eight single lines with other uses of the word.

## Where the documents left a choice

"First reading" is what the model did before any comparison.

| # | Question | First reading | The chip |
|---|---|---|---|
| Q1 | The host line falls, but is high again at the start-bit sample. | no byte | same |
| Q2 | Value of the input synchronizer after reset | 1 | 0; matters only if the host line is low when reset ends |
| Q3 | Order of several waiting notices | lowest code first | same |
| Q4 | When a TX entry leaves the FIFO if its byte needs an escape | with the first byte | same |
| Q5 | `shin` and `pK <- q` in one instruction: does `q` see the sampled bit? | no | yes |
| Q6 | The same with `q` = stuff bit: B and RUN after it | one update | two: sampled bit, then stuff bit |
| Q7 | Does `d` set the last driven value in differential mode too? | yes | same |
| Q8 | Which S a following pin shows | the one at the start of the clock | same |
| Q9 | Does the prescaler counter run while the prescaler is 1? | yes | same |
| Q10 | Program fetches around an injected instruction | none | same |
| Q11 | A `rep` between `head` and `tail` | the pair stays loaded | not loaded. [arch.md 4.4](../../docs/spec/arch.md) says so: our error |
| Q12 | When a refused command is decided, and when its notice starts | not given | decided at the stop bit; the notice starts at once |
| Q13 | Does T still count in the clock of `tstop`? | yes | no |
| Q14 | Does `STEP` clear `halted`, as `RUN` does? | no | yes |

- Q2, Q5, Q6, Q12, Q13 and Q14 are now in [Instruction set 18](../../docs/04_isa.md#18-fine-points).

## Where the chip differs from the documents

- The host register PINS shows the input levels before the input filter. [arch.md 2.5](../../docs/spec/arch.md) feeds it with the level behind the filter ([B109](../../docs/19_bugs.md#b109)).
- The model follows the documents. `Cleo(divergences=('pins_raw',))` makes it follow the chip, so that the comparison can go on.

## Not modelled

- The feeder (`FEED`), the 10BASE-T receiver and the flip-flop memory. Programs that use the first two run up to the clock limit without Ethernet input.
- Memory and registers without a reset value start at 0 in both models.
