# 24 Post-layout gate-level simulation

[Root README](../../README.md) · [files/](../README.md) · previous: [23_STA_POST_PNR](../23_STA_POST_PNR/README.md) · next: [25_POWER_AND_IR_DROP](../25_POWER_AND_IR_DROP/README.md)

- Runs the system tests on the netlist of the finished layout.
- Result: 217 of 217 pass with random start values, in the [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151) on this layout's netlist.
- The report below is from the layout's own [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811), with the tests of 28 December: all pass.
- With slow-corner delays 10 of 10 pass, in the [sdf run](https://github.com/NotCleo/JS-PE/actions/runs/52238810741). With fast-corner delays too, in a [later sdf run](https://github.com/NotCleo/JS-PE/actions/runs/52761953508).
- Tool: Icarus Verilog with cocotb.

| File | What it is | Where | Size |
|---|---|---|---|
| [gls_func_pass_fail.rpt](reports/gls_func_pass_fail.rpt) | result of every test of that run | here | 11.4 kB |
| [08_verification.md](../../docs/08_verification.md#13-gate-level-with-real-delays-sdf) | results of the timed (SDF) runs, [sdf run](https://github.com/NotCleo/JS-PE/actions/runs/52238810741) | repository | 109.2 kB |
| [tb_gls.sv](../../test/tb.v) | testbench top, gate level with `GATES=yes` | repository | 4.9 kB |
| `top.gls.v` | netlist that was simulated | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/52278803811/artifacts/18049032082) | 6.4 MB |
| [gl_netlist.py](../../scripts/gl_netlist.py) | fetches that netlist by range reads | repository | 3.5 kB |
| [gl_all.py](../../scripts/gl_all.py) | runs every test as its own gate-level simulation | repository | 6.2 kB |
| [Makefile](../../test/Makefile) | gate-level build | repository | 5.1 kB |
| [gl_rand.v](../../test/gl_rand.v) | random power-up of the flip-flops | repository | 638 B |
| [sdf_prep.py](../../scripts/sdf_prep.py) | SDF rewrite for Icarus | repository | 7.0 kB |
| [sdf_log.py](../../scripts/sdf_log.py) | SDF log filter | repository | 1.1 kB |
| [sdf_check.v](../../test/sdf_check.v) | setup / hold checker | repository | 2.2 kB |
| [sdf_cases.v](../../test/sdf_cases.v) | test of what Icarus applies from SDF | repository | 4.1 kB |
| [sdf_cases.sdf](../../test/sdf_cases.sdf) | delays of that test | repository | 1.1 kB |
| [gds.yaml](../../.github/workflows/gds.yaml) | CI workflow with the gate-level shards | repository | 3.5 kB |
| [sdf.yaml](../../.github/workflows/sdf.yaml) | CI workflow of the timed runs | repository | 3.3 kB |
| `top_func_pnr.vcd` | gate-level waveform, made locally by `make sdf` or `make power-vcd`: not kept | no file |  |
| `tb_scan_patterns.sv` | scan pattern testbench: the design has no scan | no file |  |
| `gls_scan_pass_fail.rpt` | scan simulation results: the design has no scan | no file |  |
