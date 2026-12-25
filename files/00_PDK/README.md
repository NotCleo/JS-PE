# 00 PDK and libraries

[Root README](../../README.md) · [files/](../README.md) · next: [01_SOURCE_FILES](../01_SOURCE_FILES/README.md)

- The process files that every later step reads: technology, timing, layout and rules.
- All of them come from one version of the IHP PDK, and the links point to that version.
- Tool: ciel, which installs the PDK.

| File | What it is | Where | Size |
|---|---|---|---|
| [01_TECH_LEF/](01_TECH_LEF/README.md) | technology and abstract LEF, routing tracks | here |  |
| [02_LIBERTY/](02_LIBERTY/README.md) | timing libraries | here |  |
| [03_SPICE_GDS/](03_SPICE_GDS/README.md) | cell and SRAM layout and netlists | here |  |
| [04_RCX_PARASITICS/](04_RCX_PARASITICS/README.md) | extraction rules | here |  |
| [05_SIGNOFF_DECKS/](05_SIGNOFF_DECKS/README.md) | DRC, extraction and LVS setup | here |  |
| [pdk.json](reports/pdk.json) | PDK and flow version recorded by the run | here | 180 B |
| [config.json](../../src/config.json) | `MACROS` names the SRAM views the flow loads | repository | 6.3 kB |
| [RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v](../../src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v) | SRAM black box for lint and synthesis | repository | 919 B |
| [RM_IHPSG13_1P_512x16_c2_bm_bist.v](../../test/ihp_sram/RM_IHPSG13_1P_512x16_c2_bm_bist.v) | SRAM simulation wrapper model | repository | 7.5 kB |
| [RM_IHPSG13_1P_core_behavioral_bm_bist.v](../../test/ihp_sram/RM_IHPSG13_1P_core_behavioral_bm_bist.v) | SRAM simulation core model | repository | 4.3 kB |
