# 28 LVS and netlist-to-RTL equivalence

**Tool:** Magic extraction + netgen (LVS); yosys + ABC `cec` (equivalence)

## Inputs

- Extracted SPICE and the final powered netlist (LVS); final netlist and `src/` (equivalence)

## Outputs

- netgen: circuits match uniquely
- Netlist = RTL, all output and next-state functions, neteq run [49625708540](https://github.com/NotCleo/JS-PE/actions/runs/49625708540), [docs/NETLIST_EQUIV.md](../../docs/NETLIST_EQUIV.md)

## Template files

| Template file | Here |
|---|---|
| `eqy_rtl_vs_final_pnl.rpt` | [docs/NETLIST_EQUIV.md](../../docs/NETLIST_EQUIV.md) (yosys + ABC, not eqy) |
| `netgen_lvs.rpt` | [reports/67-netgen-lvs.lvs.netgen.rpt](reports/67-netgen-lvs.lvs.netgen.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/67-netgen-lvs/reports/lvs.netgen.rpt`) |
| `top.extracted.spice` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/65-magic-spiceextraction/tt_um_notcleo_jspe.spice` |

## Files in the repository

- [docs/NETLIST_EQUIV.md](../../docs/NETLIST_EQUIV.md)
- [scripts/neteq.py](../../scripts/neteq.py)
- [.github/workflows/neteq.yaml](../../.github/workflows/neteq.yaml)
- [formal/equiv.sby](../../formal/equiv.sby): RTL against a tagged RTL, `make equiv REF=<tag>`
- [formal/fv_equiv.v](../../formal/fv_equiv.v)
- [formal/equiv_ties.txt](../../formal/equiv_ties.txt)
- [scripts/equiv.py](../../scripts/equiv.py)

## More reports from run 49389605957

- [reports/65-magic-spiceextraction.magic-spiceextraction.log](reports/65-magic-spiceextraction.magic-spiceextraction.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/65-magic-spiceextraction/magic-spiceextraction.log
- [reports/67-netgen-lvs.lvs_script.lvs](reports/67-netgen-lvs.lvs_script.lvs): CI artifact: 49389605957 / GDS_logs/runs/wokwi/67-netgen-lvs/lvs_script.lvs
- [reports/67-netgen-lvs.netgen-lvs.log](reports/67-netgen-lvs.netgen-lvs.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/67-netgen-lvs/netgen-lvs.log

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/65-magic-spiceextraction/tt_um_notcleo_jspe.spice` (5.7 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/67-netgen-lvs/reports/lvs.netgen.json` (21.5 kB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/pnl/tt_um_notcleo_jspe.pnl.v` (9.4 MB)
