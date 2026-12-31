from dg import D
from build import save

S = "05_software"
W = 960


def finish(d, legend, groups, name, bullets, sources):
    y = d.maxy + 30
    d.legend(y, legend, gap=26)
    d.steps(y + 46, groups)
    save(d, S, name, bullets=bullets, sources=sources)


def toolchain():
    d = D(W, "Toolchain: from a .s program to a checked image and its three users")
    d.container(20, 24, 920, 350, "On your PC", role="board")
    d.container(228, 58, 214, 298, "sw/jspe_asm.py", role="hostbox")
    d.container(706, 58, 220, 126, "sw/jspe_iss.py", role="chip")
    d.box(40, 84, 150, 84, "Programs .s", ["docs/spec/programs/,", "one or several"], role="mem")
    d.box(40, 196, 150, 84, "Options -D", ["-D CLK_HZ=50000000", "-D uart_rx.s:RXPIN=1"], role="host")
    d.box(246, 92, 178, 66, "Constants", [".equ, replaced by -D"], role="host")
    d.box(246, 182, 178, 66, "Encode", ["Labels, sw/isa_def.py"], role="host")
    d.box(246, 272, 178, 66, "Bound check", ["Every .deadline"], role="host")
    d.box(502, 84, 150, 76, "Image .bin", ["Words, registers,", "pads, start"], role="mem")
    d.box(502, 178, 150, 62, "Listing .lst", ["Bound of each path"], role="mem")
    d.box(502, 286, 150, 62, "Error", ["No file is written"], role="ghost", dashed=True)
    d.box(722, 98, 188, 70, "sw/jspe_lint.py", ["Read before write?"], role="cleo")
    d.box(722, 202, 188, 66, "RTL test", ["test/, cocotb"], role="cleo")
    d.box(722, 398, 188, 66, "Loader", ["host/jspe.py, on the RP2350"], role="host")
    d.arrow([(190, 112), (244, 112)], "mem", badges=[(1, 0, "up", 0.35)])
    d.arrow([(190, 238), (210, 238), (210, 138), (244, 138)], "ctl", badges=[(2, 1, "on", 0.5)])
    d.arrow([(335, 158), (335, 180)], "out", badges=[(3, 0, "right")])
    d.arrow([(335, 248), (335, 270)], "out", badges=[(4, 0, "right")])
    d.arrow([(424, 292), (472, 292), (472, 122), (500, 122)], "mem", badges=[(5, 1, "on", 0.25)])
    d.arrow([(472, 209), (500, 209)], "mem")
    d.arrow([(424, 324), (500, 324)], "ctl", badges=[(6, 0, "on", 0.63)])
    d.arrow([(652, 122), (720, 122)], "mem", badges=[(7, 0, "up", 0.55)])
    d.badge(738, 114, 8)
    d.arrow([(680, 122), (680, 235), (720, 235)], "mem", badges=[(9, 0, "on", 0.7)])
    d.arrow([(680, 235), (680, 431), (720, 431)], "mem", badges=[(10, 0, "on", 0.45)])
    finish(d, [("mem", "Files, image"), ("ctl", "Options, failure"), ("out", "Inside the assembler"), ("role:mem", "File"), ("role:host", "Tool"), ("role:cleo", "Simulated chip"), ("badge", "Step")],
           [("Assemble", [(1, ".s → assembler", "One or several programs become one image; labels are separate per file"),
                          (2, "-D → constants", "NAME=value replaces an .equ in every file, file.s:NAME=value in one file. CLK_HZ is the clock the chip will get"),
                          (3, "Constants → encode", "Labels are placed and each instruction is encoded with the tables generated from isa.yaml"),
                          (4, "Encode → bound check", "For each .deadline, the slowest path from one guard to the next, with the slowest memory timing of the slot map"),
                          (5, "Check → .bin and .lst", "All paths are in time: \"8 words, 1 engines, 1 deadlines ok\" for uart_tx.s. The .hex file holds the same words as text"),
                          (6, "Check → error", "One path can be late: the line, the deadline and the bound are printed, and nothing is written")]),
            ("Use the image", [(7, "Image → simulator", "The tests in sw/tests/ pass the assembled image to the simulator directly and check the pads against a partner model"),
                               (8, "Inside the simulator", "The lint watches the run: a register, shifter or LFSR that is read before anything wrote it is a warning, with JSPE_LINT=error a failure"),
                               (9, "Image → RTL test", "The records of the .bin go over the simulated host link and are read back; every pad is then compared with the simulator in every clock"),
                               (10, "Image → loader", "load() on the RP2350 replays the same records over the real link")]),
            ("Note", [("i", "Limits", "The bound check covers only paths that have a .deadline. The loader has run against models of the chip, not on hardware.")])],
           "s01_toolchain",
           ["Command: python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/uart_tx.s -o build/uart_tx",
            "The lint is part of the simulator, not a step before the assembler: it needs a running program."],
           "docs/22_software.md sections 2 and 3; docs/04_isa.md section 7; sw/jspe_asm.py; sw/jspe_iss.py; sw/jspe_lint.py; test/test_uart.py (Bench.load); host/jspe.py")


def host_stack():
    d = D(W, "Host stack: from the PC through the RP2350 to a device")
    d.container(20, 24, 188, 452, "PC", role="board")
    d.container(248, 24, 540, 452, "Tiny Tapeout demo board", role="board")
    d.container(264, 56, 206, 406, "RP2350", role="hostbox")
    d.container(586, 56, 186, 406, "Cleo", role="chip")
    d.box(36, 92, 156, 76, "Tests", ["sw/tests/, test/"], role="host")
    d.box(36, 198, 156, 76, "Simulator", ["sw/jspe_iss.py"], role="host")
    d.box(36, 304, 156, 144, "Assembler", ["sw/jspe_asm.py"], role="host")
    d.box(280, 92, 174, 76, "Your script", ["host/examples/ or", "scenario_board.py"], role="host")
    d.box(280, 198, 174, 76, "Layer module", ["uart_layers.py, eth.py,", "debug.py, ps2.py, ..."], role="host")
    d.box(280, 304, 174, 144, "host/jspe.py", ["sync, load,", "send, recv"], role="host")
    d.box(602, 92, 154, 76, "Pins", ["ui, uo, uio"], role="cleo")
    d.box(602, 198, 154, 76, "Engines 0 to 3", ["One program each"], role="cleo")
    d.box(602, 304, 154, 144, "Host link", ["FIFOs, registers,", "program memory"], role="cleo")
    d.box(844, 82, 96, 96, "Device", ["External"], role="dev")
    d.arrow([(114, 304), (114, 276)], "mem", badges=[(1, 0, "left")])
    d.arrow([(114, 198), (114, 170)], "ret", badges=[(2, 0, "left")])
    d.arrow([(192, 376), (278, 376)], "mem", badges=[(3, 0, "up")])
    for a, b in ((168, 196), (274, 302)):
        d.arrow([(330, a), (330, b)], "out", badges=[(6, 0, "left")] if a == 168 else [])
        d.arrow([(404, b + 2), (404, a + 2)], "ret", badges=[(13, 0, "right")] if a == 168 else [])
    for y, kind, name in ((324, "out", "H_RX  ui[3]"), (368, "ret", "H_TX  uo[4]"), (412, "ctl", "H_RDY  uo[5]")):
        d.arrow([(454, y), (600, y)] if kind == "out" else [(602, y), (456, y)], kind,
                badges={"out": [(4, 0, "on", 0.3), (7, 0, "on", 0.6)], "ret": [(12, 0, "on", 0.4), (5, 0, "on", 0.7)], "ctl": [(8, 0, "on", 0.55)]}[kind])
        d.text(528, y + 21, name, 12, anchor="middle")
    for a, b in ((304, 276), (198, 170)):
        d.arrow([(650, a), (650, b)], "out", badges=[(9, 0, "left")] if a == 304 else [])
        d.arrow([(708, b - 2), (708, a - 2)], "ret")
    d.arrow([(756, 130), (842, 130)], "line", both=True, badges=[(10, 0, "up", 0.55), (11, 0, "down", 0.55)])
    finish(d, [("mem", "Image file"), ("out", "Data out"), ("ret", "Data back"), ("ctl", "Control"), ("line", "Protocol pins"), ("role:host", "Software"), ("role:cleo", "Chip"), ("badge", "Step")],
           [("On the PC", [(1, "Assembler → simulator", "The image runs in the simulator first"),
                           (2, "Simulator → tests", "Pads, streams and events are checked against models of the device"),
                           (3, "Assembler → jspe.py", "The .bin file is copied to the board, for example with mpremote")]),
            ("Start", [(4, "jspe.py → host link", "sync() finds the link, load() stops the old program, writes registers, pads and program words, and starts the engines"),
                       (5, "Host link → jspe.py", "The ID 0x4A10 as the answer to sync(), and every program word read back before the start")]),
            ("Run", [(6, "Script → layer → jspe.py", "The layer module turns a request, for example a Modbus frame, into the bytes its program expects"),
                     (7, "jspe.py → host link", "send(engine, data): the stream is selected, then the bytes follow"),
                     (8, "Host link → RP2350", "H_RDY high = wait: the RX FIFO of the selected stream is nearly full. The UART stops by itself, on its CTS input"),
                     (9, "Host link → engine → pins", "The program takes a byte from its FIFO and drives the pins at the times of the protocol"),
                     (10, "Pins → device", "The protocol itself, at 3.3 V; some protocols need parts in between (07_wiring.md)"),
                     (11, "Device → pins → engine", "The program reads the answer and puts bytes and events into its TX FIFO"),
                     (12, "Host link → jspe.py", "Bytes and events of all engines share H_TX, marked with the engine number"),
                     (13, "jspe.py → layer → script", "recv(engine) returns the bytes; the layer module turns them into fields or messages")]),
            ("Note", [("i", "Status", "Not run on hardware: the chip is not made yet. host/jspe.py runs against the simulator in the tests."),
                      ("i", "Without a layer", "UART, for example, needs none: the script sends the text itself.")])],
           "s02_host_stack",
           ["Host link pins on the board: H_RX = GPIO20, H_TX = GPIO37, H_RDY = GPIO38, UART1 of the RP2350.",
            "scenario_board.py runs a plan written on the PC by host/scenario.py; it has not run on hardware."],
           "docs/22_software.md sections 5 and 6; docs/03_architecture.md section 10; host/jspe.py; host/uart_layers.py; host/scenario_board.py")


def new_protocol():
    d = D(W, "New protocol: from the template to the board, without a change to the chip")
    d.container(20, 24, 920, 216, "On your PC: write and simulate", role="board")
    d.container(490, 264, 450, 172, "On your PC: check against the RTL", role="board")
    d.container(255, 264, 219, 172, "GitHub Actions", role="board")
    d.container(20, 264, 219, 172, "Demo board", role="board")
    X, w, h = (36, 271, 506, 741), 183, 96
    d.box(X[0], 66, w, h, "new_protocol.py", ["sw/trial/, --dry <name>"], role="host")
    d.box(X[1], 66, w, h, "Your files", ["<name>.s, design note,", "ISS test, RTL test"], role="mem")
    d.box(X[2], 66, w, h, "Assembler", ["sw/jspe_asm.py, checks", "every .deadline"], role="host")
    d.box(X[3], 66, w, h, "Simulator test", ["test_trial_<name>.py", "in sw/tests/"], role="cleo")
    d.box(X[3], 312, w, h, "RTL test", ["test_trial_<name>.py", "in test/, lockstep"], role="cleo")
    d.box(X[2], 312, w, h, "make check", ["Lint, generated files,", "diagrams, docs"], role="host")
    d.box(X[1], 312, w, h, "Gate level", ["gds.yaml: RTL tests on", "the final netlist"], role="cleo")
    d.box(X[0], 312, w, h, "Cleo", ["load(\"<name>.bin\")", "from the RP2350"], role="ghost", dashed=True)
    d.arrow([(219, 114), (269, 114)], "mem", badges=[(1, 0, "up")])
    d.badge(288, 83, 2)
    d.arrow([(454, 114), (504, 114)], "mem", badges=[(3, 0, "up")])
    d.arrow([(689, 114), (739, 114)], "mem", badges=[(4, 0, "up")])
    d.arrow([(890, 162), (890, 310)], "ret", badges=[(5, 0, "right", 0.38)])
    d.arrow([(780, 162), (780, 206), (362, 206), (362, 164)], "ctl", badges=[(6, 1, "up", 0.82)])
    d.arrow([(780, 312), (780, 206)], "ctl", head=False)
    d.arrow([(597, 162), (597, 206)], "ctl", head=False)
    d.arrow([(741, 360), (691, 360)], "ret", badges=[(7, 0, "up")])
    d.arrow([(506, 360), (456, 360)], "ret", badges=[(8, 0, "up")])
    d.arrow([(271, 360), (221, 360)], "ret", badges=[(9, 0, "up")])
    finish(d, [("mem", "Files, image"), ("ret", "Passed, go on"), ("ctl", "Failed, edit again"), ("role:mem", "You edit"), ("role:host", "Tool"), ("role:cleo", "Simulated chip"), ("role:ghost", "Not run yet")],
           [("Write", [(1, "Template → your files", "python3 sw/trial/new_protocol.py --dry <name> copies a working 8N1 transmitter, a design note and two tests into place"),
                       (2, "Edit your files", "Note the signals, bit times and frames; change the program; write a model of the partner and the checks into both tests"),
                       (3, "Files → assembler", "python3 sw/jspe_asm.py docs/spec/programs/<name>.s -o build/<name> stops when a path can miss its .deadline")]),
            ("Simulate", [(4, "Image → simulator test", "JSPE_LINT=error python3 -m pytest -q sw/tests/test_trial_<name>.py, under 1 s for the template"),
                          (5, "Simulator test → RTL test", "make test-par M=test_trial_<name> J=1: the RTL and the simulator have equal pads in every clock, 13 s for the template"),
                          (6, "Failure → your files", "A late path, a wrong bit or a difference: edit and run the same command again")]),
            ("Before the board", [(7, "RTL test → make check", "The quick checks of the whole repository; your protocol is left out of the test counts in the docs"),
                                  (8, "make check → gate level", "The gds workflow, started by hand, runs the RTL tests on the netlist of the layout. Locally: make gl-local T=<test name>, with the IHP PDK"),
                                  (9, "Gate level → board", "Copy the .bin to the RP2350; load() replaces the running program without a reset")]),
            ("Note", [("i", "Status", "The flexibility trial used this template and the same simulator, RTL and gate-level tests, with the chip design frozen. Step 9 waits for the chip.")])],
           "s03_new_protocol",
           ["The RTL and the layout stay as they are: a protocol is a program."],
           "docs/22_software.md section 8; sw/trial/new_protocol.py; sw/trial/template/; Makefile targets test-par, check and gl-local; .github/workflows/gds.yaml")


def build_all():
    toolchain()
    host_stack()
    new_protocol()
