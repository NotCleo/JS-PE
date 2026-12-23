# Power per scenario: design note

Extends D453 ([POWER.md](../POWER.md)): same netlist, SPEF, tools and checks, more workloads, and the fast corner.

1. **Existing workloads stay as they are** (`test/power_gl.py`): default activity, idle, UART + SPI, Ethernet reception. Their slow and typical numbers must come back.
2. **New workloads are replays.** `scripts/pwr_rec.py` (pytest plugin) runs the case that RUNS.yaml names for the scenario, with one change: the chip under test gets its image and every host byte over the host link (4 clocks per bit), not by backdoor. It writes the pads of every clock from reset on, inputs and outputs. The case's own checks must pass.
3. **Gate level.** `test/power_replay.py` drives those inputs into the netlist and compares all 24 outputs with the ISS on every clock, from reset through the load to the end of the window. A difference fails the run. No bus partner runs at gate level.
4. **Window.** 10 000 clocks from the first change of a protocol pad after RUN, where the traffic is; the last 10 000 if the run ends earlier. Program load: its window is the load itself.
5. **Grouping.** Per scenario, on the ISS and over the same window: pad edges, host-link bytes, instructions fired, memory reads, engines running. Scenarios with near values share the workload of one of them; POWER.md lists the members and the largest distance in each group. Slow protocols (one edge in thousands of clocks) are one group per number of engines: in the window they wait.
6. **Corners.** Slow 1.08 V 125 °C, typical 1.20 V 25 °C, fast 1.32 V −40 °C (SRAM −55 °C, the PDK's fast liberty), from the same VCD.
7. **CI.** `power.yaml`: one job for the existing workloads, shards for the replays, one job that joins the tables. Recording needs no netlist and runs in each shard for its own workloads.
