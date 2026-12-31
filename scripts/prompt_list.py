#!/usr/bin/env python3
# The prompts typed for this project, from the local Claude Code logs, in one list by time: docs/ai/prompt-list/prompts.md.
# usage: prompt_list.py [--write] [--full FILE] [--logs DIR ...]   (--write: the public list; --full: a private copy, not redacted,
# with sources; --logs, or CLEO_CLAUDE_LOGS: the log folders, claude_logs.py). --write refuses a list with fewer prompts than the page has.
# Names that must not be public are not in this file: they come from a private rules file (Rules, never committed; CLEO_REDACT names another).
import datetime, json, os, re, subprocess, sys, textwrap
from collections import Counter

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import claude_logs
from claude_logs import ROOT

OUT = os.path.join(ROOT, "docs", "ai", "prompt-list")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
SAME = 120                                         # s: the same text again within this time is one entry
SPLIT = 1_000_000                                  # bytes: above this, one file per month
PLACE = re.compile(r"\[(?:Pasted text|\.\.\.Truncated text|Image) #(\d+)[^\]]*\]")
# commands of the program itself: nothing reaches the model
UI = set("""add-dir agents autocompact bashes clear compact config context copy cost doctor effort exit export extra-usage fast feedback help hooks ide init-verifiers
 login logout mcp memory model output-style permissions plan plugin privacy-settings quit rate-limit-options release-notes reload-plugins remote-control remote-env rename resume
 rewind sandbox skills stats status statusline tasks terminal-setup theme upgrade usage vim voice color branch fork keybindings mobile desktop chrome tui restart web-setup auto-mode-setup""".split())
SYSTEM = re.compile(r"<(task-notification|local-command|bash-input|bash-stdout|bash-stderr|system-reminder|user-prompt-submit|teammate-message|tick|scheduled)|"
                    r"\[Request interrupted|Caveat: The messages below|This session is being continued from|Continue from where you left off\.$|\[Image: ")


def lines_of(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                pass


def clean(t):
    t = re.sub(r"\n?</?pasted_content[^>]*>\n?", "\n", t)
    t = re.sub(r"<system-reminder>.*?</system-reminder>", "", t, flags=re.S)
    return "\n".join(x.rstrip() for x in t.replace("\r\n", "\n").replace("\r", "\n").split("\n")).strip()


def command(t):
    # a slash command as the transcripts keep it -> as it was typed
    m = re.search(r"<command-name>/?(.*?)</command-name>", t, re.S)
    if not m:
        return t
    a = re.search(r"<command-args>(.*?)</command-args>", t, re.S)
    return ("/" + m[1].strip() + " " + (a[1].strip() if a else "")).strip()


def is_ui(t):
    m = re.match(r"/([\w:-]+)\s*(.*)$", t, re.S)
    return bool(m and m[1] in UI and len(m[2]) < 200) or t.startswith("!")


def from_transcripts(paths, ours):
    out = []
    for p in paths:
        home = None                                # folder the session was started in
        for d in lines_of(p):
            home = home or d.get("cwd")
            if d.get("isSidechain") or d.get("isMeta") or d.get("isCompactSummary") or not ours(home):
                continue
            a = d.get("attachment") or {}
            if d.get("type") == "user":
                org, body = d.get("origin"), (d.get("message") or {}).get("content")
            elif a.get("type") == "queued_command" and a.get("commandMode") == "prompt" and not a.get("isMeta"):
                org, body = a.get("origin"), a.get("prompt")
            else:
                continue
            if org and org.get("kind") != "human":
                continue
            if isinstance(body, list):
                if any(x.get("type") == "tool_result" for x in body):
                    continue
                body = "\n".join(x["text"] for x in body if x.get("type") == "text")
            t = clean(command(body or ""))
            if t and not SYSTEM.match(t):
                ts = datetime.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp()
                out.append(dict(t=ts, text=t, sid=d.get("sessionId"), cwd=home, src=[p]))
    return out


def pasted(p, got, m):
    # history keeps a short paste itself, and of a long one only the name of a file in paste-cache/
    d = got.get(m[1]) or {}
    f = os.path.join(os.path.dirname(p), "paste-cache", str(d.get("contentHash")) + ".txt")
    return d.get("content") or (open(f, encoding="utf-8", errors="replace").read() if os.path.exists(f) else m[0])


def from_history(paths, ours):
    out = []
    for p in paths:
        for d in lines_of(p):
            if not ours(d.get("project")):
                continue
            got = d.get("pastedContents") or {}
            t = PLACE.sub(lambda m: pasted(p, got, m), d.get("display") or "")
            t = clean(t)
            if t:
                out.append(dict(t=d["timestamp"] / 1000, text=t, sid=d.get("sessionId"), cwd=d["project"], src=[p]))
    return out


def key(t):
    return re.sub(r"\s+", " ", t).strip()


def matches(h, x):
    # history text h, maybe with marks of pastes that history did not keep, and full text x; a mark says how many lines it stands for
    if key(h) == key(x):
        return True
    marks = [m for m in PLACE.finditer(h) if "Image" not in m[0]]
    if not marks or PLACE.search(x):
        return False
    rx = r"\s*".join(re.escape(p) for p in re.split(r"\s+", PLACE.sub("\0", h).strip())).replace(re.escape("\0"), "(.*?)")
    m = re.fullmatch(rx, x.strip(), re.S)
    want = [re.search(r"\+(\d+) lines", k[0]) for k in marks]
    return bool(m) and all(w is None or abs(g.count("\n") - int(w[1])) <= 1 for w, g in zip(want, m.groups()))


def merge(tr, hi):
    # the transcripts have the full text, history the time of typing; first the pairs of the same second, then the late ones:
    # a prompt sent while Claude works reaches the transcript later, or history only when it is taken up (15 min)
    tr = same(sorted(tr, key=lambda e: e["t"]), 1)
    left = same(sorted(hi, key=lambda e: e["t"]), 1)
    by = {}
    for e in tr:
        by.setdefault(e["sid"], []).append(e)
    for near in (True, False):
        rest = []
        for h in left:
            c = [e for e in by.get(h["sid"], []) if not e.get("typed") and
                 (abs(e["t"] - h["t"]) < 3 if near else e["t"] - h["t"] >= -900) and matches(h["text"], e["text"])]
            if near and not c:                     # same moment, a character apart
                c = [e for e in by.get(h["sid"], []) if not e.get("typed") and abs(e["t"] - h["t"]) < 0.5]
            if c:
                e = min(c, key=lambda e: abs(e["t"] - h["t"]))
                e["t"], e["typed"], e["src"] = min(e["t"], h["t"]), True, e["src"] + h["src"]
            else:
                rest.append(h)
        left = rest
    return same(sorted(tr + left, key=lambda e: e["t"]))


def same(es, within=SAME):
    out = []
    for e in es:
        d = next((o for o in reversed(out[-60:]) if e["t"] - o["t"] <= within and (key(o["text"]) == key(e["text"])
                  or matches(e["text"], o["text"]) or matches(o["text"], e["text"]))), None)
        if d is None:
            out.append(dict(e))
        else:
            d["src"] = d["src"] + [s for s in e["src"] if s not in d["src"]]
            if PLACE.search(d["text"]) and not PLACE.search(e["text"]):
                d["text"] = e["text"]
    return out


def collect(roots, project=None):
    project = project or claude_logs.Project()
    tr, hi = [], []
    for r in roots:
        tr += from_transcripts(project.sessions(r), project.has)
        hi += from_history([r + "/history.jsonl"] if os.path.exists(r + "/history.jsonl") else [], project.has)
    es = merge(tr, hi)
    return [e for e in es if not is_ui(e["text"])], [e for e in es if is_ui(e["text"])]


PLANNED = "9fcfd0b:docs/ai/PROMPT-LIST/prompts.md"   # the first prompt list: the prompts as they were planned, in order


def planned():
    g = subprocess.run(["git", "show", PLANNED], cwd=ROOT, capture_output=True, text=True)
    return re.findall(r"^\*\*Prompt \d+[^*]*\*\*[^\n]*\n```\n(.*?)\n```", g.stdout, re.S | re.M)


def fill(es, plan):
    # a prompt that is only a mark: the planned prompt at the same place in the order, if it has the same number of lines
    start = lambda t: key(t)[:60]
    at = -1
    for e in es:
        m = re.fullmatch(r"\[Pasted text #\d+ \+(\d+) lines\]", e["text"].strip())
        if m:
            k = next((k for k in range(at + 1, min(at + 4, len(plan))) if plan[k].count("\n") == int(m[1])), None)
            if k is not None:
                e["text"], e["planned"], at = clean(plan[k]), True, k
        else:
            at = next((k for k in range(at + 1, min(at + 12, len(plan))) if start(plan[k]) == start(e["text"])), at)


def command_file(t, day):
    # (path, text) of the project command a prompt starts with, as it was in git on that day, or in its first version
    m = re.match(r"/([\w-]+)", t)
    path = f".claude/commands/{m[1]}.md" if m else ""
    log = subprocess.run(["git", "log", "--format=%h %cI", "--", path], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")[:-1] if m else []
    if not log:
        return None
    rev = next((x.split()[0] for x in log if x.split()[1][:10] <= f"{day:%Y-%m-%d}"), log[-1].split()[0])
    return path, clean(subprocess.run(["git", "show", f"{rev}:{path}"], cwd=ROOT, capture_output=True, text=True).stdout)


# ---- redaction -------------------------------------------------------------------------------------------------------
KEYS = (r"\b(?:sk|pk|rk)-[\w-]{16,}|\bgh[a-z]_\w{20,}|\bgithub_pat_\w{20,}|\bAKIA[0-9A-Z]{12,}|\bxox[a-z]-[\w-]{10,}|\bAIza[\w-]{30,}|"
        r"\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]*|-----BEGIN [A-Z ]*KEY-----.*?(?:-----END [A-Z ]*KEY-----|$)|"
        r"\b(?=[A-Za-z0-9+/_]*[a-z])(?=[A-Za-z0-9+/_]*[A-Z])(?=[A-Za-z0-9+/_]*\d)(?=\S*[A-Za-z0-9]{24})[A-Za-z0-9+/_]{32,}={0,2}|\b[0-9a-f]{41,}\b")
GENERIC = [
    ("email", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[redacted]"),
    ("key or token", KEYS, "[redacted]"),
    ("phone", r"(?<![\w.])\+\d{1,3}[ -]?\(?\d{2,5}\)?(?:[ -]?\d{2,5}){2,3}(?![\w.])|(?<![\w.])(?:\(\d{3}\) ?|\d{3}[ -])\d{3}[ -]\d{4}(?![\w.])", "[redacted]"),
    ("home path", r"/home/[a-z_][\w-]*(?=/|\b)", "~"),
]
ABOUT = {"directory tree": "the files and folders of the repository", "log output": "messages of a tool run"}
KINDS = [("directory tree", re.compile(r"[\s│]*[├└│]")),
         ("log output", re.compile(r"\s*(\[?\d{4}-\d\d-\d\d[T ]\d\d:|\[?(INFO|WARN(ING)?|ERROR|DEBUG|OK|FAIL(ED)?|PASS(ED)?)\b|\S+\.\w+:\d+:|[-dl][rwx-]{9}\s)"))]


def private_dir():
    # the private folder of the main checkout, also from a worktree
    g = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=ROOT, capture_output=True, text=True, check=True)
    return os.path.join(os.path.dirname(g.stdout.strip()), "docs", "inputs")


class Rules:
    # what must not be public and is particular to this project: a private file, one rule per line, fields split by tabs:
    # sub, kind, regular expression, replacement | omit, regular expression (the whole prompt stays off the page) |
    # clause, regular expression (a clause with it becomes CLAUSE) | leak, name, regular expression (must not be on the page)
    def __init__(self, lines=()):
        self.sub, self.omit, self.clause, self.leak = [], [], [], []
        for line in lines:
            if line.strip() and not line.startswith("#"):
                what, *f = line.rstrip("\n").split("\t")
                want = {"sub": 3, "omit": 1, "clause": 1, "leak": 2}[what]
                assert len(f) == want, line
                getattr(self, what).append(f if want > 1 else f[0])
        self.omit_rx, self.clause_rx = (re.compile("|".join(x), re.I) if x else None for x in (self.omit, self.clause))
        self.leak = [(k, re.compile(rx)) for k, rx in self.leak]


def rules_path():
    return os.environ.get("CLEO_REDACT") or os.path.join(private_dir(), "redact.txt")


def private_rules():
    # without the file (CI, a clone): the generic rules alone, enough for the check of the committed page
    try:
        with open(rules_path(), encoding="utf-8") as f:
            return Rules(f)
    except (OSError, subprocess.CalledProcessError):
        return Rules()


def cut_dumps(t, n):
    # more than 40 lines of tool output or listings in a row -> one line that says so
    lines, out, i = t.split("\n"), [], 0
    while i < len(lines):
        for kind, rx in KINDS:
            j = last = i
            while j < len(lines) and (rx.match(lines[j]) or (not lines[j].strip() and j + 1 < len(lines) and rx.match(lines[j + 1]))):
                last = j = j + 1
            if last - i > 40:
                out.append(f"[pasted {last - i} lines of {kind}: {ABOUT[kind]}]")
                n["long paste"] += 1
                i = last
                break
        else:
            out.append(lines[i])
            i += 1
    return "\n".join(out)


CUT = "[...]"
CLAUSE = "[publishing rules]"
# a clause ends at ; , . : or a bracket before a space, at an empty line and before a list item
CLAUSES = re.compile(r"""([;,.:]["'”]?(?=\s|$)|[()]|\n\s*\n|\n(?=\s*(?:[-*]|\w{1,2}[.)])\s))""")
CLAUSE_RUN = re.compile(re.escape(CLAUSE) + r"(?:(?:\s*[;,.])?\s*" + re.escape(CLAUSE) + ")+")


def cut_clauses(t, rx, n):
    part = CLAUSES.split(t)
    for i in range(0, len(part), 2):
        if rx.search(part[i]):
            pre = re.match(r"\s*(?:(?:[-*]|\w{1,2}[.)])\s+)?", part[i])[0]
            part[i] = pre + CLAUSE + re.search(r"\s*$", part[i][len(pre):])[0]
            n["publishing rule"] += 1
    return CLAUSE_RUN.sub(CLAUSE, "".join(part))


def redact(t, rules=None, n=None):
    n, rules = Counter() if n is None else n, rules or Rules()
    t = cut_dumps(t, n)
    for kind, rx, new in GENERIC + rules.sub:
        t, k = re.subn(rx, new, t, flags=re.S if kind == "key or token" else 0)
        n[kind] += k
    if rules.clause_rx:
        t = cut_clauses(t, rules.clause_rx, n)
    # names in a row become one cut: their number is not told
    return re.sub(r'(?:"?\[\.\.\.\]"?(?:/| / |, | and | or )){1,}"?\[\.\.\.\]"?', CUT, t)


def leaks(text, rules=None):
    # (line number, what) for everything that must not be in a public prompt file; also used by doc_lint.py
    rx = [("email", re.compile(GENERIC[0][1])), ("home path", re.compile(r"/home/\w"))] + (private_rules() if rules is None else rules).leak
    return [(n, what) for n, line in enumerate(text.splitlines(), 1) for what, r in rx if r.search(line)]


# ---- pages -----------------------------------------------------------------------------------------------------------
# first prompt of each phase: the anchors other pages link to
PHASES = [("phase-1-requirements", "Phase 1: requirements", r"/phase1-distill"),
          ("phase-2a-architecture", "Phase 2a: architecture", r"/phase2a-arch"),
          ("phase-2b-full-spec-and-isa", "Phase 2b: full spec and ISA", r"/phase2b-isa"),
          ("phase-3-adversarial-spec-review", "Phase 3: spec review, my decisions", r"Decisions \(REVIEW\.md 7\)"),
          ("phase-4-assembler-and-golden-iss", "Phase 4: assembler and simulator", r"Run the procedure in \.claude/commands/phase4-iss"),
          ("phase-5-walking-skeleton-through-the-tt-gds-flow", "Phase 5: walking skeleton through the GDS flow", r"/phase5-skeleton"),
          ("phase-6-rtl-blocks", "Phase 6: RTL blocks", r"/rtl-block"),
          ("integration-and-timing-closure", "Integration and timing closure", r"Integrate jspe_engine"),
          ("phase-7-protocol-bring-up", "Phase 7: protocol bring-up", r"/protocol uart"),
          ("phase-8-formal-verification", "Phase 8: formal verification", r"/phase8-signoff formal"),
          ("phase-8-timing-and-area", "Phase 8: timing and area", r"/phase8-signoff timing"),
          ("phase-8-gate-level-simulation-and-ir-drop", "Phase 8: gate level and IR drop", r"/phase8-signoff gls"),
          ("cleanup-and-write-up", "Cleanup and write-up", r"Cleanup for submission")]


SETUP = """| File | What it does |
| :--- | :--- |
| [CLAUDE.md](../../../CLAUDE.md) | Standing rules, read at the start of every session: limits of the chip, RTL rules, commands, reply length, commit steps |
| [PROGRESS.md](../../../PROGRESS.md) | Handoff ledger: what is done, what comes next, area numbers; updated after every subtask, so a new session can go on |
| A local handoff file, not in git | Notes for this computer: load rules, open runs, what is left |
| [.claude/settings.json](../../../.claude/settings.json) | Runs the hook below before every shell command |
| [.claude/hooks/no_pgrep_wait.sh](../../../.claude/hooks/no_pgrep_wait.sh) | Blocks wait loops that match their own process and never end |
| [.claude/agents/test-runner.md](../../../.claude/agents/test-runner.md) | Subagent on Claude Haiku: runs the make targets, returns pass and fail counts, keeps logs out of the main session |
| [.claude/agents/reviewer.md](../../../.claude/agents/reviewer.md) | Subagent with a fresh context, read only: looks for faults in RTL, programs and spec before a block counts as done |
| [.claude/commands/phase1-distill.md](../../../.claude/commands/phase1-distill.md) | Reads the task and the template, writes the requirements |
| [.claude/commands/phase2a-arch.md](../../../.claude/commands/phase2a-arch.md) | Draws up separate architecture candidates to choose from |
| [.claude/commands/phase2b-isa.md](../../../.claude/commands/phase2b-isa.md) | Writes the full spec, instruction set, first programs on paper and test plan of the chosen one |
| [.claude/commands/phase3-review.md](../../../.claude/commands/phase3-review.md) | Attacks the finished spec in a new session |
| [.claude/commands/phase4-iss.md](../../../.claude/commands/phase4-iss.md) | Builds the assembler and the simulator, runs the paper programs |
| [.claude/commands/phase5-skeleton.md](../../../.claude/commands/phase5-skeleton.md) | Takes a small design through the whole layout flow early |
| [.claude/commands/rtl-block.md](../../../.claude/commands/rtl-block.md) | Phase 6: one RTL block, tests first |
| [.claude/commands/protocol.md](../../../.claude/commands/protocol.md) | Phase 7: one protocol on the full chip, in lockstep with the simulator |
| [.claude/commands/phase8-signoff.md](../../../.claude/commands/phase8-signoff.md) | Formal proofs, gate-level simulation, timing |
| [.claude/commands/writeup.md](../../../.claude/commands/writeup.md) | Phase 9: the submission documents |
| [.claude/commands/checkpoint.md](../../../.claude/commands/checkpoint.md) | Saves the state in PROGRESS.md before a session ends |
| [.claude/commands/resume.md](../../../.claude/commands/resume.md) | Picks the work up from PROGRESS.md and git |
| [.claude/skills/numbered-flow-diagram](../../../.claude/skills/numbered-flow-diagram/SKILL.md) | How to draw the numbered diagrams of this repository with its own generator |
"""


def when(e):
    return datetime.datetime.fromtimestamp(e["t"], IST)


def fenced(t):
    # long lines wrapped at spaces, so that the page needs no sideways scrolling; no word changed
    out = []
    for line in t.split("\n"):
        pad = re.match(r"\s*(?:[-*] |\d+[.)] )?", line)[0]
        out += textwrap.wrap(line, 118, subsequent_indent=" " * len(pad), break_long_words=False, break_on_hyphens=False,
                             replace_whitespace=False, drop_whitespace=True, expand_tabs=False) or [""] if len(line) > 118 else [line]
    f = "`" * max(3, 1 + max(map(len, re.findall(r"`+", t)), default=0))
    return f"{f}text\n" + "\n".join(out) + f"\n{f}\n"


def pages(es, ui, n, left=0):
    # {file name: text}
    first = {}
    for i, e in enumerate(es, 1):
        for a, title, rx in PHASES:
            if a not in first and re.match(rx, e["text"]):
                first[a] = i
    body, day = {}, None
    for i, e in enumerate(es, 1):
        w = when(e)
        out = body.setdefault(w.strftime("%Y-%m"), [])
        if w.date() != day:
            day = w.date()
            k = sum(when(x).date() == day for x in es)
            out.append(f"## {day:%Y-%m-%d} ({k} prompt{'s' * (k > 1)})\n")
        out += [f'<a id="{a}"></a>\n' for a, _, _ in PHASES if first.get(a) == i]
        out.append(f"**{i}.** {w:%H:%M}\n\n{fenced(e['text'])}")
        if e.get("planned"):
            out.append("Text from the planned prompt list in git: the typing history kept only its number of lines, which is the same.\n")
        if e.get("command"):
            out.append(f"The command it runs, `{e['command'][0]}`:\n\n{fenced(e['command'][1])}")
    split = sum(len(x.encode()) for v in body.values() for x in v) > SPLIT
    a, b = when(es[0]).date(), when(es[-1]).date()
    have = {when(e).date() for e in es}
    empty = [d for d in (a + datetime.timedelta(k) for k in range((b - a).days + 1)) if d not in have]
    plan = sum(bool(e.get("planned")) for e in es)
    marks = sum(bool(PLACE.search(e["text"])) for e in es)
    per = Counter(when(e).strftime("%Y-%m") for e in es)
    gone = sum(bool(e.get("only_history")) for e in es)
    logs = next((d for d in sorted(have) if 2 * sum(when(e).date() == d and not e.get("only_history") for e in es) > sum(when(e).date() == d for e in es)), a)
    head = ["# Cleo: the prompts, in order\n",
            f"**{len(es)} prompts** typed into Claude Code for this project from {a} to {b}, by day, with the time in IST (UTC+5:30). "
            "Source: the local session logs and the typing history. "
            "How the prompts were used: [AI usage](../../21_ai_usage.md).\n",
            "| Month | Prompts |\n| :--- | ---: |\n" + "".join(f"| {('[%s](%s.md)' % (m, m)) if split else m} | {k} |\n" for m, k in sorted(per.items())),
            "## How Claude Code was set up for this project\n",
            SETUP,
            "## About this list\n",
            "**Notes on this list**\n",
            f"- Commands of the program itself, which send nothing to the model, are not listed ({len(ui)}: `/clear`, `/model`, `/effort`, shell lines with `!` and similar).\n"
            f"- Claude Code deletes its session logs after 30 days. {gone} prompts, most of them before {logs}, come from the typing history alone. "
            + (f"It kept {plan} long pastes only as a number of lines; their text here is from the planned prompt list in git, and each one says so.\n" if plan else "\n")
            + (f"- The text of {marks} paste{'s' * (marks != 1)}, shown as `[Pasted text #1 +15 lines]`.\n" if marks else "") +
            (f"- {left} more prompt{'s are' if left != 1 else ' is'} left out as a whole: the ones about work that was withdrawn from the repository (D557 in [decisions](../../18_decisions.md)), and others we chose not to publish. The numbers run on without a gap.\n" if left else "") +
            "- Days without a prompt in this list: " + (", ".join(f"{d:%Y-%m-%d}" for d in empty) or "none") + ".\n",
            "**What was taken out before publishing, and why**\n",
            "| Shown as | What it was | Times |\n| :--- | :--- | ---: |\n"
            f"| `[redacted]` | Personal data: names, dates, e-mail addresses, phone numbers, keys | {sum(n[k] for k in ('email', 'key or token', 'phone', 'personal data'))} |\n"
            f"| `[removed]` | Names, links and notes we chose not to publish | {n['other name']} |\n"
            f"| `[private file]`, `[private note removed]` | Names of private working notes and quotes from them | {n['private file name'] + n['private note']} |\n"
            f"| `[...]` | Names of working sessions | {n['session name']} |\n"
            f"| `{CLAUSE}` | Clauses about what the public pages may say | {n['publishing rule']} |\n"
            f"| `[pasted N lines of ...]` | Listings and tool output over 40 lines, with what they were | {n['long paste']} |\n"
            f"| `~` | Home folder in a path | {n['home path']} |\n"
            f"| `<workdir>`, `<worktree>` | The folder of the project on our computer, and names of extra working copies in it | {n['work folder'] + n['work copy']} |\n",
            "The rest of each prompt is as typed, spelling included; only long lines are wrapped. After a project command stands the text of its file, as it was in git that day or in its first version. The same text sent twice within 2 minutes is one entry.\n"]
    if first:
        home = lambda i: when(es[i - 1]).strftime("%Y-%m") + ".md" if split else ""
        head.append("**Where each phase starts**\n")
        head.append("".join(f"- [{t}]({home(first[a])}#{a}), prompt {first[a]}\n" for a, t, _ in PHASES if a in first))
    if not split:
        return {"prompts.md": "\n".join(head + [x for m in sorted(body) for x in body[m]])}
    out = {m + ".md": f"# Prompts of {m}\n\n[All months](prompts.md)\n\n" + "\n".join(v) for m, v in body.items()}
    return {"prompts.md": "\n".join(head), **out}


def full(es, ui):
    out = ["# Every prompt, not redacted, with sources (private)\n"]
    for i, e in enumerate(sorted(es + ui, key=lambda e: e["t"]), 1):
        out.append(f"## {i}. {when(e):%Y-%m-%d %H:%M:%S}\n\nfolder {e['cwd']}, session {e['sid']}\n" +
                   "".join(f"- {s}\n" for s in dict.fromkeys(e["src"])) + "\n" + fenced(e["text"]))
    return "\n".join(out)


def published():
    # number of prompts on the page as it is now
    path = os.path.join(OUT, "prompts.md")
    m = re.search(r"^\*\*(\d+) prompts\*\*", open(path, encoding="utf-8").read(), re.M) if os.path.exists(path) else None
    return int(m[1]) if m else 0


def main(argv):
    roots = claude_logs.roots(argv)
    es, ui = collect(roots)
    if not es:
        sys.exit("nothing written: no session of this project in " + ", ".join(roots) + "; name the log folders with --logs or CLEO_CLAUDE_LOGS")
    priv = private_dir()
    if not os.path.exists(rules_path()):
        sys.exit("nothing written: the private redaction rules are missing: " + rules_path())
    rules = private_rules()
    if "--full" in argv:
        path = argv[argv.index("--full") + 1] if len(argv) > argv.index("--full") + 1 and argv[argv.index("--full") + 1][0] != "-" else os.path.join(priv, "prompt_list_full.md")
        if subprocess.run(["git", "check-ignore", "-q", path], cwd=os.path.dirname(priv)).returncode:
            sys.exit(f"{path} is not ignored by git: the private copy is not written there")
        open(path, "w", encoding="utf-8").write(full(es, ui))
    fill(es, planned())
    gone = [e for e in es if rules.omit_rx and rules.omit_rx.search(e["text"])]
    es = [e for e in es if e not in gone]
    n = Counter()
    for e in es:
        e["only_history"] = all(s.endswith("history.jsonl") for s in e["src"])
        e["command"] = command_file(e["text"], when(e).date())
        e["text"] = redact(e["text"], rules, n)
        if e["command"]:
            e["command"] = (e["command"][0], redact(e["command"][1], rules, n))
    out = pages(es, ui, n, len(gone))
    bad = [(f, *x) for f, t in out.items() for x in leaks(t, rules)]
    if bad:
        sys.exit("not written, private text left: " + ", ".join(f"{f}:{k} {w}" for f, k, w in bad[:10]))
    if "--write" in argv and len(es) < published():
        sys.exit(f"not written: {len(es)} prompts found, the page has {published()}; a log folder is missing (--logs), or delete the page first")
    if "--write" in argv:
        for f, t in out.items():
            open(os.path.join(OUT, f), "w", encoding="utf-8").write(t)
    print(f"{len(es)} prompts, {len(gone)} left out by content, {len(ui)} program commands left out, {sum(len(t.encode()) for t in out.values())} bytes in {len(out)} file(s)")
    print("per month:", dict(sorted(Counter(when(e).strftime("%Y-%m") for e in es).items())))
    print("redactions:", dict(sorted(n.items())))


if __name__ == "__main__":
    main(sys.argv[1:])
