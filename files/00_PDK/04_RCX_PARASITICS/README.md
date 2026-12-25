# 00 PDK / extraction rules

[Root README](../../../README.md) · [files/](../../README.md) · [00_PDK](../README.md)

- Resistance and capacitance of the wires, for parasitic extraction.
- Tool: OpenRCX.
- The PDK files here are unchanged copies from IHP-Open-PDK, under Apache-2.0.

| File | What it is | Where | Size |
|---|---|---|---|
| [rcx_nom.rules](IHP_rcx_patterns.rules) | OpenRCX rules, nominal corner | here | 50.3 kB |
| `rcx_min.rules` | minimum-corner rules: the flow extracts only the `nom` corner | no file |  |
| `rcx_max.rules` | maximum-corner rules: the flow extracts only the `nom` corner | no file |  |
