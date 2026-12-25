# 00 PDK / technology and abstract views

[Root README](../../../README.md) · [files/](../../README.md) · [00_PDK](../README.md)

- Sizes and rules of layers, vias and cells, read by placement and routing.
- Tool: IHP-Open-PDK, installed by ciel.
- The PDK files here are unchanged copies from IHP-Open-PDK, under Apache-2.0.

| File | What it is | Where | Size |
|---|---|---|---|
| [tech.tlef](sg13cmos5l_tech.lef) | IHP SG13CMOS5L technology LEF: layers, vias, rules | here | 21.5 kB |
| [stdcells.lef](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef/sg13cmos5l_stdcell.lef) | standard-cell LEF, all `sg13cmos5l` cells | PDK | 190.0 kB |
| [macros.lef](RM_IHPSG13_1P_512x16_c2_bm_bist.lef) | LEF of the 512x16 SRAM macro | here | 74.0 kB |
| [merged.nom.lef](sg13cmos5l_tech.lef) | technology and cell LEF, which this flow reads as two files | here, PDK | 21.5 kB; 190.0 kB |
| [tracks.info](tracks.info) | routing track pitch and offset per layer, PDK default | here | 188 B |
| [config.tracks](reports/13-openroad-floorplan.config.tracks) | routing tracks as this run used them | here | 380 B |
