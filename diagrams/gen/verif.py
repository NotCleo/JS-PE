from dg import D
from build import save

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
    d = D(W, "1 · Lint: Verilator reads every RTL file with all warnings on")
    B = pipeline(d, {
        "src": (50, 70, 170, 96, "RTL sources", ["src/*.v and the", "generated jspe_isa.vh"], "mem"),
        "ver": (270, 70, 200, 96, "Verilator", ["--lint-only -Wall", "SRAM and flop builds"], "host"),
        "log": (520, 70, 170, 96, "build/lint.log", ["First 20 %Error and", "%Warning lines shown"], "mem"),
        "ok": (740, 70, 180, 96, "Clean", ["Exit 0 in both", "builds"], "test")},
        "Your PC: make lint, make check", (30, 24, 900, 166))
    h(d, B["src"], B["ver"], 48, "mem", 1)
    h(d, B["ver"], B["log"], 48, "ret", 2)
    h(d, B["log"], B["ok"], 48, "ret", 3)
    finish(d, ["mem", "ret"], ["mem", "host", "test"],
           [("Run", [(1, "src/ → Verilator", "make lint: every file in src/ with the top module, the SRAM build; make lint MEM=flop for the flop fallback"),
                     (2, "Verilator → lint.log", "-Wall, every warning except DECLFILENAME"),
                     (3, "lint.log → verdict", "Verilator's non-zero exit fails the target; the first 20 messages are printed; make check runs both builds")]),
            ("Note", [("i", "Proves", "The RTL passes Verilator -Wall (DECLFILENAME off) in both memory builds."),
                      ("i", "Does not prove", "Anything about behaviour: it is a static check of the source text."),
                      ("i", "Where", "make lint and make check run on a PC.")])],
           "v01_lint", "docs/VERIFICATION.md section 2 (lint row); Makefile targets lint and check")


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
    d = D(W, "3 · ISS and toolchain tests: every program against independent bus models")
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
            ("Note", [("i", "Proves", "Every program meets its protocol timing in the ISS, against models that share no code with it."),
                      ("i", "Slow tests", "The other 8 slow tests pass locally, outside CI (VERIFICATION.md 2)."),
                      ("i", "Does not prove", "That the RTL does the same (lockstep checks that); a timing rule that the ISS and a model both misread stays hidden.")])],
           "v03_iss_tests", "docs/VERIFICATION.md section 2 (ISS + toolchain, bus models); sw/tests/; full run 48608906344")


def v04_bounds():
    d = D(W, "4 · Static arming bound against the ISS sweep")
    B = pipeline(d, {
        "s": (36, 150, 150, 96, "Program .s", ["Every paper", "program"], "mem"),
        "asm": (240, 50, 190, 96, "sw/jspe_asm.py", ["Walks every path from", "each guarded instruction"], "host"),
        "iss": (240, 230, 190, 130, "sw/jspe_iss.py", ["Slot maps 0xE4, 0x00,", "0x44, 0x24", "x 4 slot phases"], "cleo"),
        "mod": (36, 300, 150, 80, "Stimulus", ["Models, events down", "to 0 clk apart"], "hip"),
        "bnd": (480, 50, 190, 96, "Bound per path", ["clk from a guard firing", "to the next guard armed"], "mem"),
        "mea": (480, 230, 190, 130, "Measured arming", ["T5: every .deadline path", "T6: every step of", "every program"], "mem"),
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
                         (5, "ISS → measured", "T5 measures every .deadline path; T6 every step of every program, and checks every .assume armed")]),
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
                      ("i", "Does not prove", "Blocks without a block test (jspe_mem, alu, timer, shift, epins, seq; the Ethernet helpers): engine lockstep, the eth_rx tests, system tests and formal cover them (VERIFICATION.md 7). Nor the glue between blocks.")])],
           "v05_block_tests", "docs/VERIFICATION.md sections 2 and 7 (RTL block tests); test/unit/; .github/workflows/test.yaml (unit job)")


def v06_engine_lockstep():
    d = D(W, "6 · Engine lockstep: one RTL engine against the ISS, clock by clock")
    B = pipeline(d, {
        "scn": (36, 60, 170, 96, "Scenarios", ["Instruction tests, paper", "programs, random code"], "mem"),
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
           [("Record", [(1, "Scenarios → ISS", "Instruction and timing vectors, the paper programs (UART, SPI, I2C, not designed in), random programs, some with undefined words"),
                        (2, "ISS → trace", "Per clock: the inputs, the expected outputs and the engine state")]),
            ("Replay", [(3, "Trace → replay", "Engine reset; where a trace starts mid-run, the ISS state is deposited first"),
                        (4, "Replay → RTL", "Each clock drives the inputs and mem_rdata (random bits when no read is valid)"),
                        (5, "RTL → replay", "At the falling edge: every output and every internal state register"),
                        (6, "Replay → verdict", "Any difference fails with the clock and the signal; cold-start traces compare outputs only, and nothing may be X")]),
            ("Note", [("i", "Size", "Default 16 seeds x 5 000 clk; full run 48608906344: 250 random seeds + 62 with undefined words x 20 000 clk, 6.24 M clk, 12/12 tests."),
                      ("i", "Proves", "The RTL engine equals the ISS engine, internal state included, on these traces."),
                      ("i", "Does not prove", "That the ISS is right (one reading of the spec), or the other blocks and their glue (system lockstep, diagram 7).")])],
           "v06_engine_lockstep", "docs/VERIFICATION.md section 2 (engine lockstep); test/unit/jspe_engine/test_jspe_engine.py, iss_trace.py; full.yaml lockstep job; full run 48608906344")


def build_all():
    v01_lint()
    v02_isa_source()
    v03_iss_tests()
    v04_bounds()
    v05_block_tests()
    v06_engine_lockstep()
