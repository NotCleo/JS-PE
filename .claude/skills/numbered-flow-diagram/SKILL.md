---
name: numbered-flow-diagram
description: Draw numbered flow diagrams (UML communication diagrams): blocks, color-coded arrows with numbered step badges, a legend and a step list, as light and dark SVGs for READMEs. Use for protocol flows, driver stacks, setup sequences, verification pipelines.
---

# Numbered flow diagram

Formal name: UML communication diagram (formerly collaboration diagram): participants as blocks, links as arrows, numbered messages giving the order.

## Tooling
Use diagrams/gen (dg.py primitives, frame.py chip frame, protocols.py, concepts.py, verif.py). Never hand-edit SVG. Run `python3 diagrams/gen/run.py diagrams` and require 0 warnings (text overflow and legend width are measured with Inter metrics). Render with `rsvg-convert -z 2` into diagrams/build/png/ (gitignored) and look at every PNG, light and dark, before committing.

## Anatomy (all five, every time)
1. Blocks: rounded rects, title 14 px medium + up to 3 subtitle lines 12 px. Real names: module, file, pin, tool.
2. Containers: dashed rounded rects for boundaries (chip, board, host, "simulation on your PC", CI run). Label where no arrow passes.
3. Arrows: orthogonal paths, never through a block or a label; both heads for a bidirectional wire.
4. Step badges: orange circle r=10, white number, above horizontal segments, left of vertical ones, `on` the line when tight; steps inside a block in its top-left corner. Numbered in time order: setup, then operation.
5. Legend row, then the step list: badge | From → To | what happens, grouped by phase; a Note group for limits and simulation-only status.

## Colors by meaning
Paths: control/clock/config = amber dashed; outgoing data/request = purple; returning data/reply = green; memory/DMA/files = pink; line signals = gray dashed.
Blocks: Cleo or the device under test = blue; under test (driver, SoC) = purple; host, PC, tools = gray; external parts you add = coral dashed; memory and artefacts = amber; independent reference or third-party software = teal; absent part = no fill, dashed gray.
Unused paths stay drawn at opacity 0.2 so a family shares one skeleton.

## Layout
Same family = same coordinates. Host/PC top-left, external device top-right, chip below; verification pipelines left to right with the verdict at the right. 760-960 px wide. Two font weights, sentence case, nothing under 11 px. No overlaps between badges, labels and boxes.

## Accuracy
Every name and number from the repo (PINS.md, PROGRAMS.md, program headers, ARCHITECTURE.md, HOST_INTERFACE.md, VERIFICATION.md and its linked reports). Missing value = leave it out. Simulation-only = say so.

## Checklist
Both themes rendered and viewed; every badge in the step list and on the drawing (`python3 diagrams/gen/check.py diagrams` exits 0); legend matches the kinds used; no arrow crosses a block; sources listed in DIAGRAMS.md.
