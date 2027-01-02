# Power per scenario: design note

Extends D453 ([17_power.md](../17_power.md)): same netlist, SPEF, tools and checks, more workloads, and the fast corner.

1. **Existing workloads stay as they are** (`test/power_gl.py`): default activity, idle, UART + SPI, Ethernet reception. Their slow and typical numbers must come back.
2. **New workloads are replays.** `scripts/pwr_rec.py` (pytest plugin) runs the case that runs.yaml names for the scenario (`power:` where a longer stream is needed, `scripts/pwr_calls.py`), with one change: the chip under test gets its image, every host byte, and every memory or register write of the test over the host link (4 clocks per bit), not by backdoor. It writes the pads of every clock from reset on, inputs and outputs. The case's own checks must pass.
3. **Gate level.** `test/power_replay.py` drives those inputs into the netlist and compares all 24 outputs with the ISS on every clock, from reset through the load to the end of the window. A difference fails the run. No bus partner runs at gate level.
4. **Window.** 10 000 clocks from the first change of a protocol pad after RUN, where the traffic is; the last 10 000 if the run ends earlier, and the whole run after RUN if that is shorter. Program load: its window is the load itself. A run is cut 150 000 clocks after RUN once the window is complete.
5. **Grouping.** Per scenario, on the ISS with the case unchanged and over the same window: pad edges, host-link bytes, instructions fired and memory reads per 10 000 clocks (`docs/scenarios/activity.csv`; the number of running engines is listed but not a criterion).
   - The core protocols lead their own workload; then, longest window first, a scenario joins the nearest workload with the same clock if every value is within 200 per 10 000 clocks, or within 25 % of the workload's value where that is more (a host byte counts as 5).
   - Otherwise it becomes a workload. Result: `docs/scenarios/workloads.yaml`, with the members and the largest distance. The eight members farthest from their workload are replayed as well (`check-...`), so the error of the grouping is measured, not assumed.
6. **Corners.** Slow 1.08 V 125 °C, typical 1.20 V 25 °C, fast 1.32 V −40 °C (SRAM −55 °C, the PDK's fast liberty), from the same VCD.
7. **CI.** `power.yaml`: one job for the existing workloads, shards for the replays, one job that joins the tables. Recording needs no netlist and runs in each shard for its own workloads.
