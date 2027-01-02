from dg import D
from build import save


def architecture():
    # blocks and wires as instantiated in src/tt_um_notcleo_jspe.v and src/jspe_engine.v
    d = D(960, "Cleo architecture: blocks and connections of the RTL",
          "Pin plane, host link, FIFOs, arbiter, SRAM, feeder, four engines, shared flags and LFSR, Ethernet receiver")
    # ports
    for x, w, t in ((44, 80, "ui_in[7:0]"), (132, 88, "uio_in[7:0]"), (596, 126, "uio_out, uio_oe"), (740, 104, "uo_out[7:0]")):
        d.box(x, 24, w, 30, t, role="host", tsize=12, rx=6)
    d.box(278, 24, 100, 30, "clk, rst_n", role="host", tsize=12, rx=6)
    d.box(392, 24, 100, 30, "ena (unused)", role="ghost", dashed=True, tsize=12, rx=6)
    d.container(16, 82, 854, 756, "", dashed=False)
    d.text(262, 99, "Cleo", 13, bold=True, color="text")
    d.text(300, 99, "tt_um_notcleo_jspe, Tiny Tapeout 8x4 tiles")
    # pin plane
    d.container(32, 114, 824, 100, "", role="board")
    d.text(262, 131, "Pin plane", 13, bold=True, color="text")
    d.text(330, 131, "jspe_pins")
    d.box(44, 146, 176, 54, "Input sync", ["2 flip-flops, 16 inputs"], role="cleo")
    d.box(262, 146, 140, 54, "Input filter", ["3 samples, per pin"], role="cleo")
    d.box(440, 146, 118, 54, "Pad control", ["owner, mode, on"], role="cleo")
    d.box(596, 146, 248, 54, "Output routing", ["one owner engine per pad, flip-flops"], role="cleo")
    # left column
    d.box(40, 312, 170, 74, "Host link", ["jspe_link", "commands, registers"], role="cleo")
    d.box(40, 432, 170, 58, "FIFOs x8", ["jspe_fifo, 4 deep"], role="cleo")
    d.box(40, 536, 170, 58, "Memory feeder", ["jspe_feed"], role="cleo")
    d.box(40, 640, 170, 88, "Arbiter + slot map", ["jspe_arb, 4 time slots", "free slot: host leg"], role="cleo")
    d.box(40, 768, 170, 58, "SRAM 512 x 16", ["jspe_mem"], role="mem")
    # engines
    d.container(284, 312, 356, 214, "Four engines", role="board", sub="jspe_engine x4")
    for e in range(4):
        d.box(292 + 86 * e, 346, 82, 168, "E%d" % e, ["Sequencer", "Timer", "Shifter", "ALU", "Logical pins"], role="cleo", ssize=11.5)
    # right column
    d.box(698, 312, 140, 58, "Flags G0 to G7", ["jspe_sig, shared"], role="cleo")
    d.box(698, 420, 140, 58, "LFSR, 32 bit", ["jspe_lfsr, shared"], role="cleo")
    d.container(690, 536, 156, 206, "Ethernet RX", role="board")
    d.box(698, 568, 140, 54, "Edge sampler", ["jspe_eth_smp"], role="cleo")
    d.box(698, 664, 140, 68, "Receiver", ["jspe_eth_rx: DPLL,", "SFD, CRC-32, ring"], role="cleo")
    d.box(895, 574, 62, 42, "RXD", ["uio_in[2]"], role="host", tsize=12, ssize=11, rx=6)

    # pins
    d.arrow([(84, 54), (84, 144)], "ret", badges=[(17, 0, "right", 0.17)])
    d.arrow([(176, 54), (176, 144)], "ret", badges=[(17, 0, "right", 0.17)])
    d.arrow([(220, 173), (260, 173)], "ret", badges=[(18, 0, "up", 0.45)])
    d.arrow([(332, 200), (332, 310)], "ret", badges=[(19, 0, "on", 0.12)])
    d.arrow([(620, 312), (620, 202)], "ret", badges=[(20, 0, "on", 0.14)])
    d.arrow([(558, 173), (594, 173)], "ctl", badges=[(21, 0, "up", 0.45)])
    d.arrow([(659, 146), (659, 56)], "ret", badges=[(22, 0, "right", 0.83)])
    d.arrow([(792, 146), (792, 56)], "ret", badges=[(22, 0, "right", 0.83)])
    d.arrow([(70, 200), (70, 310)], "ret", badges=[(1, 0, "on", 0.5)])
    d.arrow([(104, 312), (104, 246), (740, 246), (740, 202)], "ret", badges=[(2, 1, "on", 0.05)])
    # host link: control
    d.arrow([(138, 312), (138, 264), (499, 264), (499, 202)], "ctl", badges=[(6, 1, "on", 0.21)])
    d.arrow([(172, 312), (172, 282), (767, 282), (767, 310)], "ctl", both=True, badges=[(15, 1, "on", 0.36)])
    d.arrow([(212, 338), (282, 338)], "ctl", both=True, badges=[(7, 0, "up", 0.5)])
    d.arrow([(210, 372), (252, 372), (252, 754), (720, 754), (720, 734)], "ctl", badges=[(6, 2, "on", 0.32)])
    d.arrow([(252, 552), (212, 552)], "ctl")
    d.arrow([(252, 714), (212, 714)], "ctl", badges=[(6, 0, "on", 0.0)])
    # memory
    d.arrow([(210, 356), (232, 356), (232, 656), (212, 656)], "mem", badges=[(3, 1, "on", 0.83)])
    d.arrow([(100, 728), (100, 766)], "mem", badges=[(4, 0, "left", 0.5)])
    d.arrow([(210, 808), (780, 808), (780, 734)], "mem", badges=[(5, 0, "on", 0.62)])
    d.arrow([(430, 808), (430, 528)], "mem", badges=[(5, 0, "on", 0.6)])
    d.arrow([(40, 797), (28, 797), (28, 349), (38, 349)], "mem", badges=[(5, 1, "on", 0.78)])
    d.arrow([(28, 565), (38, 565)], "mem")
    d.arrow([(340, 528), (340, 678), (212, 678)], "mem", both=True, badges=[(8, 0, "on", 0.35)])
    d.arrow([(125, 594), (125, 638)], "mem", both=True, badges=[(13, 0, "left", 0.5)])
    d.arrow([(696, 696), (212, 696)], "mem", both=True, badges=[(26, 0, "on", 0.3)])
    # data
    d.arrow([(84, 386), (84, 430)], "out", badges=[(9, 0, "left", 0.5)])
    d.arrow([(160, 430), (160, 388)], "out", badges=[(11, 0, "left", 0.5)])
    d.arrow([(212, 461), (282, 461)], "out", both=True, badges=[(10, 0, "up", 0.8)])
    d.arrow([(125, 536), (125, 492)], "out", badges=[(12, 0, "left", 0.5)])
    d.arrow([(642, 341), (696, 341)], "ctl", both=True, badges=[(14, 0, "up", 0.24)])
    d.arrow([(642, 449), (696, 449)], "out", both=True, badges=[(16, 0, "up", 0.24)])
    # Ethernet
    d.arrow([(895, 595), (840, 595)], "ret", badges=[(23, 0, "on", 0.23)])
    d.arrow([(767, 622), (767, 662)], "ret", badges=[(24, 0, "left", 0.5)])
    d.arrow([(200, 200), (200, 228), (680, 228), (680, 682), (696, 682)], "ret", badges=[(25, 2, "on", 0.62)])
    d.arrow([(838, 698), (856, 698), (856, 341), (840, 341)], "ctl", badges=[(27, 1, "on", 0.48)])

    # what a line carries
    for x, y, t, a in ((78, 234, "commands", "start"), (150, 239, "replies, ready", "start"), (400, 257, "pad settings", "start"), (400, 275, "flags", "start"), (340, 300, "16 levels", "start"),
                       (604, 300, "levels, enables", "end"), (92, 409, "in", "start"), (168, 409, "out", "start"), (247, 352, "run, stop", "middle"), (231, 475, "bytes", "middle"),
                       (660, 355, "flags", "middle"), (660, 463, "bits", "middle"), (348, 614, "request, grant", "start"), (438, 596, "read data, 16 bit", "start"),
                       (560, 687, "frames", "start"), (108, 753, "address, data", "start"), (330, 745, "settings", "start")):
        d.text(x, y, t, 11, a, color="muted")
    d.legend(866, [("ret", "Pins"), ("out", "Data"), ("ctl", "Control, flags"), ("mem", "Memory port"), ("badge", "Step"),
                   ("role:cleo", "Logic"), ("role:mem", "Memory"), ("role:host", "Chip pins")], gap=26)
    d.text(30, 894, "Notation: jspe_... is the Verilog module; x4 and x8 are copies; two arrow heads mean both directions.", 12)
    d.text(30, 912, "The small grey text says what a line carries. The number on a line is its row in the list below.", 12)
    d.steps(954, [
        ("Program load", [
            (1, "Input sync → Host link", "H_RX = ui_in[3]: the host's command bytes; not filtered"),
            (2, "Host link → Output routing", "H_TX = uo_out[4] and H_RDY = uo_out[5]: replies and ready, always driven"),
            (3, "Host link → Arbiter", "Program words and memory reads on the host leg: only in a clock no engine uses"),
            (4, "Arbiter → SRAM", "One access per clock: enable, write, address, data"),
            (5, "SRAM → readers", "The same 16 read wires go to the engines, the host link, the feeder and the Ethernet receiver"),
            (6, "Host link → registers", "Pad control and filter, slot map, feeder and Ethernet RX registers")]),
        ("Run", [
            (7, "Host link ↔ Engines", "Run, stop, step, reset and one injected instruction; state and program counter back"),
            (8, "Engines ↔ Arbiter", "Request, address and store data; grant back in the engine's own slot"),
            (9, "Host link → FIFOs", "Bytes for a program, into the RX FIFO of one engine"),
            (10, "FIFOs ↔ Engines", "Each engine reads its own RX FIFO and writes its own TX FIFO"),
            (11, "FIFOs → Host link", "Bytes and events from the four TX FIFOs, sent to the host"),
            (12, "Feeder → FIFOs", "Bytes from memory into one engine's RX FIFO, without the host"),
            (13, "Feeder ↔ Arbiter", "One read per 16-bit word, last on the host leg: link first, then Ethernet RX, then feeder"),
            (14, "Engines ↔ Flags", "Any engine sets or clears a flag, all engines see it"),
            (15, "Host link ↔ Flags", "The host reads and writes the same eight flags"),
            (16, "Engines ↔ LFSR", "One shared 32-bit LFSR for CRCs: bits in, value out")]),
        ("Pin I/O", [
            (17, "Pads → Input sync", "All 16 inputs go through two flip-flops"),
            (18, "Input sync → Input filter", "A 3-sample filter the host switches on per pin"),
            (19, "Input filter → Engines", "The 16 levels go to every engine; each one selects its four logical pins"),
            (20, "Engines → Output routing", "Value and output enable of the 4 x 4 logical pins"),
            (21, "Pad control → Output routing", "Per pad: owner engine and pin, inverted, open-drain, on"),
            (22, "Output routing → Pads", "Registered uo_out, uio_out and uio_oe")]),
        ("Ethernet RX", [
            (23, "RXD → Edge sampler", "uio_in[2] straight from the pad, sampled at the falling clock edge"),
            (24, "Edge sampler → Receiver", "First of two samples per clock"),
            (25, "Input sync → Receiver", "Second sample: the same pin after the synchronizer, rising clock edge"),
            (26, "Receiver ↔ Arbiter", "Frame words and status into a ring in the SRAM, after the link on the host leg"),
            (27, "Receiver → Flags", "Sets a flag when a frame is stored")]),
        ("Note", [
            ("i", "Not drawn", "clk goes to every block, rst_n (synchronized in the top) to the control logic; the host link can also read all 16 pin levels; the "
             "feeder sets a flag when it is done; the receiver can take TXP as its input for a loopback test"),
            ("i", "Build option", "JSPE_MEM_FLOP replaces the SRAM by 128 x 16 flip-flops")])], col1=214)
    save(d, "01_concepts", "architecture", sources="src/tt_um_notcleo_jspe.v; src/jspe_engine.v; src/jspe_pins.v; src/jspe_arb.v; "
         "src/jspe_link.v; src/jspe_feed.v; src/jspe_eth_rx.v; docs/02_architecture.md")
