#!/usr/bin/env python3
# docs/test_index.md: every test file with what it checks, why, how to run it and its time. The texts are in docs/ci/test_files.txt,
# the times in docs/ci/test_times.csv (from the newest runs of the workflows test and verify).
# usage: test_index.py [--write | --check | --fetch [test run] [verify run]]   --check exits 1 if a test file has no line, a line has no file, or
# the page is old; --fetch reads the times of two runs with gh (default: the newest that passed on main), then writes
import csv, glob, json, os, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from mdblock import fit_tables, nb_tables

DATA, TIMES, PAGE = "docs/ci/test_files.txt", "docs/ci/test_times.csv", "docs/test_index.md"
FOLDERS = ("test/", "sw/tests/", "sw/indep/", "fpga/sim/", "fpga/formal/", "simulator/test/", "scenarios/")
NAME = re.compile(r"(^|/)(test_[^/]*|[^/]*_test|check[^/]*|[^/]*_check|tb|tb_[^/]*)\.(py|sh|v|js|mjs|html|ml)$")   # a test outside these folders
ELSEWHERE = ("formal/", "files/")           # formal/README.md has one row per block (formal_index.py checks it); files/ holds copies of reports


def tracked():
    return subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")[:-1]


def sections():
    out = []
    for n, line in enumerate(open(DATA, encoding="utf-8"), 1):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        f = [x.strip() for x in line.lstrip("= ").split(" |")]
        if line.startswith("= "):
            out.append((f[0], f[1] if len(f) > 1 else "", f[2] if len(f) > 2 else "", []))
            continue
        want = 3 if out[-1][0].startswith("Helpers") else 5
        if len(f) != want or not all(f[:3]):
            sys.exit("test_index: %s:%d has %d fields, wanted %d, the first three not empty" % (DATA, n, len(f), want))
        out[-1][3].append(f)
    return out


def times():
    return {r["file"]: float(r["seconds"]) for r in csv.DictReader(open(TIMES, encoding="utf-8"))} if os.path.exists(TIMES) else {}


def shown(s):
    return "under 1 s" if s < 1 else "%d s" % round(s) if s < 90 else "%d min" % round(s / 60)


def page():
    t, runs = times(), {r["run"]: r["workflow"] for r in csv.DictReader(open(TIMES, encoding="utf-8"))} if os.path.exists(TIMES) else {}
    link = lambda p: "[%s](../%s)" % (re.sub(r"^(test/unit/|test/|sw/tests/|sw/indep/|simulator/|fpga/|scenarios/|scripts/)", "", p), p)
    md, lost = [], []
    secs = sections()
    md += ["| Part | Files |", "|---|---|"] + ["| [%s](#%s) | %d |" % (s[0], slug(s[0]), len(s[3])) for s in secs] + ["| [Not tested, and why](#not-tested-and-why) | - |", ""]
    for title, text, how, rows in secs:
        md += ["## " + title, ""] + ([text, ""] if text else [])
        if title.startswith("Helpers"):
            md += ["| File | What it is | Used by |", "|---|---|---|"] + ["| %s | %s | %s |" % (link(p), a, b) for p, a, b in rows] + [""]
            continue
        md += ["| File | What it checks | Why | How to run | Time |", "|---|---|---|---|---|"]
        for p, what, why, cmd, took in rows:
            if not took:
                if p not in t:
                    lost.append(p)
                took = shown(t[p]) if p in t else "not timed yet"
            m = os.path.splitext(os.path.basename(p))[0]
            md.append("| %s | %s | %s | %s | %s |" % (link(p), what, why, (cmd or how).format(m=m, f=p) if "<" not in (cmd or how) else cmd or how, took))
        md.append("")
    return fit_tables(nb_tables("\n".join(md)), 128).strip("\n"), lost, runs


def slug(s):
    return re.sub(r"[^\w\- ]", "", s.lower()).replace(" ", "-")


def faults():
    have = [r[0] for s in sections() for r in s[3]]
    files = tracked()
    need = [p for p in files if (p.startswith(FOLDERS) or NAME.search(p)) and not p.startswith(ELSEWHERE) and not p.endswith((".md", ".gitignore"))]
    own = {p for p in need if re.search(r"(test_trial_|trial_)\w+\.py$", p) and not in_git(p)}
    out = ["%s has no line in %s" % (p, DATA) for p in need if p not in have and p not in own]
    out += ["%s names %s, which does not exist" % (DATA, p) for p in have if p not in files]
    return out + ["%s names %s twice" % (DATA, p) for p in sorted({p for p in have if have.count(p) > 1})]


def in_git(p):                              # a reader's own protocol, not committed yet, needs no line
    return subprocess.run(["git", "cat-file", "-e", "HEAD:" + p], capture_output=True).returncode == 0


def render():
    body, lost, runs = page()
    old = open(PAGE, encoding="utf-8").read()
    a, b = "<!-- test_index:begin -->", "<!-- test_index:end -->"
    i, j = old.index(a) + len(a), old.index(b)
    return old, old[:i] + "\n\n" + body + "\n\n" + old[j:], lost


def fetch(test, verify):
    def newest(w):
        return str(json.loads(subprocess.run(["gh", "run", "list", "--workflow", w, "--branch", "main", "--status", "success", "--limit", "1", "--json", "databaseId"],
                                             capture_output=True, text=True, check=True).stdout)[0]["databaseId"])
    rows = {}
    for wf, run, names in (("test", test or newest("test.yaml"), ("test-results-*", "unit-results")), ("verify", verify or newest("verify.yaml"), ("swtest-*",))):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["gh", "run", "download", run, "-D", d] + [x for n in names for x in ("-p", n)], check=True)
            for f in glob.glob(d + "/**/*.xml", recursive=True):
                for c in ET.parse(f).getroot().iter("testcase"):
                    if c.find("skipped") is not None:
                        continue
                    p = re.sub(r"^.*/JS-PE/(?=test/)", "", c.get("file") or "") or c.get("classname").replace(".", "/") + ".py"
                    k = rows.setdefault(p, [0, 0.0, wf, run])
                    k[0], k[1] = k[0] + 1, k[1] + float(c.get("time"))
    with open(TIMES, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["file", "tests", "seconds", "workflow", "run"])
        w.writerows([p, n, "%.1f" % s, wf, run] for p, (n, s, wf, run) in sorted(rows.items()))
    print("test_index: times of %d files" % len(rows))


def main():
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if "--fetch" in sys.argv:
        fetch(*(sys.argv[2:4] + [None, None])[:2])
    bad = faults()
    old, new, lost = render()
    if "--check" in sys.argv:
        bad += [PAGE + " is old: python3 scripts/test_index.py --write"] if old != new else []
    elif old != new:
        open(PAGE, "w", encoding="utf-8").write(new)
    print("\n".join("test_index: " + b for b in bad) or "test_index: %d files, each with a line%s" % (
        sum(len(s[3]) for s in sections()), "; %d without a time yet: --fetch after their first run on main" % len(lost) if lost else ""))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
