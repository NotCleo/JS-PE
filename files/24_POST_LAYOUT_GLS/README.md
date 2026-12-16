# 24 Post-layout gate-level simulation

Runs the tests on the final netlist: 167 pass, 0 fail without delays and with random power-up; 10 of 10 runs pass with slow-corner SDF delays.

**Tool:** Icarus Verilog + cocotb

| file | what it is | in repo or link | size |
|---|---|---|---|
| `gls_func_pass_fail.rpt` | one line per test: 167 pass, 0 fail, 3 RND2 tests not run; extracted from the result XML files of [gl-results-0](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16818502101), [gl-results-1](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16817220920), [gl-results-2](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16817483366), [gl-results-3](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16814972708), [gl-results-4](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16813593947), [gl-results-5](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16816236577) | in repo: [reports/gls_func_pass_fail.rpt](reports/gls_func_pass_fail.rpt) | 10.0 kB |
| `SDF_SIM.md` | results of the timed (SDF) runs, sdf run [49666909540](https://github.com/NotCleo/JS-PE/actions/runs/49666909540) | in repo: [docs/SDF_SIM.md](../../docs/SDF_SIM.md) | 5.2 kB |
| `tb_gls.sv` | testbench top, gate level with `GATES=yes` | in repo: [test/tb.v](../../test/tb.v) | 4.9 kB |
| `top.gls.v` | netlist that was simulated | Not copied: 6.4 MB, too large for the repo: artifact [tt_submission](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16812628613) `tt_submission/tt_um_notcleo_jspe.v` | 6.4 MB |
| `gl_netlist.py` | fetches that netlist by range reads | in repo: [scripts/gl_netlist.py](../../scripts/gl_netlist.py) | 3.5 kB |
| `gl_all.py` | runs every test as its own gate-level simulation | in repo: [scripts/gl_all.py](../../scripts/gl_all.py) | 2.5 kB |
| `Makefile` | gate-level build | in repo: [test/Makefile](../../test/Makefile) | 4.5 kB |
| `gl_rand.v` | random power-up of the flip-flops | in repo: [test/gl_rand.v](../../test/gl_rand.v) | 638 B |
| `sdf_prep.py` | SDF rewrite for Icarus | in repo: [scripts/sdf_prep.py](../../scripts/sdf_prep.py) | 6.8 kB |
| `sdf_log.py` | SDF log filter | in repo: [scripts/sdf_log.py](../../scripts/sdf_log.py) | 1.1 kB |
| `sdf_check.v` | setup / hold checker | in repo: [test/sdf_check.v](../../test/sdf_check.v) | 2.0 kB |
| `sdf_cases.v` | test of what Icarus applies from SDF | in repo: [test/sdf_cases.v](../../test/sdf_cases.v) | 3.5 kB |
| `sdf_cases.sdf` | delays of that test | in repo: [test/sdf_cases.sdf](../../test/sdf_cases.sdf) | 1.1 kB |
| `gds.yaml` | CI workflow with the gate-level shards | in repo: [.github/workflows/gds.yaml](../../.github/workflows/gds.yaml) | 3.0 kB |
| `sdf.yaml` | CI workflow of the timed runs | in repo: [.github/workflows/sdf.yaml](../../.github/workflows/sdf.yaml) | 3.0 kB |
| `top_func_pnr.vcd` | gate-level waveform, made locally by `make sdf` or `make power-vcd` | no file: not kept | – |
| `tb_scan_patterns.sv` | scan pattern testbench | no file: the design has no scan | – |
| `gls_scan_pass_fail.rpt` | scan simulation results | no file: the design has no scan | – |
