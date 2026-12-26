# 22 Parasitic extraction

[Root README](../../README.md) · [files/](../README.md) · previous: [21_FILLER_DECAP_INSERTION](../21_FILLER_DECAP_INSERTION/README.md) · next: [23_STA_POST_PNR](../23_STA_POST_PNR/README.md)

- Computes the resistance and capacitance of the finished wires, for one nominal corner.
- Tool: OpenRCX in OpenROAD.

| File | What it is | Where | Size |
|---|---|---|---|
| `top_nom.spef` | parasitics, nominal corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 34.4 MB |
| `top_min.spef` | parasitics, minimum corner: the flow extracts only the `nom` corner | no file |  |
| `top_max.spef` | parasitics, maximum corner: the flow extracts only the `nom` corner | no file |  |
| [rcx.log](reports/55-openroad-rcx.rcx.log) | extraction log | here | 4.6 kB |
