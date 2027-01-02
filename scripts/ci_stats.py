#!/usr/bin/env python3
# Every CI run of the repository: docs/ci/runs.csv, the tables of docs/24_log_index.md made from it, and three charts in docs/ci/.
# usage: ci_stats.py --fetch (new log from GitHub with gh, then --write) | --write (tables and charts from the log) | --check (they equal the log)
import csv
import datetime
import os
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from math import fsum  # the same total in every Python version; sum() changed in 3.12

from mdblock import get, nb_tables, put

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG, DOC, OUT = "docs/ci/runs.csv", "docs/24_log_index.md", "docs/ci/"
COLS = ["run", "workflow", "branch", "commit", "event", "result", "attempts", "start_utc", "minutes"]
REPO = "NotCleo/JS-PE"
OLD = "removed"                    # workflows that are not in the repository any more
# branch names that say nothing about this design as it is now
HIDE = re.compile("fp" + r"ga|^s7-|^du" + r"et|a5-ready|pc-tool|cleo-pc", re.I)
BLUE, INK, SOFT, GRID, PAPER = "#257de0", "#191919", "#666666", "#e4e4e4", "#ffffff"


def fetch():
    q = '.workflow_runs[]|[.id,.path,.head_branch,.head_sha[0:7],.event,.conclusion//"",.run_attempt,.run_started_at,.updated_at,.status]|@tsv'
    g = subprocess.run(["gh", "api", "--paginate", f"repos/{REPO}/actions/runs?per_page=100", "--jq", q], capture_output=True, text=True, check=True)
    here = {f[:-5] for f in os.listdir(".github/workflows") if f.endswith(".yaml")}
    rows, open_ = {}, 0
    for line in g.stdout.splitlines():
        i, path, branch, sha, event, result, att, a, b, status = line.split("\t")
        wf = os.path.basename(path)[:-5]
        t0, t1 = (datetime.datetime.fromisoformat(x.replace("Z", "+00:00")) for x in (a, b))
        if status != "completed" and (datetime.datetime.now(datetime.timezone.utc) - t0).days < 2:
            open_ += 1             # still going: in the next log
            continue
        rows[i] = [i, wf if wf in here else OLD, "other" if HIDE.search(branch) else branch, sha, event, result or "never started", att,
                   f"{t0:%Y-%m-%d %H:%M}", f"{(t1 - t0).total_seconds() / 60:.1f}"]
    with open(LOG, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLS)
        w.writerows(rows[k] for k in sorted(rows, key=int))
    print(f"{len(rows)} runs written, {open_} still going")


def load():
    with open(LOG, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["minutes"] = float(r["minutes"])
    return rows


def n(x):
    return f"{round(x):,}".replace(",", " ")


def rate(rs):
    c = Counter(r["result"] for r in rs)
    return f"{100 * c['success'] / (c['success'] + c['failure']):.0f} %" if c["success"] + c["failure"] else "-"


def by(rows, key):
    d = defaultdict(list)
    for r in rows:
        d[key(r)].append(r)
    return d


def tables(rows):
    wf = by(rows, lambda r: r["workflow"])
    order = sorted((w for w in wf if w != OLD), key=lambda w: -fsum(r["minutes"] for r in wf[w])) + ([OLD] if OLD in wf else [])
    days = sorted({r["start_utc"][:10] for r in rows})
    c = Counter(r["result"] for r in rows)
    ev = Counter(r["event"] for r in rows)
    rest = len(rows) - c["success"] - c["failure"] - c["cancelled"]
    head = (f"- **{n(len(rows))} runs** from {days[0]} to {days[-1]}: {n(c['success'])} passed, {c['failure']} failed, {c['cancelled']} were cancelled" +
            (f", {rest} never started" if rest else "") + ".\n"
            f"- Started by: push {n(ev['push'])}, pull request {ev['pull_request']}, by hand {ev['workflow_dispatch']}, by the weekly timer {ev['schedule']}.\n"
            f"- Busiest day: {max(Counter(r['start_utc'][:10] for r in rows).items(), key=lambda x: x[1])[0]} with "
            f"{max(Counter(r['start_utc'][:10] for r in rows).values())} runs.\n")
    line = lambda name, rs: [name, n(len(rs)), n(sum(r["result"] == "success" for r in rs)), n(sum(r["result"] == "failure" for r in rs)),
                             n(sum(r["result"] == "cancelled" for r in rs)), rate(rs), n(fsum(r["minutes"] for r in rs))]
    row = lambda x: "| " + " | ".join(x) + " |\n"
    t1 = row(["Workflow", "Runs", "Passed", "Failed", "Cancelled", "Success rate", "Minutes"]) + "|---|---:|---:|---:|---:|---:|---:|\n"
    t1 += "".join(row(line("removed workflows" if w == OLD else f"[{w}](../.github/workflows/{w}.yaml)", wf[w])) for w in order) + row([f"**{x}**" for x in line("All", rows)])
    t2 = row(["Workflow", "Median run", "Longest run"]) + "|---|---:|---:|\n"
    for w in order:
        m = [r["minutes"] for r in wf[w] if r["result"] == "success"] or [0]
        t2 += row(["removed workflows" if w == OLD else w, f"{statistics.median(m):.1f} min", f"{max(m):.0f} min"])
    mo = by(rows, lambda r: r["start_utc"][:7])
    t3 = row(["Month", "Runs", "Passed", "Failed", "Cancelled", "Success rate", "Minutes"]) + "|---|---:|---:|---:|---:|---:|---:|\n"
    t3 += "".join(row(line(m, mo[m])) for m in sorted(mo))
    return head + "\n**Per workflow**\n\n" + t1 + "\n**Length of a passed run**\n\n" + t2 + "\n**Per month**\n\n" + t3


def text(x, y, s, anchor="start", fill=SOFT, size=12, weight=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="{fill}" font-size="{size}"{weight}>{s}</text>'


def svg(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}" '
            'font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif">\n'
            f'<rect width="{w}" height="{h}" fill="{PAPER}"/>\n' + text(16, 26, title, fill=INK, size=15, weight=' font-weight="600"') + "\n" + "\n".join(body) + "\n</svg>\n")


def bar(x, y, w, h, tip):          # flat at the baseline, round at the end
    r = min(4, w)
    return f'<path d="M{x:.1f} {y:.1f}h{w - r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{h - 2 * r:.1f}q0 {r:.1f} {-r:.1f} {r:.1f}h{r - w:.1f}z" fill="{BLUE}"><title>{tip}</title></path>'


def bars(title, items, top, label):  # one bar per workflow
    x0, wide, body = 96, 480, []
    for i, (name, v) in enumerate(items):
        y = 46 + i * 24
        w = max(1.5, wide * v / top)
        body += [text(x0 - 8, y + 12, name, "end"), bar(x0, y, w, 16, f"{name}: {label(v)}"), text(x0 + w + 6, y + 12, label(v), fill=INK)]
    h = 46 + len(items) * 24 + 10
    body.append(f'<path d="M{x0} 42V{h - 14}" stroke="{SOFT}" stroke-width="1"/>')
    return svg(660, h, title, body)


def per_day(rows):
    c = Counter(r["start_utc"][:10] for r in rows)
    a, b = (datetime.date.fromisoformat(x) for x in (min(c), max(c)))
    days = [a + datetime.timedelta(k) for k in range((b - a).days + 1)]
    x0, y0, wide, high = 44, 210, 600, 160
    step, top = wide / len(days), 50 * -(-max(c.values()) // 50)
    body = []
    for v in range(0, top + 1, 50 if top <= 250 else 100):
        y = y0 - high * v / top
        body += [f'<path d="M{x0} {y:.1f}h{wide}" stroke="{SOFT if v == 0 else GRID}" stroke-width="1"/>', text(x0 - 6, y + 4, v, "end")]
    for i, d in enumerate(days):
        k, x = c[d.isoformat()], x0 + i * step
        if k:
            h, w = high * k / top, step - 2
            r = min(3, h)
            body.append(f'<path d="M{x + 1:.1f} {y0}v{r - h:.1f}q0 {-r:.1f} {r:.1f} {-r:.1f}h{w - 2 * r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{h - r:.1f}z" fill="{BLUE}"><title>{d}: {k} runs</title></path>')
        if d.weekday() == 0:
            body.append(text(x + step / 2, y0 + 18, f"{d.day} {d:%b}", "middle"))
    return svg(660, 240, "CI runs started per day", body)


def charts(rows):
    wf = by([r for r in rows if r["workflow"] != OLD], lambda r: r["workflow"])
    mins = sorted(((w, fsum(r["minutes"] for r in rs)) for w, rs in wf.items()), key=lambda x: -x[1])
    ok = {w: Counter(r["result"] for r in rs) for w, rs in wf.items()}
    good = [(w, 100 * ok[w]["success"] / max(1, ok[w]["success"] + ok[w]["failure"])) for w, _ in mins]
    return {"minutes.svg": bars("Minutes per workflow, all runs together", mins, mins[0][1], n),
            "runs_per_day.svg": per_day(rows),
            "success.svg": bars("Success rate per workflow, cancelled runs not counted", good, 100, lambda v: f"{v:.0f} %")}


def main(argv):
    os.chdir(ROOT)
    if "--fetch" in argv:
        fetch()
    rows = load()
    t, cs = tables(rows), charts(rows)
    if "--fetch" in argv or "--write" in argv:
        put(DOC, "ci_stats", t)
        for f, s in cs.items():
            open(OUT + f, "w", encoding="utf-8").write(s)
    bad = [DOC] if get(DOC, "ci_stats") != nb_tables(t).strip("\n") else []
    bad += [OUT + f for f, s in cs.items() if not os.path.exists(OUT + f) or open(OUT + f, encoding="utf-8").read() != s]
    if bad:
        sys.exit(f"not equal to {LOG}, run scripts/ci_stats.py --write: " + ", ".join(bad))
    print(f"ci_stats: {len(rows)} runs, tables and {len(cs)} charts equal the log")


if __name__ == "__main__":
    main(sys.argv[1:])
