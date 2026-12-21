# Power from simulated activity (D453)

as of `50c9b86` (final), on the Gate 2 netlist: GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (`src/` = tag rtl-freeze 2387fee), nominal SPEF, PDK e73adb4, OpenSTA of LibreLane 3.1.0rc1 (the sign-off version). Source of every number: [power run 50610223642](https://github.com/NotCleo/JS-PE/actions/runs/50610223642) on `50c9b86` (final), which repeats the numbers of the first run, [49619252415](https://github.com/NotCleo/JS-PE/actions/runs/49619252415) (commit 20eaf2e, history). The final GDS run [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) has the same `src/` and sign-off numbers as the Gate 2 run.

The flow's 10.86 mW uses OpenSTA's default switching activity, not a workload. Here the activity comes from gate-level simulation of three workloads.

| Scenario (clock) | Slow, 1.08 V 125 °C | Typical, 1.20 V 25 °C | Typical vs the flow's 10.86 mW |
|---|---|---|---|
| flow figure, default activity (50 MHz) | 8.63 mW | 10.86 mW | — |
| idle: out of reset, link synchronised, no program running (50 MHz) | 8.72 mW | 10.78 mW | −0.7 % |
| busy: UART TX + RX at 1 Mbaud and SPI controller at 6.25 MHz, three engines (50 MHz) | 9.11 mW | 11.32 mW | +4.2 % |
| Ethernet: 10BASE-T reception into the RX ring (40 MHz) | 7.08 mW | 8.76 mW | not comparable: 40 MHz clock |

Typical corner, by group (mW):

| Scenario | Registers | Logic | Clock tree | SRAM | Leakage (in the groups) |
|---|---|---|---|---|---|
| flow figure | 6.960 | 0.278 | 3.575 | 0.048 | 0.047 |
| idle | 7.166 | 0.026 | 3.575 | 0.015 | 0.047 |
| busy | 7.213 | 0.408 | 3.575 | 0.124 | 0.047 |
| Ethernet, 40 MHz | 5.765 | 0.104 | 2.868 | 0.023 | 0.047 |

- The flow figure is representative but not an upper bound: the busy case is 0.46 mW higher.
- Power hardly depends on the workload. Clock tree and register clock pins are over 95 % of it, because there is no clock gating (a project rule); idle costs 95 % of busy.
- SRAM: the busy case reads it in 11.1 % of the clocks. A program mix that reads it in every clock would add about 0.85 mW (19.57 pJ per read from the liberty file × 50 MHz = 0.98 mW instead of 0.12); this is a calculation, not a run.

## Method
1. [test/power_gl.py](../test/power_gl.py) runs each workload on the netlist with the instruction-set simulator in lockstep, so the activity belongs to correct operation. Program load is outside the window. Windows: 10 000 clocks (idle, busy), 9 529 clocks = two 126-byte frames (Ethernet). In the busy window the SPI moves 99 words and the UART 20 characters each way.
2. tb.v writes a VCD of every cell pin; OpenSTA reads netlist, SPEF, the flow's SDC, liberty files and the VCD ([scripts/power.tcl](../scripts/power.tcl)).
3. CI: [power.yaml](../.github/workflows/power.yaml).

## Checks
- Without a VCD the same script returns the flow's 8.627 and 10.861 mW (the job fails above 1 % difference).
- VCD activity reaches 102 866 of 102 866 pins in every scenario (the job fails below 99 %). The first run passed with only the 43 ports annotated; its numbers were discarded and this check added.
- SRAM by hand: idle 0.3077 pJ × 50 MHz = 15.4 µW, reported 15.5; busy 1 111 reads in 10 000 clocks on the RTL = 122.4 µW plus address pins, reported 124.5.

## Limits
- Zero-delay simulation: glitches are not counted, so logic power (at most 0.41 mW here) is a lower bound.
- Nominal parasitics only. Output load is the SDC's 6 fF per pin: the Tiny Tapeout multiplexer, pads and board are not included.
- Two corners as asked; the fast corner (1.32 V) was not run.
- Simulation, not silicon.
