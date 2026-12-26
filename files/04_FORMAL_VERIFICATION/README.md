# 04 Formal property checks

[Root README](../../README.md) · [files/](../README.md) · previous: [03_FUNCTIONAL_VERIFICATION](../03_FUNCTIONAL_VERIFICATION/README.md) · next: [05_CONSTRAINTS](../05_CONSTRAINTS/README.md)

- Proofs that hold for every input of a block. A simulation tries only some.
- The guide to these files is [formal/README.md](../../formal/README.md).
- Tool: SymbiYosys with Yosys.
- Run: `make formal B=arb T="prove cover"`, about 2 seconds.

| File | What it is | Where | Size |
|---|---|---|---|
| [BMC_PROOFS/](BMC_PROOFS/README.md) | proof scripts and results | here |  |
| [PROPERTIES/](PROPERTIES/README.md) | assertions and mutants | here |  |
| [PLAN.md](../../formal/PLAN.md) | formal plan | repository | 9.5 kB |
| [equiv_ties.txt](../../formal/equiv_ties.txt) | nets tied for the equivalence check | repository | 811 B |
| [formal_summary.py](../../scripts/formal_summary.py) | writes `formal/RESULTS.md` | repository | 6.3 kB |
| [verify.yaml](../../.github/workflows/verify.yaml) | CI workflow of the proofs | repository | 5.4 kB |
