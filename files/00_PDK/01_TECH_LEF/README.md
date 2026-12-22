# 00 PDK / technology and abstract views

[Root README](../../../README.md) · [files/](../../README.md) · [00_PDK](../README.md)

Layer, via and cell geometry that placement and routing read. The PDK reaches the SRAM views through a symlink from `ihp-sg13cmos5l` to `ihp-sg13g2`.

**Tool:** IHP-Open-PDK, ciel

| file | what it is | in repo or link | size |
|---|---|---|---|
| `tech.tlef` | IHP SG13CMOS5L technology LEF: layers, vias, rules (PDK commit e73adb4) | in repo: [sg13cmos5l_tech.lef](sg13cmos5l_tech.lef), copy of [IHP-Open-PDK `ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef/sg13cmos5l_tech.lef`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef/sg13cmos5l_tech.lef) | 21.5 kB |
| `stdcells.lef` | standard-cell LEF, all `sg13cmos5l` cells (PDK commit e73adb4) | Not copied: 190.0 kB, too large for the repo: [IHP-Open-PDK `ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef/sg13cmos5l_stdcell.lef`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef/sg13cmos5l_stdcell.lef) | 190.0 kB |
| `macros.lef` | LEF of the 512x16 SRAM macro (PDK commit e73adb4) | in repo: [RM_IHPSG13_1P_512x16_c2_bm_bist.lef](RM_IHPSG13_1P_512x16_c2_bm_bist.lef), copy of [IHP-Open-PDK `ihp-sg13g2/libs.ref/sg13g2_sram/lef/RM_IHPSG13_1P_512x16_c2_bm_bist.lef`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13g2/libs.ref/sg13g2_sram/lef/RM_IHPSG13_1P_512x16_c2_bm_bist.lef) | 74.0 kB |
| `merged.nom.lef` | IHP SG13CMOS5L tech + cell LEF (PDK commit e73adb4); this flow reads the two separately and writes no merged file | in repo: [sg13cmos5l_tech.lef](sg13cmos5l_tech.lef), copy of [IHP-Open-PDK `ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef/sg13cmos5l_tech.lef`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef/sg13cmos5l_tech.lef)<br>Not copied: 190.0 kB, too large for the repo: [IHP-Open-PDK `ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef/sg13cmos5l_stdcell.lef`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef/sg13cmos5l_stdcell.lef) | 21.5 kB<br>190.0 kB |
| `tracks.info` | routing track pitch and offset per layer, PDK default | in repo: [tracks.info](tracks.info), copy of [IHP-Open-PDK `ihp-sg13cmos5l/libs.tech/librelane/sg13cmos5l_stdcell/tracks.info`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.tech/librelane/sg13cmos5l_stdcell/tracks.info) | 188 B |
| `config.tracks` | routing tracks as this run used them | in repo: [reports/13-openroad-floorplan.config.tracks](reports/13-openroad-floorplan.config.tracks), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/13-openroad-floorplan/config.tracks` | 380 B |

The PDK files in this folder are unchanged copies from IHP-Open-PDK (Apache-2.0).
