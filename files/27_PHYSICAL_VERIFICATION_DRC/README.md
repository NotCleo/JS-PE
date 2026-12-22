# 27 Design rule check

[Root README](../../README.md) · [files/](../README.md) · previous: [26_GDS_STREAMOUT_AND_FILL](../26_GDS_STREAMOUT_AND_FILL/README.md) · next: [28_LVS_AND_FINAL_LEC](../28_LVS_AND_FINAL_LEC/README.md)

All rule counts are 0; the Tiny Tapeout precheck runs KLayout DRC again (step 29). Also 0 in the final run on `50c9b86`: gds [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595).

**Tool:** KLayout with the CMOS5L deck

| file | what it is | in repo or link | size |
|---|---|---|---|
| `klayout_drc.rpt` | violation count per rule | in repo: [reports/63-klayout-drc.drc.klayout.json](reports/63-klayout-drc.drc.klayout.json), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/63-klayout-drc/reports/drc.klayout.json` | 8.1 kB |
| `drc.klayout.lyrdb` | KLayout report database | in repo: [reports/63-klayout-drc.drc.klayout.lyrdb](reports/63-klayout-drc.drc.klayout.lyrdb), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/63-klayout-drc/reports/drc.klayout.lyrdb` | 66.0 kB |
| `klayout-drc.log` | DRC log | in repo: [reports/63-klayout-drc.klayout-drc.log](reports/63-klayout-drc.klayout-drc.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/63-klayout-drc/klayout-drc.log` | 63.3 kB |
| `magic_drc.rpt` | Magic DRC | no file: not run (`RUN_MAGIC_DRC` 0) | – |
| `post_gds_antenna.rpt` | antenna check on the GDS | no file: not run; antennas are checked after routing (step 20) | – |
| `config.json` | DRC switches | in repo: [src/config.json](../../src/config.json) | 6.3 kB |
