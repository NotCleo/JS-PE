from dg import D
from build import save
from runs import GDS_SIGNOFF, GDS_GL, GDS_GL_SHA, SDF, NETEQ, FULL, MUTATE, POWER, USBIP, ARP, TEST, VERIFY

V = "04_verification"
W = 960
LEG = {"out": "Stimulus", "ret": "Result", "line": "Pin signals", "ctl": "Control", "mem": "Files"}
ROLE = {"cleo": "Under test", "hip": "Reference", "host": "Tools", "mem": "Inputs", "test": "Verdict"}


def pipeline(d, stages, where=None, box=(0, 0, 0, 0)):
    # stages: key -> (x, y, w, h, title, subs, role); where: dashed container label around box (x, y, w, h)
    if where:
        d.container(*box, where, role="board")
    B = {}
    for k, st in stages.items():
        x, y, w, h, t, s, r = st[:7]
        kw = {"title_dy": st[7]} if len(st) > 7 else {}
        B[k] = d.box(x, y, w, h, t, s, role=r, dashed=r == "ghost", **kw)
    return B


def h(d, a, b, dy, kind, n=None, side="up", frac=0.5, both=False, opacity=1.0):
    # horizontal arrow from box a to box b at a.y + dy (b to the right or left of a)
    ax, ay, aw, _ = a
    bx, _, bw, _ = b
    y = ay + dy
    pts = [(ax + aw, y), (bx - 2, y)] if bx > ax else [(ax, y), (bx + bw + 2, y)]
    d.arrow(pts, kind, both=both, badges=[(n, 0, side, frac)] if n else [], opacity=opacity)


def v(d, a, b, dx, kind, n=None, side="left", frac=0.5, both=False):
    # vertical arrow from box a to box b at a.x + dx
    ax, ay, _, ah = a
    _, by, _, bh = b
    x = ax + dx
    pts = [(x, ay + ah), (x, by - 2)] if by > ay else [(x, ay), (x, by + bh + 2)]
    d.arrow(pts, kind, both=both, badges=[(n, 0, side, frac)] if n else [])


def finish(d, kinds, roles, groups, name, sources):
    y = d.maxy + 30
    d.legend(y, [(k, LEG[k]) for k in kinds] + [("role:" + r, ROLE[r]) for r in roles])
    d.steps(y + 46, groups)
    save(d, V, name, sources=sources)


def v01_lint():
    d = D(W, "1 · Lint and structure: Verilator and yosys read every RTL file")
    B = pipeline(d, {
        "src": (50, 70, 170, 226, "RTL sources", ["src/*.v and the", "generated jspe_isa.vh;", "SRAM and flop builds"], "mem"),
        "ver": (270, 70, 200, 96, "Verilator", ["--lint-only -Wall", "make lint"], "host"),
        "log": (520, 70, 170, 96, "build/lint.log", ["First 20 %Error and", "%Warning lines shown"], "mem"),
        "ys": (270, 200, 200, 96, "yosys", ["check -assert, no latch", "cells; make struct"], "host"),
        "slog": (520, 200, 170, 96, "build/struct.log", ["Warnings and errors", "on failure"], "mem"),
        "ok": (740, 70, 180, 226, "Clean", ["Both tools, both", "memory builds:", "0 problems,", "0 latches"], "test")},
        "make lint, make struct, make check on a PC; make struct also in CI verify", (30, 24, 900, 296))
    h(d, B["src"], B["ver"], 48, "mem", 1)
    h(d, B["ver"], B["log"], 48, "ret", 2)
    h(d, B["log"], B["ok"], 48, "ret", 3)
    d.arrow([(220, 248), (268, 248)], "mem", badges=[(4, 0, "up")])
    d.arrow([(470, 248), (518, 248)], "ret", badges=[(5, 0, "up")])
    d.arrow([(690, 248), (738, 248)], "ret", badges=[(6, 0, "up")])
    finish(d, ["mem", "ret"], ["mem", "host", "test"],
           [("Lint", [(1, "src/ → Verilator", "make lint: every file in src/ with the top module, the SRAM build; make lint MEM=flop for the flop fallback"),
                      (2, "Verilator → lint.log", "-Wall, every warning except DECLFILENAME"),
                      (3, "lint.log → verdict", "Verilator's non-zero exit fails the target; the first 20 messages are printed")]),
            ("Structure", [(4, "src/ → yosys", "make struct: read src/*.v, hierarchy -check, proc, flatten; SRAM build with the macro black-boxed, and MEM=flop"),
                           (5, "yosys → struct.log", "check -assert (combinational loops, multiple or missing drivers) and select -assert-none on latch cells"),
                           (6, "struct.log → verdict", "Any problem fails the target: 0 problems, 0 latches in both builds (D547)")]),
            ("Note", [("i", "Proves", "No lint or style warnings; no combinational loops, no multiple or missing drivers, no latches."),
                      ("i", "Does not prove", "Anything about behaviour: both are static checks of the source text."),
                      ("i", "Where", "make check runs both on a PC; CI's verify workflow runs make struct in its formal job (D547).")])],
           "v01_lint", "docs/VERIFICATION.md section 2 (lint, structure row); Makefile targets lint, struct and check; .github/workflows/verify.yaml; D547")


def v02_isa_source():
    d = D(W, "2 · One ISA source: isa.yaml generates every encoding")
    B = pipeline(d, {
        "yaml": (40, 182, 160, 96, "isa.yaml", ["docs/spec/: fields,", "opcodes, encodings"], "mem"),
        "gen": (236, 182, 164, 96, "sw/gen_isa.py", ["Writes the three", "generated files"], "host"),
        "py": (470, 70, 200, 90, "sw/isa_def.py", ["Imported by jspe_asm.py", "and jspe_iss.py"], "mem"),
        "vh": (470, 185, 200, 90, "src/jspe_isa.vh", ["RTL decode constants", "(never hand-edited)"], "mem"),
        "fv": (470, 300, 200, 90, "formal/jspe_fv_isa.vh", ["Encodings for the", "formal properties"], "mem"),
        "ok": (740, 170, 190, 120, "gen_isa.py --check", ["67 instructions, 3 416", "undefined words, 0 errors"], "test", 44)},
        "make check on a PC; sw/tests/test_toolchain.py in CI", (20, 24, 924, 390))
    d.arrow([(200, 230), (234, 230)], "mem", badges=[(1, 0, "up")])
    d.arrow([(400, 230), (468, 230)], "out", badges=[(2, 0, "up", 0.3)])
    for y in (115, 345):
        d.arrow([(435, 230), (435, y), (468, y)], "out")
    d.arrow([(670, 230), (738, 230)], "ret")
    for y in (115, 345):
        d.arrow([(670, y), (705, y), (705, 230)], "ret", head=False)
    d.badge(722, 210, 3)
    d.badge(760, 190, 4)
    finish(d, ["mem", "out", "ret"], ["mem", "host", "test"],
           [("Generate", [(1, "isa.yaml → gen_isa.py", "One machine-readable file holds every instruction field, opcode and encoding"),
                          (2, "gen_isa.py → generated files", "sw/isa_def.py, src/jspe_isa.vh and formal/jspe_fv_isa.vh, each marked: generated, do not edit")]),
            ("Check", [(3, "Generated → --check", "--check regenerates all three and compares them with the committed files"),
                       (4, "Inside --check", "It also self-checks the encoding; sw/tests/test_toolchain.py asserts \"67 instructions, 3416 undefined words, 0 errors\"")]),
            ("Note", [("i", "Proves", "The assembler, the ISS, the RTL and the formal properties use the same encodings."),
                      ("i", "Does not prove", "That the encodings mean what the spec says: that is the job of the ISS tests, lockstep and formal.")])],
           "v02_isa_source", "docs/VERIFICATION.md section 2 (ISA consistency); sw/gen_isa.py; sw/tests/test_toolchain.py")


def v03_iss_tests():
    d = D(W, "3 · ISS and toolchain tests: all 112 programs against independent bus models")
    B = pipeline(d, {
        "s": (36, 70, 130, 96, "Program .s", ["docs/spec/", "programs/"], "mem"),
        "asm": (200, 70, 150, 96, "sw/jspe_asm.py", ["Assembler, static", "arming bound"], "host"),
        "bin": (384, 70, 120, 96, ".bin image", ["Words, pads,", "registers"], "mem"),
        "iss": (540, 70, 170, 96, "sw/jspe_iss.py", ["Cycle-accurate ISS,", "written from the spec"], "cleo"),
        "mod": (540, 220, 170, 96, "Bus models", ["sw/tests/models.py,", "from the standards"], "hip"),
        "ok": (756, 70, 176, 96, "pytest", ["4 062 pass; of 704", "slow, 696 pass in CI"], "test")},
        "GitHub Actions: verify.yaml (make swtest), full.yaml (slow)", (20, 24, 924, 312))
    h(d, B["s"], B["asm"], 48, "mem", 1)
    h(d, B["asm"], B["bin"], 48, "mem", 2)
    h(d, B["bin"], B["iss"], 48, "mem", 3)
    v(d, B["iss"], B["mod"], 85, "line", 4, both=True)
    h(d, B["iss"], B["ok"], 48, "ret", 5)
    d.arrow([(710, 268), (844, 268), (844, 168)], "ret", badges=[(6, 1, "right")])
    finish(d, ["mem", "line", "ret"], ["mem", "host", "cleo", "hip", "test"],
           [("Build", [(1, ".s → assembler", "Each test assembles its program with the -D options it needs"),
                       (2, "Assembler → .bin", "Words, pad and register records in the .bin; every .deadline bound checked at assembly and listed in the .lst"),
                       (3, ".bin → ISS", "The ISS loads the image as the host link would")]),
            ("Run", [(4, "ISS ↔ bus models", "Pad levels every clock: the models drive the inputs and check the outputs against the protocol's timing"),
                     (5, "ISS → pytest", "Host streams and events: bytes, error codes, frame ends"),
                     (6, "Models → pytest", "Protocol verdicts: timing violations, wrong bits, missing ACKs")]),
            ("Note", [("i", "Proves", "Each of the 112 programs meets the protocol timing its tests check in the ISS, against models that share no code with it."),
                      ("i", "Slow tests", "The other 8 slow tests pass locally, outside CI (VERIFICATION.md 2)."),
                      ("i", "Does not prove", "That the RTL does the same (lockstep checks that); a timing rule that the ISS and a model both misread stays hidden.")])],
           "v03_iss_tests", f"docs/VERIFICATION.md section 2 (ISS + toolchain, bus models); sw/tests/; full run {FULL}")


def v04_bounds():
    d = D(W, "4 · Static arming bound against the ISS sweep")
    B = pipeline(d, {
        "s": (36, 150, 150, 96, "Program .s", ["The 99 programs", "in test_sweep.py"], "mem"),
        "asm": (240, 50, 190, 96, "sw/jspe_asm.py", ["Walks every path from", "each guarded instruction"], "host"),
        "iss": (240, 230, 190, 130, "sw/jspe_iss.py", ["Slot maps 0xE4, 0x00,", "0x44, 0x24", "x 4 slot phases"], "cleo"),
        "mod": (36, 300, 150, 80, "Stimulus", ["Models, events down", "to 0 clk apart"], "hip"),
        "bnd": (480, 50, 190, 96, "Bound per path", ["clk from a guard firing", "to the next guard armed"], "mem"),
        "mea": (480, 230, 190, 130, "Measured arming", ["T5: every .deadline path", "T6: every step of", "the 99 programs"], "mem"),
        "ok": (720, 150, 210, 110, "Bound ≥ measured", ["0 violations (D100)", "test_bounds, test_sweep"], "test", 34)},
        "GitHub Actions: verify.yaml (make swtest); slow parts in full.yaml", (20, 10, 924, 390))
    d.arrow([(186, 198), (210, 198), (210, 98), (238, 98)], "mem", badges=[(1, 2, "up", 0.4)])
    d.arrow([(210, 198), (210, 270), (238, 270)], "mem", badges=[(3, 1, "down", 0.4)])
    d.arrow([(186, 340), (238, 340)], "out", badges=[(4, 0, "up", 0.45)])
    h(d, B["asm"], B["bnd"], 48, "ret", 2)
    d.arrow([(430, 295), (478, 295)], "ret", badges=[(5, 0, "up", 0.5)])
    d.arrow([(670, 98), (695, 98), (695, 190), (718, 190)], "ret")
    d.arrow([(670, 295), (695, 295), (695, 225), (718, 225)], "ret")
    d.badge(740, 170, 6)
    finish(d, ["mem", "out", "ret"], ["mem", "host", "cleo", "hip", "test"],
           [("Bound", [(1, ".s → assembler", "For every guarded instruction and every path from it (ISA_REFERENCE 8: largest slot gap G, chained step K, accesses on the path)"),
                       (2, "Assembler → bound", "Clocks until the next guard is armed; .deadline n makes a path over n an assembly error")]),
            ("Measure", [(3, ".s → ISS", "The same program in slot maps 0xE4, 0x00, 0x44, 0x24 x 4 slot phases"),
                         (4, "Stimulus → ISS", "UART, Manchester and SPI senders, random pad toggles and host bytes, event spacing down to 0 clk; in-contract worst cases (header rates, ±2 %, jitter)"),
                         (5, "ISS → measured", "T5 measures every .deadline path; T6 every step of the 99 programs in test_sweep.py, and checks every .assume armed")]),
            ("Verdict", [(6, "Bound vs measured", "The bound is never below the measured arming time: 0 violations (D100)")]),
            ("Note", [("i", "First step", "Also swept on all 256 slot maps in the ISS, and in RTL lockstep on 0x00, 0x24, 0x90 (D297)."),
                      ("i", "Proves", "An event spaced more than the stated bound after the previous one finds its guard armed, in every swept map and phase."),
                      ("i", "Does not prove", "Other maps for steps after the first, or traffic outside a program's stated contract (.assume); ISS only, except the first step.")])],
           "v04_bounds", "docs/VERIFICATION.md section 2 (static bound row); docs/ISA_REFERENCE.md section 8; D100, D297; sw/tests/test_bounds.py, test_sweep.py")


def v05_block_tests():
    d = D(W, "5 · RTL block tests: one cocotb test file per block")
    B = pipeline(d, {
        "spec": (36, 170, 150, 96, "ARCH.md", ["Block ports, timing", "and behaviour"], "mem"),
        "iss": (250, 40, 190, 90, "ISS traces", ["jspe_engine only", "(diagram 6)"], "hip"),
        "tb": (250, 170, 190, 96, "test_<block>.py", ["cocotb, written", "from the spec"], "host"),
        "dut": (500, 170, 190, 96, "Block RTL", ["One jspe_* module", "under Icarus"], "cleo"),
        "ok": (750, 170, 180, 96, "65 pass", ["make unit-all", "CI test workflow"], "test")},
        "test/unit/<block>/: arb, engine, eth_rx, feed, fifo, lfsr, link, pins, sig", (20, 10, 924, 290))
    h(d, B["spec"], B["tb"], 48, "mem", 1)
    v(d, B["iss"], B["tb"], 95, "mem", 2, side="right")
    d.arrow([(440, 205), (498, 205)], "out", badges=[(3, 0, "up", 0.5)])
    d.arrow([(498, 240), (440, 240)], "ret")
    d.arrow([(690, 218), (748, 218)], "ret", badges=[(4, 0, "up", 0.5)])
    finish(d, ["mem", "out", "ret"], ["mem", "hip", "host", "cleo", "test"],
           [("Write", [(1, "ARCH.md → test", "Each block's test is written from its ARCH.md section"),
                       (2, "ISS → engine test", "The engine test replays traces recorded from the ISS (diagram 6)")]),
            ("Run", [(3, "Test ↔ block", "The test drives the block's ports under Icarus and checks what comes back"),
                     (4, "Block → verdict", "make unit B=<block> for one; make unit-all runs every test/unit/jspe_* in the CI test workflow (D285): 65 tests pass")]),
            ("Note", [("i", "Proves", "Each of the 9 blocks behaves as ARCH.md says at its ports, in the cases the tests drive."),
                      ("i", "Does not prove", "Blocks without a block test (jspe_mem, alu, timer, shift, epins, seq; the Ethernet helpers): engine lockstep, the eth_rx tests, system tests and formal cover them (VERIFICATION.md 7); the three Ethernet helpers are proven only inside the eth_rx proof. Nor the glue between blocks.")])],
           "v05_block_tests", "docs/VERIFICATION.md sections 2 and 7 (RTL block tests); test/unit/; .github/workflows/test.yaml (unit job)")


def v06_engine_lockstep():
    d = D(W, "6 · Engine lockstep: one RTL engine against the ISS, clock by clock")
    B = pipeline(d, {
        "scn": (36, 60, 170, 96, "Scenarios", ["Instruction tests, spec", "programs, random code"], "mem"),
        "iss": (250, 60, 170, 96, "ISS + iss_trace.py", ["Recorder: one", "record per clock"], "hip"),
        "tr": (460, 60, 190, 96, "Trace", ["Inputs, expected outputs,", "engine state"], "mem"),
        "rep": (460, 220, 190, 96, "cocotb replay", ["Drives inputs; random", "mem_rdata when idle"], "host"),
        "dut": (250, 220, 170, 96, "jspe_engine RTL", ["Icarus"], "cleo"),
        "ok": (720, 140, 210, 110, "Same every clock", ["Outputs and internal", "state, or fail at clk k"], "test", 34)},
        "make unit B=jspe_engine; full.yaml lockstep job", (20, 10, 924, 330))
    h(d, B["scn"], B["iss"], 48, "mem", 1)
    h(d, B["iss"], B["tr"], 48, "ret", 2)
    v(d, B["tr"], B["rep"], 95, "mem", 3, side="right")
    h(d, B["rep"], B["dut"], 30, "out", 4)
    d.arrow([(420, 290), (458, 290)], "ret", badges=[(5, 0, "down", 0.5)])
    d.arrow([(650, 268), (685, 268), (685, 215), (718, 215)], "ret", badges=[(6, 1, "right", 0.5)])
    finish(d, ["mem", "out", "ret"], ["mem", "hip", "host", "cleo", "test"],
           [("Record", [(1, "Scenarios → ISS", "Instruction and timing vectors, the spec's UART, SPI and I2C programs, plus WS2812 and Manchester (not designed in), random programs, some with undefined words"),
                        (2, "ISS → trace", "Per clock: the inputs, the expected outputs and the engine state")]),
            ("Replay", [(3, "Trace → replay", "Engine reset; where a trace starts mid-run, the ISS state is deposited first"),
                        (4, "Replay → RTL", "Each clock drives the inputs and mem_rdata (random bits when no read is valid)"),
                        (5, "RTL → replay", "At the falling edge: every output and every internal state register"),
                        (6, "Replay → verdict", "Any difference fails with the clock and the signal; cold-start traces compare outputs only, and nothing may be X")]),
            ("Note", [("i", "Size", f"Default 16 seeds x 5 000 clk; full run {FULL}: 250 random seeds + 62 with undefined words x 20 000 clk, 6.24 M clk, 12/12 tests."),
                      ("i", "Proves", "The RTL engine equals the ISS engine, internal state included, on these traces."),
                      ("i", "Does not prove", "That the ISS is right (one reading of the spec), or the other blocks and their glue (system lockstep, diagram 7).")])],
           "v06_engine_lockstep", f"docs/VERIFICATION.md section 2 (engine lockstep); test/unit/jspe_engine/test_jspe_engine.py, iss_trace.py; full.yaml lockstep job; full run {FULL}")


def v07_system_lockstep():
    d = D(W, "7 · System lockstep: the whole chip against the ISS at the pads")
    B = pipeline(d, {
        "prog": (36, 60, 130, 96, "Programs", [".s and -D, one", "image per test"], "mem"),
        "host": (200, 60, 165, 96, "Host link model", ["Sends the image as", "link commands"], "host"),
        "bus": (200, 240, 165, 96, "Bus models", ["Partners written", "from the standards"], "hip"),
        "in": (400, 150, 150, 96, "Inputs", ["ui_in, uio_in:", "same to both"], "mem"),
        "rtl": (590, 50, 170, 96, "Chip RTL", ["tb.v, Icarus"], "cleo"),
        "iss": (590, 250, 170, 96, "ISS chip", ["sw/jspe_iss.py,", "every engine"], "hip"),
        "ok": (796, 140, 136, 130, "191/191", ["24 pad bits", "equal; checks", "pass"], "test", 42)},
        "test/: make test (cocotb, Icarus); CI test workflow", (20, 10, 924, 350))
    h(d, B["prog"], B["host"], 48, "mem", 1)
    d.arrow([(365, 108), (382, 108), (382, 180), (398, 180)], "line", badges=[(2, 1, "on", 0.5)])
    d.arrow([(365, 288), (382, 288), (382, 216), (398, 216)], "line", badges=[(3, 1, "on", 0.5)])
    d.arrow([(550, 180), (570, 180), (570, 98), (588, 98)], "line", badges=[(4, 1, "on", 0.5)])
    d.arrow([(550, 216), (570, 216), (570, 298), (588, 298)], "line")
    d.arrow([(760, 98), (778, 98), (778, 180), (794, 180)], "ret", badges=[(5, 1, "on", 0.5)])
    d.arrow([(760, 298), (778, 298), (778, 220), (794, 220)], "ret")
    d.badge(814, 158, 6)
    finish(d, ["mem", "line", "ret"], ["mem", "host", "hip", "cleo", "test"],
           [("Drive", [(1, "Programs → host link model", "The test assembles its programs and sends the image as host link commands, as the RP2350 would"),
                       (2, "Host link model → inputs", "Link bits on the host pads"),
                       (3, "Bus models → inputs", "UART, SPI, I2C, CAN and other partners drive the protocol pins and read the chip's outputs"),
                       (4, "Inputs → RTL and ISS", "The same ui_in and uio_in every clock; a uio pad nobody drives reads high")]),
            ("Compare", [(5, "RTL, ISS → compare", "At every falling edge uo_out, uio_out and uio_oe (24 bits) must equal the ISS"),
                         (6, "Verdict", "Pads equal every clock and the bus models' protocol checks pass: 191/191 in CI (the 15 trial tests included)")]),
            ("Note", [("i", "Proves", "The whole chip, host link and all four engines, matches the ISS at the pads every clock, and the protocols are right on the pads by models that share no code with the ISS."),
                      ("i", "Does not prove", "That the spec was read right (one reading), the netlist (gate level, later diagrams), or anything analog at the pads.")])],
           "v07_system_lockstep", "docs/VERIFICATION.md section 2 (system lockstep); test/test.py; test/*.py")


def v08_random():
    d = D(W, "8 · Random regression: random programs (RND1) and random protocol traffic (RND2)")
    B = pipeline(d, {
        "s1": (36, 50, 110, 96, "Seed", ["RND1"], "mem"),
        "g1": (180, 50, 200, 96, "Random programs", ["512 words, 4 engines;", "odd seeds: undefined"], "host"),
        "c1": (420, 50, 200, 96, "Chip RTL = ISS", ["Lockstep at the pads,", "as diagram 7"], "cleo"),
        "o1": (660, 50, 270, 96, "No divergence", ["200 seeds, 27.9 M clk", f"(full run {FULL})"], "test"),
        "s2": (36, 200, 110, 96, "Seed", ["RND2"], "mem"),
        "g2": (180, 200, 200, 96, "87 generators", ["Payload, rate, slot", "phase, line errors"], "host"),
        "i2": (420, 200, 200, 96, "ISS + bus models", ["84 of the 112 programs,", "directed-test models"], "hip"),
        "o2": (660, 200, 270, 96, "17 400 / 17 400", ["200 seeds x 87", "generators"], "test"),
        "r2": (420, 330, 200, 96, "RTL lockstep", ["UART, SPI, I2C", "both roles"], "cleo"),
        "o3": (660, 330, 270, 96, "60 / 60", ["20 seeds x 3"], "test")},
        "GitHub Actions: full.yaml; fewer seeds on a push", (20, 10, 924, 432))
    h(d, B["s1"], B["g1"], 48, "mem", 1)
    h(d, B["g1"], B["c1"], 48, "out", 2)
    h(d, B["c1"], B["o1"], 48, "ret", 3)
    h(d, B["s2"], B["g2"], 48, "mem", 4)
    h(d, B["g2"], B["i2"], 48, "out", 5)
    h(d, B["i2"], B["o2"], 48, "ret")
    d.arrow([(280, 296), (280, 378), (418, 378)], "out", badges=[(6, 1, "up", 0.5)])
    h(d, B["r2"], B["o3"], 48, "ret")
    finish(d, ["mem", "out", "ret"], ["mem", "host", "cleo", "hip", "test"],
           [("RND1", [(1, "Seed → programs", "Random full-memory programs (512 words; 128 on the flop fallback) on 4 engines, undefined words on odd seeds"),
                      (2, "Programs → chip", "Random pads, host commands, breaks, mid-run reset and reload, while RTL and ISS run in lockstep"),
                      (3, "Chip → verdict", "200 seeds, 27.9 M clk without a divergence; 2 seeds on a push")]),
            ("RND2", [(4, "Seed → generators", "87 generators for 84 of the 112 programs: payload, rate, slot phase and line errors drawn per seed"),
                      (5, "Generators → ISS", "Checked by the directed tests' models: 17 400 / 17 400 (200 seeds x 87)"),
                      (6, "Generators → RTL", "UART (TX INV/MSB too), SPI and I2C controller and target, in lockstep: 60 / 60 (20 seeds x 3); one seed each on a push")]),
            ("Note", [("i", "History", "The first ISS run of RND2 found 32 failures; all were root-caused (D283)."),
                      ("i", "Proves", "RND1: the glue between blocks matches the ISS on random code. RND2: those 84 programs meet their headers under random traffic."),
                      ("i", "Does not prove", "RND2 at RTL for protocols other than UART, SPI and I2C; random code is not a protocol; the shared reading of the spec.")])],
           "v08_random", "docs/VERIFICATION.md sections 2 and 7; docs/COVERAGE.md section 3; D283; test/test.py, test/test_rnd.py, sw/tests/test_rnd.py")


def v09_coverage():
    d = D(W, "9 · Coverage: what the tests and proofs reach")
    B = pipeline(d, {
        "t": (36, 60, 170, 96, "Tests", ["167 system + 65 block", "(b3cea74)"], "mem"),
        "cov": (250, 60, 190, 96, "make cov", ["Verilator --coverage"], "host"),
        "n": (480, 60, 220, 96, "Code coverage", ["line 186/188, branch 568/570", "expr 1 247/1 261"], "mem"),
        "f": (36, 190, 170, 96, "formal/*.sby", ["cover statements", "per block"], "mem"),
        "sby": (250, 190, 190, 96, "SymbiYosys", ["make formal"], "host"),
        "fc": (480, 190, 220, 96, "329 covers", ["reached"], "mem"),
        "pm": (36, 320, 170, 96, "PROTOCOL_MATRIX", ["DONE rows,", "sections 1–9"], "mem"),
        "map": (250, 320, 190, 96, "protocol_tests.yaml", ["Row → tests;", "checked by doc_lint"], "host"),
        "pr": (480, 320, 220, 96, "101 DONE rows", ["ISS 101; RTL 70 full,", "26 part, 5 none"], "mem"),
        "doc": (750, 170, 180, 120, "COVERAGE.md", ["Numbers only,", "per block and", "per protocol"], "test", 30)},
        "make cov on a PC at b3cea74; formal covers in verify.yaml", (20, 10, 924, 428))
    for a, b, n in (("t", "cov", 1), ("f", "sby", 3), ("pm", "map", 5)):
        h(d, B[a], B[b], 48, "mem", n)
    for a, b, n in (("cov", "n", 2), ("sby", "fc", 4), ("map", "pr", 6)):
        h(d, B[a], B[b], 48, "ret", n)
    d.arrow([(700, 108), (725, 108), (725, 210), (748, 210)], "ret")
    d.arrow([(700, 238), (748, 238)], "ret")
    d.arrow([(700, 368), (725, 368), (725, 266), (748, 266)], "ret")
    d.badge(770, 190, 7)
    finish(d, ["mem", "ret"], ["mem", "host", "test"],
           [("Code", [(1, "Tests → make cov", "167 system tests, measured at b3cea74 (the 191 in diagrams 7 and 12 includes later tests), and 65 block tests under Verilator with coverage on; the 3 RND2 tests skipped"),
                      (2, "make cov → counts", "Line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470")]),
            ("Formal", [(3, "cover statements → SymbiYosys", "Every block's covers are run with its proofs"),
                        (4, "SymbiYosys → reached", "329 covers reached")]),
            ("Protocols", [(5, "DONE rows → mapping", "Every PROTOCOL_MATRIX row with a DONE item names its tests in docs/spec/protocol_tests.yaml; doc_lint checks the keys"),
                           (6, "Mapping → count", "101 DONE rows: all 101 have an ISS test; RTL tests cover every item of 70, some items of 26, none of 5")]),
            ("Report", [(7, "All → COVERAGE.md", "One table per kind, numbers only, with the commit they were measured on")]),
            ("Note", [("i", "Unhit lines", "The 2 unhit lines are unreachable defaults of the link state machines (VERIFICATION.md 7)."),
                      ("i", "Proves", "Which lines, branches, covers and protocol rows the tests reach."),
                      ("i", "Does not prove", "That what is reached is checked correctly; ISS functional coverage bins are planned, not collected.")])],
           "v09_coverage", "docs/COVERAGE.md sections 1 and 2; docs/VERIFICATION.md sections 2 and 7; docs/spec/protocol_tests.yaml")


def v10_formal():
    d = D(W, "10 · Formal: every block proven against properties from the spec")
    B = pipeline(d, {
        "spec": (36, 60, 150, 96, "ARCH.md, ISA.md", ["Block behaviour,", "isa.yaml encodings"], "mem"),
        "prop": (220, 60, 180, 96, "formal/fv_<block>.v", ["assert, assume, cover;", "one .sby per block"], "mem"),
        "sby": (440, 60, 180, 96, "SymbiYosys", ["k-induction; PDR", "for jspe_mem"], "host"),
        "rtl": (440, 220, 180, 96, "Block RTL", ["src/jspe_<block>.v;", "top: others cut free"], "cleo"),
        "pr": (670, 40, 260, 96, "232 properties", ["All PASS, 15 blocks", "(formal/RESULTS.md)"], "test"),
        "cv": (670, 170, 260, 96, "329 covers", ["All reached"], "test")},
        "CI verify workflow: make formal, every block", (20, 10, 924, 330))
    h(d, B["spec"], B["prop"], 48, "mem", 1)
    h(d, B["prop"], B["sby"], 48, "mem", 2)
    v(d, B["rtl"], B["sby"], 90, "mem", 3, side="right")
    d.arrow([(620, 88), (668, 88)], "ret", badges=[(4, 0, "up", 0.5)])
    d.arrow([(620, 130), (645, 130), (645, 218), (668, 218)], "ret", badges=[(5, 1, "left", 0.5)])
    finish(d, ["mem", "ret"], ["mem", "host", "cleo", "test"],
           [("Write", [(1, "Spec → properties", "Assertions transcribed from ARCH.md and ISA.md, helper invariants for induction; environment assumptions only where listed (most blocks: every input free)"),
                       (2, "Properties → SymbiYosys", "make formal B=<block>; the sequencer's decoder is checked against the encodings generated from isa.yaml")]),
            ("Prove", [(3, "RTL → SymbiYosys", "The block's own RTL; in the top-level proof the other blocks are cut to free outputs"),
                       (4, "SymbiYosys → proven", "k-induction (k = 1 to 7 by block), PDR (unbounded) for jspe_mem in the flop and SRAM builds: 232 properties PASS; plus bounded checks: link receiver-cut bmc 16, top whole-chip idle bmc 40"),
                       (5, "SymbiYosys → covers", "Every cover is reached (329), so the assumptions do not rule out the behaviour the covers name")]),
            ("Note", [("i", "Top level", "From any state, reset reaches the reset values with no X, and no pad drives until the host enables it."),
                      ("i", "Proves", "The properties hold in every reachable state of each block, not only in the states the tests visit."),
                      ("i", "Does not prove", "Programs or protocols (no protocol is proven); properties nobody wrote (diagram 11 checks the written ones bite); the SRAM beyond the PDK behavioural model.")])],
           "v10_formal", "docs/VERIFICATION.md section 3; formal/RESULTS.md; formal/PLAN.md; formal/*.sby")


def v11_mutation():
    d = D(W, "11 · Mutation: do the formal properties catch real faults?")
    B = pipeline(d, {
        "rtl": (36, 60, 150, 96, "Block RTL", ["src/, equal to", "tag rtl-freeze"], "cleo"),
        "mut": (36, 210, 150, 96, "Mutant list", ["formal/mutants/", "<block>.yaml"], "mem"),
        "py": (230, 130, 170, 96, "scripts/mutate.py", ["Plants one mutant", "at a time"], "host"),
        "sby": (440, 130, 180, 96, "Prove tasks", ["Same properties,", "SymbiYosys"], "host"),
        "c": (670, 40, 260, 96, "327 caught", ["A prove task fails with", "a counterexample"], "test"),
        "e": (670, 220, 260, 96, "5 survive", ["All equivalent, reason", "in the mutant file"], "test")},
        f"Run {MUTATE} (verify, mutants ticked): make mutate B=<block>, 15 blocks", (20, 10, 924, 320))
    d.arrow([(186, 108), (208, 108), (208, 160), (228, 160)], "mem", badges=[(1, 1, "on", 0.5)])
    d.arrow([(186, 258), (208, 258), (208, 196), (228, 196)], "mem", badges=[(2, 1, "on", 0.5)])
    h(d, B["py"], B["sby"], 48, "out", 3)
    d.arrow([(620, 160), (645, 160), (645, 88), (668, 88)], "ret", badges=[(4, 1, "left", 0.5)])
    d.arrow([(620, 196), (645, 196), (645, 268), (668, 268)], "ret", badges=[(5, 1, "left", 0.5)])
    finish(d, ["mem", "out", "ret"], ["cleo", "mem", "host", "test"],
           [("Plant", [(1, "RTL → mutate.py", "The block's RTL as frozen"),
                       (2, "Mutant list → mutate.py", "332 hand-written RTL mutants, listed per block"),
                       (3, "mutate.py → prove tasks", "Each mutant is planted alone and the block's prove tasks run")]),
            ("Verdict", [(4, "Caught", "327: a prove task fails with a counterexample; no mutant ended unproven or in a tool error"),
                         (5, "Survivors", "5, all equivalent: eth_rx, feed, mem and two in seq; each file says why the change cannot be observed")]),
            ("Note", [("i", "Proves", "The properties detect real faults in the RTL: 327 of 332, and the other 5 change nothing observable."),
                      ("i", "Does not prove", "That faults nobody thought of would be caught: the mutants are hand-written.")])],
           "v11_mutation", "docs/MUTATION.md; docs/VERIFICATION.md section 2 (mutation); scripts/mutate.py; formal/mutants/")


def v12_gate_level():
    d = D(W, "12 · Gate level: the system tests on the post-layout netlist")
    B = pipeline(d, {
        "gds": (36, 60, 170, 96, "gds workflow", ["LibreLane, run", f"{GDS_GL}"], "host"),
        "net": (250, 60, 180, 96, "Netlist", ["gate_level_netlist.v", "+ cell, SRAM models"], "mem"),
        "rnd": (250, 210, 180, 96, "gl_rand.v", ["Reset flops start at", "random 0/1 (D441)"], "mem"),
        "sim": (470, 130, 180, 96, "Chip netlist", ["Icarus, GATES=yes"], "cleo"),
        "tst": (470, 290, 180, 80, "191 system tests", ["Lockstep vs ISS"], "hip"),
        "ok": (700, 130, 230, 96, "191 / 191", ["PASS, 0 fail, 0 skip;", "8 shards, gl_summary"], "test")},
        f"GitHub Actions: gds workflow, gl_test and gl_summary jobs (main {GDS_GL_SHA})", (20, 10, 924, 380))
    h(d, B["gds"], B["net"], 48, "mem", 1)
    d.arrow([(430, 108), (450, 108), (450, 160), (468, 160)], "mem", badges=[(2, 1, "on", 0.5)])
    d.arrow([(430, 258), (450, 258), (450, 196), (468, 196)], "mem", badges=[(3, 1, "on", 0.5)])
    v(d, B["tst"], B["sim"], 90, "line", 4, side="right", both=True)
    h(d, B["sim"], B["ok"], 48, "ret", 5)
    finish(d, ["mem", "line", "ret"], ["host", "mem", "cleo", "hip", "test"],
           [("Build", [(1, "gds → netlist", f"The post-layout netlist of GDS run {GDS_GL} (main {GDS_GL_SHA}); src/ = rtl-freeze, the same RTL as the Gate 2 netlist in diagrams 13–15"),
                       (2, "Netlist → simulator", "With the IHP cell models and the SRAM model, in Icarus (GATES=yes)"),
                       (3, "gl_rand.v → simulator", "Every reset flop starts at a random 0/1, as silicon does, not at the models' X (GL_RAND=1, D441)")]),
            ("Run", [(4, "Tests ↔ netlist", "The same system tests as diagram 7, in lockstep with the ISS at the pads"),
                     (5, "Netlist → verdict", "gl_summary over 8 shards: PASS 191, FAIL 0, SKIP 0 of 191, no test lost")]),
            ("Note", [("i", "X power-up", f"On the Gate 2 netlist, 164 of 167 pass with GL_RAND=0 (3 X-pessimism fails); not rerun on {GDS_GL_SHA} (D439, D441)."),
                      ("i", "Proves", "Synthesis and layout did not change behaviour in anything the system tests exercise."),
                      ("i", "Does not prove", "Timing (no delays here: SDF, diagram 13), untested logic (equivalence, diagram 14), or anything analog.")])],
           "v12_gate_level", f"docs/VERIFICATION.md section 8; gds run {GDS_GL} (gl_summary); test/Makefile; test/gl_rand.v; D439, D441")


def v13_sdf():
    d = D(W, "13 · SDF simulation: the netlist with slow-corner delays")
    B = pipeline(d, {
        "gds": (36, 60, 160, 96, "gds workflow", ["Gate 2 sign-off,", f"run {GDS_SIGNOFF}"], "host"),
        "net": (236, 60, 190, 96, "Netlist + SDF", ["nom_slow_1p08V_125C,", "50 MHz"], "mem"),
        "sim": (470, 60, 190, 96, "Icarus with delays", ["Wire and max cell", "delays annotated"], "cleo"),
        "chk": (470, 230, 190, 96, "sdf_check.v", ["Setup, hold, width", "from the same SDF"], "hip"),
        "tst": (236, 230, 190, 96, "10 test runs", ["Reset, load, UART, SPI,", "I2C, CAN, 10BASE-T RX"], "hip"),
        "ok": (700, 60, 230, 130, "10 / 10 pass", ["0 setup, hold, width", "violations; least margins", "setup 8.492, hold 0.810 ns"], "test", 28)},
        f"GitHub Actions: sdf workflow, run {SDF}", (20, 10, 924, 340))
    h(d, B["gds"], B["net"], 48, "mem", 1)
    h(d, B["net"], B["sim"], 48, "mem", 2)
    v(d, B["chk"], B["sim"], 95, "line", 3, side="right", both=True)
    d.arrow([(426, 278), (448, 278), (448, 130), (468, 130)], "line", both=True, badges=[(4, 1, "on", 0.3)])
    h(d, B["sim"], B["ok"], 48, "ret", 5)
    finish(d, ["mem", "line", "ret"], ["host", "mem", "cleo", "hip", "test"],
           [("Annotate", [(1, "gds → netlist + SDF", "The Gate 2 netlist and its slow-corner SDF (src/ = tag rtl-freeze), clock 20 ns"),
                          (2, "SDF → Icarus", "Interconnect and max-column cell delays; SDF entries Icarus misreads are rewritten, checked first by test/sdf_cases.v")]),
            ("Run", [(3, "Checkers ↔ netlist", "Icarus ignores TIMINGCHECK, so separate checkers use the same limits: 2 617 setup / hold pairs, 2 574 pulse widths"),
                     (4, "Tests ↔ netlist", "Outputs vs the ISS at every falling edge in the protocol runs; inputs change 4 ns after the edge; random power-up, fail on any X after 150 ns"),
                     (5, "Netlist → verdict", "All 10 runs pass, 0 violations; outputs settle within 1.52 ns of the clock edge")]),
            ("Note", [("i", "Proves", "Function, setup, hold and pulse width hold at slow-corner delays on every path these tests toggle."),
                      ("i", "Does not prove", "Paths the tests do not toggle (STA is the sign-off: +2.059 ns, diagram 15), glitches shorter than a gate delay, other corners, pads, board or metastability.")])],
           "v13_sdf", f"docs/SDF_SIM.md; .github/workflows/sdf.yaml; test/sdf_check.v, test/sdf_cases.v; sdf run {SDF}")


def v14_neteq():
    d = D(W, "14 · Netlist equivalence: the post-route netlist computes the RTL")
    B = pipeline(d, {
        "rtl": (36, 50, 170, 96, "RTL", ["src/ = tag", "rtl-freeze (2387fee)"], "cleo"),
        "net": (36, 220, 170, 96, "Post-route netlist", [f"gds run {GDS_SIGNOFF}", "SRAM macro black box"], "mem"),
        "ys": (250, 135, 180, 96, "yosys", ["Both sides to AND /", "NOT gates and flops"], "host"),
        "pair": (470, 135, 190, 96, "Register pairs", ["2 557 by name; 16 from", "the FSM code table"], "mem"),
        "cec": (470, 280, 190, 80, "ABC cec", ["Inductive, no depth", "limit"], "host"),
        "ok": (700, 135, 230, 120, "Equivalent", ["2 691 functions, and 18", "after one reset clock;", "20 / 20 mutants fail"], "test", 28)},
        f"GitHub Actions: neteq workflow, run {NETEQ}; scripts/neteq.py", (20, 10, 924, 370))
    d.arrow([(206, 98), (228, 98), (228, 165), (248, 165)], "mem", badges=[(1, 1, "on", 0.5)])
    d.arrow([(206, 268), (228, 268), (228, 201), (248, 201)], "mem", badges=[(2, 1, "on", 0.5)])
    h(d, B["ys"], B["pair"], 48, "out", 3)
    v(d, B["pair"], B["cec"], 95, "out", 4, side="right")
    d.arrow([(660, 320), (680, 320), (680, 230), (698, 230)], "ret", badges=[(5, 1, "on", 0.5)])
    finish(d, ["mem", "out", "ret"], ["cleo", "mem", "host", "test"],
           [("Reduce", [(1, "RTL → yosys", "The frozen RTL"),
                        (2, "Netlist → yosys", "The netlist after synthesis, placement, clock tree, hold repair and routing; the SRAM macro stays a black box")]),
            ("Prove", [(3, "yosys → pairs", "Registers pair one to one: 2 557 by name, 16 that hold the 4 re-encoded state machines through the synthesis code table"),
                       (4, "Pairs → ABC cec", "Inputs = pins, SRAM read data, register state; outputs = pins, SRAM inputs, next state: equal state now gives equal outputs and equal next state")]),
            ("Verdict", [(5, "cec → verdict", "Proof 1: 2 691 functions equivalent; proof 2: one reset clock brings the re-encoded machines into step (18); 20 random netlist mutants all fail")]),
            ("Note", [("i", "Proves", "The netlist computes the same function as the RTL in every output and every register, for every input, with no depth limit."),
                      ("i", "Does not prove", "The SRAM macro (PDK model, gate level only); a misreading that yosys shares in synthesis and here; layout = netlist (that is LVS); timing (STA, SDF).")])],
           "v14_neteq", f"docs/NETLIST_EQUIV.md; scripts/neteq.py; .github/workflows/neteq.yaml; neteq run {NETEQ}")


def v15_signoff():
    d = D(W, "15 · Physical sign-off: timing, layout checks, power")
    B = pipeline(d, {
        "src": (36, 122, 160, 96, "src/, config.json", ["tag rtl-freeze,", "CLOCK_PERIOD 20"], "mem"),
        "ll": (240, 122, 180, 96, "LibreLane 3.1.0rc1", ["OpenROAD; PDK", "e73adb4, SRAM build"], "host"),
        "sta": (470, 20, 220, 90, "STA, 3 corners", ["Setup slow 2.059 ns,", "hold slow 0.601 ns"], "test", 30),
        "phy": (470, 125, 220, 90, "DRC, LVS, antenna", ["0, 0, 0 (DRC by", "KLayout)"], "test", 30),
        "pre": (470, 230, 220, 90, "TT precheck", ["pass"], "test", 30),
        "pw": (470, 335, 220, 90, "Area, power, IR", ["41.1 % of core;", "10.86 mW; 0.38 mV"], "test", 30),
        "out": (740, 122, 190, 96, "GDS", ["final/metrics.json", "for every number"], "test")},
        f"GitHub Actions: gds workflow, run {GDS_SIGNOFF} (Gate 2)", (20, 0, 924, 440))
    d.arrow([(196, 170), (238, 170)], "mem", badges=[(1, 0, "up")])
    d.arrow([(420, 170), (468, 170)], "mem")
    for y in (65, 275, 380):
        d.arrow([(445, 170), (445, y), (468, y)], "mem")
    for y in (65, 275, 380):
        d.arrow([(690, y), (715, y), (715, 170)], "ret", head=False)
    d.arrow([(690, 170), (738, 170)], "ret", badges=[(6, 0, "up", 0.75)])
    for y, n in ((20, 2), (125, 3), (230, 4), (335, 5)):
        d.badge(490, y + 18, n)
    finish(d, ["mem", "ret"], ["mem", "host", "test"],
           [("Flow", [(1, "RTL → LibreLane", "The frozen RTL and config.json at 20 ns (50 MHz), SRAM build, IHP PDK e73adb4")]),
            ("Checks", [(2, "Timing", "STA at slow, typ and fast: setup 2.059 / 6.194 / 6.045 ns, hold 0.601 / 0.283 / 0.104 ns, TNS 0; max slew and cap 0"),
                        (3, "Layout", "DRC (route, KLayout), LVS and antenna: 0, 0, 0"),
                        (4, "Tiny Tapeout", "The TT precheck passes"),
                        (5, "Area and power", "497 059 µm² incl. the 45 309 µm² macro = 41.1 % of core (limit 60 %, D051); 10.86 mW typ; IR drop (PSM) 0.38 mV")]),
            ("Result", [(6, "Checks → GDS", "Every number above comes from the run's metrics file")]),
            ("Note", [("i", "Rating", "50 MHz rated; Fmax ≈ 55.7 MHz is an estimate from the slack, not a run (D370)."),
                      ("i", "Proves", "The layout meets timing at three corners, matches its netlist and passes the foundry and Tiny Tapeout checks."),
                      ("i", "Does not prove", "That the chip works: there is no silicon. The IR drop by hand is a worst-case estimate; pads, package and board are not modelled.")])],
           "v15_signoff", f"docs/VERIFICATION.md sections 2 and 4; gds run {GDS_SIGNOFF} (final/metrics.json); D051, D370")


def v16_power():
    d = D(W, "16 · Power from real workloads, and IR drop")
    d.container(20, 0, 924, 340, f"GitHub Actions: power workflow, run {POWER}", role="board")
    d.container(190, 356, 754, 130, "By hand: docs/IR_DROP.md", role="board")
    B = pipeline(d, {
        "gds": (36, 70, 140, 96, "gds workflow", ["Gate 2 sign-off,", f"run {GDS_SIGNOFF}"], "host"),
        "net": (206, 70, 160, 96, "Netlist, SPEF, SDC", ["Range requests;", "nominal parasitics"], "mem"),
        "sim": (400, 70, 170, 96, "Gate-level Icarus", ["VCD of every", "cell pin"], "cleo"),
        "wl": (400, 224, 170, 96, "test/power_gl.py", ["Idle, busy, 10BASE-T", "RX; ISS in lockstep"], "hip"),
        "sta": (604, 70, 140, 96, "OpenSTA", ["scripts/power.tcl,", "slow and typical"], "host"),
        "ok": (776, 70, 154, 250, "Typical corner", ["idle 10.78 mW,", "busy 11.32 mW,", "Ethernet 8.76 mW"], "test", 90),
        "pdn": (206, 380, 160, 96, "Power grid", ["Metal4 stripes; flow", "10.86 mW = 9.05 mA"], "mem"),
        "hand": (400, 380, 170, 96, "Hand estimate", ["Stripe, via and rail", "resistance, 2× margin"], "host"),
        "ir": (776, 380, 154, 96, "IR drop ≤ 5 %", ["Worst 25.3 mV per", "net = 2.1 %"], "test")})
    h(d, B["gds"], B["net"], 48, "mem", 1)
    v(d, B["wl"], B["sim"], 85, "line", 2, both=True)
    h(d, B["sim"], B["sta"], 48, "mem", 3)
    d.arrow([(286, 70), (286, 46), (674, 46), (674, 68)], "mem", badges=[(4, 1, "up", 0.5)])
    h(d, B["sta"], B["ok"], 48, "ret", 5)
    d.arrow([(106, 166), (106, 428), (204, 428)], "mem", badges=[(6, 0, "left", 0.45)])
    h(d, B["pdn"], B["hand"], 48, "mem", 7)
    h(d, B["hand"], B["ir"], 48, "ret", 8)
    finish(d, ["mem", "line", "ret"], ["host", "mem", "cleo", "hip", "test"],
           [("Power", [(1, "gds → netlist", "The Gate 2 netlist, its nominal SPEF, the flow's SDC and power reports, read by range request"),
                       (2, "Workloads ↔ netlist", "Idle; busy = UART TX + RX at 1 Mbaud and SPI controller at 6.25 MHz on three engines; 10BASE-T RX at 40 MHz; program load outside the window"),
                       (3, "Netlist → OpenSTA", "Windows of 10 000 clocks (idle, busy) and 9 529 (two 126-byte frames); activity on 102 866 of 102 866 pins"),
                       (4, "SPEF, SDC → OpenSTA", "Slow 1.08 V 125 °C and typical 1.20 V 25 °C; without a VCD it gives the flow's 8.627 and 10.861 mW (job fails above 1 %)"),
                       (5, "OpenSTA → verdict", "Busy is 4.2 % above the flow's 10.86 mW, idle 0.7 % below; clock tree and register clock pins are over 95 % (no clock gating)")]),
            ("IR drop", [(6, "gds → power grid", "The D370 grid: Metal4 stripes 2.1 µm wide at a 67.66 µm pitch, 25 per net; the macro straps add paths and are ignored"),
                         (7, "Grid → estimate", "Current spread evenly, each stripe fed from one edge; Metal4 0.103 Ω/□, 20 Ω per via cut; 2× for the fast corner and the worst mix"),
                         (8, "Estimate → verdict", "Lumped 2×: 25.3 mV per net = 2.1 %, 50.6 mV VDD + VSS = 4.2 % (limit 5 % per net); distributed 2×: 9.7 mV; PSM 0.38 mV")]),
            ("Note", [("i", "Proves", "Activity-based power at two corners: the two 50 MHz loads are within 4.2 % of the flow's figure; the grid drop is within budget with 2× margin."),
                      ("i", "Does not prove", "Glitch power (zero-delay simulation: logic is a lower bound), the fast corner, the TT multiplexer, pads and board, di/dt or decap. No silicon.")])],
           "v16_power", f"docs/POWER.md; docs/IR_DROP.md; .github/workflows/power.yaml; test/power_gl.py; scripts/power.tcl; power run {POWER}; gds run {GDS_SIGNOFF}; D370, D453")


def v17_margin():
    d = D(W, "17 · Timing margin: sweep two parameters, compare with the predicted boundary")
    B = pipeline(d, {
        "s": (36, 70, 150, 96, "Program .s", ["uart_rx, spi_tgt,", "can2b (LISTEN=1)"], "mem"),
        "py": (220, 70, 170, 96, "scripts/margin.py", ["Patches the swept", "constant into a copy"], "host"),
        "iss": (424, 70, 180, 96, "sw/jspe_iss.py", ["One run per point;", "senders: models.py"], "cleo"),
        "bnd": (220, 230, 170, 96, "Predicted boundary", ["Sampling inequality,", "assembler bounds"], "hip"),
        "ok": (660, 70, 270, 256, "docs/MARGIN.md + SVGs", ["No predicted point fails;", "CAN: none passes outside", "the theoretical boundary"], "test", 70)},
        "make margin on a PC (ISS only)", (20, 24, 924, 322))
    h(d, B["s"], B["py"], 48, "mem", 1)
    h(d, B["py"], B["iss"], 48, "out", 2)
    h(d, B["iss"], B["ok"], 48, "ret", 3)
    d.arrow([(111, 166), (111, 278), (218, 278)], "mem", badges=[(4, 0, "left", 0.5)])
    h(d, B["bnd"], B["ok"], 48, "ret", 5)
    finish(d, ["mem", "out", "ret"], ["mem", "host", "cleo", "hip", "test"],
           [("Sweep", [(1, ".s → margin.py", "uart_rx.s 8N1 at BIT 50 and 16, spi_tgt.s mode 0, can2b.s listen-only (BIT 100, SJW 12); the programs are not changed"),
                       (2, "margin.py → ISS", "Axes: sender bit-period error × sample point (UART, CAN); SCK period × CS lead (SPI)"),
                       (3, "ISS → map", "A point passes only if every byte or frame is right for all slot phases and both start-edge extremes")]),
            ("Predict", [(4, ".s → boundary", "Derived from when each bit is sampled; the assembler's static arming bounds (ISA.md 10) narrow it to the predicted region"),
                         (5, "Boundary → map", "make margin fails if a predicted point fails, or if a CAN point passes outside the theoretical boundary")]),
            ("Note", [("i", "Proves", "The programs sample right across the stated clock error and timing, and the assembler's static bounds are never optimistic."),
                      ("i", "UART", "907 (BIT 50) and 214 (BIT 16) predicted points, 0 fail; BIT 50 passes −4.8 .. +5.5 % sender error."),
                      ("i", "SPI", "The derived boundary (CS lead ≥ 7, SCK period ≥ 10 clk) equals the measurement at 315 of 315 points."),
                      ("i", "CAN", "No proven pass region: at 70 % −1.80 .. +2.30 % against −2.10 .. +2.60 % in theory; supported sample point 47–77 %."),
                      ("i", "Does not prove", "Pad, wire or transceiver delay (ISS pad levels), worst-case CAN frames (max stuffing: −1.25 .. +1.5 %), the RTL. Simulation only.")])],
           "v17_margin", "docs/MARGIN.md; docs/spec/margin_design.md; scripts/margin.py; sw/tests/models.py; D443, D520, D521, D524")


def v18_sigrok():
    d = D(W, "18 · sigrok cross-check: third-party decoders read the RTL pads")
    B = pipeline(d, {
        "tst": (36, 60, 150, 96, "System tests", ["test/test_*.py,", "own assertions"], "host"),
        "rtl": (216, 60, 160, 96, "Chip RTL, Icarus", ["tb.v, JSPE_SIGROK:", "five pad vectors"], "cleo"),
        "vcd": (406, 60, 138, 96, "VCD", ["ui_in, uo_out,", "uio out/oe/in"], "mem"),
        "run": (578, 60, 150, 96, "sigrok_run.py", ["Channel per pad,", "sample every 10 ns"], "host"),
        "sr": (776, 60, 154, 96, "sigrok-cli 0.7.2", ["libsigrokdecode", "decoders"], "hip"),
        "hook": (216, 220, 160, 96, "Cases", ["sigrok_hook.py: window,", "decoder, expected data"], "mem"),
        "ok": (578, 220, 352, 96, "docs/SIGROK.md: 361 / 373 pass", ["12 fail, each a decoder limit shown on", "the waveform or in the decoder source"], "test")},
        "make sigrok on a PC", (20, 10, 924, 326))
    h(d, B["tst"], B["rtl"], 48, "out", 1)
    h(d, B["rtl"], B["vcd"], 48, "mem", 2)
    d.arrow([(111, 156), (111, 268), (214, 268)], "mem", badges=[(3, 0, "left", 0.5)])
    h(d, B["vcd"], B["run"], 40, "mem", 4)
    d.arrow([(376, 268), (560, 268), (560, 132), (576, 132)], "mem", badges=[(5, 0, "up", 0.5)])
    h(d, B["run"], B["sr"], 30, "out", 6)
    h(d, B["sr"], B["run"], 66, "ret", 7, side="down")
    v(d, B["run"], B["ok"], 75, "ret", 8)
    finish(d, ["out", "mem", "ret"], ["host", "cleo", "mem", "hip", "test"],
           [("Record", [(1, "Tests → RTL", "The existing cocotb system tests; one simulation per test module that records cases"),
                        (2, "RTL → VCD", "Only the five pad vectors; uio[n] = uio_oe ? uio_out : uio_in"),
                        (3, "Tests → cases", "After its own assertions a test calls sg.case(...) with the time window, channels, decoder and the payload it asserted")]),
            ("Decode", [(4, "VCD → sigrok_run.py", "One channel per pad, sampled every 10 ns: chip pads change on rising, bench pads on falling edges of the 20 ns clock"),
                        (5, "Cases → sigrok_run.py", "The expected payload; scaled-clock builds get the matching lower sample rate"),
                        (6, "sigrok_run.py → sigrok-cli", "sigrok-cli -I binary with the case's decoder (i2c, spi, can, usb_packet, ...)"),
                        (7, "sigrok-cli → sigrok_run.py", "Decoded items, compared item by item with the expected payload"),
                        (8, "Compare → verdict", "373 cases, 361 pass; the 12 fails are decoder limits (F1–F11), e.g. dmx512 needs mark time, ps2 waits for a 12th clock edge")]),
            ("Note", [("i", "Proves", "An independent decoder reads the data the tests assert at the RTL pads, in every family that has a decoder; the 12 fails are decoder limits."),
                      ("i", "Does not prove", "Families without a decoder (Manchester, 10BASE-T, SENT, SpaceWire, ...), PS/2 host-to-device frames, the netlist or the silicon.")])],
           "v18_sigrok", "docs/SIGROK.md; docs/spec/sigrok_check.md; scripts/sigrok_run.py; test/sigrok_hook.py; test/tb.v; D420")


def v19a_openocd():
    d = D(W, "19a · Interop: unmodified OpenOCD debugs Cleo over JTAG and SWD")
    B = pipeline(d, {
        "ocd": (36, 60, 170, 96, "OpenOCD 0.12.0+dev", ["remote_bitbang", "adapter over TCP"], "hip"),
        "br": (250, 60, 180, 96, "interop_openocd.py", ["cocotb bridge: one", "character per pin change"], "host"),
        "rtl": (474, 60, 190, 96, "Chip RTL, Icarus", ["jtag_tap.s MEM=1", "or swd_dp.s"], "cleo"),
        "iss": (474, 220, 190, 96, "sw/jspe_iss.py", ["Beside the RTL:", "outputs every clock"], "hip"),
        "hm": (250, 220, 180, 96, "Host link model", ["SWD: host/debug.py", "DpBox + MEM-AP"], "host"),
        "ok": (708, 60, 222, 256, "OpenOCD reads, writes", ["JTAG IDCODE 0x1C1E0001;", "SWD DPIDR 0x0C001001;", "WAIT retried (D527)"], "test", 70)},
        "make interop on a PC; GitHub Actions: interop workflow, openocd job (simulation)", (20, 10, 924, 326))
    h(d, B["ocd"], B["br"], 48, "out", 1, both=True)
    h(d, B["br"], B["rtl"], 48, "line", 2, both=True)
    d.arrow([(474, 140), (452, 140), (452, 268), (432, 268)], "out", both=True, badges=[(3, 1, "left", 0.5)])
    v(d, B["rtl"], B["iss"], 95, "line", 4, side="right", both=True)
    d.arrow([(664, 108), (706, 108)], "ret", badges=[(5, 0, "up")])
    finish(d, ["out", "line", "ret"], ["hip", "host", "cleo", "test"],
           [("Session", [(1, "OpenOCD ↔ bridge", "remote_bitbang: one character per pin change over TCP; TDO and SWDIO are read back the same way"),
                         (2, "Bridge ↔ pads", "Each TCK / SWCLK level held 40 clk = 625 kHz at 50 MHz (limits: 1.39 MHz jtag_tap.s, 781 kHz swd_dp.s)"),
                         (3, "Chip ↔ host link", "JTAG: MEM=1 adds MADR / MDAT over Cleo's own SRAM, also read over the host link. SWD: AP accesses go to the host model, so the memory is the host's"),
                         (4, "RTL ↔ ISS", "Every output compared every clock")]),
            ("Result", [(5, "Chip → verdict", "JTAG: chain scan, IDCODE, user register and BYPASS scans, words written and read back both ways. SWD: AP IDR, 4 preset words read, 5 written and read back; SWDIO never driven from both ends")]),
            ("Note", [("i", "Slow host", "The host answers each AP request 40 000 clk (0.8 ms) late: OpenOCD gets WAIT, clears the overrun flag through ABORT and retries."),
                      ("i", "Proves", "OpenOCD's own JTAG and ADIv5 state machines accept Cleo's TAP and DP programs, including WAIT and overrun recovery."),
                      ("i", "Does not prove", "Adapter speeds (OpenOCD's speed setting does nothing here); a chip or an RP2350. Two multidrop DPs need ORUN=0, and then a WAIT breaks a session.")])],
           "v19a_openocd", "docs/INTEROP.md (OpenOCD); test/interop_openocd.py; .github/workflows/interop.yaml; D527")


def v19b_usbip():
    d = D(W, "19b · Interop: the Linux kernel enumerates Cleo's USB device over USB/IP")
    B = pipeline(d, {
        "lx": (36, 60, 170, 96, "Linux 7.0 kernel", ["vhci-hcd, usbip", "attach, lsusb -v"], "hip"),
        "srv": (250, 60, 180, 96, "usbip_cleo.py", ["USB/IP server; bus", "reset, SET_ADDRESS"], "host"),
        "hm": (474, 60, 180, 96, "USB host model", ["sw/tests/usb_host.py:", "requests → packets"], "host"),
        "chip": (700, 60, 230, 96, "Cleo: usb_ls.s", ["48 MHz build; ISS for", "the kernel, RTL = ISS"], "cleo"),
        "rp": (700, 220, 230, 96, "RP2350 model", ["Descriptors; fills the", "IN buffer over the link"], "host"),
        "ok": (36, 220, 394, 96, "Enumerated: 1209:0001", ["Configured; HID boot keyboard, endpoint", "0x81, 63-byte report descriptor"], "test")},
        f"GitHub Actions: interop workflow, usbip job, run {USBIP} (simulation)", (20, 10, 924, 326))
    h(d, B["lx"], B["srv"], 30, "out", 1)
    h(d, B["srv"], B["hm"], 30, "out", 2)
    h(d, B["hm"], B["chip"], 48, "line", 3, both=True)
    v(d, B["chip"], B["rp"], 115, "out", 4, both=True)
    h(d, B["hm"], B["srv"], 66, "ret", 5, side="down")
    h(d, B["srv"], B["lx"], 66, "ret", 6, side="down")
    v(d, B["lx"], B["ok"], 85, "ret", 7)
    finish(d, ["out", "line", "ret"], ["hip", "host", "cleo", "test"],
           [("Request", [(1, "Linux → server", "usbip attach: the kernel's control and interrupt requests over TCP"),
                         (2, "Server → host model", "The server does the bus reset and SET_ADDRESS itself (a USB/IP server never receives the kernel's SET_ADDRESS)"),
                         (3, "Host model ↔ chip", "Packets on D+ / D−: Cleo does SYNC, PID, CRC and handshakes, and NAKs until the IN buffer is armed"),
                         (4, "Chip ↔ RP2350 model", "The descriptors Linux reads are the RP2350 model's; it fills the IN buffer over the host link")]),
            ("Reply", [(5, "Host model → server", "Data stages and handshakes as USB/IP replies; STALL for the missing string descriptor"),
                       (6, "Server → Linux", "The slowest request, the report descriptor, took 4.9 s of simulation against the kernel's 5 s limit"),
                       (7, "Linux → verdict", "\"new low-speed USB device\", configured; lsusb lists device, configuration, interface, endpoint and report descriptor; detached cleanly")]),
            ("Note", [("i", "Simulators", "Kernel attach with the ISS only (the RTL is too slow for 5 s); make interop-usbip-rtl: the same enumeration by a client, RTL = ISS every clock."),
                      ("i", "Proves", "An unmodified Linux USB stack enumerates the device whose packet layer usb_ls.s implements."),
                      ("i", "Does not prove", "HID driver binding (not checked), OUT data stages (STALL), keep-alive and suspend, a slower runner (it can miss the 5 s), silicon.")])],
           "v19b_usbip", f"docs/INTEROP.md (USB/IP); scripts/usbip_cleo.py; sw/tests/usb_host.py; interop run {USBIP}")


def v19c_arp_tap():
    d = D(W, "19c · Interop: Linux resolves Cleo's address with ARP over a TAP device")
    B = pipeline(d, {
        "lx": (36, 60, 170, 96, "Linux 7.0 kernel", ["tap0 198.18.7.1/24;", "arping 20240117"], "hip"),
        "br": (250, 60, 180, 96, "interop_arp_rtl.py", ["TAP ↔ 10BASE-T", "waveforms, FCS"], "host"),
        "rtl": (474, 60, 200, 96, "Chip RTL, 40 MHz", ["jspe_eth_rx into the ring;", "eth_tx.s on TXP / TXN"], "cleo"),
        "iss": (718, 60, 212, 96, "sw/jspe_iss.py", ["Beside the RTL:", "outputs every clock"], "hip"),
        "hm": (474, 220, 200, 96, "host/eth.py", ["erx_recv, arp_answer,", "etx_send; UART link"], "host"),
        "ok": (36, 220, 394, 96, "198.18.7.2 is 02:c1:e0:00:00:02", ["ip neigh REACHABLE; arping \"Unicast", "reply\", exit 0"], "test")},
        f"GitHub Actions: interop workflow, arp job, run {ARP} (simulation)", (20, 10, 924, 326))
    h(d, B["lx"], B["br"], 30, "out", 1)
    h(d, B["br"], B["rtl"], 30, "line", 2)
    v(d, B["rtl"], B["hm"], 100, "out", 3, both=True)
    h(d, B["rtl"], B["br"], 66, "line", 4, side="down")
    h(d, B["br"], B["lx"], 66, "ret", 5, side="down")
    h(d, B["rtl"], B["iss"], 48, "line", 6, both=True)
    v(d, B["lx"], B["ok"], 85, "ret", 7)
    finish(d, ["out", "line", "ret"], ["hip", "host", "cleo", "test"],
           [("Request", [(1, "Linux → bridge", "A UDP datagram to 198.18.7.2 starts neighbour resolution; the kernel's and arping's ARP requests leave on tap0"),
                         (2, "Bridge → RXD", "Padded to 60 bytes with its FCS, played as Manchester on RXD by the RX kit's line model")]),
            ("Answer", [(3, "Chip ↔ host model", "The RX block puts the frame in the ring; host/eth.py reads it over the UART host link (4 clk per bit), builds the reply and writes it back"),
                        (4, "TXP / TXN → bridge", "eth_tx.s sends the reply; the bridge decodes the pads and checks the FCS"),
                        (5, "Bridge → Linux", "The reply frame written to tap0"),
                        (6, "RTL ↔ ISS", "Every output compared every clock")]),
            ("Result", [(7, "Linux → verdict", "2 replies, 15 387 and 14 758 clk (385 / 369 µs at 40 MHz), 6.0 and 5.7 s of wall time; the queued UDP datagram received and ignored")]),
            ("Note", [("i", "Kernel setting", "ARP gives up after 3 probes 1 s apart and the RTL needs 3.6–6.0 s per exchange, so CI sets retrans_time_ms = 120 000 on tap0; kernel code unchanged."),
                      ("i", "Proves", "An unmodified Linux network stack accepts the reply that the RX block, the host and eth_tx.s produce, byte for byte with a good FCS."),
                      ("i", "Does not prove", "Link pulses or a PHY's link check (the clock runs only per frame), the host's own reply time, frames over 126 bytes, silicon.")])],
           "v19c_arp_tap", f"docs/INTEROP.md (ARP over a TAP device); docs/spec/arp_tap_design.md; test/interop_arp_rtl.py; interop run {ARP}; D451")


def v20_pio_model():
    d = D(W, "20 · PIO host link: checked on a PIO model that two references agree with")
    B = pipeline(d, {
        "sdk": (290, 50, 190, 96, "host/jspe.py", ["PIO link TX / RX", "programs, one DMA"], "cleo"),
        "emu": (290, 200, 190, 96, "sw/pio_emu.py", ["PIO model, system", "clock 2 × clk"], "host"),
        "pico": (36, 200, 180, 96, "pico-examples", ["uart_tx.pio,", "uart_rx.pio"], "hip"),
        "xemu": (36, 330, 180, 90, "rp2040-pio-emulator", ["0.88.0, independent"], "hip"),
        "chip": (540, 200, 170, 96, "Chip ISS / RTL", ["H_RX, H_TX, H_RDY", "at LINK B = 4"], "cleo"),
        "ok": (760, 200, 170, 96, "Link works", ["Emulated: not run", "on hardware"], "test")},
        "sw/tests and test/ in CI; scripts/pio_check_*.py on a PC", (20, 0, 924, 440))
    v(d, B["sdk"], B["emu"], 95, "mem", 1)
    h(d, B["emu"], B["chip"], 48, "line", 2, both=True)
    h(d, B["chip"], B["ok"], 48, "ret", 3)
    h(d, B["pico"], B["emu"], 48, "line", 4)
    d.arrow([(216, 375), (385, 375), (385, 298)], "line", both=True, badges=[(5, 0, "up", 0.5)])
    finish(d, ["mem", "line", "ret"], ["cleo", "host", "hip", "test"],
           [("Link", [(1, "jspe.py → model", "Link(None, clk, 16, pio=...) loads its programs and DMA on the model; system clock 96 MHz = 2 × clk, 2-cycle input sync"),
                      (2, "Model ↔ chip", "4 clk per bit = 12 Mbaud at clk 48 MHz; per-byte H_RDY: command bytes never wait, data bytes do"),
                      (3, "Chip → verdict", "sw/tests/test_pio_link.py on the ISS; test.py test_pio_link_b4 on the RTL: load + read-back, H_RDY back-pressure on a stopped stream, echo")]),
            ("Model", [(4, "pico-examples → model", "Raspberry Pi's uart_tx / uart_rx run on the model with the timing their comments document; our TX = the pico TX waveform cycle for cycle"),
                       (5, "Emulator ↔ model", "Our programs on both: the same pin waveform, instruction trace (stalls included) and RX FIFO, cycle for cycle")]),
            ("Note", [("i", "Proves", "host/jspe.py's PIO link and the chip's link agree at 4 clk per bit, on a PIO model two independent references agree with."),
                      ("i", "Does not prove", "A real RP2350: link pins above GPIO31, the USB CDC rate and the on-board parse rate are open bench checks. Emulated only.")])],
           "v20_pio_model", "docs/HOST_INTERFACE.md sections 1 and 8; docs/spec/pio_link_design.md; sw/pio_emu.py; sw/tests/test_pio_link.py; test/test.py; scripts/pio_check_pico.py, pio_check_xemu.py")


def v21_scenario():
    d = D(W, "21 · Scenario runner: one YAML file, checked, then run on the ISS, the RTL or a board")
    B = pipeline(d, {
        "yaml": (36, 150, 150, 96, "scenarios/*.yaml", ["Programs, pins,", "stimulus, expects"], "mem"),
        "sc": (220, 150, 170, 96, "host/scenario.py", ["Conflict check before", "anything is loaded"], "host"),
        "rej": (220, 300, 170, 80, "Rejected", ["Exit code 2"], "test"),
        "iss": (450, 40, 200, 90, "BACKEND=iss", ["sw/jspe_iss.py and", "partner models"], "cleo"),
        "rtl": (450, 150, 200, 96, "BACKEND=rtl", ["cocotb, lockstep with the", "ISS over the real link"], "cleo"),
        "brd": (450, 270, 200, 110, "BACKEND=board", ["JSON plan + .bin for", "host/scenario_board.py;", "not run on hardware"], "host"),
        "ok": (710, 150, 220, 96, "PASS / FAIL", ["One line per expectation,", "verdict; exit 0 / 1"], "test")},
        "make scenario S=<yaml> BACKEND=iss|rtl|board", (20, 0, 924, 400))
    h(d, B["yaml"], B["sc"], 48, "mem", 1)
    v(d, B["sc"], B["rej"], 85, "ret", 2)
    d.arrow([(390, 198), (448, 198)], "out", badges=[(3, 0, "up", 0.25)])
    for y in (85, 325):
        d.arrow([(430, 198), (430, y), (448, y)], "out")
    d.arrow([(650, 198), (708, 198)], "ret", badges=[(4, 0, "up", 0.3)])
    d.arrow([(650, 85), (690, 85), (690, 198)], "ret", head=False)
    d.arrow([(650, 325), (690, 325), (690, 246), (708, 246)], "ret", badges=[(5, 0, "down", 0.4)], opacity=0.2)
    finish(d, ["mem", "out", "ret"], ["mem", "host", "cleo", "test"],
           [("Check", [(1, "YAML → runner", "Programs and -D options, engines, pins the RP2350 or a Pmod drives, stimulus (host writes, faults, seeded campaign, partners), expected streams, events, waveforms"),
                       (2, "Runner → rejected", "An engine, pad or memory region claimed twice, a chip-driven pad driven from outside (:od / :shared excepted), link pads, slot maps, LFSR users, CLK_HZ")]),
            ("Run", [(3, "Runner → backend", "ISS by default; BACKEND=rtl for scenarios that list it (uart_echo, can_uart): cocotb in lockstep with the ISS over the real host link; BACKEND=board writes a JSON plan and the .bin"),
                     (4, "ISS / RTL → verdict", "One PASS / FAIL line per expectation, then the verdict"),
                     (5, "Board → verdict", "MicroPython: host writes, faults, PWM partners and stream checks; pad and partner-model checks SKIP, so the run ends INCOMPLETE (drawn faint: not run)")]),
            ("Note", [("i", "Tests", "sw/tests/test_scenario.py: all 7 files pass on the ISS, mutated expects fail, each conflict rule rejects; test/test_scenario.py runs uart_echo.yaml on the RTL."),
                      ("i", "Proves", "One file describes a bench, the same expectations run on the ISS and the RTL, and conflicting setups are refused before loading."),
                      ("i", "Does not prove", "The board backend (not run on hardware), or anything a scenario does not state as an expectation.")])],
           "v21_scenario", "docs/HOST_INTERFACE.md section 10; docs/spec/scenario_design.md; host/scenario.py, host/scenario_board.py; scenarios/; sw/tests/test_scenario.py; test/test_scenario.py")


def v22_trial():
    d = D(W, "22 · Flexibility trial: five protocols drawn by a public beacon, on the frozen chip")
    B = pipeline(d, {
        "drw": (36, 150, 150, 96, "drand quicknet", ["Round 34901812,", "12-17 12:00 UTC"], "hip"),
        "py": (216, 150, 150, 96, "sw/trial/draw.py", ["First 5 of 25 by", "SHA-256 order"], "host"),
        "new": (396, 150, 160, 96, "Per protocol", ["Program, partner", "model, tests"], "mem"),
        "c12": (600, 40, 180, 90, "Criteria 1, 2", ["Lint; ISS vs a partner", "model from the spec"], "test", 30),
        "c34": (600, 150, 180, 96, "Criteria 3, 4", ["RTL pads = ISS every", "clock; Gate 2 netlist"], "test", 30),
        "c56": (600, 266, 180, 96, "Criteria 5, 6", ["sigrok on the RTL pads;", "src/ = tag rtl-freeze"], "test", 30),
        "ok": (810, 150, 120, 96, "4 / 5 PASS", ["lpc FAIL:", "decoder"], "test")},
        "72 h box from the draw, to 2026-12-20 12:00 UTC", (20, 0, 924, 390))
    h(d, B["drw"], B["py"], 48, "out", 1)
    h(d, B["py"], B["new"], 48, "out", 2)
    d.arrow([(556, 198), (598, 198)], "out")
    for y in (85, 314):
        d.arrow([(578, 198), (578, y), (598, y)], "out")
    for y in (85, 314):
        d.arrow([(780, y), (795, y), (795, 198)], "ret", head=False)
    d.arrow([(780, 198), (808, 198)], "ret")
    for b, n in (("c12", 3), ("c34", 4), ("c56", 5)):
        x, y = B[b][0], B[b][1]
        d.badge(x + 20, y + 18, n)
    d.badge(822, 136, 6)
    finish(d, ["out", "ret"], ["hip", "host", "mem", "test"],
           [("Draw", [(1, "drand → draw.py", "Randomness and signature of round 34901812, published 2026-12-17 12:00:00 UTC; draw.py checks randomness = SHA-256(signature)"),
                      (2, "draw.py → protocols", "1 tdm, 2 lpc, 3 em4100, 4 qi, 5 maple; nothing for a pool protocol was written before the draw")]),
            ("Criteria", [(3, "Program, ISS", "Assembled with lint as errors; ISS tests pass: tdm 56, lpc 36, em4100 54, qi 136, maple 37"),
                          (4, "RTL, gate level", f"3 / 3 cocotb tests each; the same 3 / 3 on the netlist of gds run {GDS_SIGNOFF}, random and X power-up"),
                          (5, "Decode, chip", "sigrok 2 / 2 for tdm, em4100, qi, maple, 0 / 2 for lpc; src/, ISA, assembler and ISS unchanged")]),
            ("Verdict", [(6, "Criteria → verdict", "4 of 5 PASS; lpc FAILs criterion 5: sigrok's lpc decoder reads no I/O write or read with wait states (own decoder: 3 / 3)")]),
            ("Note", [("i", "Time", "Started 1 h 30 min into the box; about 3 h 50 min in all, review included; first passing versions after 20–31 min."),
                      ("i", "CI", f"On main, 15 of the 191 system tests in test run {TEST} are trial tests."),
                      ("i", "Proves", "Protocols nobody chose ran on the frozen chip with only new programs, models and tests, at ISS, RTL and gate level."),
                      ("i", "Does not prove", "Hardware (nothing ran on a board); static timing (no .deadline in the five programs); em4100 and qi ran time-scaled at RTL and GL.")])],
           "v22_trial", f"docs/FLEXIBILITY_TRIAL.md; sw/trial/draw.py, new_protocol.py; test run {TEST}; gds run {GDS_SIGNOFF}; D421, D538")


def v23_fpga():
    d = D(W, "23 · FPGA board run: the frozen RTL on an Arty S7-25 with real pins")
    d.container(270, 60, 270, 236, "Arty S7-25, 50 MHz", role="board")
    B = pipeline(d, {
        "bit": (36, 76, 170, 96, "cleo_arty_s7_25.bit", ["src/ = tag rtl-freeze,", "built in 7dfcfc0"], "mem"),
        "pc": (36, 210, 170, 96, "PC", ["Terminal, or", "fpga/tools/cleo_pc.py"], "host"),
        "fpga": (290, 100, 230, 176, "Cleo RTL on the FPGA", ["ROM images 0–3 (SW1, SW0,", "BTN0), or programs", "loaded from the PC"], "cleo"),
        "la": (590, 100, 140, 96, "Logic analyzer", ["Standard decoders", "on the JD pins"], "hip"),
        "ok": (770, 60, 160, 270, "11 / 11 tests", ["One board,", "2026-12-18"], "test", 70)})
    d.arrow([(206, 124), (288, 124)], "mem", badges=[(1, 0, "up")])
    d.arrow([(206, 250), (288, 250)], "line", both=True, badges=[(2, 0, "up")])
    d.arrow([(520, 148), (588, 148)], "line", badges=[(3, 0, "up")])
    d.arrow([(730, 148), (768, 148)], "ret", badges=[(4, 0, "up")])
    d.arrow([(121, 306), (121, 316), (768, 316)], "ret", badges=[(5, 1, "down", 0.3)])
    finish(d, ["mem", "line", "ret"], ["mem", "host", "cleo", "hip", "test"],
           [("Setup", [(1, "Bitstream → FPGA", "The hand-over bitstream (SHA-256 in SHA256SUMS), built 2026-12-16 from src/ = tag rtl-freeze; openFPGALoader or Vivado Lab"),
                       (2, "PC ↔ FPGA", "USB serial: a terminal for the UART echo (image 0), or PC mode (SW3 on): cleo_pc.py is the host, link at 3.125 Mbaud")]),
            ("Run", [(3, "FPGA → analyzer", "Programs drive the Pmod pins; the analyzer decodes them"),
                     (4, "Analyzer → verdict", "UART 115200 and 1 Mbaud; SPI 1 MHz \"Cleo\", 4 MHz; I2C 100 kHz (ACK only with pull-ups), ~300 kHz; PWM 1 ms; Manchester 1 Mbit/s; WS2812; CAN 250 kbit/s ID 0x123, CRC right, no ACK (one node)"),
                     (5, "PC → verdict", "Text echoes; PC mode reads chip ID 0x4A10, programs load and read back")]),
            ("Note", [("i", "Who", "Reported by a team member on 2026-12-18: one Arty S7-25 at 50 MHz; the manual's \"expected\" values come from simulation."),
                      ("i", "Proves", "The frozen RTL works in real hardware: real pins, the real host protocol, signals that standard decoders accept."),
                      ("i", "Does not prove", "The chip's speed, power or pads (different technology), the SRAM macro (the FPGA has its own memory), Ethernet or USB on a cable, the Arty A7-100T.")])],
           "v23_fpga", "docs/FPGA_MANUAL_ARTY_S7.md (Tested on a board, sections 2, 5, 8); fpga/handover/arty_s7_25/SHA256SUMS; docs/VERIFICATION.md 7, 9")


def v24_overview():
    d = D(W, "24 · Every method, by the layer it checks")
    cols = [
        (36, 132, "Spec, ISA", ["docs/spec,", "isa.yaml"], "mem", [(2, "ISA source")]),
        (186, 140, "ISS, programs", ["jspe_iss.py,", "jspe_asm.py"], "cleo",
         [(3, "ISS tests"), (4, "Arming bounds"), (17, "Margin"), (21, "Scenarios"), (22, "Trial")]),
        (344, 150, "RTL", ["src/ = tag", "rtl-freeze"], "cleo",
         [(1, "Lint, structure"), (5, "Block tests"), (6, "Engine lockstep"), (7, "System lockstep"), (8, "Random"),
          (9, "Coverage"), (10, "Formal"), (11, "Mutation"), (18, "sigrok"), (19, "Interop"), (20, "PIO link")]),
        (512, 140, "Netlist", ["Post-layout,", "Gate 2"], "cleo",
         [(12, "Gate level"), (13, "SDF timing"), (14, "Equivalence"), (16, "Power, IR drop")]),
        (670, 120, "Layout", ["GDS, IHP", "SG13 CMOS5L"], "cleo", [(15, "Sign-off")]),
        (808, 122, "FPGA", ["Arty S7-25"], "cleo", [(23, "Board run")])]
    for x, w, t, subs, role, items in cols:
        d.box(x, 70, w, 420, t, subs, role=role, title_dy=24)
        for i, (n, lab) in enumerate(items):
            y = 174 + i * 30
            d.badge(x + 20, y, n)
            d.text(x + 38, y, lab, color="text")
    for a, b in ((168, 186), (326, 344), (494, 512), (652, 670)):
        d.arrow([(a, 100), (b - 2, 100)], "mem")
    d.arrow([(419, 70), (419, 46), (869, 46), (869, 68)], "mem")
    finish(d, ["mem"], ["mem", "cleo"],
           [("Spec and ISS", [(2, "ISA source", "One isa.yaml generates the assembler's, the ISS's, the RTL's and the formal encodings"),
                              (3, "ISS tests", "112 programs against bus models written from the standards; 84 with random generators; 99 in the arming sweep"),
                              (4, "Arming bounds", "The assembler's static bound is never below the ISS's measured time"),
                              (17, "Margin", "Clock error and timing sweeps against the predicted boundary"),
                              (21, "Scenarios", "One YAML bench run on the ISS (and the RTL), conflicts refused"),
                              (22, "Trial", "Five drawn protocols, ISS to gate level, on the frozen chip")]),
            ("RTL", [(1, "Lint, structure", "Verilator and yosys: no warnings, loops or latches"),
                     (5, "Block tests", "Each block against ARCH.md"),
                     (6, "Engine lockstep", "One engine = ISS, internal state every clock"),
                     (7, "System lockstep", "Whole chip = ISS on all output pads every clock, bus models on the pads"),
                     (8, "Random", "Random programs and protocol traffic, chip vs ISS"),
                     (9, "Coverage", "Line, branch, expression, toggle; formal covers"),
                     (10, "Formal", "Properties from the spec proven per block"),
                     (11, "Mutation", "Broken RTL must fail a formal proof"),
                     (18, "sigrok", "Third-party decoders read the RTL pads"),
                     (19, "Interop", "OpenOCD, the Linux USB stack and Linux ARP talk to the simulation"),
                     (20, "PIO link", "The RP2350 PIO host link on a checked model")]),
            ("Netlist and layout", [(12, "Gate level", "System tests on the post-layout netlist"),
                                    (13, "SDF timing", "The same with slow-corner delays and timing checkers"),
                                    (14, "Equivalence", "Netlist = RTL in every output and register"),
                                    (15, "Sign-off", "STA at 3 corners, DRC, LVS, antenna, TT precheck"),
                                    (16, "Power, IR drop", "Power from workloads; grid drop by hand")]),
            ("FPGA", [(23, "Board run", "The frozen RTL on an Arty S7-25 with a logic analyzer")]),
            ("Note", [("i", "Shared weak point", "ISS and RTL come from one reading of the spec; independent bus models, formal properties and reviews are the counterweight."),
                      ("i", "Does not prove", "That the chip works (no silicon), anything analog, Ethernet or USB on a real link, measured timing margins.")])],
           "v24_overview", "docs/VERIFICATION.md sections 1, 2, 7 and 9; diagrams 1–23")


def build_all():
    v01_lint()
    v02_isa_source()
    v03_iss_tests()
    v04_bounds()
    v05_block_tests()
    v06_engine_lockstep()
    v07_system_lockstep()
    v08_random()
    v09_coverage()
    v10_formal()
    v11_mutation()
    v12_gate_level()
    v13_sdf()
    v14_neteq()
    v15_signoff()
    v16_power()
    v17_margin()
    v18_sigrok()
    v19a_openocd()
    v19b_usbip()
    v19c_arp_tap()
    v20_pio_model()
    v21_scenario()
    v22_trial()
    v23_fpga()
    v24_overview()
