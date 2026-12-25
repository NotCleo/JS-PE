# Miscellaneous

Notes that fit on no other page.

## Diagrams: how the set grew

The drawings are listed in [diagrams/README.md](../diagrams/README.md). This is how the set came about, in the order of the work.

- 21 December 2026: a first set of 26 was drawn: 9 concepts, 14 protocols and 3 uses.
- 21 December: every text and number of the concepts and protocols was compared with the program headers and the documents.
- 21 December: the 3 uses were replaced by application drawings: driver test, bus monitor, bridge, fault testing and scenario files.
- 21 December: one general drawing, how a protocol runs, covers every protocol that uses the chip in the usual way.
- 21 December: the bridges, the bus monitor, fault injection and data in memory got their own, because they use the chip differently.
- 21 December: 25 verification drawings were added, one per method, in batches of at most three.
- 21 December: reviews found wrong claims in some drawings of each batch, and those were corrected.
- 21 December: a script now compares each step list with the badges on the drawing.
- 22 December: the instruction formats were added, drawn from the ISA source.
- 23 December: the architecture, 10BASE-T in one picture, the layout map and the pin headers of the demo board were added.
- 24 December: the two uses that the competition describes were added: the emulated sensor and the controller that is loaded again.
- 24 December: 37 schematics, 39 wiring guides and 3 SPICE plots were added; the first two come from one table of external parts.
- 25 December: three software drawings were added: the toolchain, the host library and the steps of a new protocol.
- 25 December: the UART echo on the demo board and the Ethernet Pmod brought the numbered set to 68.
- 26 December: the folders got the numbers 01 to 09, one README lists every drawing, and `diagrams/template/` has a script for each kind.
- The wording is controller and target in every drawing.
- CI run ids come from one file, `diagrams/gen/runs.py`, and are never typed into a drawing.
- A drawing that shows something not run on hardware says so.
