# 28 LVS and netlist-to-RTL equivalence

[Root README](../../README.md) · [files/](../README.md) · previous: [27_PHYSICAL_VERIFICATION_DRC](../27_PHYSICAL_VERIFICATION_DRC/README.md) · next: [29_TT_PRECHECK](../29_TT_PRECHECK/README.md)

- Shows that the layout equals the netlist, and that the netlist equals the RTL.
- Layout against netlist: the circuits match.
- Netlist against RTL: 2 691 output and next-state functions and 18 reset functions proven equal.
- The proof was tested with 20 planted netlist errors and found all 20.
- Tool: Magic and netgen; Yosys and ABC `cec`.

| File | What it is | Where | Size |
|---|---|---|---|
| [netgen_lvs.rpt](reports/68-netgen-lvs.lvs.netgen.rpt) | LVS report | here | 77.9 kB |
| [lvs.netgen.json](reports/68-netgen-lvs.lvs.netgen.json) | LVS result as JSON | here | 21.5 kB |
| [lvs_script.lvs](reports/68-netgen-lvs.lvs_script.lvs) | netgen input script | here | 1.4 kB |
| [netgen-lvs.log](reports/68-netgen-lvs.netgen-lvs.log) | netgen log | here | 20.4 kB |
| `top.extracted.spice` | SPICE netlist extracted from the layout | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/52278803811/artifacts/18049176748) | 5.7 MB |
| [spiceextraction.log](reports/66-magic-spiceextraction.magic-spiceextraction.log) | extraction log | here | 16.6 kB |
| [eqy_rtl_vs_final_pnl.rpt](../../docs/08_verification.md#12-netlist-equivalence) | equivalence result (yosys + ABC, not eqy), [neteq run](https://github.com/NotCleo/JS-PE/actions/runs/52238815277) | repository | 109.2 kB |
| [neteq.py](../../scripts/neteq.py) | netlist-to-RTL proof script | repository | 16.5 kB |
| [neteq.yaml](../../.github/workflows/neteq.yaml) | CI workflow of the proof | repository | 3.7 kB |
| [equiv.sby](../../formal/equiv.sby) | RTL against a tagged RTL, `make equiv REF=<tag>` | repository | 210 B |
| [fv_equiv.v](../../formal/fv_equiv.v) | equivalence miter | repository | 709 B |
| [equiv_ties.txt](../../formal/equiv_ties.txt) | nets tied for that check | repository | 811 B |
| [equiv.py](../../scripts/equiv.py) | runner of that check | repository | 5.0 kB |
