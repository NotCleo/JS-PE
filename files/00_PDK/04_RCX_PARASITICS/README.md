# 00 PDK / extraction rules

[Root README](../../../README.md) · [files/](../../README.md) · [00_PDK](../README.md)

Wire resistance and capacitance model for parasitic extraction.

**Tool:** OpenRCX

| file | what it is | in repo or link | size |
|---|---|---|---|
| `rcx_nom.rules` | OpenRCX pattern rules, nominal corner; the CMOS5L file is a symlink to this one (PDK commit e73adb4) | in repo: [IHP_rcx_patterns.rules](IHP_rcx_patterns.rules), copy of [IHP-Open-PDK `ihp-sg13g2/libs.tech/librelane/openrcx/IHP_rcx_patterns.rules`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13g2/libs.tech/librelane/openrcx/IHP_rcx_patterns.rules) | 50.3 kB |
| `rcx_min.rules` | minimum-corner rules | no file: the flow extracts only the `nom` corner | – |
| `rcx_max.rules` | maximum-corner rules | no file: the flow extracts only the `nom` corner | – |

The PDK files in this folder are unchanged copies from IHP-Open-PDK (Apache-2.0).
