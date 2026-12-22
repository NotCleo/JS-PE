# 29 Tiny Tapeout precheck

[Root README](../../README.md) · [files/](../README.md) · previous: [28_LVS_AND_FINAL_LEC](../28_LVS_AND_FINAL_LEC/README.md)

The submission checks of Tiny Tapeout: all 10 pass. The precheck also passes in the final run on `50c9b86`: gds [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595).

**Tool:** Tiny Tapeout precheck action (KLayout, Magic, netlist and pin checks)

| file | what it is | in repo or link | size |
|---|---|---|---|
| `results.md` | check table | in repo: [reports/results.md](reports/results.md), copy of artifact [precheck_reports](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811309575) `results.md` | 459 B |
| `results.xml` | check results as XML | in repo: [reports/results.xml](reports/results.xml), copy of artifact [precheck_reports](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811309575) `results.xml` | 632 B |
| `drc_sg13cmos5l.xml` | KLayout DRC report | in repo: [reports/drc_sg13cmos5l.xml](reports/drc_sg13cmos5l.xml), copy of artifact [precheck_reports](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811309575) `drc_sg13cmos5l.xml` | 66.8 kB |
| `drc_pin_label.xml` | pin label DRC report | in repo: [reports/drc_pin_label.xml](reports/drc_pin_label.xml), copy of artifact [precheck_reports](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811309575) `drc_pin_label.xml` | 4.1 kB |
| `drc_zero_area.xml` | zero-area polygon report | in repo: [reports/drc_zero_area.xml](reports/drc_zero_area.xml), copy of artifact [precheck_reports](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811309575) `drc_zero_area.xml` | 447 B |
| `commit_id.json` | commit of the checked submission | in repo: [reports/commit_id.json](reports/commit_id.json), copy of artifact [tt_submission](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16812628613) `tt_submission/commit_id.json` | 223 B |
| `info.yaml` | project description that is checked | in repo: [info.yaml](../../info.yaml) | 2.5 kB |
| `info.md` | datasheet page | in repo: [docs/info.md](../../docs/info.md) | 5.4 kB |
| `gds.yaml` | CI workflow with the precheck job | in repo: [.github/workflows/gds.yaml](../../.github/workflows/gds.yaml) | 3.5 kB |
