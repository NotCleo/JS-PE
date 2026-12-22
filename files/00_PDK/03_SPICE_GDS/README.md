# 00 PDK / layout and SPICE views

[Root README](../../../README.md) · [files/](../../README.md) · [00_PDK](../README.md)

Cell and SRAM layout for streamout and transistor netlists for LVS. The PDK reaches the SRAM views through a symlink from `ihp-sg13cmos5l` to `ihp-sg13g2`.

**Tool:** IHP-Open-PDK, ciel

| file | what it is | in repo or link | size |
|---|---|---|---|
| `stdcells.gds` | standard-cell layout (PDK commit e73adb4) | Not copied: 626.7 kB, too large for the repo: [IHP-Open-PDK `ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/gds/sg13cmos5l_stdcell.gds`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/gds/sg13cmos5l_stdcell.gds) | 626.7 kB |
| `stdcells.spice` | standard-cell SPICE netlists (PDK commit e73adb4) | in repo: [sg13cmos5l_stdcell.spice](sg13cmos5l_stdcell.spice), copy of [IHP-Open-PDK `ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/spice/sg13cmos5l_stdcell.spice`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/spice/sg13cmos5l_stdcell.spice) | 119.0 kB |
| `macros.gds` | SRAM macro layout (PDK commit e73adb4) | Not copied: 466.7 kB, too large for the repo: [IHP-Open-PDK `ihp-sg13g2/libs.ref/sg13g2_sram/gds/RM_IHPSG13_1P_512x16_c2_bm_bist.gds`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13g2/libs.ref/sg13g2_sram/gds/RM_IHPSG13_1P_512x16_c2_bm_bist.gds) | 466.7 kB |
| `macros.spice` | SRAM macro netlist in CDL (PDK commit e73adb4) | in repo: [RM_IHPSG13_1P_512x16_c2_bm_bist.cdl](RM_IHPSG13_1P_512x16_c2_bm_bist.cdl), copy of [IHP-Open-PDK `ihp-sg13g2/libs.ref/sg13g2_sram/cdl/RM_IHPSG13_1P_512x16_c2_bm_bist.cdl`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13g2/libs.ref/sg13g2_sram/cdl/RM_IHPSG13_1P_512x16_c2_bm_bist.cdl) | 404.0 kB |

The PDK files in this folder are unchanged copies from IHP-Open-PDK (Apache-2.0).
