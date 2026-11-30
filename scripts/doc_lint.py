#!/usr/bin/env python3
# I-11 doc lint: cited repo paths and run IDs exist, counts equal their sources, info.md follows HOSTIF 6, result tables
# carry an "as of <commit>" stamp, no tracked doc cites the private raw inputs. usage: doc_lint.py [--runs] (--runs: check run IDs with gh). Exit 1 on any finding.
import glob, os, re, subprocess, sys

REPO = "NotCleo/JS-PE"
DOCS = ["README.md"] + sorted(glob.glob("docs/*.md")) + sorted(glob.glob("docs/spec/*.md")) + \
       sorted(glob.glob("docs/spec/programs/*.md"))
SKIP = {"docs/DECISIONS.md"}  # dated log: old paths and counts are history
TOP = ("src", "sw", "host", "formal", "scripts", "test", "docs", "scenarios", ".github")
STAMPED = {"README.md": "## 8. Verification", "docs/VERIFICATION.md": "## 2. Methods"}
# paths in other repos, cited with their repo name
EXTERNAL = {"src/ttboard/pins/gpio_map_dbv3.py", "src/rp2350/hardware_regs/include/hardware/regs/io_bank0.h"}


PRIVATE = "docs/" + "inputs"  # gitignored raw inputs; split so this file does not match


def num(s):
    return int(s.replace(" ", "").replace(" ", "").replace(",", ""))


def facts():
    f = {}
    res = open("formal/RESULTS.md").read()
    secs = re.split(r"(?m)^## ", res)[1:]
    per, cov = {}, {}
    for s in secs:
        b = s.split()[0]
        rows = [l for l in s.splitlines() if re.match(r"\| [ah]_\w+", l)]
        per[b] = len(rows)
        extra = [l for l in s.splitlines() if l.startswith("Other covers")]
        cov[b] = len(re.findall(r"\bc_\w+(?:\[\d+\])?@", "\n".join(rows + extra)))  # arb covers are indexed
    f["blocks"], f["props"], f["covers"], f["per"], f["cov"] = len(per), sum(per.values()), sum(cov.values()), per, cov
    mut = {}
    for b, t, c, e in re.findall(r"(?m)^- (\w+): (\d+) tried, (\d+) caught(?:, \d+ survivors \((\d+) equivalent)?", res):
        mut[b] = (int(t), int(c), int(e or 0))
    f["mut"] = mut
    f["mut_tried"] = sum(v[0] for v in mut.values())
    f["mut_caught"] = sum(v[1] for v in mut.values())
    f["mut_eq"] = sum(v[2] for v in mut.values())
    f["cocotb"] = sum(open(p).read().count("@cocotb.test") for p in glob.glob("test/test*.py"))
    f["unit"] = sum(open(p).read().count("@cocotb.test") for p in glob.glob("test/unit/**/*.py", recursive=True))
    env = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONPATH="")
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-m", "not slow", "sw/tests"],
                         capture_output=True, text=True, env=env).stdout
    m = re.search(r"(\d+)/(\d+) tests collected", out) or re.search(r"(\d+) tests? collected", out)
    if m:
        f["sw_fast"], f["sw_all"] = int(m.group(1)), int(m.group(m.lastindex))
        f["sw_slow"] = f["sw_all"] - f["sw_fast"]
    return f


# (file, regex, fact keys per group); a pattern that no longer matches is a finding too, so wording changes are seen
COUNTS = [
    ("README.md", r"([\d ]+)/([\d ]+) system tests at RTL", ["cocotb", "cocotb"]),
    ("README.md", r"([\d ]+) assembler/simulator tests", ["sw_all"]),
    ("README.md", r"([\d ]+) formal properties proven", ["props"]),
    ("README.md", r"Assembler and simulator tests \| ([\d ]+) in `make swtest` and CI[^;|]*; ([\d ]+) slow ones", ["sw_fast", "sw_slow"]),
    ("README.md", r"RTL block tests \| ([\d ]+) \|", ["unit"]),
    ("README.md", r"System tests, RTL and simulator in lockstep \| ([\d ]+)/([\d ]+)", ["cocotb", "cocotb"]),
    ("README.md", r"Formal proofs \(SymbiYosys, (\d+) blocks\) \| ([\d ]+) properties proven", ["blocks", "props"]),
    ("README.md", r"([\d ]+) of ([\d ]+) mutants caught, (\d+) equivalent", ["mut_caught", "mut_tried", "mut_eq"]),
    ("docs/VERIFICATION.md", r"([\d ]+) properties proven, ([\d ]+) covers reached", ["props", "covers"]),
    ("docs/VERIFICATION.md", r"([\d ]+) mutants: ([\d ]+) caught, (\d+) equivalent", ["mut_tried", "mut_caught", "mut_eq"]),
    ("docs/VERIFICATION.md", r"`make swtest`: ([\d ]+) tests \(\d{4}-\d\d-\d\d:[^;|]*; ([\d ]+) slow", ["sw_fast", "sw_slow"]),
    ("docs/VERIFICATION.md", r"engine against the ISS \| ([\d ]+) tests pass", ["unit"]),
    ("docs/VERIFICATION.md", r"`make test`: ([\d ]+)/([\d ]+)", ["cocotb", "cocotb"]),
]


def check_counts(f, out):
    for path, rx, keys in COUNTS:
        ms = list(re.finditer(rx, open(path).read()))
        if not ms:
            out.append(f"{path}: count pattern not found: {rx}")
        for m in ms:
            for i, k in enumerate(keys, 1):
                if k in f and num(m.group(i)) != f[k]:
                    out.append(f"{path}: '{m.group(0)}': {k} = {f[k]}")
    # ARCHITECTURE block table: '[jspe_x](..)' or top row: 'N properties' and 'C/T mutants (E equivalent)'
    for line in open("docs/ARCHITECTURE.md"):
        m = re.match(r"\| \[(jspe_\w+|tt_um_\w+)\]", line)
        if not m:
            continue
        b = "top" if m.group(1).startswith("tt_um") else m.group(1)[5:]
        p = re.search(r"(\d+) properties", line)
        if p and int(p.group(1)) != f["per"].get(b):
            out.append(f"docs/ARCHITECTURE.md: {m.group(1)} '{p.group(0)}': RESULTS.md has {f['per'].get(b)}")
        q = re.search(r"(\d+)/(\d+) mutants(?: \((\d+) equivalent\))?", line)
        if q and b in f["mut"]:
            t, c, e = f["mut"][b]
            if (int(q.group(1)), int(q.group(2)), int(q.group(3) or 0)) != (c, t, e):
                out.append(f"docs/ARCHITECTURE.md: {m.group(1)} '{q.group(0)}': RESULTS.md has {c}/{t} ({e} equivalent)")
        if b in f["per"] and not p and b != "mem":
            out.append(f"docs/ARCHITECTURE.md: {m.group(1)} has a proof in RESULTS.md but no property count")


def check_table(f, out):
    # VERIFICATION 3: one row per RESULTS.md block plus Total; properties, covers, mutants equal the results
    text = open("docs/VERIFICATION.md").read()
    i = text.find("## 3. Formal results per block")
    sec = text[i:text.find("\n## ", i + 1)] if i >= 0 else ""
    cells = [[c.strip() for c in l.split("|")[1:-1]] for l in sec.splitlines() if l.startswith("|")]
    rows = {c[0]: c for c in cells[2:] if len(c) == 6}
    want = {b: (f["per"][b], f["cov"][b], f["mut"].get(b)) for b in f["per"]}
    want["Total"] = (f["props"], f["covers"], (f["mut_tried"], f["mut_caught"], f["mut_eq"]))
    for b in sorted(set(want) | set(rows)):
        if b not in rows or b not in want:
            out.append(f"docs/VERIFICATION.md section 3: row '{b}' {'missing' if b in want else 'not in RESULTS.md'}")
            continue
        p, c = re.match(r"\d+", rows[b][1]), re.fullmatch(r"\d+", rows[b][3])
        m = re.fullmatch(r"(\d+)/(\d+)(?:, (\d+) equivalent)?", rows[b][4])
        got = (p and int(p.group()), c and int(c.group()), m and (int(m.group(2)), int(m.group(1)), int(m.group(3) or 0)))
        for name, g, w in zip(("properties", "covers", "mutants (tried, caught, equivalent)"), got, want[b]):
            if g != w:
                out.append(f"docs/VERIFICATION.md section 3: {b} {name} {g}, RESULTS.md has {w}")


def check_paths(path, text, out):
    for m in re.finditer(rf"github\.com/{REPO}/(?:blob|tree)/main/([^)\s#?\"'>]+)", text):
        if not os.path.exists(m.group(1).rstrip("/")):
            out.append(f"{path}: missing {m.group(1)}")
    for m in re.finditer(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", text):
        t = m.group(1)
        if re.match(r"\w+:", t) or t.startswith("/") or t.startswith("../../workflows/"):  # GitHub badge routes
            continue
        if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(path), t))):
            out.append(f"{path}: missing link target {t}")
    for m in re.finditer(r"`([\w.-]+/[\w./-]+)`", text):
        t = m.group(1)
        if t.split("/")[0] in TOP and t not in EXTERNAL and not re.search(r"[*<>]", t) and not os.path.exists(t.rstrip("/").split(":")[0]):
            out.append(f"{path}: missing `{t}`")


def check_private(out):
    ls = subprocess.run(["git", "ls-files", "-z", "*.md", "*.yaml", "*.yml", "*.json", "*.txt"], capture_output=True,
                        text=True, check=True).stdout
    for p in filter(os.path.isfile, ls.split("\0")):
        for n, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
            if PRIVATE in line:
                out.append(f"{p}:{n}: private path {PRIVATE}")


def check_runs(texts, out):
    ids = sorted({m for t in texts.values() for m in re.findall(r"(?<![\d.])(4\d{10})(?![\d.])", t)})
    for i in ids:
        r = subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs/{i}", "--jq", ".id"], capture_output=True, text=True)
        if r.returncode != 0 or r.stdout.strip() != i:
            out.append(f"run {i}: not found on {REPO}")
    return len(ids)


def check_info(out):
    # HOSTIF 6 load order as worded in info.md step 2: sync, write + read back, pads en = 0, init, pads on, run
    info = open("docs/info.md").read()
    steps = ["sync()", "reads back", "enable = 0", "initialisation instructions", "enables the pads", "starts the engines"]
    pos = [info.find(s) for s in steps]
    if -1 in pos or pos != sorted(pos):
        out.append(f"docs/info.md: load steps missing or out of HOSTIF 6 order: {dict(zip(steps, pos))}")
    hostif = open("docs/spec/HOSTIF.md").read()
    hostif = hostif[hostif.find("## 6."):hostif.find("## 7.")]
    order = ["`SYNC`", "`WRMEM` the image; `RDMEM`", "with `en` = 0", "`EXEC` the engine's initialisation",
             "again with `en` = 1", "`RUN m`"]
    hp = [hostif.find(s) for s in order]
    if -1 in hp or hp != sorted(hp):
        out.append(f"docs/spec/HOSTIF.md: section 6 wording changed, update doc_lint check_info: {dict(zip(order, hp))}")


def check_stamps(out):
    for path, anchor in STAMPED.items():
        text = open(path).read()
        i = text.find(anchor)
        m = re.search(r"[Aa]s of `?([0-9a-f]{7,40})`?", text[i:i + 4000]) if i >= 0 else None
        if not m:
            out.append(f"{path}: results table near '{anchor}' has no 'as of <commit>' stamp")
        elif subprocess.run(["git", "cat-file", "-e", m.group(1) + "^{commit}"], capture_output=True).returncode:
            out.append(f"{path}: stamp commit {m.group(1)} not in git")


def main():
    out = []
    texts = {p: open(p).read() for p in DOCS if p not in SKIP}
    for p, t in texts.items():
        check_paths(p, t, out)
    f = facts()
    if "sw_all" not in f:
        out.append("pytest --collect-only gave no count (pytest not installed?)")
    check_counts(f, out)
    check_table(f, out)
    check_info(out)
    check_stamps(out)
    check_private(out)
    nruns = check_runs(texts, out) if "--runs" in sys.argv else 0
    for l in out:
        print(l)
    print(f"doc_lint: {len(texts)} files, {len(out)} findings; formal {f['blocks']} blocks / {f['props']} properties / "
          f"{f['covers']} covers, mutants {f['mut_caught']}/{f['mut_tried']} ({f['mut_eq']} equivalent), cocotb "
          f"{f['cocotb']} system + {f['unit']} block, pytest {f.get('sw_fast')}/{f.get('sw_all')}"
          + (f", {nruns} run IDs checked" if nruns else ""))
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
