# 00 PDK and libraries

[Root README](../../README.md) · [files/](../README.md) · next: [01_SOURCE_FILES](../01_SOURCE_FILES/README.md)

The IHP SG13 CMOS5L files every later step reads, at ciel version `e73adb4045731ddec21634146d536380057f6a26`.

**Tool:** ciel (PDK manager)

| file | what it is | in repo or link | size |
|---|---|---|---|
| `01_TECH_LEF/` | technology and abstract LEF, routing tracks | in repo: [01_TECH_LEF/README.md](01_TECH_LEF/README.md) | – |
| `02_LIBERTY/` | timing libraries | in repo: [02_LIBERTY/README.md](02_LIBERTY/README.md) | – |
| `03_SPICE_GDS/` | cell and SRAM layout and netlists | in repo: [03_SPICE_GDS/README.md](03_SPICE_GDS/README.md) | – |
| `04_RCX_PARASITICS/` | extraction rules | in repo: [04_RCX_PARASITICS/README.md](04_RCX_PARASITICS/README.md) | – |
| `05_SIGNOFF_DECKS/` | DRC, extraction and LVS setup | in repo: [05_SIGNOFF_DECKS/README.md](05_SIGNOFF_DECKS/README.md) | – |
| `pdk.json` | PDK and flow version recorded by the run | in repo: [reports/pdk.json](reports/pdk.json), copy of artifact [tt_submission](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16812628613) `tt_submission/pdk.json` | 180 B |
| `config.json` | `MACROS` names the SRAM views the flow loads | in repo: [src/config.json](../../src/config.json) | 6.3 kB |
| `RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v` | SRAM black box for lint and synthesis | in repo: [src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v](../../src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v) | 919 B |
| `RM_IHPSG13_1P_512x16_c2_bm_bist.v` | SRAM simulation wrapper model | in repo: [test/ihp_sram/RM_IHPSG13_1P_512x16_c2_bm_bist.v](../../test/ihp_sram/RM_IHPSG13_1P_512x16_c2_bm_bist.v) | 7.5 kB |
| `RM_IHPSG13_1P_core_behavioral_bm_bist.v` | SRAM simulation core model | in repo: [test/ihp_sram/RM_IHPSG13_1P_core_behavioral_bm_bist.v](../../test/ihp_sram/RM_IHPSG13_1P_core_behavioral_bm_bist.v) | 4.3 kB |
