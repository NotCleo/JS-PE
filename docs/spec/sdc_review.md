# SDC review: constraints of main's green GDS run (2026-12-05)

Read-only review; nothing in `src/` or `src/config.json` changed. Run 46595517421 (main 96f02de, `src/` unchanged since),
tt-gds-action `ttihp27a`, LibreLane 3.1.0.dev4, PDK ihp-sg13 89d42ee (sg13cmos5l). Sources: the job log, and
`runs/wokwi/resolved.json`, `final/sdc/tt_um_notcleo_jspe.sdc` and the post-PnR STA reports of the GDS_logs artifact
(single files by HTTP range request).

## 1. Which SDC

- No project SDC exists. The log says "'PNR_SDC_FILE' is not defined.
- Using generic fallback SDC" (same for `SIGNOFF_SDC_FILE`), so every OpenROAD step and sign-off STA read LibreLane's generic `base.sdc` (package `librelane/scripts`), filled from the PDK's `libs.tech/librelane/config.tcl` (`config.json` sets none of these variables).
- Synthesis (ABC) used its own `synthesis.abc.sdc` from the same values.
- The final written SDC holds exactly: `create_clock`, clock transition, uncertainty, `set_propagated_clock`, ±5 % derate, `set_max_fanout 10`, 18 input delays, 24 output delays, 24 loads, 19 driving cells.
- No `set_false_path`, `set_multicycle_path`, `set_max_delay`, `set_case_analysis`, `set_disable_timing`.

Design facts the review relies on (checked in RTL): one clock, `posedge clk` only (no `negedge` in `src/`); every pad
input goes only into synchronizer stage `s1` (src/jspe_pins.v line 32); `rst_n` only into `rst_s[0]`
(src/tt_um_notcleo_jspe.v line 18), synchronous reset everywhere (no async reset in RTL, no recovery/removal checks in
the reports); `ena` is unused; `uo_out`, `uio_out`, `uio_oe` come straight from flops (src/jspe_pins.v lines 81-93).

## 2. Constraints

| # | Constraint (value) | Status | Risk | Reasoning |
|---|---|---|---|---|
| 1 | `create_clock clk -period 20` waveform {0 10}, propagated after CTS | correct, conditional | medium until checked on the board | 50 MHz sign-off target. STA is valid only if no real cycle is shorter than 20 ns. The host makes `clk` with RP2350 PWM (`clock_project_PWM`, host/coldstart.py line 21); the demos assert sys/clk is an integer. A fractional PWM divider would make some cycles shorter by up to one sys clock (6.7 ns at 150 MHz); not checked in the firmware source. Waveform: duty is irrelevant while there are no `negedge` flops (a 150/50 MHz PWM gives 1/3 duty). |
| 2 | `set_clock_uncertainty 0.25` (setup and hold) | setup: correct (conditional on #1); hold: pessimistic | low | After CTS skew is computed, so 0.25 ns covers jitter only. A cycle-exact PWM leaves PLL jitter, small next to 0.25 ns at 20 ns. On hold, same-edge jitter cancels, so 0.25 ns is pure margin: safe, and it is why the worst setup path carries two `dlygate4sd3` hold cells (2.15 ns). |
| 3 | `set_timing_derate -early 0.95 -late 1.05` (cells and nets, clock and data) | correct | low | Flat OCV for nominal-library corners; CRPR is on (−0.043 ns on the worst hold path). Note: D119 says "no OCV derate in the flow"; the flow has this 5 % derate. D119's conclusion (keep the hold margins) still holds. |
| 4 | `set_clock_transition 0.15` | correct | none | Applies to ideal clocks only (pre-CTS steps); sign-off uses propagated clocks. |
| 5 | `set_input_delay 4.0` (20 %) on `ui_in`, `uio_in`, `rst_n`, `ena` | correct (nominal) | low | The inputs are asynchronous to `clk`; the only timed path is port → `s1` D pin, which the 2-FF synchronizer makes safe whatever the arrival time. The 4 ns value bounds the port wire only. No input path is among the 1000 worst paths of either corner (so setup slack > 5.92 ns slow, hold > 0.235 ns fast). `ena` drives nothing. VERIF_PLAN 9 calls these inputs "unconstrained": they are constrained, only nominally. |
| 6 | `set_output_delay 4.0` on `uo_out`, `uio_out`, `uio_oe` | correct (nominal) | low | Outputs are flop Q → port, with no logic; no receiver samples them synchronously to `clk` (section 3). Not among the 1000 worst paths: setup slack > 5.92 ns. Hold against a 4 ns output delay cannot fail. |
| 7 | `set_load 0.006` pF on outputs | optimistic | low | The real load is the TT mux input and its route, outside the tile, almost certainly more than 6 fF. The template's `DESIGN_REPAIR_BUFFER_OUTPUT_PORTS 0` leaves the flop driving the port. With > 5.9 ns setup slack, even ten times the load stays met. |
| 8 | `set_driving_cell sg13cmos5l_buf_4`, input transition 0, on all inputs incl. `clk` | optimistic (mild) | low | The real driver is the TT mux. On data inputs only the port → `s1` wire is affected. On `clk` a slower edge adds latency mostly before the split into the flop tree and the SRAM tree, so it cancels except for the small part after the split. |
| 9 | `set_max_fanout 10`; library `default_max_fanout 8` | correct | none | Not an electrical sign-off check. The reports list clock leaf buffers at fanout 15-18 against the library's 8; slew and cap are the real limits (#10). |
| 10 | max transition / max capacitance: not in the SDC, so the library defaults apply (2.507 ns / 0.3 pF slow; SRAM `A_DOUT` 0.064 pF) | optimistic where violated | **medium** | 15 slow-corner slew and 2 cap violations remain (10_verification.md 7). **The worst setup path (slack 0.598 ns) goes through one:** `_27441_` (`a221oi_1`) drives 0.162 pF with a 3.15 ns slew, and its 2.58 ns delay is extrapolated beyond the characterized table. The 0.598 ns slack therefore has no table behind it. Slow corner only (typ and fast have 0 slew violations). |
| 11 | corners: `nom_{slow 1.08 V 125 °C, typ, fast 1.32 V −40 °C}`, one RCX ruleset `nom_*` | RC: optimistic | low-medium | No Cmax/Cmin RC corners. The 5 % net derate covers part of the RC spread. Wire-heavy setup paths could lose a few tenths of a ns against a 0.598 ns slack (estimate). |
| 12 | SRAM fast library is `fast_1p32V_m55C`, used for the −40 °C corner | mismatch, direction unclear | low | IHP ships no −40 °C SRAM library. A colder macro is faster: pessimistic for hold paths it launches. The worst fast-corner hold paths are flop to flop (`s2` → filter `h1`, 0.096 ns), not the macro. |
| 13 | false / multicycle paths: none | correct (pessimistic where paths are quasi-static) | none | Nothing to prove. Quasi-static registers (PAD[j], SLOTMAP, LINK, FILT) and the async-input → `s1` paths are timed as single-cycle paths. That is pessimistic and safe; keep it that way. |
| 14 | reset: `rst_n` → `rst_s[0]` → `rst_s[1]` → synchronous reset of the control flops (`eng_rst = ~rst_i \| l_rst`) | correct | none | `rst_n` is timed like any async input (#5). Its synchronized copy is an ordinary single-cycle path and met. There are no async reset pins, so recovery/removal checks are not needed. |

## 3. Tiny Tapeout mux and pad path

- The SDC ends at the tile pins; the TT mux, the pads and the board are outside it (TT closes them at chip level). Our budget for them is the estimate in requirements.md (≈ 10 ns pad + mux round trip).
- STA doesn't need it because no interface is synchronous to `clk` outside the chip. The host link is 8N1 sampled at the middle of each 4/8/16-clk bit (hostif.md 1). Protocol pins pass the 2-FF synchronizer and are handled by programs that count `clk` cycles.
- Pad and mux delay, and pin-to-pin skew (which can move one pin's capture by 1 clk), enter the protocol reaction budgets (pins.md, 02_architecture.md: 70-90 ns reaction floor), not the SDC.
- The clock's own pad and mux insertion delay is common to all sinks and cancels.

## 4. Findings, ranked (no change made; each needs your call)

1. **Worst setup path depends on an extrapolated delay** (#10). Margin if it is wrong: setup is the recoverable
   failure; the host can lower `clk` (48 MHz demos already give +0.83 ns; images carry their CLK record, D089).
   Flow-side fixes D279 and D280 failed. A tighter `MAX_TRANSITION_CONSTRAINT` would need a full GDS + GL run under
   the soft freeze.
2. **`clk` period assumes an exact PWM cycle** (#1). Check, before relying on 50 MHz: read the PWM divider that
   `clock_project_PWM` programs, or scope `clk` cycle-to-cycle on the board.
3. **Single RC corner** (#11): no action; listed as a sign-off limit next to finding 1.
4. **Future `negedge` logic** (eth_rtl_design.md, negedge sampler): with a 1/3-duty PWM clock, the `{0 10}` waveform
   would be optimistic for half-cycle paths. That design would then need the real waveform in a project SDC.
5. Doc fixes (text only, applied 2026-12-05, D368; the notes above describe the text before the fix): D119 "no OCV derate in the flow" (#3); VERIF_PLAN 9 "unconstrained inputs" (#5);
   02_architecture.md 9 still cites run 45553919240 (2.68 ns) as the sign-off, while 10_verification.md 4 cites run
   46595517421 (0.598 ns).
