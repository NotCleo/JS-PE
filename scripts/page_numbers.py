#!/usr/bin/env python3
# Every count and figure that the pages state comes from one generated file, docs/numbers.json. It is made from the tests, proofs,
# programs and scenarios in the tree, from the metrics of the final layout run and from docs/ci/results.yaml (results of runs).
# usage: page_numbers.py [--check]   without --check: write docs/numbers.json, then each number in the pages and in the drawing scripts.
# --check changes nothing and exits 1 if a number is stale, if a rule below matches nothing, or if a page states a count that no rule covers.
import csv
import glob
import json
import os
import re
import subprocess
import sys

import yaml

import doc_lint
from mdblock import fit_tables, marks, nb_tables

OUT, RUNS, METRICS = "docs/numbers.json", "docs/ci/results.yaml", "files/06_FLOW_SCRIPTS/reports/metrics.json"
# records of a day, a run or a design step keep the numbers of their day
DATED = re.compile(r"^(docs/(ai|history|trial_logs|ci)/|docs/(22_decisions|23_bugs|21_story|24_log_index|25_misc)\.md|docs/spec/.*(_design|_review|_sweep|backlog|RESULTS)\.md"
                   r"|docs/spec/(arch|verif_plan|requirements)\.md|\.claude/|CLAUDE\.md|PROGRESS\.md|files/(?!24_|README)|formal/(?!README)|tools/driver_bench/runs\.md)")
CORNERS = [("slow", "nom_slow_1p08V_125C", "Slow, 1.08 V, 125 °C"), ("typ", "nom_typ_1p20V_25C", "Typical, 1.20 V, 25 °C"), ("fast", "nom_fast_1p32V_m40C", "Fast, 1.32 V, −40 °C")]

# "{key}" is a number; a space also matches a no-break space, a line break or <br>. Applied to every page that is not dated, and to CODE.
CODE = ["diagrams/gen/verif.py", "diagrams/gen/protocols.py", "scripts/repo_tree.py"]
RULES = """
{sys}/{sys} system tests at RTL
{sys} system tests | `make test`
all {sys} system tests, one after the other
`make test`: {sys}/{sys}
at RTL, {sys} system and {unit} block tests pass
RTL system tests against the simulator | {sys} pass
{unit} block tests pass
RTL block tests | {unit} pass
{tests} assembler and simulator tests
Assembler and simulator tests | {tests} pass
{tests} assembler and simulator tests pass
`make swtest`: {tests} tests
["{tests} pass; {slow_run} slow", "ones pass too"]
{slow_run} slow ones pass
Slow tests, {slow_run} in the last
{props} formal properties
{props} properties proven, {covers} covers reached, {blocks} blocks
Formal, {blocks} blocks | {props} properties proven
proven over {blocks} blocks
"{props} properties", ["All PASS, {blocks} blocks"
flop and SRAM builds: {props} properties PASS
Every cover is reached ({covers})
{covers} covers reached
"{covers} covers"
{mut} mutants: {mut_ok} caught, {mut_eq} equivalent
{mut} mutants: {mut_ok} caught, {mut_eq} survive, all {mut_eq} equivalent
Of {mut} errors planted in the RTL, the proofs catch {mut_ok}; the other {mut_eq}
{mut} hand-written RTL mutants
"{mut_ok} caught"
faults in the RTL: {mut_ok} of {mut}, and the other {mut_eq}
One program: {pp} properties, {pc} covers; {pm} planted errors, {pm_ok} caught, {pm_eq} equivalent
{sim_tests} recorded system tests, {sim_clocks} clocks, 0 different
{gl}/{gl} in CI (the {trial} trial tests included)
"{gl}/{gl}", ["24 pad bits
"{gl} / {gl}", ["PASS
"{gl} system tests", ["Lockstep
{gl_x} of {gl} pass with GL_RAND=0
{trial} of the {gl} system tests
All system tests on the final netlist | {gl} pass
On the netlist, all {gl} tests
delays | {gl}/{gl} tests
layout | {gl}/{gl} tests
{gl_x_fail} of {gl} fail
{gl_x_fail} of {gl} tests fail
{gl_x_fail} of {gl} gate-level tests fail
Final netlist: {gl} pass
seeds 1, 2, 3 | {gl} pass
lockstep simulation ({gl}/{gl})
All {gl} tests pass from random
all {gl} system tests pass on the final netlist
recorded workloads is {i_peak} mA
largest current of all recorded workloads on this page is {i_peak} mA
finished layout, {gl} of {gl}
Result: {gl} of {gl} pass
all {programs} programs against
all {programs} programs and
of the {programs} programs
{programs} programs cover {rows} combinations
| {programs} programs with design notes
in our pages, {programs} programs and {rows} rows
"{programs} programs against bus
| {programs} programs against bus
all {programs} run in tests; {rows} rows
full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151)); {programs} programs
all {programs} `.s` files
{programs} in the submitted set
{rows} combinations
({rows} rows
runs: {rows} rows
| {rows} rows of program
{dl_prog} of the {programs} programs carry {dl} such checks
{dl_prog} of {programs} programs carry {dl} `.deadline` checks
Of all {programs} programs, {dl_prog} carry {dl} `.deadline` checks
{dl} `.deadline` checks in {dl_prog} programs
`.deadline` path: {dl} checks in {dl_prog} programs
{dl_none} programs have no `.deadline`
{dl_none} programs without a `.deadline`, {dl_sweep} rely
{sweep} programs swept
"The {sweep} programs", "of the two
"the {sweep} programs"], "mem"
every step of the {sweep} programs
{gens} generators for {gen_prog} of the {programs} programs
those {gen_prog} programs
["{gen_prog} of the {programs} programs
{clk_free} of the {programs} programs have no `CLK_HZ`. {clk_time} of them
The other {clk_none} programs follow
{clk} of the {programs} programs have `CLK_HZ`
Of the {dl_none} programs without a `.deadline`
{dl_none} programs without a `.deadline`
{scn} scenarios measured, {scn_rtl} values
the {scn} scenarios
scenarios.csv): {scn} scenarios
is in {wl_scn} scenarios
{scn} measured cases
the {scn} scenarios, {wl_scn} have a workload
{images} scenario images
{wl} scenario workloads (+{wl_load} load workload) for {wl_scn} scenarios
{wl} scenario workloads (+{wl_load} load workload, 8 check runs) stand for the {wl_scn} scenarios
{diagrams} numbered diagrams
{decisions} logged decisions
{decisions} rows in 22_decisions.md record a decision of our team
{instr} instruction entries
["{instr} instructions, {undef}", "undefined words
All {modules} modules
{modules} Verilog modules
{modules} Verilog-2005 modules
the same {modules} modules
{sigrok} cases, {sigrok_ok} pass, {sigrok_bad} fail
{sigrok} cases, {sigrok_ok} pass; the {sigrok_bad} fails
sigrok decodes {sigrok_ok} of {sigrok} captures
{neteq} + {neteq_reset} functions proven equal
"{neteq} functions, and {neteq_reset}"
rated at 50 MHz with {setup_slow} ns of setup slack
keeps {setup_slow} ns of setup slack
Slow-corner setup slack is {setup_slow} ns
all corners, {setup_slow} ns slow-corner setup slack
STA is the sign-off: +{setup_slow} ns
sign-off (setup +{setup_slow} ns
Setup slack at 50 MHz | {setup_slow2} ns slow, {setup_typ2} ns typical, {setup_fast2} ns fast corner
Hold slack | {hold_fast2} ns at worst
fills {util} % of the core
uses {util} % of the core
Area | {util} % of the core
of them {ffs} flip-flops, {repair} timing-repair
all {ffs} flip-flops
{ffs} flip-flops, without the SRAM
the {ffs} flip-flops
{cells} standard cells
plus the {sram} µm² SRAM macro
SRAM macro ({sram} µm²)
{p_idle} mW idle, {p_busy} mW with UART and SPI
{p_eth} to {p_busy} mW comes from simulated activity
{p_flow} mW at 50 MHz in the typical corner
"{util} % of core;", "{p_flow} mW; {ir_flow} mV"
{p_flow} mW = {i_flow} mA
{f2_clocks} recorded clocks
{f2_soak} rounds of the hot swap
{ir_vpwr} mV VPWR, {ir_vgnd} mV VGND
"""
# what a stray count looks like: a number in front of one of these words that no rule has seen
NOUNS = re.compile(r"(?<![\w.,/#:+-])(?<!\d )(\d{1,3}(?: \d{3})+|\d+) (system tests|block tests|formal properties|properties proven|covers reached|numbered diagrams|scenario images"
                   r"|assembler and simulator tests|simulator tests|combinations of protocol|rows of program|Verilog modules|standard cells|planted errors)")
# counts of a part, or of a named older run; (file, text with plain spaces)
STRAY_OK = {("docs/01_writeup.md", "36 simulator tests"), ("docs/01_writeup.md", "57 planted errors"), ("docs/10_verification.md", "57 planted errors"),
            ("docs/10_verification.md", "20 planted errors")} | {(p, "%s tests" % t) for t in ("167 system", "65 block") for p in
            ("docs/10_verification.md", "diagrams/README.md", "diagrams/gen/verif.py")}  # the coverage run of 16 December


def show(v):  # 33473 -> "33 473"
    return "{:,}".format(v).replace(",", " ") if isinstance(v, int) else str(v)


def collect(f=None):
    n = {}

    def add(source, **kv):
        for k, v in kv.items():
            n[k] = {"value": v, "shown": show(v), "from": source}

    f = f or doc_lint.facts()
    add("test functions in test/ and sw/tests/", sys=f["all_cocotb"], unit=f["unit"], trial=f["trial_cocotb"], tests=f.get("all_fast"), slow=f.get("all_slow"))
    add("formal/RESULTS.md", props=f["props"], covers=f["covers"], blocks=f["blocks"], mut=f["mut_tried"], mut_ok=f["mut_caught"], mut_eq=f["mut_eq"],
        pp=f["prog_props"], pc=f["prog_covers"], pm=f["prog_tried"], pm_ok=f["prog_caught"], pm_eq=f["prog_eq"])
    later = {p for x in doc_lint.own() for p in doc_lint.own_files(x)}  # added after the submission: the pages count the submitted set (docs/07_protocols.md 1)
    prog = sorted(set(glob.glob("docs/spec/programs/*.s")) - later)
    dl = [len(re.findall(r"(?m)^\s*\.deadline", open(p, encoding="utf-8").read())) for p in prog]
    add("docs/spec/programs/*.s of the submitted set", programs=len(prog), dl=sum(dl), dl_prog=sum(x > 0 for x in dl), dl_none=sum(x == 0 for x in dl))
    name = lambda p: os.path.basename(p)[:-2]
    free = [name(p) for p in prog if "CLK_HZ" not in open(p, encoding="utf-8").read()]
    sys.path[:0] = ["sw", "sw/tests", "host"]
    import image_rules, test_rnd, test_sweep, test_sweep_trial
    swept = {x[0] for x in test_sweep.PROGS + test_sweep_trial.CASES}
    timed = sum(bool(v) for v in image_rules.IN_CLOCKS.values())
    add("the same programs and host/image_rules.py", clk=len(prog) - len(free), clk_free=len(free), clk_time=timed, clk_none=len(free) - timed)
    add("sw/tests/test_sweep.py, test_sweep_trial.py", sweep=len(swept), dl_sweep=sum(x == 0 and name(p) in swept for p, x in zip(prog, dl)))
    add("sw/tests/test_rnd.py", gens=len(test_rnd.PROGS), gen_prog=len({name(p) for p in prog} & set(test_rnd.PROGS)))
    add("docs/07_protocols.md 7.1", rows=int(re.search(r"\| \*\*Total\*\* \| \*\*(\d+)\*\* \|", doc_lint.read("docs/07_protocols.md")).group(1)))
    ids = lambda p: {r["id"] for r in csv.DictReader(open(p, encoding="utf-8"))}
    add("docs/scenarios/", scn=len(ids("docs/scenarios/scenarios.csv")), scn_rtl=sum(1 for _ in open("docs/scenarios/rtl_cycles.csv", encoding="utf-8")) - 1, wl=f["wl"], wl_load=f["wl_load"], wl_scn=f["wl_scn"])
    add("scripts/scn_load.py check", images=int(re.search(r"and (\d+) scenario images", run("scripts/scn_load.py", "check")).group(1)))
    add("diagrams/README.md", diagrams=len(set(re.findall(r'src="(\w+/\w+)\.light\.svg"', doc_lint.read("diagrams/README.md")))))
    m = re.search(r"(\d+) instructions, (\d+) undefined words", run("sw/gen_isa.py", "--check"))
    add("sw/gen_isa.py --check", instr=int(m.group(1)), undef=int(m.group(2)))
    add("docs/22_decisions.md, sections with 'user decision', 'user request' or 'approved'", decisions=doc_lint.team_decisions()[1])
    add("simulator/test/recordings.txt", sim_tests=len(re.findall(r"(?m)^test_", open("simulator/test/recordings.txt").read())))
    add("src/", modules=len(glob.glob("src/jspe_*.v") + glob.glob("src/tt_um_*.v")))
    m = json.load(open(METRICS))
    c, a = "design__instance__count__", "design__instance__area__"
    add(METRICS, cells=m[c + "stdcell"], cells_um2=round(m[a + "stdcell"]), ffs=m[c + "class:sequential_cell"], sram=round(m[a + "macros"]),
        util="%.1f" % (100 * m["design__instance__utilization"]), util_std="%.1f" % (100 * m["design__instance__utilization__stdcell"]),
        die=m["design__die__area"], core=m["design__core__area"], placed=round(m[a + "stdcell"] + m[a + "macros"]), holdbuf=m[c + "hold_buffer"], repair=m[c + "class:timing_repair_buffer"],
        wire=m["route__wirelength"], wire_max=round(m["route__wirelength__max"]), vias=m["route__vias"], p_flow="%.2f" % (1e3 * m["power__total"]),
        i_flow="%.2f" % (1e3 * m["power__total"] / 1.2), ir_flow="%.2f" % (1e3 * m["design_powergrid__drop__worst__net:VPWR"]))
    for k, corner, _ in CORNERS:
        for w in ("setup", "hold"):
            v = m["timing__%s__ws__corner:%s" % (w, corner)]
            add(METRICS, **{"%s_%s" % (w, k): "%.3f" % v, "%s_%s2" % (w, k): "%.2f" % v, "%s_r2r_%s" % (w, k): "%.3f" % m["timing__%s_r2r__ws__corner:%s" % (w, corner)]})
    for k in (1, 2):
        eq = [int(x) for x in re.findall(r"equal in (\d+) clocks", fpga_run(k)[1])]
        add("fpga/board_runs/run%d_replay.txt" % k, **{"f%d_recs" % k: len(eq), "f%d_clocks" % k: sum(eq)})
    add("fpga/board_runs/run2_results.txt", f2_soak=int(re.search(r"(\d+) rounds in 60 s, 0 failed", fpga_run(2)[0]).group(1)))
    r = yaml.safe_load(open(RUNS, encoding="utf-8"))
    for k, v in r.items():
        s = "%.2f" % v["value"] if k.startswith("p_") else v["value"] if isinstance(v["value"], int) else "%.3f" % v["value"]
        add("run %s: %s" % (v["run"], v["what"]) if "run" in v else "%s: %s" % (v["by"], v["what"]), **{RENAME.get(k, k): s})
    add(RUNS, sigrok_bad=r["sigrok_all"]["value"] - r["sigrok_ok"]["value"], gl_x=r["gl_tests"]["value"] - r["gl_x_fail"]["value"])
    add(RUNS, i_peak="%.2f" % (r["p_busy_fast"]["value"] / 1.32))
    return n


def fpga_run(k):  # the table and the replay report of a run of the FPGA prototype; a failed replay must not be counted
    res, rep = (open("fpga/board_runs/run%d_%s.txt" % (k, x), encoding="utf-8").read() for x in ("results", "replay"))
    assert not re.search(r"(?m)^FAIL", rep), "fpga/board_runs/run%d_replay.txt has a FAIL" % k
    return res, rep


def ai_use(v):  # README: the short form of docs/20_ai_usage.md
    page = doc_lint.read("docs/20_ai_usage.md")
    n, _, out, _, _, total = re.search(r"\| \*\*All\*\* \| (\d+) \|" + r" ([\d,]+) \|" * 5, page).groups()
    span = re.search(r"Covers (.*?);", page).group(1)
    fails, false = re.search(r"The (\d+) most significant failures", page).group(1), re.search(r"(\w+) were false claims by the model", page).group(1).lower()
    mio = lambda x: show(round(int(x.replace(",", "")) / 1e6))
    return "\n".join((
        "- **Written by Claude:** the RTL, the assembler and simulator, the programs, the tests, the proofs and the documents.",
        "- **Decided by our team:** requirements, rules, the choice of architecture and the merges; [%s logged decisions](docs/20_ai_usage.md#4-decisions-by-our-team) are ours." % v["decisions"],
        "- **How we checked it:** spec first, then a simulator, then RTL compared with it in every clock; bus models written apart from the programs; proofs tested with planted errors; outside software ([list](docs/20_ai_usage.md#2-how-the-results-were-checked)).",
        "- **Amount:** %s sessions, %s million output tokens, %s million tokens in all, most of them the same context read again (%s, [by model](docs/20_ai_usage.md#3-tokens))." % (n, mio(out), mio(total), span),
        "- **Where the models failed:** the %s most significant failures have their cause and fix; %s were false claims by a model ([table](docs/20_ai_usage.md#5-where-the-models-failed))." % (fails, false),
        "- **Two examples:** skipped tests reported as passed (F10), and a prefetcher that grew until it broke 50 MHz (F02).",
        "- **Prompts:** [as typed, phase by phase](docs/ai/prompt-list/prompts.md); the rules for the models: [CLAUDE.md](CLAUDE.md)."))


def fpga_table(v):  # fpga/README.md: both runs in short, then result and recorded part of each demo
    out = ["| | Run 1, [rc2]({0}-v1-rc2) | Run 2, [rc3]({0}-v1-rc3) = [v1]({0}-v1) |".format("https://github.com/NotCleo/JS-PE/releases/tag/fpga-nexys"), "|---|---|---|"]
    rows, rec, bad = {}, {}, {}
    for k in (1, 2):
        res, rep = fpga_run(k)
        rows[k] = [(run or "single", int(d), r) for run, d, r in re.findall(r"(?m)^(first|single|D15 \d|soak)? *D(\d+) .*? (PASS|FAIL|SKIP) ", res)]
        rec[k] = {}
        for name, d, side, text in re.findall(r"(?m)^(?:PASS|not used) ((?:first_)?demo(\d\d)(?:_mid)?)_([ab])\.csv: (.*)$", rep):
            m = re.search(r"covers the (whole|first [\d.]+ ms)|, ([\d.]+ ms from [\d.]+ ms on)", text)
            rec[k][name, side] = "not used" if "stays in reset" in text else (m.group(1) or m.group(2))
        n = {r: sum(x == r for _, _, x in rows[k]) for r in ("PASS", "FAIL", "SKIP")}
        bad[k] = "%d PASS, %d FAIL, %d SKIP" % (n["PASS"], n["FAIL"], n["SKIP"])
    out += ["| What ran | the automatic self-test, each demo once | the automatic self-test, each demo once, D8 once more, all demos in a row three times, D3 for 60 s (%s rounds) |" % v["f2_soak"],
            "| Lines of the table | %s; the automatic self-test, not in the table, failed | %s |" % (bad[1], bad[2]),
            "| Recordings replayed | %s, %s clocks, 0 mismatches | %s, %s clocks, 0 mismatches |" % (v["f1_recs"], v["f1_clocks"], v["f2_recs"], v["f2_clocks"]),
            "", "| Demo | Run 1 | Recorded: Cleo A; Cleo B | Run 2, once; three times in a row | Recorded: Cleo A; Cleo B |", "|---|---|---|---|---|",
            "| D0, automatic | FAIL | - | %s | %s; %s |" % (next(r for w, _, r in rows[2] if w == "first"), rec[2]["first_demo00", "a"], rec[2]["first_demo00", "b"])]
    for d in range(13):
        c = []
        for k in (1, 2):
            one, three = [r for w, x, r in rows[k] if w == "single" and x == d], [r for w, x, r in rows[k] if w[:3] == "D15" and x == d]
            c.append("-" if not one else "%s%s" % (one[0], "; " + " ".join(three) if three else ""))
            a, b = (rec[k].get(("demo%02d" % d, s)) for s in "ab")
            mid = rec[k].get(("demo%02d_mid" % d, "b"))
            c.append("-" if not one else "%s; %s%s" % (a, b, " and " + mid if mid else ""))
        out.append("| D%d | %s |" % (d, " | ".join(c)))
    return "\n".join(out)


RENAME = {"gl_tests": "gl", "sigrok_all": "sigrok", "neteq_same": "neteq"}


def run(*cmd):
    r = subprocess.run([sys.executable, *cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit("numbers: %s failed\n%s" % (cmd[0], r.stdout + r.stderr))
    return r.stdout


def kinds():
    m = json.load(open(METRICS))
    get = lambda *ks: tuple(round(sum(m["design__instance__%s__class:%s" % (w, k)] for k in ks)) for w in ("count", "area"))
    return [("Logic, more than one input", get("multi_input_combinational_cell")), ("Flip-flops", get("sequential_cell")), ("Timing repair buffers", get("timing_repair_buffer")),
            ("Clock buffers and inverters", get("clock_buffer", "clock_inverter")), ("Inverters and one buffer", get("inverter", "buffer")), ("Antenna cells", get("antenna_cell"))], get("fill_cell")


# formal/README.md, one row per job: what its properties say. The files come from the job, the result from formal/RESULTS.md
PROOFS = {
    "alu": "every arithmetic instruction gives the result and the flags of the instruction set",
    "arb": "one reader of the program memory at a time; an engine waits at most until its next slot",
    "epins": "an engine sees the pin it asked for, and every edge once",
    "eth_rx": "a received Ethernet frame is stored complete and in order, and is marked good only if it is",
    "feed": "bytes from memory reach an engine once, in order, and none is lost",
    "fifo": "no byte between host and engine is lost, repeated or reordered",
    "lfsr": "each checksum step is right, and two engines do not disturb each other",
    "link": "no host bytes, in any order or timing, put the chip in a forbidden state",
    "mem": "a read returns the last word written",
    "pins": "only the owner of a pad drives it",
    "seq": "no event is lost, each instruction is ready in time, and each word is decoded as [isa.yaml](../docs/spec/isa.yaml) says",
    "shift": "each bit is shifted once and counted once",
    "sig": "a shared flag changes only by a set or a clear",
    "timer": "every tick comes in its clock, and a bit rate does not drift",
    "top": "after reset no pad drives before the host enables it, from any state at power-up",
    "uart_tx": "every byte leaves the program [uart_tx.s](../docs/spec/programs/uart_tx.s) with the right bits, bit times and no gap (8N1, 11 clocks per bit)",
}
SEQ = {"dec": "decoder", "evt": "events", "fetch": "fetch", "wch": "watchers, trap, halt"}


def proof_table():
    jobs = {os.path.basename(p)[:-4] for p in glob.glob("formal/*.sby")} - {"equiv"}   # equiv compares two versions of the RTL: its own section
    if jobs != set(PROOFS):
        sys.exit("numbers: formal/ and PROOFS of scripts/page_numbers.py differ in %s" % sorted(jobs ^ set(PROOFS)))
    f = doc_lint.facts_formal()
    out, used = ["| Block | What it proves | Job | Property files | Mutants | Result |", "|---|---|---|---|---|---|"], set()
    for b in sorted(jobs, key=lambda b: (b in doc_lint.PROGRAMS, b)):
        props = [x for x in re.findall(r"(?m)^(fv_\w+\.v)$", open("formal/%s.sby" % b).read()) if x.startswith("fv_" + b)]
        used |= set(props)
        if not props or not os.path.exists("formal/mutants/%s.yaml" % b):
            sys.exit("numbers: formal/%s.sby names no property file, or it has no list of mutants" % b)
        bad, n, c, (t, k, e) = f[b]
        out.append("| %s | %s | [%s.sby](%s.sby) | %s | [%s.yaml](mutants/%s.yaml) | %s |" % ("`%s`, a program" % b if b in doc_lint.PROGRAMS else "`%s`" % b, PROOFS[b], b, b,
            "<br>".join("[%s](%s)%s" % (x, x, ": " + SEQ[x[7:-2]] if b == "seq" else "") for x in sorted(props)), b, b,
            "[%s](RESULTS.md#%s): %d %s, %d covers; %d of %d mutants caught%s" % ("FAIL" if bad else "PASS", f["anchor"][b], n, "property" if n == 1 else "properties", c, k, t, ", %d equivalent" % e if e else "")))
    lost = {os.path.basename(p) for p in glob.glob("formal/fv_*.v")} - used - {"fv_equiv.v", "fv_sram.v"}
    if lost:
        sys.exit("numbers: no job in formal/ uses %s" % sorted(lost))
    return "\n".join(out)


def blocks(n):  # the tables that are written whole: (file, name of the block, text)
    v = {k: x["shown"] for k, x in n.items()}
    m = json.load(open(METRICS))
    kind, fill = kinds()
    assert sum(c for _, (c, _) in kind) == m["design__instance__count__stdcell"]
    x0, y0, x1, y1 = m["design__die__bbox"].split()
    die = "%s x %s µm" % ("{:,}".format(float(x1)).replace(",", " "), y1)
    cells = "| Kind | Cells | Area µm² |\n|---|---|---|\n" + "".join("| %s | %s | %s |\n" % (k, show(c), show(a)) for k, (c, a) in kind) + \
        "| **Standard cells** | **%s** | **%s** |\n| Fill and decap cells | %s | %s |" % (v["cells"], v["cells_um2"], show(fill[0]), show(fill[1]))
    skew = {k: [m["clock__skew__worst_%s__corner:%s" % (w, corner)] for w in ("setup", "hold")] for k, corner, _ in CORNERS}
    minus = lambda x: ("%.3f" % x).replace("-", "−")
    slack = "| Corner | Setup, worst slack | Setup, register to register | Hold, worst slack | Clock skew, setup / hold | Violations |\n|---|---|---|---|---|---|\n" + "".join(
        "| %s | %s ns | %s ns | %s ns | %s / %s ns | %d |\n" % (name, v["setup_" + k], v["setup_r2r_" + k], v["hold_" + k], minus(skew[k][0]), minus(skew[k][1]),
        m["timing__setup_vio__count__corner:" + corner] + m["timing__hold_vio__count__corner:" + corner]) for k, corner, name in CORNERS)
    result = "\n".join(["| Item | Value |", "|---|---|", "| Tiles | 8x4 |", "| Die | %s = %s µm² |" % (die, v["die"]), "| Core | %s µm² |" % v["core"],
        "| Placed standard cells | %s µm² |" % v["cells_um2"], "| SRAM macro | %s µm² |" % v["sram"],
        "| Placed total | %s µm² = **%s %%** of the core (limit 60 %%, D051); standard cells alone %s %% |" % (v["placed"], v["util"], v["util_std"]),
        "| Wire | %s µm in total, longest net %s µm, %s vias |" % (v["wire"], v["wire_max"], v["vias"])])
    by = {k: x for k, x in kind}
    share = lambda x: "%.1f %%" % (100 * x / m["design__core__area"])
    area = "- Die: 8x4 tiles, %s = %s µm².\n- Core, the part that cells may use: %s µm² = 100 %% in the table.\n\n| Area | Cells | Area | Share of the core |\n|---|---|---|---|\n" % (die, v["die"], v["core"]) + "".join(
        "| %s | %s | %s µm² | %s |\n" % (t, show(by[k][0]), show(by[k][1]), share(by[k][1])) for t, k in
        (("Logic", "Logic, more than one input"), ("Flip-flops", "Flip-flops"), ("Timing repair buffers", "Timing repair buffers"), ("Clock tree", "Clock buffers and inverters"))) + \
        "| Inverters, antenna cells | %s | %s µm² | %s |\n" % tuple([show(by["Inverters and one buffer"][0] + by["Antenna cells"][0]), show(by["Inverters and one buffer"][1] + by["Antenna cells"][1]),
        share(by["Inverters and one buffer"][1] + by["Antenna cells"][1])]) + \
        "| SRAM macro, 512 x 16 | 1 macro | %s µm² | %s |\n| **Used** | **%s + 1 macro** | **%s µm²** | **%s %%** |" % (v["sram"], share(m["design__instance__area__macros"]), v["cells"], v["placed"], v["util"])
    timing = "| Timing at 50 MHz (20 ns) | Slow, 1.08 V, 125 °C | Typical, 1.20 V, 25 °C | Fast, 1.32 V, −40 °C |\n|---|---|---|---|\n" + "".join(
        "| %s | %s |\n" % (t, " | ".join(x)) for t, x in (("Setup, worst slack", ["**%s ns**" % v["setup_slow"], v["setup_typ"] + " ns", v["setup_fast"] + " ns"]),
        ("Setup, register to register", [v["setup_r2r_" + k] + " ns" for k in ("slow", "typ", "fast")]), ("Hold, worst slack", [v["hold_slow"] + " ns", v["hold_typ"] + " ns", "**%s ns**" % v["hold_fast"]]),
        ("Clock skew, setup / hold", ["%s / %s ns" % tuple(map(minus, skew[k])) for k in ("slow", "typ", "fast")]), ("Violations", ["0" if not m["timing__setup_vio__count__corner:" + c] + m["timing__hold_vio__count__corner:" + c] else "SOME" for _, c, _ in CORNERS]))) + \
        "| Worst path | flip-flop to the SRAM's inputs | from or to a pin | from or to a pin |"
    amp = lambda p, volt: "%.2f mA" % (float(p) / volt)
    power = "| Power, simulated activity | Slow, 1.08 V | Typical, 1.20 V | Fast, 1.32 V |\n|---|---|---|---|\n" + "".join("| %s | %s |\n" % (t, " | ".join(
        "%s mW, %s" % (v[p], amp(v[p], u)) for p, u in ((k + "_slow", 1.08), (k, 1.2), (k + "_fast", 1.32)))) for t, k in
        (("Idle, 50 MHz", "p_idle"), ("UART and SPI on three engines, 50 MHz", "p_busy"), ("10BASE-T receive, 40 MHz", "p_eth"))) + \
        "\n| Drop on the supply wires, at %s mA | VPWR | VGND | Both at one cell | Of 1.2 V |\n|---|---|---|---|---|\n| Fed as on the chip, by Tiny Tapeout's straps | %s mV | %s mV | %s mV | %.2f %% |\n| Worst case, fed at one die edge only | %s mV | %s mV | %s mV | %.2f %% |" % (
        v["i_flow"], v["ir_vpwr"], v["ir_vgnd"], v["ir_both"], float(v["ir_both"]) / 12, v["ir_edge_vpwr"], v["ir_edge_vgnd"], v["ir_edge_both"], float(v["ir_edge_both"]) / 12)
    return [("docs/16_area.md", "area-result", result), ("docs/16_area.md", "area-kinds", cells), ("docs/15_timing.md", "slack", slack),
            ("fpga/README.md", "fpga-runs", fpga_table(v)), ("formal/README.md", "formal-blocks", proof_table()), ("README.md", "area", area), ("README.md", "timing", timing), ("README.md", "power", power), ("README.md", "ai-use", ai_use(v))]


GAP = "(?:[ \u00a0]|<br>|\n(?:  )?)"


def compiled():
    out = []
    for rule in RULES.strip().split("\n"):
        keys = re.findall(r"\{(\w+)\}", rule)
        parts = [re.escape(p).replace(r"\ ", GAP).replace("<br>", GAP) for p in re.split(r"\{\w+\}", rule)]
        rx = parts[0] + "".join("(\\d{1,3}(?:[ \u00a0]\\d{3})+|\\d+(?:\\.\\d+)?)" + p for p in parts[1:])
        out.append((rule, re.compile(("(?<![\\w.,/])(?<!\\d[ \u00a0])" if rule[0] == "{" else "") + rx), keys))
    return out


def pages():
    return [p for p in doc_lint.DOCS if not DATED.search(p) and os.path.exists(p)]


def rewrite(text, n, rules, used, seen):
    for rule, rx, keys in rules:
        def sub(m):
            used.add(rule)
            s, at = m.group(0), m.start(0)
            for i in range(len(keys), 0, -1):
                a, b = m.start(i) - at, m.end(i) - at
                new = n[keys[i - 1]]["shown"]
                s = s[:a] + (new.replace(" ", "\u00a0") if "\u00a0" in m.group(i) else new) + s[b:]
            return s
        text = rx.sub(sub, text)
        seen += [(m.start(i), m.end(i)) for m in rx.finditer(text) for i in range(1, len(keys) + 1)]
    return text


def results(n):  # (path, text as it is, text as it must be) of every page and script, the rules that matched, stray counts
    rules, used, stray, out = compiled(), set(), [], []
    whole = {}
    for p, name, text in blocks(n):
        whole.setdefault(p, []).append((name, text))
    for p in pages() + CODE:
        old = open(p, encoding="utf-8").read()
        new = rewrite(old, n, rules, used, [])
        for name, text in whole.get(p, []):
            a, b = marks(name)
            if a not in new or b not in new:
                stray.append("%s: the block %s is missing" % (p, a.strip()))
                continue
            i, j = new.index(a) + len(a), new.index(b)
            new = new[:i] + "\n" + fit_tables(nb_tables(text.strip("\n"))) + "\n\n" + new[j:]
        if p.endswith(".md"):
            new = nb_tables(new)
        seen = []
        rewrite(new, n, rules, set(), seen)
        flat = new.replace("\u00a0", " ")
        for m in NOUNS.finditer(flat):
            if not any(a <= m.start(1) < b for a, b in seen) and (p, m.group(0)) not in STRAY_OK:
                stray.append("%s:%d: '%s' is a count that no rule of scripts/page_numbers.py covers" % (p, flat.count("\n", 0, m.start()) + 1, m.group(0)))
        out.append((p, old, new))
    stray += ["scripts/page_numbers.py: rule matches nothing: " + r for r, _, _ in rules if r not in used]
    return out, stray


def findings(n=None):  # for doc_lint.py
    n = n or collect()
    pg, out = results(n)
    text = json.dumps(n, indent=1, ensure_ascii=False) + "\n"
    if not os.path.exists(OUT) or open(OUT, encoding="utf-8").read() != text:
        out.append(OUT + " is stale")
    for p, old, new in pg:
        if old != new:
            a, b = next((x, y) for x, y in zip(old.split("\n") + [""], new.split("\n") + [""]) if x != y)
            out.append("%s has a stale number\n    now:  %s\n    want: %s" % (p, a.strip()[:220], b.strip()[:220]))
    return out


def main():
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    n = collect()
    if "--check" in sys.argv:
        out = findings(n)
        print("\n".join(out) or "numbers: %d numbers, every page is current" % len(n))
        if out:
            print("run ./cleo.sh refresh-docs and commit what it changes")
        return bool(out)
    pg, stray = results(n)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(n, indent=1, ensure_ascii=False) + "\n")
    for p, old, new in pg:
        if old != new:
            with open(p, "w", encoding="utf-8") as f:
                f.write(new)
            print("changed", p)
    print("\n".join(stray))
    return bool(stray)


if __name__ == "__main__":
    sys.exit(main())
