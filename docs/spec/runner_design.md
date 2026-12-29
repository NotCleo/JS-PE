# One entry point: cleo.sh

A single script at the root of the repository for everything a user can do with it, from the first check to a layout on a fork.

- It calls the `make` targets and scripts that exist. It has no test, build or proof of its own.
- The three setups are the Docker image, GitHub Codespaces and native Ubuntu 24.04.

## Two ways to use it

| Way | How |
|---|---|
| edit | remove the `#` in front of a line of the TASKS block, set the variables below it, run `./cleo.sh` |
| command line | `./cleo.sh <task> [NAME=value ...]`, `./cleo.sh list`, `./cleo.sh help <task>` |

- The TASKS lines are the only list of tasks: `list` and `help` read them from the file, so they cannot differ.
- `help <task>` goes through the task without running anything, so it prints the real commands.

## What a task prints

1. What it does, which files it takes, the expected time.
2. For each step: the command, the result to expect, its output, the time it took.
3. One last line: `PASS`, `FAIL` or `NOT RUN`, the task and its time. After `FAIL`: the step, what to check, and section 11 of the guide.

- `NOT RUN` is for a tool or board that is missing, and for the tasks that only explain steps in CI. It is never counted as a pass.
- Exit status: 0 for PASS and for an explanation, 1 for FAIL, 2 for NOT RUN or a wrong command.

## Which tests belong to a program

- [scripts/program_tests.py](../../scripts/program_tests.py) reads them from the family tables of [protocols](../protocols.md#3-families), so there is no second list.
- A program made with `new_protocol.py` has the test files of its name.
- Proof blocks: the ones every program passes through, plus LFSR, ALU, shifter and shared flags when the listing uses them.

## Choices

| Choice | Reason |
|---|---|
| `BACKEND=rtl` is the default and runs the simulator first, then the RTL | both belong to a full run; `BACKEND=iss` is the quick one |
| `formal/RESULTS.md` is put back after a proof if it had no changes before | a user's check should not leave changed files; the results stay in `build/formal/` |
| `LOCK=<file>` is empty by default | heavy steps of several shells can wait for each other when the user wants it |
| CI runs it in the image, in the docs workflow, on every push | the quick tasks take about a minute there |
