# Flow sweep on the final RTL (2026-12-01)

Question: does a one-line `src/config.json` change close timing above 50 MHz on main (96f02de, feeder merged)?
Accept: slow-corner setup slack ≥ 0.3 ns and fast-corner hold slack ≥ 0.08 ns at the variant's own target.
Branches are not merged. Values: `final/metrics.json` of each run's GDS_logs (single files read by HTTP range request,
because the job log truncates the STA table). Slack = worst slack; a negative value is the WNS. Corners: slow / typ / fast.

| metric | main (baseline) | A flow-a | B flow-b | C flow-c | D flow-d |
|---|---|---|---|---|---|
| change | none | CLOCK_PERIOD 18 | CLOCK_PERIOD 16.67 | B + SRAM at x 544.64 (was 3.36) | B + SYNTH_STRATEGY "DELAY 1" |
| gds run, commit | 46595517421, 96f02de | 46596211885, c13f59b | 46596211927, bdca9bb | 46598171502, d0ac004 | 46598171398, a040e13 |
| target period ns (MHz) | 20 (50) | 18 (55.6) | 16.67 (60) | 16.67 (60) | 16.67 (60) |
| setup slack ns | 0.598 / 7.754 / 11.854 | **-1.402** / 5.754 / 9.854 | **-2.732** / 4.424 / 8.524 | **-3.477** / 3.958 / 8.380 | **-13.314** / **-1.918** / 4.710 |
| setup TNS ns | 0 / 0 / 0 | -13.49 / 0 / 0 | -136.19 / 0 / 0 | -105.14 / 0 / 0 | -5523.40 / -2.03 / 0 |
| setup violating endpoints | 0 / 0 / 0 | 34 / 0 / 0 | 143 / 0 / 0 | 132 / 0 / 0 | 1447 / 3 / 0 |
| hold slack ns | 0.595 / 0.276 / 0.096 | 0.595 / 0.276 / 0.096 | 0.595 / 0.276 / 0.096 | 0.596 / 0.281 / 0.104 | 0.607 / 0.274 / 0.092 |
| hold TNS ns | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| shortest slow-corner period ns (target − slack) | 19.40 | 19.40 | 19.40 | 20.15 | 29.98 |
| max slew violations | 15 / 0 / 0 | 15 / 0 / 0 | 15 / 0 / 0 | 54 / 16 / 7 | 148 / 24 / 8 |
| max cap violations | 2 / 2 / 2 | 2 / 2 / 2 | 2 / 2 / 2 | 0 / 0 / 0 | 10 / 10 / 11 |
| area µm² (std cells + SRAM) | 465 319 | 465 319 | 465 319 | 464 532 | 440 075 |
| utilisation % of core | 38.5 | 38.5 | 38.5 | 38.4 | 36.4 |
| power mW (typ, at target clock) | 9.58 | 10.64 | 11.49 | 11.48 | 11.11 |
| route DRC / KLayout DRC | 0 / 0 | 0 / 0 | 0 / 0 | **41 / 64** | 0 / 0 |
| LVS errors | 0 | 0 | 0 | 0 | 0 |
| antenna violating nets / pins | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| PDN grid violations | 0 | 0 | 0 | 0 | 0 |
| IR drop worst mV, VPWR / VGND (%) | 0.46 / 0.38 (0.04 / 0.03) | 0.52 / 0.42 (0.04 / 0.04) | 0.56 / 0.46 (0.05 / 0.04) | 0.43 / 0.33 (0.04 / 0.03) | 0.32 / 0.25 (0.03 / 0.02) |
| gds job | pass | fail: setup | fail: setup | fail: setup, DRC | fail: setup |
| precheck | pass | not run | not run | not run | not run |
| gl_test | pass: 66, fail 0, skip 16 | not run | not run | not run | not run |

## Findings

1. CLOCK_PERIOD alone does not change the layout: A and B have the baseline's area and wirelength (1 768 253), and
   their slow slack is the baseline's minus the period change. `DEFAULT_CORNER` is typ, `RSZ_CORNERS` and
   `PNR_CORNERS` are unset, and B's `repair_timing -setup` logs "No setup violations found" while signoff STA counts 143
   slow-corner endpoints. Likely cause: setup repair never sees the slow corner.
2. C: x = 3.36 + 8 x 67.66 (PDN pitch), so the Metal4 stripes keep their position on the supply columns (D128-D130);
   y unchanged. Centre ≈ 663 µm, near the baseline's median flop x (656). A local run to PDN generation joined 40/40
   columns with every power pin starting at y = 3.78 µm; in CI, PSM reports both nets connected and LVS matches.
   The 41 route DRC errors are shorts on 4 nets (Metal2-4), 35 of them against the SRAM, where wires cross the macro;
   KLayout finds M3.b (60) and M3.e (4). Timing is also worse than the baseline at 20 ns.
3. D: the flow default is already `DELAY 4`. D uses `DELAY 1`, the best of DELAY 0-3 in local pre-layout STA at
   16.67 ns (slow slack: DELAY 0 -6.73, 1 -3.50, 2 -9.19, 3 -4.05, default 4 +8.32). No alternative beat the default
   before layout, and DELAY 1 is far worse after routing.
4. All 1 000 slow-corner paths in the baseline-layout report start at one flop (`lvl_raw[3]`, the synchronised H_RX
   level); the worst ends at the SRAM. Slow setup slack was 2.68 ns on the build before the feeder (D131).

## Recommendation

Keep the main configuration (50 MHz, `CLOCK_PERIOD` 20, default strategy, SRAM at [3.36, 3.78]): slow setup
+0.598 ns and fast hold +0.096 ns meet both limits. No variant meets them at its target; 60 MHz is not reached.

Not tried: adding the slow corner to `RSZ_CORNERS` / `PNR_CORNERS` so that setup repair optimises for it.
