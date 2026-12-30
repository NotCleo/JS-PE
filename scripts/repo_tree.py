# Top level of the repository as a tree -L 1 code block in README.md, checked against git ls-files. usage: repo_tree.py [--write]; exit 1 if one has no line here
import re, subprocess, sys

MAP = """
.claude/ | rules, phase commands and subagents for Claude Code
.devcontainer/ | the container for VS Code and GitHub Codespaces
.github/ | CI workflows, shared install steps, issue form
diagrams/ | 69 numbered diagrams, schematics, wiring guides, their generator
docs/ | design, verification and usage documents, protocol programs
files/ | every file of the ASIC flow, step by step
formal/ | proofs, properties and planted errors
host/ | MicroPython library and demos for the RP2350
scenarios/ | test benches, one YAML file each
scripts/ | checks, reports and flow helpers
src/ | the RTL in Verilog, frozen
src_hardcaml/ | the same RTL in Hardcaml, proven equivalent
sw/ | assembler, simulator, their tests, protocol template
template/ | step-by-step guide, from clone to board
test/ | simulation of the chip with cocotb
tools/ | pinned versions, OSS CAD Suite installer, driver bench
.dockerignore | files the image build may read
.gitattributes | line endings, LF on every system
.gitignore | files git leaves out
CLAUDE.md | working rules the models followed
Dockerfile | the image with every tool, pinned
LICENSE | Apache-2.0
Makefile | every command, listed by make help
PROGRESS.md | progress log of the AI-assisted work
README.md | this page
cleo.sh | one script for every task, ./cleo.sh list
info.yaml | Tiny Tapeout project file: pins, sources, tiles
requirements.lock | the same packages with hashes
requirements.txt | every Python package with its version
"""
DOC = "README.md"
BLOCK = re.compile(r"(?<=folder or file is missing here\.\n\n)(?:TREE|```text\n.*?\n```)(?=\n\n)", re.S)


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
    w = max(len(n) for n in names) + 2
    lines = ["%s %s# %s" % ("└──" if i == len(rows) - 1 else "├──", n.ljust(w), t) for i, (n, t) in enumerate(rows)]
    return "```text\n.\n" + "\n".join(lines) + "\n```"


if __name__ == "__main__":
    t = tree()
    if "--write" in sys.argv:
        s = open(DOC, encoding="utf-8").read()
        if len(BLOCK.findall(s)) != 1:
            sys.exit("repo_tree: no place for the tree in " + DOC)
        open(DOC, "w", encoding="utf-8").write(BLOCK.sub(lambda m: t, s))
    else:
        print(t)
