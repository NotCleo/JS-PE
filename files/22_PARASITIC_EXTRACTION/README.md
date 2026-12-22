# 22 Parasitic extraction

[Root README](../../README.md) · [files/](../README.md) · previous: [21_FILLER_DECAP_INSERTION](../21_FILLER_DECAP_INSERTION/README.md) · next: [23_STA_POST_PNR](../23_STA_POST_PNR/README.md)

Extracts wire resistance and capacitance of the routed layout, one `nom` corner.

**Tool:** OpenRCX (in OpenROAD)

| file | what it is | in repo or link | size |
|---|---|---|---|
| `top_nom.spef` | parasitics, nominal corner | Not copied: 34.4 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/55-openroad-rcx/nom/tt_um_notcleo_jspe.nom.spef` | 34.4 MB |
| `top_min.spef` | parasitics, minimum corner | no file: the flow extracts only the `nom` corner | – |
| `top_max.spef` | parasitics, maximum corner | no file: the flow extracts only the `nom` corner | – |
| `rcx.log` | extraction log | in repo: [reports/55-openroad-rcx.rcx.log](reports/55-openroad-rcx.rcx.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/55-openroad-rcx/nom/rcx.log` | 4.6 kB |
