# scripts: checks, reports and flow helpers

[Root README](../README.md) · [Software](../docs/04_software.md) · [Verification](../docs/10_verification.md)

- These scripts run the checks, turn long tool output into short reports, and write the tables of the documents.
- They are not part of the chip. The design is in [src/](../src), the assembler and the simulator are in [sw/](../sw).
- Most run through a `make` target; `make help` lists them all. [cleo.sh](../cleo.sh) puts the targets together into tasks; [every script and its task](../docs/spec/entry_points.md).
- The comment at the top of each file gives its arguments.
- "By hand" in the last column means that no target or CI workflow calls the script.

## Checks of the documents and the clone

| Script | What it does | Called by |
|---|---|---|
| [doc_lint.py](doc_lint.py) | compares links, counts and tables in the documents with their sources; fails on a merge conflict marker in any tracked text file (`--markers`: only that) | `make check`, docs workflow |
| [files_index.py](files_index.py) | writes the file list of [files/](../files/README.md) and the sizes in its folder guides | `make check`, docs workflow |
| [fresh_clone_check.sh](fresh_clone_check.sh) | clones the repository, runs `make check` and the quick commands of the guide; `--remote [branch]` also reads the state of every workflow | by hand |
| [guide_steps.sh](guide_steps.sh) | runs the installation steps of the guide as written | workspace workflow |
| [workspace_check.sh](workspace_check.sh) | runs every tool once and prints a PASS or FAIL table; `--quick` takes about a minute | by hand, workspace workflow |
| [ci_stats.py](ci_stats.py) | writes the [log of all CI runs](../docs/ci/runs.csv), its tables and charts in the [log index](../docs/24_log_index.md#all-ci-runs) | `make check`, docs workflow; new log by hand |
| [cleo_lib.sh](cleo_lib.sh) | output, logs, questions and stopping of child jobs; needs only bash 3.2 | [cleo.sh](../cleo.sh), workspace_check.sh |
| [cleo_setup.sh](cleo_setup.sh) | finds out what the computer has and installs the rest, as listed in [setup.conf](../tools/setup.conf) | `./cleo.sh setup` |
| [check_packages.py](check_packages.py) | compares the installed Python packages with requirements.lock | [cleo.sh](../cleo.sh), workspace_check.sh |
| [budgets.py](budgets.py) | writes what every program uses, and which pairs fit, to [09_budgets.md](../docs/09_budgets.md) | `make check`, docs workflow, [cleo.sh](../cleo.sh) |
| [program.py](program.py) | assembles a program, or runs it on the simulator and draws its pads; help text and hints for a typing error | `./cleo.sh assemble`, `./cleo.sh simulate` |
| [fit.py](fit.py) | says whether a list of programs fits on the chip together, and why not | [cleo.sh](../cleo.sh), budgets.py |
| [page_numbers.py](page_numbers.py) | writes [numbers.json](../docs/numbers.json) from the tests, proofs, programs and layout reports, then every count and figure on the pages; `--check` fails if one is stale | `./cleo.sh refresh-docs`, docs workflow, doc_lint.py |
| [program_tests.py](program_tests.py) | finds the tests and the proof blocks of a program | [cleo.sh](../cleo.sh) |
| [rename_docs.py](rename_docs.py) | renames pages of docs/ and every reference to them, also in the website's repository | by hand |
| [repo_tree.py](repo_tree.py) | writes the folder tree of the root README | by hand, checked by `make check` |
| [mdblock.py](mdblock.py) | replaces a marked block of a Markdown file | the scripts that write tables |

## Drawings of the driver bench

They write a light and a dark SVG into [diagrams/02_applications/](../diagrams/README.md#02_applications), or into the folder given as argument, and fail if texts, boxes or arrows collide. They need the packages in [requirements.txt](../requirements.txt), `fc-match` and the fonts Inter and DejaVu Sans Mono. `--png` also writes PNG copies.

| Script | What it does | Called by |
|---|---|---|
| [diagrams/lm75_read.py](diagrams/lm75_read.py) | how Linux reads a real LM75, shown in the [driver bench](../docs/11_driver_bench.md#11-how-linux-reads-a-real-lm75) | by hand |
| [diagrams/bench.py](diagrams/bench.py) | the [same read on the bench](../docs/11_driver_bench.md#12-the-same-read-on-the-bench) | by hand |
| [diagrams/draw.py](diagrams/draw.py) | the drawing layer of both: text, boxes, arrows, colours, collision check | the two scripts above |

## Drawing of the hot-swap demo

| Script | What it does | Called by |
|---|---|---|
| [diagrams/terminal.py](diagrams/terminal.py) | records the commands of [Get Started](../README.md#get-started) in a new Ubuntu container and draws the animated picture from the recording | by hand; needs Docker |
| [diagrams/hotswap.py](diagrams/hotswap.py) | draws the timeline of the [hot-swap demo](../docs/08_demo_hotswap.md) from a run on the simulator, light and dark | by hand, `./cleo.sh demo-hotswap` |

## Tests on the RTL and the netlist

| Script | What it does | Called by |
|---|---|---|
| [gl_all.py](gl_all.py) | runs each system test as its own process, several at a time | `make test-par`, `make gl-all`, `make cov` |
| [test_summary.py](test_summary.py) | shortens a test run to one line | every `make` target with cocotb |
| [full_summary.py](full_summary.py) | adds up the counts of the long regression | full workflow |
| [cov_summary.py](cov_summary.py) | code coverage per RTL module | `make cov` |
| [gl_netlist.py](gl_netlist.py) | downloads the netlist of a layout run | `make gl-fetch`, sdf, neteq, power, full workflows |
| [ir_drop.sh](ir_drop.sh) | IR drop of a layout run: fetches the files, runs OpenROAD once for each net | `make ir-drop`, irdrop workflow |
| [ir_drop.tcl](ir_drop.tcl) | the OpenROAD commands: three ways to feed the tile | ir_drop.sh |
| [ir_table.py](ir_table.py) | table of the IR drop; fails if the flow's own figures do not come back or a net drops over 5 % | ir_drop.sh |
| [gds_file.py](gds_file.py) | downloads single files of a layout run | sdf and power workflows |
| [sdf_prep.py](sdf_prep.py) | prepares the delay file for Icarus Verilog | `make sdf`, sdf workflow |
| [sdf_log.py](sdf_log.py) | finds timing violations in the log of a delay simulation | `make sdf`, sdf workflow |

## Proofs

| Script | What it does | Called by |
|---|---|---|
| [formal_summary.py](formal_summary.py) | writes the result of each property to [RESULTS.md](../formal/RESULTS.md) | `make formal`, `make formal-all` |
| [mutate.py](mutate.py) | plants errors in the RTL and checks that a proof fails | `make mutate` |
| [formal_prog.py](formal_prog.py) | writes the program words of the proof of uart_tx.s with the assembler; `--check` compares | by hand, `make check` |
| [equiv.py](equiv.py) | proves that two versions of the RTL behave alike | `make equiv`, verify workflow |
| [x_sat.sh](x_sat.sh) | runs the gate-level tests that fail from X, with a recorder, and starts the check | `make x-sat` |
| [x_rec.py](x_rec.py) | writes that recorder, a Verilog module | x_sat.sh |
| [x_sat.py](x_sat.py) | decides whether a pad depends on the unknown power-up bits | x_sat.sh |
| [neteq.py](neteq.py) | proves that the finished netlist equals the RTL | neteq workflow |
| [hardcaml_equiv.sh](hardcaml_equiv.sh) | proves that each Hardcaml module equals its Verilog module | hardcaml workflow |
| [hardcaml_sim.sh](hardcaml_sim.sh) | runs the Hardcaml port in Cyclesim and compares its pads with the ISS | hardcaml workflow |

## Comparisons with outside software

| Script | What it does | Called by |
|---|---|---|
| [sigrok_run.py](sigrok_run.py) | lets sigrok decode the pads of the simulated chip | `make sigrok` |
| [usbip_cleo.py](usbip_cleo.py) | offers the simulated USB device to Linux | `make interop-usbip`, interop workflow |
| [pio_check_pico.py](pio_check_pico.py) | compares our model of the RP2350's PIO with Raspberry Pi's examples | by hand |
| [pio_check_xemu.py](pio_check_xemu.py) | compares the same model with a second PIO emulator | by hand |

## Cycle counts and timing margins

| Script | What it does | Called by |
|---|---|---|
| [cycles.py](cycles.py) | records and measures the cycle counts of every scenario | by hand |
| [cyc_measures.py](cyc_measures.py) | what is measured for each scenario | cycles.py |
| [cyc_doc.py](cyc_doc.py) | writes the cycle tables of [timing](../docs/15_timing.md) | cycles.py |
| [scn_rec.py](scn_rec.py) | records the pads while a test runs | cycles.py |
| [scn_wave.py](scn_wave.py) | measures times in a recording | cycles.py |
| [scn_calls.py](scn_calls.py) | traffic for scenarios that have no test of their own | cycles.py |
| [scn_load.py](scn_load.py) | measures how long each program takes to load; `check` builds every program and scenario and finds two CRC users, code in the data region, open drain on `uo_out` and mixed clocks | cycles.py, `make check`, docs workflow |
| [test_index.py](test_index.py) | writes the [index of every test file](../docs/test_index.md) from [test_files.txt](../docs/ci/test_files.txt); `--check` fails if a test file has no line, `--fetch` reads the times from CI | `make check`, docs workflow |
| [tutorial_check.py](tutorial_check.py) | runs the [ISA tutorial](../docs/03_isa.md#14-write-your-own-program) and the [first program](../template/README.md#first-program-in-15-minutes) as printed and compares the output | `make check` |
| [margin.py](margin.py) | finds how far a partner's timing may drift | `make margin` |

## Power

| Script | What it does | Called by |
|---|---|---|
| [power_scn.py](power_scn.py) | records each workload and groups scenarios with like activity | `make power-replay`, power workflow |
| [pwr_rec.py](pwr_rec.py) | records the host bytes and pads of a workload | power_scn.py |
| [pwr_calls.py](pwr_calls.py) | long traffic for the workloads | power_scn.py |
| [vcd_window.py](vcd_window.py) | cuts the measured window out of a waveform | `make power-vcd`, power workflow |
| [power_sta.sh](power_sta.sh) | computes power at three corners from one waveform | power workflow |
| [power.tcl](power.tcl) | the OpenSTA commands for one corner | power_sta.sh |
| [power_table.py](power_table.py) | turns the power reports into a table and checks them | power workflow |
| [pwr_doc.py](pwr_doc.py) | writes the table per scenario in [power](../docs/17_power.md) | by hand |

## Area, layout and program sizes

| Script | What it does | Called by |
|---|---|---|
| [area.py](area.py) | cell count per module, before layout | `make area` |
| [layout_map.py](layout_map.py) | draws the layout picture with the outline of each block | by hand |
| [isa_card.py](isa_card.py) | draws the printable instruction card | `make check`, docs workflow |
| [program_sizes.py](program_sizes.py) | size and load time of every program | `make check`, docs workflow |

## Records of the AI-assisted work

| Script | What it does | Called by |
|---|---|---|
| [claude_logs.py](claude_logs.py) | finds the session logs of this project on the computer it runs on | prompt_list.py, ai_tokens.py |
| [ai_tokens.py](ai_tokens.py) | counts the tokens per model for [AI usage](../docs/20_ai_usage.md) | by hand |
| [ai_usage.py](ai_usage.py) | counts the tokens per project stage | by hand |
| [prompt_list.py](prompt_list.py) | writes the list of prompts | by hand |
