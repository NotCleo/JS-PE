# 00 PDK and libraries

**Tool:** ciel (PDK manager); files used by every later step

## Inputs

- IHP SG13 CMOS5L open PDK, `ihp-sg13cmos5l`, ciel version `e73adb4045731ddec21634146d536380057f6a26`
- Standard cells `sg13cmos5l_stdcell`; SRAM macro `RM_IHPSG13_1P_512x16_c2_bm_bist` (GDS, LEF, CDL, three timing corners)

## Outputs

- Liberty, LEF, GDS, Verilog models and DRC / LVS decks read by the steps below (not stored in this repository)

## Subfolders

- [01_TECH_LEF](01_TECH_LEF/README.md)
- [02_LIBERTY](02_LIBERTY/README.md)
- [03_SPICE_GDS](03_SPICE_GDS/README.md)
- [04_RCX_PARASITICS](04_RCX_PARASITICS/README.md)
- [05_SIGNOFF_DECKS](05_SIGNOFF_DECKS/README.md)

## Files in the repository

- [src/config.json](../../src/config.json): `MACROS` names the SRAM views
- [src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v](../../src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v): black box of the SRAM for lint and synthesis
- [test/ihp_sram/RM_IHPSG13_1P_512x16_c2_bm_bist.v](../../test/ihp_sram/RM_IHPSG13_1P_512x16_c2_bm_bist.v): SRAM simulation model
- [test/ihp_sram/RM_IHPSG13_1P_core_behavioral_bm_bist.v](../../test/ihp_sram/RM_IHPSG13_1P_core_behavioral_bm_bist.v): SRAM simulation model

## More reports from run 49389605957

- [reports/pdk.json](reports/pdk.json): CI artifact: 49389605957 / tt_submission/tt_submission/pdk.json
