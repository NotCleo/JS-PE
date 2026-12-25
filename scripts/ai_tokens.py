#!/usr/bin/env python3
# Tokens and sessions per model and terminal for the whole project, from the local Claude Code session logs. Prints totals
# only: no prompt, path, session id or name leaves the logs. usage: ai_tokens.py [--write] (--write: the table in
# docs/AI_USAGE.md 3)
import glob, json, os, re, sys
from collections import Counter, defaultdict

import mdblock

DOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "AI_USAGE.md")
TERMINALS = [("A6", "~/.claude/projects"), ("A237", "~/.claude-b/projects")]
OURS = re.compile(r"/JS-PE(-\w+)?(/|$)")  # working folders of this project; others do not count
KEYS = ("inp", "out", "cr", "cw")
OPUS, FABLE = "claude-opus-5-5", "claude-fable-5-2"
# Logs up to 20 Nov are mostly gone: those days come from the per-stage table made on 20 Nov (scripts/ai_usage.py, in git
# history of docs/AI_USAGE.md), so log lines up to that day are not counted a second time. Input, output, cache read, cache
# write per stage; a stage counts for the model of its main sessions, subagents included; the RTL block stage used two.
SNAP_END = "2026-11-20"
SNAP_FIRST, SNAP_SESSIONS = "2026-11-14", 32
SNAP = [(OPUS, 106, 62952, 2302350, 402151), (FABLE, 60, 168922, 3811670, 239739), (FABLE, 166, 832621, 19857177, 1104183),
        (FABLE, 88, 469642, 9593402, 533077), (OPUS, 801, 528589, 74528562, 954620), (OPUS, 367, 166830, 41118692, 756826),
        (OPUS + " and " + FABLE + ", RTL blocks (not logged apart)", 731, 537890, 48176411, 1274485), (OPUS, 542, 316060, 57116051, 841052),
        (OPUS, 1636, 1711253, 131811729, 3069460), (OPUS, 636, 673911, 79368224, 983051), (OPUS, 234, 62096, 10469814, 502832),
        (OPUS, 264, 69567, 8667267, 237110), (OPUS, 60, 9203, 841970, 73627), (OPUS, 190, 105707, 15812237, 278230)]
SKIP_DAYS = {"2026-11-26"}  # not counted; the line under the table shows the gap


def records(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                pass


def collect():
    tab, sessions, best, days = defaultdict(Counter), defaultdict(set), {}, set()
    for term, root in TERMINALS:
        for path in sorted(glob.glob(os.path.join(os.path.expanduser(root), "*", "**", "*.jsonl"), recursive=True)):
            for d in records(path):
                m = d.get("message") or {}
                if d.get("type") != "assistant" or not m.get("usage") or m.get("model") in (None, "<synthetic>") or not OURS.search(d.get("cwd") or ""):
                    continue
                day = d["timestamp"][:10]
                if day <= SNAP_END or day in SKIP_DAYS:
                    continue
                best[m.get("id") or d.get("uuid")] = (term, m["model"], d.get("sessionId"), day, m["usage"])  # once per message id: a resumed session repeats old ones
    for term, model, sid, day, u in best.values():
        tab[(term, model)].update(inp=u.get("input_tokens", 0), out=u.get("output_tokens", 0),
                                  cr=u.get("cache_read_input_tokens", 0), cw=u.get("cache_creation_input_tokens", 0))
        sessions[(term, model)].add(sid)
        days.add(day)
    for model, *v in SNAP:
        tab[("A6", model)].update(dict(zip(KEYS, v)))
    return tab, sessions, sorted(days)


def day(s):
    return "%d %s" % (int(s[8:]), {"11": "Nov", "12": "Dec"}.get(s[5:7], s[5:7]))


def table():
    tab, sessions, days = collect()
    o = ["| Model | Terminal | Sessions | Input tokens | Output tokens | Cache read | Cache write | Total |", "|" + "---|" * 8]
    tot = Counter()
    row = lambda c: " | ".join("{:,}".format(c[k]) for k in KEYS) + " | {:,}".format(sum(c[k] for k in KEYS))
    for (t, m), c in sorted(tab.items(), key=lambda x: (x[0][0] != "A6", -sum(x[1][k] for k in KEYS))):
        tot.update(c)
        n = len(sessions[(t, m)])
        o.append("| %s | %s | %s | %s |" % (m, t, n or "-", row(c)))
    every = set().union(*sessions.values())
    o.append("| **All** | both | %d | %s |" % (len(every) + SNAP_SESSIONS, row(tot)))
    gap = sorted(SKIP_DAYS)[0]
    before, after = max(d for d in days if d < gap), min(d for d in days if d > gap)
    o += ["", "Covers %s to %s and %s to %s 2026; logs older than 30 days were partly deleted by Claude Code's retention, so early days "
          "are counted from an earlier snapshot." % (day(SNAP_FIRST), day(before), day(after), day(days[-1]))]
    return "\n".join(o)


if __name__ == "__main__":
    t = table()
    print(t)
    if "--write" in sys.argv:
        mdblock.put(DOC, "ai_tokens", t)
