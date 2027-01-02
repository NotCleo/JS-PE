# Everything that can be started, and its task in cleo.sh

The audit behind [cleo.sh](../../cleo.sh): each script, make target, board example and CI workflow of the repository.

- **Reachable: 147.** Everything meant for a user has a task: 81 scripts and board examples, 47 make targets, 17 workflows.
- **Internal: 57.** Parts of another script, steps inside a container, CI helpers, and records that need our own logs.
- [test_cleo_sh.py](../../sw/tests/test_cleo_sh.py) fails if a new entry point is missing here, a named task does not exist, or a count is wrong.
- Any make target also runs with `./cleo.sh make <target>`, any other command with `./cleo.sh shell <command>`.

## Scripts and board examples

| File | Task |
|---|---|
| [diagrams/gen/check.py](../../diagrams/gen/check.py) | `docs` |
| [diagrams/gen/run.py](../../diagrams/gen/run.py) | `diagrams`, `refresh-docs` |
| [diagrams/gen/spice.py](../../diagrams/gen/spice.py) | `spice` |
| [fpga/formal/run.py](../../fpga/formal/run.py) | `fpga` |
| [fpga/sim/run.py](../../fpga/sim/run.py) | `fpga` |
| [fpga/sim/test_same.py](../../fpga/sim/test_same.py) | `fpga` |
| [fpga/sim/test_tools.py](../../fpga/sim/test_tools.py) | `fpga` |
| [fpga/sim/bd_netlist.py](../../fpga/sim/bd_netlist.py) | `fpga` |
| [fpga/tools/check_ila.py](../../fpga/tools/check_ila.py) | `fpga-board` |
| [fpga/tools/check_pins.py](../../fpga/tools/check_pins.py) | `fpga` |
| [fpga/tools/gen_rom.py](../../fpga/tools/gen_rom.py) | `fpga`, `fpga-build` |
| [fpga/tools/release.py](../../fpga/tools/release.py) | `fpga-build` |
| [host/examples/bridge.py](../../host/examples/bridge.py) | `board` |
| [host/examples/can.py](../../host/examples/can.py) | `board` |
| [host/examples/eth_arp.py](../../host/examples/eth_arp.py) | `board` |
| [host/examples/i2c.py](../../host/examples/i2c.py) | `board` |
| [host/examples/joybus.py](../../host/examples/joybus.py) | `board` |
| [host/examples/manchester.py](../../host/examples/manchester.py) | `board` |
| [host/examples/spi.py](../../host/examples/spi.py) | `board` |
| [host/examples/tt_demoboard/cleo_uart_echo.py](../../host/examples/tt_demoboard/cleo_uart_echo.py) | `board` |
| [host/examples/uart.py](../../host/examples/uart.py) | `board` |
| [host/examples/usb_hid.py](../../host/examples/usb_hid.py) | `board` |
| [host/examples/ws2812.py](../../host/examples/ws2812.py) | `board` |
| [host/scenario.py](../../host/scenario.py) | `scenario` |
| [scripts/area.py](../../scripts/area.py) | `area` |
| [scripts/budgets.py](../../scripts/budgets.py) | `budgets`, `refresh-docs` |
| [scripts/ci_stats.py](../../scripts/ci_stats.py) | `docs`, `refresh-docs` |
| [scripts/cycles.py](../../scripts/cycles.py) | `cycle-tables` |
| [scripts/diagrams/bench.py](../../scripts/diagrams/bench.py) | `diagrams` |
| [scripts/diagrams/hotswap.py](../../scripts/diagrams/hotswap.py) | `demo-hotswap` |
| [scripts/diagrams/lm75_read.py](../../scripts/diagrams/lm75_read.py) | `diagrams` |
| [scripts/doc_lint.py](../../scripts/doc_lint.py) | `docs` |
| [scripts/equiv.py](../../scripts/equiv.py) | `equiv` |
| [scripts/files_index.py](../../scripts/files_index.py) | `docs`, `refresh-docs` |
| [scripts/program.py](../../scripts/program.py) | `assemble`, `simulate` |
| [scripts/fit.py](../../scripts/fit.py) | `fit` |
| [scripts/formal_prog.py](../../scripts/formal_prog.py) | `docs`, `refresh-docs` |
| [scripts/fresh_clone_check.sh](../../scripts/fresh_clone_check.sh) | `fresh-clone` |
| [scripts/gds_file.py](../../scripts/gds_file.py) | `delay-test`, `power` |
| [scripts/gl_netlist.py](../../scripts/gl_netlist.py) | `netlist-test` |
| [scripts/hardcaml_equiv.sh](../../scripts/hardcaml_equiv.sh) | `hardcaml` |
| [scripts/hardcaml_sim.sh](../../scripts/hardcaml_sim.sh) | `hardcaml-sim` |
| [scripts/ir_drop.sh](../../scripts/ir_drop.sh) | `ir-drop` |
| [scripts/isa_card.py](../../scripts/isa_card.py) | `docs`, `refresh-docs` |
| [scripts/margin.py](../../scripts/margin.py) | `margin` |
| [scripts/mutate.py](../../scripts/mutate.py) | `mutation` |
| [scripts/neteq.py](../../scripts/neteq.py) | `netlist-proof` |
| [scripts/page_numbers.py](../../scripts/page_numbers.py) | `docs`, `refresh-docs` |
| [scripts/pio_check_pico.py](../../scripts/pio_check_pico.py) | `pio-check` |
| [scripts/pio_check_xemu.py](../../scripts/pio_check_xemu.py) | `pio-check` |
| [scripts/power_sta.sh](../../scripts/power_sta.sh) | `power` |
| [scripts/power_table.py](../../scripts/power_table.py) | `power` |
| [scripts/program_sizes.py](../../scripts/program_sizes.py) | `docs`, `refresh-docs` |
| [scripts/program_tests.py](../../scripts/program_tests.py) | `run-protocol` |
| [scripts/repo_tree.py](../../scripts/repo_tree.py) | `refresh-docs` |
| [scripts/scn_load.py](../../scripts/scn_load.py) | `docs` |
| [scripts/sigrok_run.py](../../scripts/sigrok_run.py) | `sigrok` |
| [scripts/test_index.py](../../scripts/test_index.py) | `docs`, `refresh-docs` |
| [scripts/tutorial_check.py](../../scripts/tutorial_check.py) | `docs` |
| [scripts/usbip_cleo.py](../../scripts/usbip_cleo.py) | `interop` |
| [scripts/workspace_check.sh](../../scripts/workspace_check.sh) | `check`, `check-full` |
| [scripts/x_sat.sh](../../scripts/x_sat.sh) | `x-check` |
| [sw/gen_isa.py](../../sw/gen_isa.py) | `docs` |
| [sw/indep/diff_test.py](../../sw/indep/diff_test.py) | `indep-model` |
| [sw/indep/plant.py](../../sw/indep/plant.py) | `indep-faults` |
| [sw/jspe_asm.py](../../sw/jspe_asm.py) | `assemble` |
| [sw/jspe_iss.py](../../sw/jspe_iss.py) | `scenario` |
| [sw/tests/iss_cover.py](../../sw/tests/iss_cover.py) | `coverage` |
| [sw/tests/run_micropython.py](../../sw/tests/run_micropython.py) | `micropython` |
| [sw/tests/trial_joybus_ref.py](../../sw/tests/trial_joybus_ref.py) | `demo-joybus` |
| [sw/trial/draw.py](../../sw/trial/draw.py) | `trial-draw` |
| [sw/trial/new_protocol.py](../../sw/trial/new_protocol.py) | `new-protocol` |
| [test/interop_usbip.py](../../test/interop_usbip.py) | `interop` |
| [tools/driver_bench/clean.sh](../../tools/driver_bench/clean.sh) | `driver-bench` |
| [tools/driver_bench/run.sh](../../tools/driver_bench/run.sh) | `driver-bench` |
| [tools/install_oss_cad.sh](../../tools/install_oss_cad.sh) | `setup` |
| [simulator/build.sh](../../simulator/build.sh) | `sim` |
| [simulator/serve.py](../../simulator/serve.py) | `sim` |
| [simulator/test/pages.py](../../simulator/test/pages.py) | `sim-check` |
| [simulator/test/parts.sh](../../simulator/test/parts.sh) | `sim-check` |
| [simulator/test/ram.sh](../../simulator/test/ram.sh) | `sim-check` |
| [simulator/test/record.sh](../../simulator/test/record.sh) | `sim-check` |
| [simulator/test/replay.sh](../../simulator/test/replay.sh) | `sim-check` |

## Make targets

| Target | Task |
|---|---|
| `area` | `area` |
| `check` | `check` |
| `clean` | `clean` |
| `cov` | `coverage` |
| `cover-iss` | `coverage` |
| `cycles-rtl` | `cycle-counts` |
| `edge-delay` | `edge-delay` |
| `equiv` | `equiv` |
| `formal` | `formal` |
| `formal-all` | `formal` |
| `fpga-build` | `fpga-build` |
| `fpga-check` | `fpga` |
| `fpga-sim` | `fpga` |
| `fpga-tools` | `fpga` |
| `freeze-check` | `check` |
| `gl` | `make` |
| `gl-all` | `netlist-test` |
| `gl-fetch` | `netlist-test` |
| `gl-local` | `netlist-test` |
| `help` | `make` |
| `interop` | `interop` |
| `interop-arp-rtl` | `interop` |
| `interop-usbip` | `interop` |
| `interop-usbip-rtl` | `interop` |
| `ir-drop` | `ir-drop` |
| `lint` | `lint` |
| `long-echo` | `long-runs` |
| `margin` | `margin` |
| `micropython` | `micropython` |
| `mutate` | `mutation` |
| `power-replay` | `power` |
| `power-vcd` | `power` |
| `real-rate` | `long-runs` |
| `rnd` | `random` |
| `rnd-rtl` | `random` |
| `scenario` | `scenario` |
| `sdf` | `delay-test` |
| `sdf-cases` | `delay-test` |
| `sigrok` | `sigrok` |
| `struct` | `lint` |
| `swtest` | `software` |
| `swtest-all` | `software` |
| `test` | `make` |
| `test-par` | `system-tests` |
| `unit` | `block-tests` |
| `unit-all` | `block-tests` |
| `x-sat` | `x-check` |

## CI workflows

The task runs the same checks on your computer; `layout` and `gate-level` print how to start the workflow on your fork.

| Workflow | Task |
|---|---|
| [docs](../../.github/workflows/docs.yaml) | `docs`, `demo-joybus`, `setup`, `check` |
| [fpga](../../.github/workflows/fpga.yaml) | `fpga` |
| [freeze](../../.github/workflows/freeze.yaml) | `check` |
| [full](../../.github/workflows/full.yaml) | `layout` |
| [gds](../../.github/workflows/gds.yaml) | `layout`, `gate-level` |
| [hardcaml](../../.github/workflows/hardcaml.yaml) | `hardcaml`, `hardcaml-sim` |
| [interop](../../.github/workflows/interop.yaml) | `interop`, `driver-bench` |
| [irdrop](../../.github/workflows/irdrop.yaml) | `ir-drop` |
| [neteq](../../.github/workflows/neteq.yaml) | `netlist-proof`, `x-check` |
| [power](../../.github/workflows/power.yaml) | `power` |
| [sdf](../../.github/workflows/sdf.yaml) | `delay-test` |
| [setup](../../.github/workflows/setup.yaml) | `setup`, `check` |
| [sim](../../.github/workflows/sim.yaml) | `sim-check` |
| [spice](../../.github/workflows/spice.yaml) | `spice` |
| [test](../../.github/workflows/test.yaml) | `system-tests`, `block-tests`, `indep-model` |
| [verify](../../.github/workflows/verify.yaml) | `software`, `formal`, `equiv`, `mutation`, `micropython` |
| [workspace](../../.github/workflows/workspace.yaml) | `check-full` |

## Internal

| Entry point | Why it has no task |
|---|---|
| [scripts/diagrams/terminal.py](../../scripts/diagrams/terminal.py) | run by hand after a change of Get Started in the README |
| [.claude/hooks/no_pgrep_wait.sh](../../.claude/hooks/no_pgrep_wait.sh) | rule for the coding assistant |
| [.devcontainer/post_create.sh](../../.devcontainer/post_create.sh) | first start of the dev container |
| [diagrams/gen/build.py](../../diagrams/gen/build.py) | part of run.py |
| [diagrams/gen/external.py](../../diagrams/gen/external.py) | part of run.py |
| [diagrams/gen/package.py](../../diagrams/gen/package.py) | picture files for the website |
| [diagrams/gen/parts.py](../../diagrams/gen/parts.py) | part of run.py |
| [diagrams/gen/schematics.py](../../diagrams/gen/schematics.py) | part of run.py |
| [diagrams/gen/wiring.py](../../diagrams/gen/wiring.py) | part of run.py |
| [fpga/tools/redact.py](../../fpga/tools/redact.py) | part of `fpga/tools/release.py` |
| [scripts/ai_tokens.py](../../scripts/ai_tokens.py) | needs our session logs |
| [scripts/ai_usage.py](../../scripts/ai_usage.py) | needs our session logs |
| [scripts/check_packages.py](../../scripts/check_packages.py) | part of `setup` and `check` |
| [scripts/cleo_lib.sh](../../scripts/cleo_lib.sh) | part of cleo.sh |
| [scripts/cleo_setup.sh](../../scripts/cleo_setup.sh) | part of cleo.sh |
| [scripts/cov_summary.py](../../scripts/cov_summary.py) | part of `make cov` |
| [scripts/diagrams/draw.py](../../scripts/diagrams/draw.py) | drawing layer of two scripts |
| [scripts/formal_summary.py](../../scripts/formal_summary.py) | writes the result of proofs |
| [scripts/full_summary.py](../../scripts/full_summary.py) | CI only: adds up the shards |
| [scripts/gl_all.py](../../scripts/gl_all.py) | starts the tests of `make test-par` |
| [scripts/guide_steps.sh](../../scripts/guide_steps.sh) | CI only: runs the guide as written |
| [scripts/ir_table.py](../../scripts/ir_table.py) | part of ir_drop.sh |
| [scripts/layout_map.py](../../scripts/layout_map.py) | drew one picture from the final layout |
| [scripts/mdblock.py](../../scripts/mdblock.py) | used by the scripts that write tables |
| [scripts/power_scn.py](../../scripts/power_scn.py) | part of `make power-replay`, and records its workloads |
| [scripts/prompt_list.py](../../scripts/prompt_list.py) | needs our session logs |
| [scripts/pwr_doc.py](../../scripts/pwr_doc.py) | writes a table from a CI run of the power workflow |
| [scripts/rename_docs.py](../../scripts/rename_docs.py) | renames pages of docs/, a change for a pull request |
| [scripts/sdf_log.py](../../scripts/sdf_log.py) | part of `make sdf` |
| [scripts/sdf_prep.py](../../scripts/sdf_prep.py) | part of `make sdf` |
| [scripts/test_summary.py](../../scripts/test_summary.py) | shortens the output of tests |
| [scripts/vcd_window.py](../../scripts/vcd_window.py) | part of `make power-vcd` |
| [scripts/x_rec.py](../../scripts/x_rec.py) | part of x_sat.sh |
| [scripts/x_sat.py](../../scripts/x_sat.py) | part of x_sat.sh |
| [sw/tests/micropython/cases.py](../../sw/tests/micropython/cases.py) | runs inside MicroPython |
| [test/Makefile](../../test/Makefile) | called by the Makefile at the top |
| [test/unit/Makefile](../../test/unit/Makefile) | called by the Makefile at the top |
| [tools/driver_bench/bench.py](../../tools/driver_bench/bench.py) | runs in the bench's container |
| [tools/driver_bench/fetch.sh](../../tools/driver_bench/fetch.sh) | runs in the bench's container |
| [tools/driver_bench/guest/Makefile](../../tools/driver_bench/guest/Makefile) | builds in the virtual machine |
| [tools/driver_bench/guest/bridge.py](../../tools/driver_bench/guest/bridge.py) | runs in the virtual machine |
| [tools/driver_bench/guest/op.py](../../tools/driver_bench/guest/op.py) | runs in the virtual machine |
| [tools/driver_bench/openocd.sh](../../tools/driver_bench/openocd.sh) | runs in the bench's container |
| [tools/driver_bench/report.py](../../tools/driver_bench/report.py) | part of run.sh |
| [tools/driver_bench/repro/Makefile](../../tools/driver_bench/repro/Makefile) | builds in the virtual machine |
| [tools/driver_bench/repro/i2c_hold.py](../../tools/driver_bench/repro/i2c_hold.py) | part of `driver-bench FAULTS=repro` |
| [tools/driver_bench/repro/i2c_timeout.py](../../tools/driver_bench/repro/i2c_timeout.py) | part of `driver-bench FAULTS=repro` |
| [tools/driver_bench/repro/openocd_fix.sh](../../tools/driver_bench/repro/openocd_fix.sh) | builds two OpenOCD versions, for one finding |
| [tools/driver_bench/repro/show.py](../../tools/driver_bench/repro/show.py) | reads the result of the repro |
| [tools/driver_bench/repro/swd_wait.py](../../tools/driver_bench/repro/swd_wait.py) | part of `driver-bench FAULTS=repro` |
| [tools/driver_bench/repro/usb_zero.py](../../tools/driver_bench/repro/usb_zero.py) | part of `driver-bench FAULTS=repro` |
| [tools/fetch.sh](../../tools/fetch.sh) | part of `setup` |
| [simulator/examples.py](../../simulator/examples.py) | part of simulator/build.sh |
| [simulator/library.py](../../simulator/library.py) | part of simulator/build.sh |
| [simulator/test/pack.py](../../simulator/test/pack.py) | part of simulator/test/record.sh |
| [simulator/test/parts_ref.py](../../simulator/test/parts_ref.py) | part of simulator/test/parts.sh |
| `venv-check` | part of other targets: is `.venv` active |
