# Top-level folders and files in README.md, checked against git ls-files. usage: repo_tree.py [--write]; exit 1 if one has no line here
import re, subprocess, sys

MAP = """
.claude/ | rules, phase commands and subagents for Claude Code
.devcontainer/ | the toolchain as a container
.github/ | CI workflows and shared install steps
diagrams/ | 68 numbered diagrams, schematics, wiring guides, their generator
docs/ | all documents, the spec and the protocol programs
files/ | every file of the ASIC flow, step by step
formal/ | proofs, properties and planted errors
host/ | MicroPython library and demos for the RP2350
scenarios/ | test benches, one YAML file each
scripts/ | checks, reports and flow helpers
src/ | the RTL in Verilog, frozen
src_hardcaml/ | the same RTL in Hardcaml, proven equivalent
sw/ | assembler, simulator, their tests, protocol template
template/ | start here: guide from clone to board
test/ | simulation of the chip with cocotb
.gitignore | files git leaves out
CLAUDE.md | working rules the models followed
LICENSE | Apache-2.0
Makefile | every command; `make help` lists them
PROGRESS.md | progress log of the AI-assisted work
README.md | this page
info.yaml | Tiny Tapeout project file: pins, sources, tiles
"""
DOC = "README.md"
BLOCK = re.compile(r"(?<=folder or file has no line here\.\n\n).*?(?=\n\n)", re.S)


def tree():
    files = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")[:-1]
    top = {f.split("/")[0] + ("/" if "/" in f else "") for f in files}
    rows = [[x.strip() for x in line.split("|", 1)] for line in MAP.strip().split("\n")]
    names = [n for n, _ in rows]
    if set(names) != top:
        sys.exit("repo_tree: no line for %s; no tracked file for %s" % (sorted(top - set(names)), sorted(set(names) - top)))
    long = [n for n, t in rows if len(t.split()) >= 10]
    if long:
        sys.exit("repo_tree: ten words or more for " + ", ".join(long))
    return "| Path | What it holds |\n|---|---|\n" + "\n".join("| [%s](%s) | %s |" % (n, n.rstrip("/"), t) for n, t in rows)


if __name__ == "__main__":
    t = tree()
    if "--write" in sys.argv:
        s = open(DOC, encoding="utf-8").read()
        open(DOC, "w", encoding="utf-8").write(BLOCK.sub(lambda m: t, s))
    else:
        print(t)
