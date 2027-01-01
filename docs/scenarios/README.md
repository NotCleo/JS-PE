# docs/scenarios: the data behind the cycle and power tables

[Root README](../../README.md) · [All docs](../README.md) · [Timing](../06_timing.md) · [Power](../15_power.md)

- A scenario is one program with one set of options, one clock and one partner. There are 303.
- The files keep the measured numbers, so a reader can sort them without running anything.
- The tables in [06_timing.md](../06_timing.md) and [15_power.md](../15_power.md) are written from these files.
- Do not edit a measured file by hand. Only `scenarios.csv` is a list we chose.
- These are not the YAML test benches; those are in [scenarios/](../../scenarios/README.md).

## Files

| File | What it is | Made by | Used for |
|---|---|---|---|
| [scenarios.csv](scenarios.csv) | the list of the 303 scenarios | by hand, options checked with the assembler | the input of every other file |
| [runs.yaml](runs.yaml) | the test that plays each scenario | by hand and by script | recording cycles and power |
| [cycles.csv](cycles.csv) | 1 221 cycle counts | `scripts/cycles.py measure` | tables of 06_timing.md |
| [loading.csv](loading.csv) | 879 loads: clocks per step of the loader | `scripts/cycles.py measure` | load times in 06_timing.md |
| [rtl_cycles.csv](rtl_cycles.csv) | 23 counts measured on RTL and simulator | `make cycles-rtl` | shows both agree |
| [activity.csv](activity.csv) | how busy the chip is in 286 scenarios | `scripts/power_scn.py activity` | choosing the power workloads |
| [workloads.yaml](workloads.yaml) | the workloads and the scenarios each stands for | `scripts/power_scn.py group` | the power CI run |
| [power.csv](power.csv) | power of each replayed workload | power workflow, `scripts/power_scn.py table` | tables of 15_power.md |

## Columns

| File | Columns |
|---|---|
| scenarios.csv | `id`, `family`, `program`, `options` (assembler `-D`)<br>`clock`, `partner` (the model on the wire)<br>`measured` (what is counted), `program_rows` (rows of the protocol table) |
| cycles.csv | `id`, `measure` (what is counted)<br>`least`, `most` in clocks, `samples` |
| loading.csv | `id`, `words`, `bytes`, `clk_per_bit`<br>clocks of each step: `sync`, `rate`, `stop`, `write`, `read`, `config`, `init`, `pads_on`, `run`<br>`total`, `running` (engines started), `first_edge` (first edge on a pad) |
| rtl_cycles.csv | `id`, `measure`, `samples`<br>`rtl_least`, `rtl_most`, `iss_least`, `iss_most` |
| activity.csv | `id`, `clocks` in the window, `run` (engines running)<br>`pads` (pad changes), `bytes`, `fires` (instructions done), `reads` (memory reads) |
| power.csv | `workload`, then mW: `slow`, `typ`, `fast` corner<br>typical corner split: `typ_sequential`, `typ_combinational`, `typ_clock`, `typ_macro` |
| runs.yaml | scenario: `test` (pytest case), `power` (another case for the power run, if needed) |
| workloads.yaml | workload: `scenario` (the one replayed), `window` (part of it)<br>`members` (scenarios it stands for), `far` (distance of the worst member, 1 is the limit) |

## Rebuild

1. Play and record every scenario: `python3 scripts/cycles.py record` (long; it writes to `build/`).
2. Count: `python3 scripts/cycles.py measure`, then `python3 scripts/cycles.py doc`.
3. Compare with the RTL: `make cycles-rtl`.
4. Power needs the layout's netlist, so it runs in the [power workflow](../../.github/workflows/power.yaml).

Design notes: [cycles](../spec/cycles_design.md), [power](../spec/power_matrix_design.md).
