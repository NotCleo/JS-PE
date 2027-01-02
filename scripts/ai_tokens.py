#!/usr/bin/env python3
# Tokens and sessions per model for the whole project, from the local Claude Code session logs. Prints totals
# only: no prompt, path, session id or name leaves the logs. usage: ai_tokens.py [--write] [--logs DIR ...] (--write: the
# table in docs/20_ai_usage.md 3, refused if the total would drop; --logs, or CLEO_CLAUDE_LOGS: the log folders, claude_logs.py)
import json, os, re, sys
from collections import Counter, defaultdict

import claude_logs
import mdblock

DOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "20_ai_usage.md")
KEYS = ("inp", "out", "cr", "cw")
OPUS, FABLE = "claude-opus-5-5", "claude-fable-5-2"
# Logs up to 20 Nov are mostly gone: those days come from the per-stage table made on 20 Nov (scripts/ai_usage.py, in git
# history of docs/20_ai_usage.md), so log lines up to that day are not counted a second time. Input, output, cache read, cache
# write per stage; a stage counts for the model of its main sessions, subagents included; the RTL block stage used two.
SNAP_END = "2026-11-20"
SNAP_FIRST, SNAP_SESSIONS = "2026-11-14", 32
SNAP = [(OPUS, 106, 62952, 2302350, 402151), (FABLE, 60, 168922, 3811670, 239739), (FABLE, 166, 832621, 19857177, 1104183),
        (FABLE, 88, 469642, 9593402, 533077), (OPUS, 801, 528589, 74528562, 954620), (OPUS, 367, 166830, 41118692, 756826),
        (OPUS + " and " + FABLE + ", RTL blocks (not logged apart)", 731, 537890, 48176411, 1274485), (OPUS, 542, 316060, 57116051, 841052),
        (OPUS, 1636, 1711253, 131811729, 3069460), (OPUS, 636, 673911, 79368224, 983051), (OPUS, 234, 62096, 10469814, 502832),
        (OPUS, 264, 69567, 8667267, 237110), (OPUS, 60, 9203, 841970, 73627), (OPUS, 190, 105707, 15812237, 278230)]


def records(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                pass


def collect(roots, project=None):
    project = project or claude_logs.Project()
    tab, sessions, best = defaultdict(Counter), defaultdict(set), {}
    for path in [f for r in roots for f in project.sessions(r)]:
        for d in records(path):
            m = d.get("message") or {}
            if d.get("type") != "assistant" or not m.get("usage") or m.get("model") in (None, "<synthetic>") or not project.has(d.get("cwd")):
                continue
            day = d["timestamp"][:10]
            if day > SNAP_END:
                best[m.get("id") or d.get("uuid")] = (m["model"], d.get("sessionId"), day, m["usage"])  # once per message id: a resumed session repeats old ones
    if not best:
        sys.exit("nothing written: no session of this project in " + ", ".join(roots) + "; name the log folders with --logs or CLEO_CLAUDE_LOGS")
    for model, sid, day, u in best.values():
        tab[model].update(inp=u.get("input_tokens", 0), out=u.get("output_tokens", 0),
                          cr=u.get("cache_read_input_tokens", 0), cw=u.get("cache_creation_input_tokens", 0))
        sessions[model].add(sid)
    for model, *v in SNAP:
        tab[model].update(dict(zip(KEYS, v)))
    return tab, sessions, max(day for _, _, day, _ in best.values())


def day(s):
    return "%d %s" % (int(s[8:]), {"11": "Nov", "12": "Dec"}.get(s[5:7], s[5:7]))


def table(roots):
    tab, sessions, last = collect(roots)
    o = ["| Model | Sessions | Input tokens | Output tokens | Cache read | Cache write | Total |", "|" + "---|" * 7]
    tot = Counter()
    row = lambda c: " | ".join("{:,}".format(c[k]) for k in KEYS) + " | {:,}".format(sum(c[k] for k in KEYS))
    for m, c in sorted(tab.items(), key=lambda x: -sum(x[1][k] for k in KEYS)):
        tot.update(c)
        o.append("| %s | %s | %s |" % (m, len(sessions[m]) or "-", row(c)))
    o.append("| **All** | %d | %s |" % (len(set().union(*sessions.values())) + SNAP_SESSIONS, row(tot)))
    o += ["", "Covers %s to %s 2026; Claude Code deletes logs older than 30 days, so the first days come from an earlier copy of the logs."
          % (day(SNAP_FIRST), day(last))]
    return "\n".join(o)


def total(text):
    m = re.search(r"(?m)^\| \*\*All\*\* \|.*\| ([\d,]+) \|$", text)
    return int(m[1].replace(",", "")) if m else 0


def main(argv):
    t = table(claude_logs.roots(argv))
    print(t)
    if "--write" in argv:
        old = total(open(DOC, encoding="utf-8").read())
        if total(t) < old:
            sys.exit("not written: the total would drop from {:,} to {:,}; a log folder is missing (--logs)".format(old, total(t)))
        mdblock.put(DOC, "ai_tokens", t)


if __name__ == "__main__":
    main(sys.argv[1:])
