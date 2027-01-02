# Top-level folders of the repository as a code block in README.md, checked against git ls-files. usage: repo_tree.py [--write]; exit 1 if one has no line here
import re, subprocess, sys

MAP = """
.claude/ | rules, phase commands and subagents for Claude Code
.devcontainer/ | the container for VS Code and GitHub Codespaces
.github/ | CI workflows, shared install steps, issue form
diagrams/ | 74 numbered diagrams, schematics, wiring guides, their generator
docs/ | numbered pages; spec/programs/ has the protocol programs
files/ | inputs, scripts and reports of the layout flow
fpga/ | prototype on an FPGA board, not the chip
formal/ | proofs, properties and planted errors
host/ | MicroPython library and demos for the RP2350
scenarios/ | runnable test benches, one YAML file each
scripts/ | checks, reports and flow helpers
src/ | the RTL in Verilog, frozen
src_hardcaml/ | the same RTL in Hardcaml, proven equivalent
sw/ | assembler, simulator, and their tests in sw/tests/
template/ | guide and files for your own protocol
test/ | tests of the Verilog with cocotb
tools/ | pinned versions, OSS CAD Suite installer, driver bench
simulator/ | the chip in the browser, with a program editor
"""
DOC = "README.md"
BLOCK = re.compile(r"(?<=folder is missing here\.\n\n)(?:TREE|```text\n.*?\n```)(?=\n\n)", re.S)


def tree():
    files = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")[:-1]
    top = {f.split("/")[0] + "/" for f in files if "/" in f}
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
