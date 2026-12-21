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


def build_all():
    v01_lint()
    v02_isa_source()
    v03_iss_tests()
