# 00 PDK / signoff decks

[Root README](../../../README.md) · [files/](../../README.md) · [00_PDK](../README.md)

Rule decks and tool setup for DRC, extraction and LVS.

**Tool:** KLayout, Magic, netgen

| file | what it is | in repo or link | size |
|---|---|---|---|
| `klayout_drc.lydrc` | top KLayout DRC deck for CMOS5L; it loads the rule files of the PDK's `rule_decks` folder | in repo: [ihp-sg13cmos5l.drc](ihp-sg13cmos5l.drc), copy of [IHP-Open-PDK `ihp-sg13cmos5l/libs.tech/klayout/tech/drc/ihp-sg13cmos5l.drc`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.tech/klayout/tech/drc/ihp-sg13cmos5l.drc) | 17.2 kB |
| `klayout_fill.lydrc` | metal fill deck | no file: the flow runs no metal fill | – |
| `magicrc` | Magic startup file for this PDK | in repo: [ihp-sg13cmos5l.magicrc](ihp-sg13cmos5l.magicrc), copy of [IHP-Open-PDK `ihp-sg13cmos5l/libs.tech/magic/ihp-sg13cmos5l.magicrc`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.tech/magic/ihp-sg13cmos5l.magicrc) | 2.0 kB |
| `magic.tech` | Magic technology file | in repo: [ihp-sg13cmos5l.tech](ihp-sg13cmos5l.tech), copy of [IHP-Open-PDK `ihp-sg13cmos5l/libs.tech/magic/ihp-sg13cmos5l.tech`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.tech/magic/ihp-sg13cmos5l.tech) | 18.9 kB |
| `netgen_setup.tcl` | netgen LVS setup | in repo: [ihp-sg13cmos5l_setup.tcl](ihp-sg13cmos5l_setup.tcl), copy of [IHP-Open-PDK `ihp-sg13cmos5l/libs.tech/netgen/ihp-sg13cmos5l_setup.tcl`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13cmos5l/libs.tech/netgen/ihp-sg13cmos5l_setup.tcl) | 11.7 kB |

The PDK files in this folder are unchanged copies from IHP-Open-PDK (Apache-2.0).
