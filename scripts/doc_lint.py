#!/usr/bin/env python3
# I-11 doc lint: cited repo paths and run IDs exist, counts equal their sources, info.md follows HOSTIF 6, result tables
# carry an "as of <commit>" stamp (not README and write-up: no commit, run or PR ids in their text), our team's decision count equals 18_decisions.md, every relative link of a tracked .md file resolves, the figures of README's small tables are on the pages they link, no tracked file has an em dash (outside NO_DASH_CHECK), no tracked .md file has a Mermaid block, no tracked doc names the private local files, every run id in docs/ is in 23_log_index.md. usage: doc_lint.py [--runs] (--runs: check run IDs with gh). Exit 1 on any finding.
import glob, os, re, subprocess, sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sw", "trial"))
from draw import POOL
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from prompt_list import leaks
from mdblock import nb_tables

HOME = "NotCleo/JS-PE"  # the links and run ids in the documents name this repository, in a fork too


def repo():  # owner/name of the repository this checkout belongs to
    url = subprocess.run(["git", "config", "--get", "remote.origin.url"], capture_output=True, text=True).stdout.strip()
    m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
    return os.environ.get("GITHUB_REPOSITORY") or (m[1] if m else HOME)


REPOS = list(dict.fromkeys([HOME, repo()]))
REPO = "(?:%s)" % "|".join(map(re.escape, REPOS))
PROMPTS = "docs/ai/prompt-list/"  # prompts as typed (scripts/prompt_list.py): old paths, run ids and punctuation are history
DOCS = subprocess.run(["git", "ls-files", "*.md"], capture_output=True, text=True).stdout.split()  # every tracked page
SKIP = {"docs/18_decisions.md", PROMPTS + "prompts.md"} | {p for p in DOCS if p.startswith(("docs/history/", ".claude/")) and not p.endswith("README.md")}  # dated logs and session files: old paths and counts are history
TOP = ("src", "sw", "host", "formal", "scripts", "test", "docs", "scenarios", ".github")
STAMPED = [("docs/24_misc.md", "## Counts and runs"), ("docs/08_verification.md", "## 10. Coverage")]
IMG_MAX, IMG_SUM = 512_000, 1_000_000  # Tiny Tapeout: bytes per image and of all images under docs/ (D535)
# (tests of make swtest, and system tests on the RTL, newer than the "Counts as of" line); back to 0 when that line is updated
NEW_TESTS = 90
NEW_SLOW = 12
NEW_SYSTEM = 24
# paths in other repos, cited with their repo name
EXTERNAL = {"src/ttboard/pins/gpio_map_dbv3.py", "src/rp2350/hardware_regs/include/hardware/regs/io_bank0.h"}


# local-only names, split so this file does not match; the local notes file may be named where the workflow is described
PRIVATE = ["docs/" + "inputs", "CLAUDE.local" + ".md", "submission_" + "answers"]
PRIVATE_OK = {PRIVATE[1]: {".claude/commands/phase1-distill.md", ".claude/commands/phase2a-arch.md", "docs/21_ai_usage.md", "docs/18_decisions.md"}}
# frozen files, not edited for punctuation
NO_DASH_CHECK = ("src/", "info.yaml", "sw/jspe_asm.py", "sw/jspe_iss.py", "sw/gen_isa.py", "docs/spec/isa.yaml", "LICENSE", "test/ihp_sram/", PROMPTS)
RUN_ID = r"(?<![\d.])([45]\d{10})(?!\d|\.\d)"  # a full stop may follow


def read(path):  # a no-break space (check_units) reads as a space
    return open(path, encoding="utf-8").read().replace("\u00a0", " ")


def num(s):
    return int(s.replace(" ", "").replace(" ", "").replace(",", ""))


# tests also printed apart (D538): flexibility-trial tests, and tests added after the 16 Dec counts; the docs state the totals (D543)
POST_FREEZE = ["sw/tests/test_doc_lint.py", "sw/tests/test_host_examples.py", "sw/tests/test_header_words.py",
               "sw/tests/test_demo_board.py", "sw/tests/test_host_link.py", "sw/tests/test_lint_gaps.py", "sw/tests/test_prompt_list.py"]


def apart(root="."):
    trial = [d % i for i in POOL for d in ("sw/tests/test_trial_%s.py", "test/test_trial_%s.py")]
    return ([p for p in trial if os.path.exists(os.path.join(root, p))],
            [p for p in POST_FREEZE if os.path.exists(os.path.join(root, p))])


def own():
    # protocols a reader started with new_protocol.py --dry (not in the trial pool, D568): not in the docs' counts
    # program <name>.s, or <name>_<role>.s for one side of a bus
    names = {re.search(r"test_trial_(\w+)\.py$", p).group(1) for d in ("sw/tests", "test") for p in glob.glob(d + "/test_trial_*.py")}
    return sorted(n for n in names if n not in POOL and own_files(n))


def own_files(n):
    return [p for p in glob.glob("docs/spec/programs/%s*.s" % n) if re.fullmatch(re.escape(n) + r"(_\w+)?\.s", os.path.basename(p))]


def cocotb_count(files):
    return sum(read(p).count("@cocotb.test") for p in files)


def collect(args, **env):
    # (tests selected, all tests) of pytest --collect-only, or None; without the own() protocols' test files and cases
    mine = own()
    args = args + ["--ignore=sw/tests/test_trial_%s.py" % n for n in mine]
    env = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONPATH="", **env)
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"] + args, capture_output=True,
                         text=True, env=env).stdout
    m = re.search(r"(\d+)/(\d+) tests collected", out) or re.search(r"(\d+) tests? collected", out)
    # cases made from their files: one per program (test_header_words.py), scenario and host example
    ids = {os.path.basename(p)[:-2] for n in mine for p in own_files(n)} | {n + ".py" for n in mine}
    ids |= {i for n in mine for p in glob.glob("scenarios/%s*.yaml" % n) for i in (os.path.basename(p), os.path.basename(p)[:-5])}
    cases = sum(l.endswith("[%s]" % i) for l in out.splitlines() for i in ids)
    return (int(m.group(1)) - cases, int(m.group(m.lastindex)) - cases) if m else None


PROGRAMS = ["uart_tx"]                                              # sections of RESULTS.md that are no RTL block


def facts():
    f = {}
    res = read("formal/RESULTS.md")
    secs = re.split(r"(?m)^## ", res)[1:]
    per, cov = {}, {}
    for s in secs:
        b = s.split()[0]
        rows = [l for l in s.splitlines() if re.match(r"\| [ah]_\w+", l)]
        per[b] = len(rows)
        extra = [l for l in s.splitlines() if l.startswith("Other covers")]
        cov[b] = len(re.findall(r"\bc_\w+(?:\[\d+\])?@", "\n".join(rows + extra)))  # arb covers are indexed
    prog = {k: (per.pop(k), cov.pop(k)) for k in PROGRAMS if k in per}      # proofs of programs count apart (D641)
    f["blocks"], f["props"], f["covers"], f["per"], f["cov"] = len(per), sum(per.values()), sum(cov.values()), per, cov
    mut = {}
    for b, t, c, e in re.findall(r"(?m)^- (\w+): (\d+) tried, (\d+) caught(?:, \d+ survivors \((\d+) equivalent)?", res):
        mut[b] = (int(t), int(c), int(e or 0))
    for k in prog:
        f["prog_props"], f["prog_covers"] = prog[k]
        f["prog_tried"], f["prog_caught"], f["prog_eq"] = mut.pop(k, (0, 0, 0))
    f["mut"] = mut
    f["mut_tried"] = sum(v[0] for v in mut.values())
    f["mut_caught"] = sum(v[1] for v in mut.values())
    f["mut_eq"] = sum(v[2] for v in mut.values())
    trial, post = apart()
    skip = set(trial + post)
    bench = [p for p in glob.glob("test/test*.py") if p not in ["test/test_trial_%s.py" % n for n in own()]]
    f["cocotb"] = cocotb_count(p for p in bench if p not in skip)
    f["unit"] = cocotb_count(glob.glob("test/unit/**/*.py", recursive=True))
    n = collect(["-m", "not slow", "sw/tests"] + ["--ignore=" + p for p in sorted(skip) if p.startswith("sw/")])
    if n:
        f["sw_fast"], f["sw_all"] = n
        f["sw_slow"] = f["sw_all"] - f["sw_fast"]
    n = collect(["-m", "not slow", "sw/tests"])
    if n:
        f["all_fast"], f["all_sw"], f["all_slow"] = n[0], n[1], n[1] - n[0]
    f["all_cocotb"] = cocotb_count(bench)
    if os.path.exists("docs/scenarios/workloads.yaml"):
        import yaml
        wl = {k: v for k, v in yaml.safe_load(open("docs/scenarios/workloads.yaml")).items() if not k.startswith("check-")}
        f["wl_load"] = sum(v.get("window") == "load" for v in wl.values())
        f["wl"] = len(wl) - f["wl_load"]
        f["wl_scn"] = len({s for v in wl.values() if v.get("window") != "load" for s in [v["scenario"]] + v["members"]})
    for name, files in (("trial", trial), ("post", post)):
        sw = [p for p in files if p.startswith("sw/")]
        f[name + "_cocotb"] = cocotb_count(p for p in files if p.startswith("test/"))
        n = collect(sw) if sw else (0, 0)
        f[name + "_sw"] = n[1] if n else None
    return f


# (file, regex, fact keys per group); a pattern that no longer matches is a finding too, so wording changes are seen
COUNTS = [
    ("README.md", r"([\d ]+)/([\d ]+) system tests at RTL", ["all_cocotb", "all_cocotb"]),
    ("README.md", r"([\d ]+) formal properties proven over (\d+) blocks", ["props", "blocks"]),
    ("docs/08_verification.md", r"([\d ]+) properties proven, ([\d ]+) covers reached", ["props", "covers"]),
    ("docs/08_verification.md", r"([\d ]+) mutants: ([\d ]+) caught, (\d+) equivalent", ["mut_tried", "mut_caught", "mut_eq"]),
    ("docs/08_verification.md", r"One program: (\d+) properties, (\d+) covers; (\d+) planted errors, (\d+) caught, (\d+) equivalent",
     ["prog_props", "prog_covers", "prog_tried", "prog_caught", "prog_eq"]),
    ("docs/08_verification.md", r"`make swtest`: ([\d ]+) tests \(\d{4}-\d\d-\d\d:[^;|]*; ([\d ]+) slow", ["all_fast", "all_slow"]),
    ("docs/08_verification.md", r"\| ([\d ]+) block tests pass", ["unit"]),
    ("docs/08_verification.md", r"`make test`: ([\d ]+)/([\d ]+)", ["all_cocotb", "all_cocotb"]),
    ("docs/08_verification.md", r"\| ([\d ]+) system tests \| `make test`", ["all_cocotb"]),
    ("docs/info.md", r"at RTL, ([\d ]+) system and ([\d ]+) block tests pass", ["all_cocotb", "unit"]),
    ("docs/info.md", r"with ([\d ]+) assembler and simulator tests and ([\d ]+) formal properties", ["all_fast", "props"]),
    ("docs/01_writeup.md", r"Assembler and simulator tests \| ([\d ]+) pass", ["all_fast"]),
    ("docs/01_writeup.md", r"The ([\d ]+) slow ones", ["all_slow"]),
    ("docs/01_writeup.md", r"RTL system tests against the simulator \| ([\d ]+) pass", ["all_cocotb"]),
    ("docs/01_writeup.md", r"RTL block tests \| ([\d ]+) pass", ["unit"]),
    ("docs/01_writeup.md", r"Formal, (\d+) blocks \| ([\d ]+) properties proven", ["blocks", "props"]),
    ("docs/01_writeup.md", r"Of ([\d ]+) errors planted in the RTL, the proofs catch ([\d ]+); the other (\d+)", ["mut_tried", "mut_caught", "mut_eq"]),
    ("docs/08_verification.md", r"([\d ]+) scenario workloads \(\+([\d ]+) load workload\) for ([\d ]+) scenarios", ["wl", "wl_load", "wl_scn"]),
    ("docs/23_log_index.md", r"([\d ]+) scenario workloads \(\+([\d ]+) load workload, 8 check runs\) for ([\d ]+) scenarios", ["wl", "wl_load", "wl_scn"]),
    ("docs/15_power.md", r"([\d ]+) scenario workloads \(\+([\d ]+) load workload, 8 check runs\) stand for the ([\d ]+) scenarios", ["wl", "wl_load", "wl_scn"]),
    ("docs/24_misc.md", r"- ([\d ]+) assembler and simulator tests, ([\d ]+) formal properties and ([\d ]+) covers: ", ["all_fast", "props", "covers"]),
    ("docs/24_misc.md", r"- ([\d ]+) system tests at RTL \((\d+) of them trial tests\) and ([\d ]+) block tests: ", ["all_cocotb", "trial_cocotb", "unit"]),
]


def check_counts(f, out):
    new = {"all_fast": NEW_TESTS, "all_sw": NEW_TESTS + NEW_SLOW, "all_slow": NEW_SLOW, "all_cocotb": NEW_SYSTEM}
    f = {k: v - new[k] if k in new else v for k, v in f.items()}
    for path, rx, keys in COUNTS:
        ms = list(re.finditer(rx, read(path).replace("<br>", " ")))
        if not ms:
            out.append(f"{path}: count pattern not found: {rx}")
        for m in ms:
            for i, k in enumerate(keys, 1):
                if k in f and num(m.group(i)) != f[k]:
                    out.append(f"{path}: '{m.group(0)}': {k} = {f[k]}")
    # ARCHITECTURE module tables, the rows of one module joined: 'N properties' and 'C/T mutants (E equivalent)'
    mods = {}
    for line in read("docs/03_architecture.md").replace("<br>", " ").splitlines():
        m = re.match(r"\| \[(jspe_\w+|tt_um_\w+)\]", line)
        if m:
            mods[m.group(0)] = mods.get(m.group(0), "") + line
    for line in mods.values():
        m = re.match(r"\| \[(jspe_\w+|tt_um_\w+)\]", line)
        b = "top" if m.group(1).startswith("tt_um") else m.group(1)[5:]
        p = re.search(r"(\d+) properties", line)
        if p and int(p.group(1)) != f["per"].get(b):
            out.append(f"docs/03_architecture.md: {m.group(1)} '{p.group(0)}': RESULTS.md has {f['per'].get(b)}")
        q = re.search(r"(\d+)/(\d+) mutants(?: \((\d+) equivalent\))?", line)
        if q and b in f["mut"]:
            t, c, e = f["mut"][b]
            if (int(q.group(1)), int(q.group(2)), int(q.group(3) or 0)) != (c, t, e):
                out.append(f"docs/03_architecture.md: {m.group(1)} '{q.group(0)}': RESULTS.md has {c}/{t} ({e} equivalent)")
        if b in f["per"] and not p and b != "mem":
            out.append(f"docs/03_architecture.md: {m.group(1)} has a proof in RESULTS.md but no property count")


def check_table(f, out):
    # VERIFICATION 3: one row per RESULTS.md block plus Total; properties, covers, mutants equal the results
    text = read("docs/08_verification.md")
    i = text.find("## 3. Formal results per block")
    sec = text[i:text.find("\n## ", i + 1)] if i >= 0 else ""
    cells = [[c.strip() for c in l.split("|")[1:-1]] for l in sec.splitlines() if l.startswith("|")]
    rows = {c[0]: c for c in cells[2:] if len(c) == 6}
    want = {b: (f["per"][b], f["cov"][b], f["mut"].get(b)) for b in f["per"]}
    want["Total"] = (f["props"], f["covers"], (f["mut_tried"], f["mut_caught"], f["mut_eq"]))
    for b in sorted(set(want) | set(rows)):
        if b not in rows or b not in want:
            out.append(f"docs/08_verification.md section 3: row '{b}' {'missing' if b in want else 'not in RESULTS.md'}")
            continue
        p, c = re.match(r"\d+", rows[b][1]), re.fullmatch(r"\d+", rows[b][3])
        m = re.fullmatch(r"(\d+)/(\d+)(?:, (\d+) equivalent)?", rows[b][4])
        got = (p and int(p.group()), c and int(c.group()), m and (int(m.group(2)), int(m.group(1)), int(m.group(3) or 0)))
        for name, g, w in zip(("properties", "covers", "mutants (tried, caught, equivalent)"), got, want[b]):
            if g != w:
                out.append(f"docs/08_verification.md section 3: {b} {name} {g}, RESULTS.md has {w}")


def check_block_counts(f, out):
    # VERIFICATION 5: every '<block>: N properties' equals RESULTS.md
    path = "docs/08_verification.md"
    text = read(path)
    i = text.find("\n## 5. ")
    ms = re.findall(r"\b(\w+): (\d+) properties\b", text[i:text.find("\n## ", i + 1)]) if i >= 0 else []
    if not ms:
        out.append(f"{path} section 5: no '<block>: N properties' found")
    out += [f"{path} section 5: '{b}: {n} properties': RESULTS.md has {f['per'].get(b)}" for b, n in ms if int(n) != f["per"].get(b)]


def check_images(out):
    size = {p: os.path.getsize(p) for p in glob.glob("docs/**/*", recursive=True)
            if re.search(r"\.(png|jpe?g|svg|gif|webp)$", p, re.I) and not p.startswith(PRIVATE[0])}
    out += [f"{p}: {n} bytes, limit {IMG_MAX} per image (D535)" for p, n in sorted(size.items()) if n >= IMG_MAX]
    if sum(size.values()) >= IMG_SUM:
        out.append(f"docs/: images {sum(size.values())} bytes together, limit {IMG_SUM} (D535)")


def unfenced(text):
    # (line number, line) outside ``` and ~~~ blocks
    fence = None
    for n, line in enumerate(text.splitlines(), 1):
        m = re.match(r"\s*(`{3,}|~{3,})", line)
        if m and (fence is None or m.group(1).startswith(fence)):
            fence = m.group(1) if fence is None else None
        elif fence is None:
            yield n, line


def cells(line):
    s = re.sub(r"(?<!\\)\|$", "", line.strip().removeprefix("|"))
    return len(re.split(r"(?<!\\)\|", s))


def check_tables(path, text, out):
    # every row has the columns of its header; GitHub splits at an unescaped | inside backticks too
    prev, cols = "", 0
    for n, line in unfenced(text):
        if cols and "|" in line:
            if cells(line) != cols:
                out.append(f"{path}:{n}: table row with {cells(line)} columns, its header has {cols} (write | in a cell as \\|)")
        else:
            rule = "|" in line and re.fullmatch(r"\s*\|?(\s*:?-+:?\s*\|)*\s*(:?-+:?)?\s*", line)
            cols = cells(line) if rule and "|" in prev else 0
            if cols and cells(prev) != cols:
                out.append(f"{path}:{n - 1}: table header with {cells(prev)} columns, its rule has {cols}")
        prev = line


def anchors(text):
    # GitHub's heading ids, plus explicit <a id> / <a name>
    got = set(re.findall(r"<a (?:id|name)=\"([^\"]+)\"", text))
    for _, line in unfenced(text):
        m = re.match(r" {0,3}#{1,6}\s+(.*?)\s*#*$", line)
        if m:
            t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", m.group(1))
            s = re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-")
            k, i = s, 0
            while k in got:
                i += 1
                k = f"{s}-{i}"
            got.add(k)
    return got


def check_anchors(path, text, out, seen):
    text = "\n".join(line for _, line in unfenced(text))
    links = [(os.path.normpath(os.path.join(os.path.dirname(path), t)) if t else path, a)
             for t, a in re.findall(r"\]\(((?!\w+:)[^)#\s]*)#([^)\s]+)\)", text)]
    links += re.findall(rf"github\.com/{REPO}/blob/main/([^)\s#?\"'>]+)#([^)\s\"'>]+)", text)
    for t, a in links:
        if not t.endswith(".md") or not os.path.exists(t):  # a missing file is check_paths' finding
            continue
        if t not in seen:
            body = read(t)
            seen[t] = anchors(body) | {f"L{n}" for n in range(1, body.count("\n") + 2)}  # #L12 = a line of the file
        if a not in seen[t]:
            out.append(f"{path}: no heading or line #{a} in {t}")


def md_rows(text, head):
    # cells of the table rows of section `head` (header and separator dropped), up to the next heading of its level or above
    i = text.find("\n" + head)
    end = re.search(r"\n#{1,%d} " % len(head.split()[0]), text[i + 1:]) if i >= 0 else None
    sec = text[i:i + 1 + end.start()] if end else text[i:] if i >= 0 else ""
    rows = [[c.strip() for c in l.split("|")[1:-1]] for l in sec.splitlines() if l.startswith("|")]
    return rows[2:]


def matrix_done_rows():
    # "Checked against the standard" tables of docs/05_protocols.md, each behind <!-- matrix:N -->; N is the key in protocol_tests.yaml
    rows, sec = [], None
    for line in read("docs/05_protocols.md").splitlines():
        m = re.match(r"<!-- matrix:(\d+) -->", line)
        sec = m.group(1) if m else None if line.startswith("#") else sec
        if sec is None:
            continue
        c = [x.strip() for x in line.split("|")[1:-1]] if line.startswith("|") else []
        if len(c) == 3 and "DONE" in c[2]:
            rows.append("%s|%s" % (sec, c[0]))
    return rows


def check_coverage(f, out):
    # D284: VERIFICATION 10 totals; 10.1 formal covers = RESULTS.md, 10.2 and 10.3 recomputed / summed
    import yaml
    path = "docs/08_verification.md"
    text = read(path)
    names = {"tt_um_notcleo_jspe": "top"}
    b1 = md_rows(text, "### 10.1 ")
    if not b1:
        out.append(f"{path}: 10.1 table missing")
    sums = [[0, 0] for _ in range(4)]
    for r in b1:
        blk = names.get(r[0], r[0].replace("jspe_", ""))
        fc = None if r[1] == "-" else num(r[1])
        if r[0] == "Total":
            if fc != f["covers"]:
                out.append(f"{path} 10.1: total formal covers {fc}, RESULTS.md has {f['covers']}")
            for k, c in enumerate(r[2:6]):
                h, t = (num(x) for x in c.split("/"))
                if [h, t] != sums[k]:
                    out.append(f"{path} 10.1: total column {k + 3} {h}/{t}, rows sum to {sums[k][0]}/{sums[k][1]}")
            continue
        if fc != f["cov"].get(blk):
            out.append(f"{path} 10.1: {r[0]} formal covers {fc}, RESULTS.md has {f['cov'].get(blk)}")
        for k, c in enumerate(r[2:6]):
            h, t = (num(x) for x in c.split("/"))
            sums[k][0] += h
            sums[k][1] += t
    m = yaml.safe_load(open("docs/spec/protocol_tests.yaml"))
    done = matrix_done_rows()
    if sorted(done) != sorted(m):
        out.append(f"docs/spec/protocol_tests.yaml: keys differ from the DONE rows of docs/05_protocols.md: "
                   f"{sorted(set(done) ^ set(m))}")
    for k, v in m.items():
        for t in v.get("iss", []) + v.get("rtl", []):
            fn, _, fun = t.partition("::")
            if not os.path.exists(fn) or fun and not re.search(r"def %s\(" % fun, read(fn)):
                out.append(f"docs/spec/protocol_tests.yaml: {k}: missing {t}")
    want = {}
    for k, v in m.items():
        s = want.setdefault(k.split("|")[0], [0, 0, 0, 0, 0])
        scope = v.get("rtl_scope") if v.get("rtl") else None
        for i, c in enumerate((True, bool(v.get("iss")), scope == "full", scope == "part", scope is None)):
            s[i] += c
    want["Total"] = [sum(x[i] for x in want.values()) for i in range(5)]
    got = {r[0].split(".")[0]: [num(x) for x in r[1:6]] for r in md_rows(text, "### 10.2 ")}
    if got != want:
        out.append(f"{path} 10.2: {got}, protocol_tests.yaml gives {want}")
    v = re.search(r"(\d+) DONE rows: (\d+) ISS, RTL (\d+) full / (\d+) part / (\d+) none", read("docs/08_verification.md").replace("<br>", " "))
    if not v or [int(x) for x in v.groups()] != want["Total"]:
        out.append(f"docs/08_verification.md section 2: DONE rows {v and v.groups()}, protocol_tests.yaml gives {want['Total']}")
    gens = collect(["sw/tests/test_rnd.py"], JSPE_RND_SEEDS="1")
    tot = [0, 0, 0, 0]
    for r in md_rows(text, "### 10.3 "):
        progs, runs, ok, bad = (num(r[i]) for i in (1, 3, 4, 5))
        if r[0] == "Total":
            if [progs, runs, ok, bad] != tot:
                out.append(f"{path} 10.3: total {[progs, runs, ok, bad]}, rows sum to {tot}")
            continue
        seeds = num(r[2])
        if r[0] == "ISS, every program" and gens and progs != gens[1]:
            out.append(f"{path} 10.3: {progs} programs in the ISS, sw/tests/test_rnd.py has {gens[1]}")
        if runs != progs * seeds or ok + bad != runs:
            out.append(f"{path} 10.3: {r[0]}: runs {runs} != {progs} x {seeds} or pass + fail != runs")
        tot = [a + b for a, b in zip(tot, (progs, runs, ok, bad))]


def check_mode_programs(out):
    # P12: every program named in a DONE / PART row of the work lists in docs/05_protocols.md is run by a test in sw/tests
    sw = "".join(open(f).read() for f in glob.glob("sw/tests/*.py"))
    n, miss = 0, []
    for line in read("docs/05_protocols.md").splitlines():
        c = [x.strip() for x in line.split("|")[1:-1]] if line.startswith("|") else []
        if len(c) == 4 and re.match(r"\d+\.\d+$", c[0]) and ("DONE" in c[3] or "PART" in c[3]):
            n += 1
            for p in sorted(set(re.findall(r"`?([a-z][a-z0-9_]+)\.s\b", c[3]))):
                if not re.search(r"[\"']%s[\"']|\b%s\.s\b" % (p, p), sw):
                    miss.append(f"{c[0]} {p}")
    out += [f"docs/05_protocols.md: work list row {x}: no test in sw/tests names the program" for x in miss]
    t = read("docs/08_verification.md")
    m = re.search(r"(\d+) DONE/PART rows of the work lists", t)
    if not m or int(m.group(1)) != n:
        out.append(f"docs/08_verification.md 10.4: {m and m.group(1)} DONE/PART rows of the work lists, docs/05_protocols.md has {n}")


def check_paths(path, text, out):
    for m in re.finditer(rf"github\.com/{REPO}/(?:blob|tree)/main/([^)\s#?\"'>]+)", text):
        if not os.path.exists(m.group(1).rstrip("/")):
            out.append(f"{path}: missing {m.group(1)}")
    for m in re.finditer(r"`([\w.-]+/[\w./-]+)`", text):
        t = m.group(1)
        if path.startswith("template/") and re.search(r"(/|_)demo[_.]", t):
            continue  # files the reader makes with new_protocol.py --dry demo (D586)
        if t.split("/")[0] in TOP and t not in EXTERNAL and not re.search(r"[*<>]", t) and not os.path.exists(t.rstrip("/").split(":")[0]):
            out.append(f"{path}: missing `{t}`")


def check_links(out):  # every relative link and picture in every tracked .md file resolves: file and #anchor (D580)
    ls = subprocess.run(["git", "ls-files", "-z", "*.md"], capture_output=True, text=True, check=True).stdout.split("\0")
    seen, n = {}, 0
    for p in filter(os.path.isfile, ls):
        text = read(p)
        body = re.sub(r"`[^`\n]*`|\(\"[^\"\n]*\"\)", "", "\n".join(line for _, line in unfenced(text)))
        for t in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", body) + re.findall(r"(?:src|srcset|href)=\"([^\"#\s]+)", body):
            n += 1
            if re.match(r"\w+:", t) or t.startswith("/"):
                continue
            if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(p), t))):
                out.append(f"{p}: missing link target {t}")
        check_anchors(p, text, out, seen)
    return n


def check_private(out):
    ls = subprocess.run(["git", "ls-files", "-z", "*.md", "*.yaml", "*.yml", "*.json", "*.txt"], capture_output=True,
                        text=True, check=True).stdout
    for p in filter(os.path.isfile, ls.split("\0")):
        for n, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
            out += [f"{p}:{n}: private name {x}" for x in PRIVATE if x in line and p not in PRIVATE_OK.get(x, ())]


def check_prompts(out):  # the public prompt list has no e-mail address, private file or name of a terminal or account
    for p in sorted(glob.glob(PROMPTS + "*.md")):
        out += [f"{p}:{n}: {what} in the public prompt list" for n, what in leaks(read(p))]


def check_em_dash(out):  # D579: a colon, comma, parentheses or full stop instead; en dashes stay in number ranges
    ls = subprocess.run(["git", "ls-files", "-z"], capture_output=True, text=True, check=True).stdout.split("\0")
    for p in filter(os.path.isfile, ls):
        data = open(p, "rb").read()
        if p.startswith(NO_DASH_CHECK) or b"\0" in data:
            continue
        out += [f"{p}:{n}: em dash (U+2014)" for n, line in enumerate(data.split(b"\n"), 1) if b"\xe2\x80\x94" in line]


DIAGRAM_SAYS = re.compile(r"\b(\d+) (?:numbered(?: flow)? diagrams|diagrams in diagrams/)")


def check_diagram_count(out):  # D589: every page that names the number of numbered diagrams has that of diagrams/README.md
    index = read("diagrams/README.md")
    n = len(set(re.findall(r'src="(\w+/\w+)\.light\.svg"', index)))
    for p in ["README.md", "PROGRESS.md", "diagrams/README.md", "scripts/repo_tree.py"] + sorted(set(glob.glob("docs/*.md")) - {"docs/18_decisions.md"}) + \
            sorted(glob.glob("template/**/*.md", recursive=True)):
        said = DIAGRAM_SAYS.findall(read(p))
        out += [f"{p}: {x} numbered diagrams, diagrams/README.md has {n}" for x in said if int(x) != n]
        if p == "README.md" and not said:
            out.append("README.md: the number of numbered diagrams is missing")


def check_units(out):  # D598: no table cell can break between a number and its unit, or inside a number
    for p in sorted(set(DOCS) - SKIP | {"docs/18_decisions.md"}):
        text = open(p, encoding="utf-8").read()
        out += [f"{p}:{n}: normal space between a number and its unit in a table, use U+00A0 (python3 scripts/mdblock.py --write)"
                for n, (a, b) in enumerate(zip(text.split("\n"), nb_tables(text).split("\n")), 1) if a != b]


def check_folder_lists(out):  # D597: the guide of a folder links every tracked file in it, and test/README.md has each file's test count
    for d in ("formal", "scenarios", "scripts", "test"):
        text = read(f"{d}/README.md")
        ls = subprocess.run(["git", "ls-files", d], capture_output=True, text=True, check=True).stdout.split()
        out += [f"{d}/README.md: no entry for {p}" for p in ls if p != f"{d}/README.md" and f"]({p[len(d) + 1:]})" not in text]
    for d in ("diagrams/gen", "docs", "docs/history", "docs/scenarios", "docs/spec", "docs/trial_logs", "host", "host/examples", "src_hardcaml", "sw", "tools"):  # a link to a folder covers what is in it
        text = read(f"{d}/README.md")
        ls = subprocess.run(["git", "ls-files", d], capture_output=True, text=True, check=True).stdout.split()
        for p in ls:
            parts = p[len(d) + 1:].split("/")
            ways = {"/".join(parts[:k]) + s for k in range(1, len(parts) + 1) for s in ("", "/", "/README.md")}
            if p != f"{d}/README.md" and not any(f"]({x})" in text for x in ways):
                out.append(f"{d}/README.md: no entry for {p}")
    for f, n in re.findall(r"(?m)^\| \[[^\]]*\]\(([\w/]+\.py)\) \| (\d*) \|", read("test/README.md")):
        have = cocotb_count(["test/" + f])
        if int(n or 0) != have:
            out.append(f"test/README.md: {f}: {n or 0} tests, the file has {have}")


TEST_SAYS = re.compile(r"\]\((?:\.\./)*((?:test|sw/tests)/[\w/]+\.py)\) \((\d+)(?=[,)])")


def check_test_counts(texts, out):  # "(N)" after a link to a test file: its cocotb tests, or its test functions under sw/tests
    for p, t in texts.items():
        for m in TEST_SAYS.finditer(t):
            if not os.path.exists(m[1]):
                continue  # check_links
            have = cocotb_count([m[1]]) if m[1].startswith("test/") else len(re.findall(r"(?m)^def test_", read(m[1])))
            if have != int(m[2]):
                out.append(f"{p}: {m[1]} ({m[2]}), the file has {have}")


# old file names in capitals: a link says what it opens in words. Real names (README.md, PLAN.md) and acronyms are fine
CAPS = re.compile(r"\[(?:AI_USAGE|APPLICATIONS|ARCH_CANDIDATES|ARCHITECTURE|AREA|DECISIONS|FLEXIBILITY_TRIAL|IMPLEMENTATION|ISA|ISA_REFERENCE|LIMITS|LOG_INDEX|MEMMAP|"
                  r"PINS|POWER|PROTOCOLS|SIGROK|SOFTWARE|TIMING|VERIFICATION|VERIF_PLAN|WAVEFORMS|WIRING|WRITEUP)(?:\.md)?(?: (?:section )?[F\d][\d.]*)?\]\(")
CAPS_OK = ("docs/18_decisions.md", "docs/history/", PROMPTS)  # history


def check_labels(out):  # D616
    for p in DOCS:
        if not p.startswith(CAPS_OK):
            out += [f"{p}:{n}: link label {m[0][:-1]} in capitals, use words" for n, line in enumerate(read(p).split("\n"), 1) for m in CAPS.finditer(line)]


def check_io(out):  # D599: the IO table of the datasheet has the pin names of info.yaml
    import yaml
    pins = yaml.safe_load(open("info.yaml"))["pinout"]
    want = [[str(i)] + [pins[f"{k}[{i}]"] for k in ("ui", "uo", "uio")] for i in range(8)]
    got = md_rows(read("docs/info.md"), "## IO")
    out += [f"docs/info.md: IO row {w[0]}: {g[1:]}, info.yaml has {w[1:]}" for w, g in zip(want, got) if w != g]
    if len(got) != 8:
        out.append(f"docs/info.md: IO table has {len(got)} rows, expected 8")


def check_mermaid(out):  # D584: drawings come from diagrams/, a components table stands beside them
    for p in subprocess.run(["git", "ls-files", "*.md"], capture_output=True, text=True).stdout.split():
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            if re.match(r"\s*(```+|~~~+)\s*\{?\.?mermaid", line, re.I):
                out.append(f"{p}:{n}: Mermaid block, use a drawing of diagrams/ or a table")


HTML = r"</?(a|b|br|code|details|div|em|h[1-6]|i|img|kbd|li|ol|p|picture|pre|source|span|strong|sub|summary|sup|table|tbody|td|th|thead|tr|ul|video)\b[^<>]*>|<(https?|mailto):"


def check_placeholders(out):  # D628: GitHub drops <name> outside backticks as an unknown HTML tag
    for p in subprocess.run(["git", "ls-files", "*.md"], capture_output=True, text=True).stdout.split():
        if p == "CLAUDE.md" or p.startswith(".claude/"):  # instructions for the tool, kept as they were
            continue
        fence = ""
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            m = re.match(r"\s*(`{3,}|~{3,})(.*)", line)
            if m and (not fence or m[1].startswith(fence) and not m[2].strip()):
                fence = "" if fence else m[1]
            elif not fence:
                text = re.sub(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)", "", line)
                out += [f"{p}:{n}: {t} is not shown on GitHub, put it in backticks" for t in re.findall(r"<[A-Za-z][^<>]*>", text) if not re.match(HTML, t, re.I)]


def check_runs(texts, out):
    ids = sorted({m for t in texts.values() for m in re.findall(RUN_ID, t)})
    for i in ids:
        got = (subprocess.run(["gh", "api", f"repos/{x}/actions/runs/{i}", "--jq", ".id"], capture_output=True, text=True) for x in REPOS)
        if not any(r.returncode == 0 and r.stdout.strip() == i for r in got):
            out.append(f"run {i}: not found on {' or '.join(REPOS)}")
    return len(ids)


def check_run_index(out):
    # every CI run id in README.md or a tracked text file of docs/ has a line in docs/23_log_index.md (01_writeup.md says so); docs/ci/ is the log of all runs
    ls = subprocess.run(["git", "ls-files", "-z", "docs", "README.md"], capture_output=True, text=True, check=True).stdout.split("\0")
    where = {}
    for p in ls:
        if re.search(r"\.(md|tex|yaml|csv|txt)$", p) and os.path.isfile(p) and not p.startswith((PROMPTS, "docs/ci/")):
            for i in re.findall(RUN_ID, open(p, encoding="utf-8", errors="replace").read()):
                where.setdefault(i, set()).add(p)
    known = set(re.findall(RUN_ID, read("docs/23_log_index.md")))
    out += [f"docs/23_log_index.md: run {i} is not indexed, cited in {', '.join(sorted(where[i]))}" for i in sorted(set(where) - known)]


def check_mutation(f, out):
    # VERIFICATION 11: one row per block plus total and the headline, all equal to the Mutants list of RESULTS.md
    path = "docs/08_verification.md"
    text = read(path)
    got = {r[0].strip("*"): tuple(num(x.strip("*")) for x in r[1:4]) for r in md_rows(text, "## 11. Mutation") if len(r) == 4}
    want = {b: (t, c, t - c) for b, (t, c, e) in f["mut"].items()}
    want["total"] = (f["mut_tried"], f["mut_caught"], f["mut_tried"] - f["mut_caught"])
    for b in sorted(set(got) | set(want)):
        if got.get(b) != want.get(b):
            out.append(f"{path}: {b} (mutants, caught, survivors) {got.get(b)}, RESULTS.md has {want.get(b)}")
    m = re.search(r"(?m)^(\d+) mutants: (\d+) caught, (\d+) survive, all (\d+) equivalent", text)
    head = (f["mut_tried"], f["mut_caught"], f["mut_tried"] - f["mut_caught"], f["mut_eq"])
    if not m or tuple(map(int, m.groups())) != head:
        out.append(f"{path}: headline {m and m.groups()}, RESULTS.md has {head}")


# line, branch (optional), expression, toggle as quoted outside VERIFICATION 10
COVQ = r"line ([\d ]+)/([\d ]+)(?: \([\d.]+ %\))?, (?:branch ([\d ]+)/([\d ]+), )?expression ([\d ]+)/([\d ]+), toggle ([\d ]+)/([\d ]+)"


def check_readme_ids(out):  # no commit id, run id or PR number in the text of a README or the write-up; link targets may have them (D558, D626)
    ls = subprocess.run(["git", "ls-files", "*README.md", "docs/01_writeup.md"], capture_output=True, text=True).stdout.split()
    for p in ls:
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            if p == "README.md" and "[submission-v" in line:  # the submission table states the commit of a tag (D581)
                continue
            for m in re.findall(r"\b(?=\d*[a-f])(?=[a-f]*\d)[0-9a-f]{7,40}\b|\b\d{11}\b|\bPR ?#?\d+", re.sub(r"\]\([^)]*\)", "]", line)):
                if (p, m) != ("docs/01_writeup.md", "87655f5"):  # the commit that fixed the trial's rules before the draw is evidence by its date (D626)
                    out.append(f"{p}:{n}: commit, run or PR id '{m}' in the text")


def check_small_tables(out):  # D626: every figure in the three small tables of README.md is on the page its table links
    body = read("README.md").split("## Power, timing and area", 1)[-1].split("\n## ", 1)[0]
    cells = re.findall(r"(?s)<td[^>]*>(.*?)</td>", body)
    if len(cells) != 3:
        out.append(f"README.md: {len(cells)} small tables under 'Power, timing and area', expected 3")
    for c in cells:
        page = re.search(r"\]\((docs/\w+\.md)\)", c)
        figures = re.findall(r"\d[\d ]*(?:\.\d+)? ?(?:mW|ns|%|µm²)|(?<=\| )\d[\d ]+(?= \|)", c)
        if not page or len(figures) < 3:
            out.append("README.md: a small table has no page link or fewer than 3 figures")
            continue
        text = read(page.group(1)).replace("<br>", " ")
        out += [f"README.md: {x} is not in {page.group(1)}" for x in figures if not re.search(r"(?<![\d.,])" + re.escape(x) + r"(?!\d)", text)]


def check_tree(out):  # the tree in README.md = scripts/repo_tree.py, every top-level folder has a line (D562, D585, D626)
    r = subprocess.run([sys.executable, "scripts/repo_tree.py"], capture_output=True, text=True)
    if r.returncode:
        out.append(r.stderr.strip())
    elif r.stdout.strip() not in read("README.md"):
        out.append("README.md: repository structure differs from scripts/repo_tree.py, run it with --write")


def check_quoted(out):
    # coverage totals and test basis quoted elsewhere equal VERIFICATION 10
    cov = read("docs/08_verification.md")
    total = next((r for r in md_rows(cov, "### 10.1 ") if r[0] == "Total"), None)
    base = re.search(r"(\d+) system tests and the (\d+) block tests", cov)
    if not total or not base:
        out.append("docs/08_verification.md 10.1: Total row or 'N system tests and the M block tests' missing")
        return
    want = [num(x) for c in total[2:6] for x in c.split("/")]
    for path in ("docs/08_verification.md", "docs/17_limits.md", "docs/23_log_index.md"):
        ms = list(re.finditer(COVQ, read(path)))
        if not ms:
            out.append(f"{path}: quoted coverage totals not found")
        for m in ms:
            bad = [g for g, w in zip(m.groups(), want) if g is not None and num(g) != w]
            if bad:
                out.append(f"{path}: '{m.group(0)}' differs from docs/08_verification.md 10.1 {total[2:6]}")
    m = re.search(r"(\d+) system \+ (\d+) block tests", read("docs/08_verification.md"))
    if not m or m.groups() != base.groups():
        out.append(f"docs/08_verification.md: coverage basis {m and m.groups()}, section 10 has {base.groups()}")


def check_info(out):
    # HOSTIF 6 load order as worded in info.md step 2: sync, write + read back, pads en = 0, init, pads on, run
    info = read("docs/info.md")
    steps = ["sync()", "reads back", "enable = 0", "initialisation instructions", "enables the pads", "starts the engines"]
    pos = [info.find(s) for s in steps]
    if -1 in pos or pos != sorted(pos):
        out.append(f"docs/info.md: load steps missing or out of HOSTIF 6 order: {dict(zip(steps, pos))}")
    hostif = read("docs/spec/hostif.md")
    hostif = hostif[hostif.find("## 6."):hostif.find("## 7.")]
    order = ["`SYNC`", "`WRMEM` the image; `RDMEM`", "with `en` = 0", "`EXEC` the engine's initialisation",
             "again with `en` = 1", "`RUN m`"]
    hp = [hostif.find(s) for s in order]
    if -1 in hp or hp != sorted(hp):
        out.append(f"docs/spec/hostif.md: section 6 wording changed, update doc_lint check_info: {dict(zip(order, hp))}")


# docs/21_ai_usage.md section 4: decisions of our team = sections with these phrases, minus false matches
DEC_RX = re.compile(r"user decision|user request|approved", re.I)
DEC_FALSE = ("D273", "D294", "D438")
DEC_SAYS = [("docs/21_ai_usage.md", r"(\d+) rows in 18_decisions\.md record a decision of our team"),
            ("docs/01_writeup.md", r"(\d+) logged decisions")]


def check_decisions(out):
    rows = re.split(r"(?m)^### (?=D\d+$)", re.sub(r"(?m)^## .*$", "", read("docs/18_decisions.md")))[1:]
    ids = [r.split("\n", 1)[0] for r in rows]
    out += ["docs/18_decisions.md: %s has two sections" % i for i in sorted({i for i in ids if ids.count(i) > 1})]
    n = str(sum(bool(DEC_RX.search(r)) and i not in DEC_FALSE for i, r in zip(ids, rows)))
    for p, rx in DEC_SAYS:
        found = re.findall(rx, read(p))
        if len(found) != 1:
            out.append(f"{p}: decision count '{rx}' found {len(found)} times, expected once")
        elif found[0] != n:
            out.append(f"{p}: says {found[0]} logged decisions, docs/18_decisions.md has {n} (AI_USAGE section 4 rule)")


def check_stamps(out):
    for path, anchor in STAMPED:
        text = read(path)
        i = text.find(anchor)
        m = re.search(r"[Aa]s of `?([0-9a-f]{7,40})`?", text[i:i + 4000]) if i >= 0 else None
        if not m:
            out.append(f"{path}: results table near '{anchor}' has no 'as of <commit>' stamp")
        elif subprocess.run(["git", "cat-file", "-e", m.group(1) + "^{commit}"], capture_output=True).returncode:
            out.append(f"{path}: stamp commit {m.group(1)} not in git")


def main():
    out = []
    texts = {p: read(p) for p in DOCS if p not in SKIP}
    for p, t in texts.items():
        check_paths(p, t, out)
        check_tables(p, t, out)
    check_links(out)
    check_labels(out)
    check_test_counts(texts, out)
    check_images(out)
    f = facts()
    if "sw_all" not in f:
        out.append("pytest --collect-only gave no count (pytest not installed?)")
    check_counts(f, out)
    check_table(f, out)
    check_block_counts(f, out)
    check_info(out)
    check_coverage(f, out)
    check_mutation(f, out)
    check_quoted(out)
    check_mode_programs(out)
    check_stamps(out)
    check_readme_ids(out)
    check_small_tables(out)
    check_tree(out)
    check_decisions(out)
    check_private(out)
    check_prompts(out)
    check_em_dash(out)
    check_mermaid(out)
    check_placeholders(out)
    check_units(out)
    check_folder_lists(out)
    check_io(out)
    check_diagram_count(out)
    check_run_index(out)
    nruns = check_runs(texts, out) if "--runs" in sys.argv else 0
    for l in out:
        print(l)
    print(f"doc_lint: {len(texts)} files, {len(out)} findings; formal {f['blocks']} blocks / {f['props']} properties / "
          f"{f['covers']} covers, mutants {f['mut_caught']}/{f['mut_tried']} ({f['mut_eq']} equivalent), cocotb "
          f"{f['cocotb']} system + {f['unit']} block, pytest {f.get('sw_fast')}/{f.get('sw_all')}; with trial and post-freeze: {f['all_cocotb']} system, "
          f"pytest {f.get('all_fast')}/{f.get('all_sw')}"
          f"; trial tests: {f['trial_sw']} pytest + {f['trial_cocotb']} system; post-freeze tests: {f['post_sw']} pytest"
          + (f", {nruns} run IDs checked" if nruns else ""))
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
