# Cycle counts, power and waveforms per scenario: design note

Input: [SCENARIOS.csv](../scenarios/SCENARIOS.csv), one row per scenario. Three uses, one recording: cycle counts (docs/CYCLES.md), power workloads, waveform panels.

1. **Stimulus.** No new bus partners. A scenario runs an existing pytest case, or a helper of a test file with the scenario's options. `docs/scenarios/RUNS.yaml` names it: `test:` a pytest node, or `call:` a helper call; `pads:` the pads by role.
2. **Proof of the build.** The recorder compares the image the test boots with the image assembled from the row's program and options (whole `.bin`: memory, init, pads, slot map). A different image is an error, so a row can't report another build's numbers.
3. **Recording.** `Chip.step` of the ISS is wrapped: changes of `ui_in`, `uio_in`, `uo_out`, `uio_out`, `uio_oe`, and every byte entering or leaving a host FIFO, with its clock. The test's own checks still run and must pass.
4. **Loading.** The same for all programs, not from tests: the `.bin` records of the scenario's image go through the host-link model (`direct=False`), every byte on the wire at 16, 8 and 4 clk per bit, escapes included, memory read back. Stages are cut at the start bit of each command. The host sends without gaps; a real host adds its own gaps.
5. **Measures.** Functions over the recording (clock period, bit, frame, gap, latency from event A to event B). Each states the edges it uses. More than one sample: least and most.
6. **Time** = cycles / clock of the row. Protocols that tests run in scaled time (long protocol constants) are marked "scaled" and give cycles only for what does not scale.
7. **RTL check.** Five scenarios on the RTL in cocotb, same measures, expected equal (the lockstep tests already compare every clock).
8. **Outside the chip, not counted:** RP2350 boot, MicroPython, Tiny Tapeout design select, clock and reset set-up by the demo board.
