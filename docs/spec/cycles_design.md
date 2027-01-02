# Cycle counts, power and waveforms per scenario: design note

Input: [scenarios.csv](../scenarios/scenarios.csv), one row per scenario. Three uses, one recording: cycle counts (docs/15_timing.md), power workloads, waveform panels.

1. **Stimulus.** No new bus partners. A scenario runs an existing pytest case, or one in `scripts/scn_calls.py` that calls a test file's helper with the scenario's options and checks the result. `docs/scenarios/runs.yaml` names it: `test:` a pytest node, `chip:` which chip of that case (0 if absent).
2. **Proof of the build.** The recorder compares the image the test boots with the image assembled from the row's program and options (whole `.bin`: memory, init, pads, slot map). A different image is an error, so a row can't report another build's numbers.
3. **Recording.** `Chip.step` of the ISS is wrapped: changes of `ui_in`, `uio_in`, `uo_out`, `uio_out`, `uio_oe`, and every byte entering or leaving a host FIFO, with its clock. The test's own checks still run and must pass.
4. **Loading.** The same for all programs, not from tests: the `.bin` records of the scenario's image go through the host-link model (`direct=False`), every byte on the wire at 16, 8 and 4 clk per bit, escapes included, memory read back. Stages are cut at the start bit of each command. The host sends without gaps; a real host adds its own gaps.
5. **Measures.** Functions over the recording (clock period, bit, frame, gap, latency from event A to event B). Each states the edges it uses. More than one sample: least and most.
6. **Time** = cycles / clock of the row. Slow protocols run at their real rate, not scaled.
7. **RTL check.** `make cycles-rtl`: five scenarios on the RTL, the image loaded over the host link, the ISS stepped with the same inputs. Pads equal on every clock, same measures from both; the reset is measured on the RTL only.
8. **Outside the chip, not counted:** RP2350 boot, MicroPython, Tiny Tapeout design select, clock and reset set-up by the demo board.
9. **Not from a recording:** start-up, idle, reload next to running engines and the hardwired Ethernet receiver have no single program image; `scripts/cycles.py` measures them with the host-link model or the line stimulus of the receiver tests.
10. **Choice of the recording.** The case with every measure and the most samples, without injected errors. Stress cases (long stretches, extreme rates) are left out when a normal case exists, so a range is typical, not a limit.
