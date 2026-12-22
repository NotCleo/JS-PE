# 28 LVS and netlist-to-RTL equivalence

[Root README](../../README.md) · [files/](../README.md) · previous: [27_PHYSICAL_VERIFICATION_DRC](../27_PHYSICAL_VERIFICATION_DRC/README.md) · next: [29_TT_PRECHECK](../29_TT_PRECHECK/README.md)

Layout equals netlist (netgen: circuits match uniquely) and netlist equals RTL on all outputs and next-state functions: 2 691 output and next-state functions and 18 reset functions proven, 20 of 20 planted netlist errors caught. Final neteq run on `50c9b86`: [50610219945](https://github.com/NotCleo/JS-PE/actions/runs/50610219945), on the Gate 2 netlist; LVS also clean in gds [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595).

**Tool:** Magic extraction + netgen; yosys + ABC `cec`

| file | what it is | in repo or link | size |
|---|---|---|---|
| `netgen_lvs.rpt` | LVS report | in repo: [reports/67-netgen-lvs.lvs.netgen.rpt](reports/67-netgen-lvs.lvs.netgen.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/67-netgen-lvs/reports/lvs.netgen.rpt` | 77.9 kB |
| `lvs.netgen.json` | LVS result as JSON | in repo: [reports/67-netgen-lvs.lvs.netgen.json](reports/67-netgen-lvs.lvs.netgen.json), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/67-netgen-lvs/reports/lvs.netgen.json` | 21.5 kB |
| `lvs_script.lvs` | netgen input script | in repo: [reports/67-netgen-lvs.lvs_script.lvs](reports/67-netgen-lvs.lvs_script.lvs), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/67-netgen-lvs/lvs_script.lvs` | 1.4 kB |
| `netgen-lvs.log` | netgen log | in repo: [reports/67-netgen-lvs.netgen-lvs.log](reports/67-netgen-lvs.netgen-lvs.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/67-netgen-lvs/netgen-lvs.log` | 20.4 kB |
| `top.extracted.spice` | SPICE netlist extracted from the layout | Not copied: 5.7 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/65-magic-spiceextraction/tt_um_notcleo_jspe.spice` | 5.7 MB |
| `spiceextraction.log` | extraction log | in repo: [reports/65-magic-spiceextraction.magic-spiceextraction.log](reports/65-magic-spiceextraction.magic-spiceextraction.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/65-magic-spiceextraction/magic-spiceextraction.log` | 16.6 kB |
| `eqy_rtl_vs_final_pnl.rpt` | equivalence result (yosys + ABC, not eqy), neteq run [49625708540](https://github.com/NotCleo/JS-PE/actions/runs/49625708540) | in repo: [docs/NETLIST_EQUIV.md](../../docs/NETLIST_EQUIV.md) | 3.6 kB |
| `neteq.py` | netlist-to-RTL proof script | in repo: [scripts/neteq.py](../../scripts/neteq.py) | 16.5 kB |
| `neteq.yaml` | CI workflow of the proof | in repo: [.github/workflows/neteq.yaml](../../.github/workflows/neteq.yaml) | 2.4 kB |
| `equiv.sby` | RTL against a tagged RTL, `make equiv REF=<tag>` | in repo: [formal/equiv.sby](../../formal/equiv.sby) | 210 B |
| `fv_equiv.v` | equivalence miter | in repo: [formal/fv_equiv.v](../../formal/fv_equiv.v) | 709 B |
| `equiv_ties.txt` | nets tied for that check | in repo: [formal/equiv_ties.txt](../../formal/equiv_ties.txt) | 811 B |
| `equiv.py` | runner of that check | in repo: [scripts/equiv.py](../../scripts/equiv.py) | 5.0 kB |
