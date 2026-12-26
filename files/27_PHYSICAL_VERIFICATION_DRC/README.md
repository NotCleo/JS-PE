# 27 Design rule check

[Root README](../../README.md) · [files/](../README.md) · previous: [26_GDS_STREAMOUT_AND_FILL](../26_GDS_STREAMOUT_AND_FILL/README.md) · next: [28_LVS_AND_FINAL_LEC](../28_LVS_AND_FINAL_LEC/README.md)

- Checks the layout against the rules of the process.
- Result: 0 violations of every rule.
- Tool: KLayout with the CMOS5L rules. The precheck of step 29 runs it again.

| File | What it is | Where | Size |
|---|---|---|---|
| [klayout_drc.rpt](reports/63-klayout-drc.drc.klayout.json) | violation count per rule | here | 8.1 kB |
| [drc.klayout.lyrdb](reports/63-klayout-drc.drc.klayout.lyrdb) | KLayout report database | here | 66.0 kB |
| [klayout-drc.log](reports/63-klayout-drc.klayout-drc.log) | DRC log | here | 63.3 kB |
| `magic_drc.rpt` | Magic DRC: not run (`RUN_MAGIC_DRC` 0) | no file |  |
| `post_gds_antenna.rpt` | antenna check on the GDS: not run; antennas are checked after routing (step 20) | no file |  |
| [config.json](../../src/config.json) | clock, repair margins, die size, SRAM position, excluded cells | repository | 6.3 kB |
