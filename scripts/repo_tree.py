# File tree in README.md from git ls-files. usage: repo_tree.py [--write]; exit 1 if a tracked file has no line here
import fnmatch, re, subprocess, sys

MAP = """
src/ | RTL (Verilog-2005), flat as Tiny Tapeout requires
src/tt_um_notcleo_jspe.v | top module
src/jspe_*.v | the 18 blocks: engine, sequencer, shifter, timer, pins, link, memory, Ethernet RX, ...
src/jspe_isa.vh | instruction encodings, generated from docs/spec/isa.yaml
src/RM_IHPSG13_*.v | empty shell of the IHP SRAM macro, for synthesis
src/config.json, src/pdn_cfg.tcl | flow settings and power grid
sw/ | PC tools in Python
sw/jspe_asm.py | assembler
sw/jspe_iss.py | cycle-accurate simulator (ISS)
sw/jspe_lint.py | read-before-write check for programs
sw/gen_isa.py, sw/isa_def.py | encodings from isa.yaml
sw/pio_emu.py | RP2350 PIO model for the host link
sw/tests/ | ISS and assembler tests, independent bus models
sw/trial/ | flexibility-trial draw and the new-protocol template
test/ | simulation of the chip (cocotb)
test/test*.py | system tests, RTL in lockstep with the ISS
test/unit/ | block tests, one folder per block
test/interop_*.py | Linux and OpenOCD talk to the simulated chip
test/power_gl.py | workloads for the power runs
test/cycles_rtl.py | cycle counts on the RTL against the ISS
test/power_replay.py | recorded host and pad inputs replayed on the netlist, for the power figures
test/sdf_*, test/gl_rand.v | helpers for the timing and gate-level simulation
test/ihp_sram/ | IHP's simulation model of the SRAM
test/tb.v, test/Makefile | testbench and make targets
test/sigrok_hook.py | records pads for the sigrok check
test/requirements.txt, test/README.md | Python packages; how to run
formal/ | SymbiYosys proofs
formal/*.sby | one proof job per block
formal/fv_* | the properties and their environments
formal/jspe_fv_isa.vh, formal/equiv_ties.txt | encodings and nets the proofs use
formal/mutants/ | errors planted to test the proofs
formal/RESULTS.md, formal/PLAN.md | result per property; plan
host/ | code for the RP2350 on the demo board (MicroPython)
host/jspe.py | loader and streams over the host link
host/scenario*.py | runs the benches in scenarios/, on the PC or the board
host/*.py | protocol layers on top of the programs
host/examples/ | demos, with the demo-board echo script
scenarios/ | one YAML per bench: programs, pins, stimulus, expected traffic
docs/ | reader documents: a few complete pages
docs/spec/ | the spec; programs/ = every protocol program and its design note
docs/*.md, docs/*.pdf | protocols, wiring, architecture, ISA, software, verification, timing, area, power, decisions, limits
docs/images/ | pictures for the README and the datasheet
docs/ai/, docs/history/ | prompt list; process records
docs/scenarios/ | every program and mode as a list, with the measured cycle counts
docs/trial_logs/ | logs of the flexibility trial
diagrams/ | 63 numbered flow diagrams, schematics and wiring guides (SVG), indexed in DIAGRAMS.md
diagrams/0*/, diagrams/isa/ | the diagrams, by topic
diagrams/layout/ | labelled chip layout and pin headers
diagrams/schematics/, diagrams/schematics/spice/ | external circuit per protocol; three extra SPICE plots with netlists
diagrams/wiring/ | wiring guides with the demo board, not built
diagrams/gen/ | the scripts that draw them
diagrams/*.md | index and plan
files/ | one folder per ASIC flow step, from PDK to precheck, naming its files
src_hardcaml/ | the same RTL in Hardcaml, every module proven equivalent to src/; the chip is built from src/
scripts/ | doc lint, cycle counts, sigrok check, gate-level, power, layout and flow helpers
.github/ | CI
.github/workflows/ | test, verify, gds, sdf, neteq, power, docs, interop, hardcaml, freeze, full
.github/actions/ | shared install steps
.claude/ | Claude Code rules, phase commands and subagents
.devcontainer/ | the toolchain as a container
Makefile | every command; make help lists them
info.yaml | Tiny Tapeout project file: pins, sources, tiles
CLAUDE.md, PROGRESS.md | rules and progress log of the AI-assisted work
README.md, LICENSE, .gitignore |
"""
DOC = "README.md"
BLOCK = re.compile(r"(?<=no line here\.\n\n```\n).*?(?=\n```\n)", re.S)


def tree():
    files = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")[:-1]
    left = set(files)
    rows = [(n.strip().split(", "), c.strip()) for n, c in (line.split("|", 1) for line in MAP.strip().split("\n"))]
    parents = {n.split("/")[0] + "/" for names, _ in rows for n in names if "/" in n.rstrip("/")}
    for names, _ in rows:
        for p in names:
            hit = [f for f in files if fnmatch.fnmatchcase(f, p + "*" if p.endswith("/") else p)]
            if not hit:
                sys.exit(f"repo_tree: '{p}' matches no tracked file")
            if p not in parents:  # a folder with its own lines below must be covered by them
                left -= set(hit)
    if left:
        sys.exit("repo_tree: no line for " + ", ".join(sorted(left)))
    out, tops = ["."], [r for r in rows if "/" not in r[0][0].rstrip("/")]
    for i, (names, note) in enumerate(tops):
        last = i == len(tops) - 1
        out.append((("└── " if last else "├── ") + ", ".join(names), note))
        kids = [r for r in rows if r[0][0].startswith(names[0]) and r is not tops[i]] if names[0].endswith("/") else []
        for j, (kn, knote) in enumerate(kids):
            text = ", ".join(k[len(names[0]):] for k in kn)
            out.append(("│   " + ("└── " if j == len(kids) - 1 else "├── ") + text, knote))
    width = 34
    return "\n".join(l if isinstance(l, str) else (l[0].ljust(width) + (" " if len(l[0]) >= width else "") + l[1]).rstrip() for l in out)


if __name__ == "__main__":
    t = tree()
    if "--write" in sys.argv:
        s = open(DOC, encoding="utf-8").read()
        open(DOC, "w", encoding="utf-8").write(BLOCK.sub(lambda m: t, s))
    else:
        print(t)
