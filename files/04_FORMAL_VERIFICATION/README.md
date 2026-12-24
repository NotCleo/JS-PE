# 04 Formal property checks

[Root README](../../README.md) · [files/](../README.md) · previous: [03_FUNCTIONAL_VERIFICATION](../03_FUNCTIONAL_VERIFICATION/README.md) · next: [05_CONSTRAINTS](../05_CONSTRAINTS/README.md)

Proves properties of each block for all inputs (verify workflow, `make formal B=<block>`; not part of the GDS run).

**Tool:** SymbiYosys (yosys)

**Run:** `make formal B=arb T="prove cover"` (about 2 s; without `T` the command also rewrites `formal/RESULTS.md`) proves the arbiter's properties and reaches its covers; the 15 block names are in [VERIFICATION section 6](../../docs/VERIFICATION.md#6-how-to-rerun).

| file | what it is | in repo or link | size |
|---|---|---|---|
| `BMC_PROOFS/` | proof scripts and results | in repo: [BMC_PROOFS/README.md](BMC_PROOFS/README.md) | – |
| `PROPERTIES/` | assertions and mutants | in repo: [PROPERTIES/README.md](PROPERTIES/README.md) | – |
| `PLAN.md` | formal plan | in repo: [formal/PLAN.md](../../formal/PLAN.md) | 9.5 kB |
| `equiv_ties.txt` | nets tied for the equivalence check | in repo: [formal/equiv_ties.txt](../../formal/equiv_ties.txt) | 811 B |
| `formal_summary.py` | writes `formal/RESULTS.md` | in repo: [scripts/formal_summary.py](../../scripts/formal_summary.py) | 6.3 kB |
| `verify.yaml` | CI workflow of the proofs | in repo: [.github/workflows/verify.yaml](../../.github/workflows/verify.yaml) | 5.4 kB |
