# Cleo: a programmable protocol emulator

Skeleton. Numbers are filled in after content freeze, only from [LOG_INDEX.md](LOG_INDEX.md).

## What Cleo is

Intent: say in plain words what the chip does and how a user reprograms it for a new protocol.

## Why

Intent: explain why running protocols that were not designed in is the goal, and what that ruled out.

## Architecture

Intent: show the engines, shared memory, pin plane and host link, and why timing is predictable ([ARCHITECTURE.md](ARCHITECTURE.md)).

## ISA

Intent: show the few ideas a program author needs, with one short example ([ISA_REFERENCE.md](ISA_REFERENCE.md)).

## Verification evidence

Intent: state what was proven, simulated and checked at gate level, each claim traced to a run in [LOG_INDEX.md](LOG_INDEX.md).

## Interop

Intent: show that software we did not write talks to our programs, and where that testing stops ([INTEROP.md](INTEROP.md)).

## Ethernet RX

Intent: explain why receive needed hardware when the other protocols are programs, and how it was tested.

## Decisions that failed

Intent: report what was tried and dropped, the evidence that killed it, and what was kept instead ([DECISIONS.md](DECISIONS.md)).

### Prefetcher

Intent: what the branch-target prefetcher was meant to fix and why it was removed.

### Floorplan

Intent: why moving the memory macro was tried and why sign-off rejected it.

### Flow experiments

Intent: which tool settings were tried for timing and area, and why the shipped settings won.

## AI usage

Intent: say which work AI did, how it was checked, and what the human decided ([AI_USAGE.md](AI_USAGE.md)).

## Limits

Intent: list plainly what is untested, simulation-only or unfinished.
