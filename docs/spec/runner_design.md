# One entry point: cleo.sh

A single script at the root of the repository for everything a user can do with it, from a machine without any tool to a layout on a fork.

- It calls the `make` targets and scripts that exist. It has no test, build or proof of its own.
- [cleo.sh](../../cleo.sh) holds the tasks and settings, [cleo_lib.sh](../../scripts/cleo_lib.sh) the output, logs and stopping, [cleo_setup.sh](../../scripts/cleo_setup.sh) the installation.
- [entry_points.md](entry_points.md) lists every script, make target and workflow with its task.
- [tools/setup.conf](../../tools/setup.conf) is the only place with versions, addresses and package names. The scripts read it and name none.

## Two ways to use it

| Way | How |
|---|---|
| command line | `./cleo.sh <task> [<task> ...] [NAME=value ...] [flags]`, `./cleo.sh list`, `./cleo.sh help <task>` |
| edit | remove the `#` in front of a line of the TASKS block, set the variables below it, run `./cleo.sh` |

- The TASKS lines are the only list of tasks: `list`, `help` and the check for missing tools read them from the file, so they cannot differ.
- `help <task>` goes through the task without running anything, so it prints the real commands.

## What a task prints

1. What it does, which settings it takes, the expected time.
2. For each step: the command, the result to expect, its output, the time it took.
3. One last line: `PASS`, `FAIL` or `NOT RUN`, the task and its time. After `FAIL`: the command, the log, what to check, and section 11 of the guide.
4. After more than one task: a table.

`NOT RUN` is for a tool or board that is missing, and for the tasks that only explain steps in CI. It is never counted as a pass.

| Exit status | Meaning |
|---|---|
| 0 | every task passed, or was an explanation |
| 1 | a task failed |
| 2 | something was not run: setup is missing, a tool or board is missing, or the command line is wrong |
| 130, 143 | stopped by Ctrl-C, or by a TERM signal |

## Setup

- Every task names what it needs in its TASKS line. Before it starts, the script checks these parts; what is missing is listed, with the question "Set up now? [Y/n]". Without a terminal it prints the command and ends with status 2.
- Parts are independent: `system`, `python`, `suite` and `sigrok` are the standard set; `docker`, `hardcaml`, `spice`, `micropython`, `board` and `github` are installed when a task asks for them, or with `--all`.

| Choice | Reason |
|---|---|
| Python is a pinned build in `.tools/python`, on every system | Ubuntu 22.04 has a Python that is too old for the packages, Fedora one that is too new for cocotb |
| Icarus, Verilator, Yosys and the solvers come from the pinned OSS CAD Suite in `.tools/`, on every system | the packages of Ubuntu 22.04 and Debian 12 are too old; one version everywhere gives one result |
| `sudo` is used only for the package manager, each command is shown and confirmed | nothing changes outside the repository without a question |
| Everything else goes to `.tools/` and `.venv/` | removing these two folders undoes it |
| Changes to groups, services and shell files are printed, never made | they are the user's |
| `pip` first runs without the user's settings, then with them | an index in a personal `pip.conf` that is not reachable stops an installation; a company may need its mirror. The hashes are checked either way |
| One setup at a time in a folder | two would write over each other |
| Downloads are checked by SHA-256, unpacked beside the target and moved when complete | an interrupted setup leaves nothing half done |
| An unknown system, or `--docker`, uses the image | the same tools without an installation |

## Which tests belong to a program

- [scripts/program_tests.py](../../scripts/program_tests.py) reads them from the family tables of [protocols](../05_protocols.md#3-families), so there is no second list.
- A program made with `new_protocol.py` has the test files of its name.
- Proof blocks: the ones every program passes through, plus LFSR, ALU, shifter and shared flags when the program uses them.

## Choices

| Choice | Reason |
|---|---|
| `BACKEND=rtl` is the default and runs the simulator first, then the RTL | both belong to a full run; `BACKEND=iss` is the quick one |
| `formal/RESULTS.md` is put back after a proof if it had no changes before | a user's check should not leave changed files; the results stay in `build/formal/` |
| parallel jobs: the CPUs, at most one per GB of memory after 2 GB for the system, at most 12 | a laptop stays usable; `--jobs N` overrides |
| each step runs in its own process group | Ctrl-C ends the simulators and solvers below it too |
| the scripts keep to bash 3.2 | macOS has no newer one |
| `LOCK=<file>` is empty by default | heavy steps of several shells can wait for each other when the user wants it |
