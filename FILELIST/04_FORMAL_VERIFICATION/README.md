# 04 Formal property checks

**Tool:** SymbiYosys (yosys)

## Inputs

- RTL in `src/` and the property files in `formal/`

## Outputs

- Proofs per block: [formal/RESULTS.md](../../formal/RESULTS.md); plan: [formal/PLAN.md](../../formal/PLAN.md)

## Subfolders

- [BMC_PROOFS](BMC_PROOFS/README.md)
- [PROPERTIES](PROPERTIES/README.md)

## Files in the repository

- [formal/PLAN.md](../../formal/PLAN.md)
- [formal/equiv_ties.txt](../../formal/equiv_ties.txt)
- [scripts/formal_summary.py](../../scripts/formal_summary.py)
- [.github/workflows/verify.yaml](../../.github/workflows/verify.yaml)

## Notes

- `make formal B=<block>`. Not an output of the GDS run (verify workflow).
