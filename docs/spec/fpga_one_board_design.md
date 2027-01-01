# FPGA prototype on one board: design note

One Nexys Video holds two Cleos, A and B, and everything they talk to. What it replaces: the version for two boards, kept at the
tag `fpga-two-boards-final`. How to use it: [fpga/steps.md](../../fpga/steps.md). Decision: D658.

| Part | Choice | Why |
|---|---|---|
| Cleo | two copies of `src/`, unchanged, SRAM as block RAM with a proof of equality | the design that is being shown |
| Hosts | one microcoded player per Cleo; its program is made from `host/jspe.py` | the same bytes the demo board's microcontroller sends |
| Wires A to B | ten, inside, with pull-up behaviour and a detector for two drivers | no cables; a clash shows as an error |
| Clock of B | 50.000 or 48.000 MHz | exact for the audio codec |
| Clock of A | 49.902 or 48.026 MHz, second MMCM | never in step with B, so every phase between the two occurs |
| Console | 64 KB text ring, read over JTAG through AMD's JTAG-to-AXI; USB-UART as an extra | one cable carries programming, console and captures |
| Remote run | a bit in the console's control register, set by the script: switches, BTNC and USB-UART input are ignored, demos D1, D8 and D9 end without typing | the board may stand in a lab that is only reached over SSH |
| Recorder | one ILA per Cleo, 12 named probes, stored on a change: 32 768 samples of A, 65 536 of B | the capture replays in the reference simulator, and D3 fits from its first step to its end |
| Middle of a demo | the control register holds a start time for the recorders | the middle of D8's tone, which is too long to record from the start |
| First self-test | waits up to 15 s for the script | the recorders are ready before it starts |
| Length of texts | D3 ends with 16 words, D12 is D3 with 1000 | one recording holds D3; D12 fills every queue that nobody empties |
| Simulation | the netlist Vivado writes for the block design, with models of AMD's IPs, in Verilator, with the ROMs and times of the board | the diagram itself is tested, without Vivado; a shorter text in the simulation would hide a full queue |

Limits
- The links between A and B stay inside the FPGA; only the parts on the board are on real pads.
- One crystal and one supply serve both Cleos.
- AMD's models are ours: JTAG, ILA and clock wizard are only proven by a run on the board.
