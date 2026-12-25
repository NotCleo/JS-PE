#!/usr/bin/env python3
# Tokens, sessions, effort and mode per terminal and model, from the local Claude Code session logs. Prints totals only: no
# prompt, path, session id or name leaves the logs. usage: ai_tokens.py [--write]   (--write: the table in
# docs/AI_USAGE.md 3)
import glob, json, os, re, sys
from collections import Counter, defaultdict

import mdblock

DOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "AI_USAGE.md")
TERMINALS = [("1", "~/.claude/projects"), ("2", "~/.claude-b/projects")]
OURS = re.compile(r"/JS-PE(-\w+)?(/|$)")  # working folders of this project; others do not count
SINCE = "2026-11-21"       # the days before are in the stage table of AI_USAGE.md 3 (scripts/ai_usage.py), and their logs are mostly gone
NOT = "not recorded"
LEFT_OUT = ("Excludes one day (26 Nov) of background reading in a separate folder, not project work. Logs before 21 Nov are partly "
            "gone (30-day retention); 14-20 Nov comes from an earlier snapshot.")


def records(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                pass


def collect():
    tab, seen, days = defaultdict(lambda: defaultdict(Counter)), set(), defaultdict(set)
    sessions = defaultdict(set)
    for term, root in TERMINALS:
        for path in sorted(glob.glob(os.path.join(os.path.expanduser(root), "*", "**", "*.jsonl"), recursive=True)):
            agent = "/subagents/" in path or os.path.basename(path).startswith("agent-")
            mode, last = NOT, {}
            for d in records(path):
                if d.get("type") in ("permission-mode", "user") and d.get("permissionMode"):
                    mode = d["permissionMode"]
                m = d.get("message") or {}
                if d.get("type") != "assistant" or not m.get("usage") or m.get("model") in (None, "<synthetic>") or not OURS.search(d.get("cwd") or ""):
                    continue
                if d["timestamp"][:10] < SINCE:
                    continue
                last[m.get("id") or d.get("uuid")] = (m["model"], d.get("effort") or NOT, mode, m["usage"], d["timestamp"][:10], d.get("sessionId"))
            for k, (model, effort, md, u, day, sid) in last.items():       # one record per message; a resumed session repeats old ones
                if k in seen:
                    continue
                seen.add(k)
                c = tab[(term, model)]
                c["tok"].update(inp=u.get("input_tokens", 0), out=u.get("output_tokens", 0), cw=u.get("cache_creation_input_tokens", 0),
                                cr=u.get("cache_read_input_tokens", 0), msg=1, sub=int(agent))
                c["effort"][effort] += 1
                c["mode"][md if not agent else "subagent"] += 1
                sessions[(term, model)].add(sid)
                sessions[term].add(sid)
                days[term].add(day)
    return tab, sessions, days


def num(n):
    return "{:,}".format(n).replace(",", " ")


def table():
    tab, sessions, days = collect()
    names = lambda c: ", ".join("%s %s" % (k, num(v)) for k, v in c.most_common())
    o = ["| Terminal | Model | Sessions | Messages (in subagents) | Effort (messages) | Permission mode (messages) | Input | Output | Cache write | Cache read |", "|" + "---|" * 10]
    tot = Counter()
    for (t, m), c in sorted(tab.items(), key=lambda x: (x[0][0], -x[1]["tok"]["out"])):
        k = c["tok"]
        tot.update(k)
        o.append("| %s | %s | %d | %s (%s) | %s | %s | %s | %s | %s | %s |" % (t, m, len(sessions[(t, m)]), num(k["msg"]), num(k["sub"]), names(c["effort"]), names(c["mode"]), *(num(k[x]) for x in ("inp", "out", "cw", "cr"))))
    all_s = set().union(*(sessions[t] for t, _ in TERMINALS))
    o.append("| **both** | all | %d | %s (%s) | | | %s | %s | %s | %s |" % (len(all_s), num(tot["msg"]), num(tot["sub"]), *(num(tot[x]) for x in ("inp", "out", "cw", "cr"))))
    o += ["", LEFT_OUT, "", "First and last day in the logs: " + "; ".join("terminal %s %s to %s, %d days with work, %d sessions" % (t, min(days[t]), max(days[t]), len(days[t]), len(sessions[t])) for t, _ in TERMINALS if days[t]) + "."]
    return "\n".join(o)


if __name__ == "__main__":
    t = table()
    print(t)
    if "--write" in sys.argv:
        mdblock.put(DOC, "ai_tokens", t)
