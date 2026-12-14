# @ID@ design note (pool row @ROW@: @PROTO@)

Required (FLEXIBILITY_TRIAL.md, fixed): @REQUIRED@

Checked by: @CHECKED@

## Wire format
From the specification, with section numbers: levels, idle state, bit order, timing limits and tolerances.

## Pins and engines
Pads used, push-pull or open-drain, which engine does what.

## Program
Words, clk per bit, how each timing limit is met (`.deadline`, `.assume`), host byte format.

## Tests
- ISS: sw/tests/test_trial_@ID@.py, partner model from the specification.
- RTL: test/test_trial_@ID@.py, lockstep with the ISS.
- Criterion 5: @CHECK5@

## Open points and external parts
Anything not met, with its cause (a FAIL is reported as it is).
