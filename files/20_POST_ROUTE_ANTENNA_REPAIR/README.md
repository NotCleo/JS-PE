# 20 Antenna check and repair

[Root README](../../README.md) · [files/](../README.md) · previous: [19_DETAILED_ROUTING](../19_DETAILED_ROUTING/README.md) · next: [21_FILLER_DECAP_INSERTION](../21_FILLER_DECAP_INSERTION/README.md)

- Finds long wires that could damage a transistor gate during manufacturing, and adds diodes.
- Result: 6 diodes, and no antenna violations after detailed routing.
- Tool: OpenROAD `check_antennas`.

| File | What it is | Where | Size |
|---|---|---|---|
| [post_drt_antenna.rpt](reports/48-openroad-checkantennas-1.antenna_summary.rpt) | antenna summary after detailed routing | here | 518 B |
| [post_drt_antenna_detail.rpt](reports/48-openroad-checkantennas-1.antenna.rpt) | antenna detail after detailed routing | here | 80 B |
| [pre_repair_antenna.rpt](reports/40-openroad-checkantennas.antenna_summary.rpt) | antenna summary before repair | here | 1.5 kB |
| [post_repair_antenna.rpt](reports/43-openroad-repairantennaspostgrt.antenna_summary.rpt) | antenna summary after diode insertion | here | 518 B |
| [diodeinsertion.log](reports/43-openroad-repairantennaspostgrt.openroad-grtantennarepair.log) | diode insertion log | here | 12.3 kB |
| `top.antenna.def` | layout with diodes (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/52278803811/artifacts/18049176748) | 6.7 MB |
| `top.antenna.odb` | layout with diodes (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/52278803811/artifacts/18049176748) | 26.1 MB |
