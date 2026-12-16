# 06 Flow scripts and resolved settings

**Tool:** LibreLane 3.1.0rc1, run by the Tiny Tapeout `ttihp27a` GitHub action

## Inputs

- `src/`, `info.yaml`, Tiny Tapeout DEF template `tt_block_8x4_pgvdd.def`

## Outputs

- One folder per flow step in artifact `GDS_logs`; final metrics

## Template files

| Template file | Here |
|---|---|
| `02_verilator_lint.sh` | [reports/01-verilator-lint.commands.txt](reports/01-verilator-lint.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/01-verilator-lint/COMMANDS`) or `make lint` |
| `03_run_sim_cov.sh` | [Makefile](../../Makefile) (`make test`, `make cov`) |
| `04_symbiyosys_formal.sh` | [Makefile](../../Makefile) (`make formal B=<block>`) |
| `07_yosys_synth.tcl` | [reports/06-yosys-synthesis.commands.txt](reports/06-yosys-synthesis.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/06-yosys-synthesis/COMMANDS`) |
| `08_eqy_rtl_vs_synth.sh` | not run after synthesis; the final netlist is compared in step 28 |
| `09_fault_dft_scan.sh` | skipped: step not in this flow |
| `10_atalanta_atpg.sh` | skipped: step not in this flow |
| `11_sta_post_dft.tcl` | skipped: step not in this flow |
| `12_openroad_floorplan.tcl` | [reports/13-openroad-floorplan.commands.txt](reports/13-openroad-floorplan.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/13-openroad-floorplan/COMMANDS`) |
| `13_openroad_tap_endcap.tcl` | [reports/19-openroad-tapendcapinsertion.commands.txt](reports/19-openroad-tapendcapinsertion.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/19-openroad-tapendcapinsertion/COMMANDS`) |
| `14_openroad_io_place.tcl` | [reports/27-odb-applydeftemplate.commands.txt](reports/27-odb-applydeftemplate.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/27-odb-applydeftemplate/COMMANDS`) |
| `15_openroad_macro_place.tcl` | [reports/17-odb-manualmacroplacement.commands.txt](reports/17-odb-manualmacroplacement.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/17-odb-manualmacroplacement/COMMANDS`) |
| `16_openroad_pdn.tcl` | [reports/21-openroad-generatepdn.commands.txt](reports/21-openroad-generatepdn.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/21-openroad-generatepdn/COMMANDS`) |
| `17_openroad_global_place.tcl` | [reports/28-openroad-globalplacement.commands.txt](reports/28-openroad-globalplacement.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/28-openroad-globalplacement/COMMANDS`) |
| `18_openroad_resizer_pre_cts.tcl` | [reports/32-openroad-repairdesignpostgpl.commands.txt](reports/32-openroad-repairdesignpostgpl.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/32-openroad-repairdesignpostgpl/COMMANDS`) |
| `19_openroad_detailed_place.tcl` | [reports/34-openroad-detailedplacement.commands.txt](reports/34-openroad-detailedplacement.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/34-openroad-detailedplacement/COMMANDS`) |
| `20_openroad_cts.tcl` | [reports/35-openroad-cts.commands.txt](reports/35-openroad-cts.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/35-openroad-cts/COMMANDS`) |
| `21_eqy_synth_vs_cts.sh` | skipped: step not in this flow |
| `22_openroad_resizer_post_cts.tcl` | [reports/37-openroad-resizertimingpostcts.commands.txt](reports/37-openroad-resizertimingpostcts.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/37-openroad-resizertimingpostcts/COMMANDS`) |
| `23_openroad_global_route.tcl` | [reports/39-openroad-globalrouting.commands.txt](reports/39-openroad-globalrouting.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/39-openroad-globalrouting/COMMANDS`) |
| `24_openroad_detailed_route.tcl` | [reports/45-openroad-detailedrouting.commands.txt](reports/45-openroad-detailedrouting.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/45-openroad-detailedrouting/COMMANDS`) |
| `25_openroad_antenna_repair.tcl` | [reports/43-openroad-repairantennas.1-openroad-diodeinsertion.commands.txt](reports/43-openroad-repairantennas.1-openroad-diodeinsertion.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/43-openroad-repairantennas/1-openroad-diodeinsertion/COMMANDS`) [reports/43-openroad-repairantennas.2-openroad-checkantennas.commands.txt](reports/43-openroad-repairantennas.2-openroad-checkantennas.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/43-openroad-repairantennas/2-openroad-checkantennas/COMMANDS`) |
| `26_openroad_fill_decap.tcl` | [reports/53-openroad-fillinsertion.commands.txt](reports/53-openroad-fillinsertion.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/53-openroad-fillinsertion/COMMANDS`) |
| `27_openrcx_extract.tcl` | [reports/55-openroad-rcx.commands.txt](reports/55-openroad-rcx.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/55-openroad-rcx/COMMANDS`) |
| `28_sta_post_pnr.tcl` | [reports/56-openroad-stapostpnr.commands.txt](reports/56-openroad-stapostpnr.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/COMMANDS`) |
| `29_iverilog_gls_scan.sh` | [scripts/gl_all.py](../../scripts/gl_all.py) (gate level; no scan) |
| `30_opensta_pdnsim_power.tcl` | [reports/57-openroad-irdropreport.commands.txt](reports/57-openroad-irdropreport.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/57-openroad-irdropreport/COMMANDS`) [scripts/power.tcl](../../scripts/power.tcl) |
| `31_magic_klayout_gds.tcl` | [reports/58-magic-streamout.commands.txt](reports/58-magic-streamout.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/58-magic-streamout/COMMANDS`) [reports/59-klayout-streamout.commands.txt](reports/59-klayout-streamout.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/59-klayout-streamout/COMMANDS`) |
| `32_magic_klayout_drc.tcl` | [reports/63-klayout-drc.commands.txt](reports/63-klayout-drc.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/63-klayout-drc/COMMANDS`) (Magic DRC off) |
| `33_netgen_eqy_signoff.tcl` | [reports/65-magic-spiceextraction.commands.txt](reports/65-magic-spiceextraction.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/65-magic-spiceextraction/COMMANDS`) [reports/67-netgen-lvs.commands.txt](reports/67-netgen-lvs.commands.txt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/67-netgen-lvs/COMMANDS`) [scripts/neteq.py](../../scripts/neteq.py) |
| `config.json` | [src/config.json](../../src/config.json) |
| `run_librelane.py` | [.github/workflows/gds.yaml](../../.github/workflows/gds.yaml) (the Tiny Tapeout action runs LibreLane) |

## Files in the repository

- [.github/workflows/gds.yaml](../../.github/workflows/gds.yaml): the run: gds, precheck, viewer, gate-level shards
- [src/config.json](../../src/config.json)
- [src/pdn_cfg.tcl](../../src/pdn_cfg.tcl): power grid script
- [Makefile](../../Makefile): local targets; no local layout run is used

## More reports from run 49389605957

- [reports/resolved.json](reports/resolved.json): CI artifact: 49389605957 / GDS_logs/runs/wokwi/resolved.json
- [reports/flow.log](reports/flow.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/flow.log
- [reports/warning.log](reports/warning.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/warning.log
- [reports/metrics.json](reports/metrics.json): CI artifact: 49389605957 / GDS_logs/runs/wokwi/final/metrics.json
- [reports/metrics.csv](reports/metrics.csv): CI artifact: 49389605957 / tt_submission/tt_submission/stats/metrics.csv

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/metrics.csv` (11.3 kB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `tt_submission/tt_submission/resolved.json` (24.5 kB)
