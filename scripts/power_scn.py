# Power per scenario (docs/spec/power_matrix_design.md):
#   power_scn.py record [-j N] [id ...]       link-mode ISS runs -> build/pwr/rec
#   power_scn.py direct [-j N] [id ...]       the same runs unchanged, activity only -> build/pwr/act
#   power_scn.py activity                     recordings -> docs/scenarios/ACTIVITY.csv
#   power_scn.py group                        activity -> docs/scenarios/WORKLOADS.yaml
#   power_scn.py replay [-j N] [--shard k/n]  record and replay the workloads at gate level -> build/pwr/vcd, windows.csv
#   power_scn.py table <dir>                  OpenSTA reports -> docs/scenarios/POWER.csv, checks
import csv, json, os, pickle, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import yaml                                          # noqa: E402
import cycles, scn_load                              # noqa: E402

REC = os.path.join(ROOT, "build", "pwr", "rec")
ACT = os.path.join(ROOT, "build", "pwr", "act")
VCD = os.path.join(ROOT, "build", "pwr", "vcd")
LOADS = os.path.join(cycles.SCN, "WORKLOADS.yaml")
CORNERS = ("slow", "typ", "fast")


def path(run, direct=False):
    return os.path.join(ACT if direct else REC, "%s__%d.pkl" % (re.sub(r"[^A-Za-z0-9_.-]+", "_", run["test"].split("/")[-1]), run.get("chip", 0)))


def runs():
    # RUNS.yaml with the power case where the scenario has one
    return {i: {"test": r["power"]} if "power" in r else r for i, r in cycles.runs().items()}


def record(jobs, ids, direct=False):
    todo = runs()
    nodes = {}
    for i, r in todo.items():
        if not ids or i in ids:
            nodes.setdefault(r["test"], set()).add(r.get("chip", 0))
    out = ACT if direct else REC
    os.makedirs(out, exist_ok=True)
    f = os.path.join(out, "jobs.json")
    json.dump({"images": sorted({cycles.digest(scn_load.image(r)) for r in scn_load.rows() if r["id"] in todo}),
               "nodes": {n: sorted(k) for n, k in nodes.items()}}, open(f, "w"))
    env = dict(os.environ, PWR_JOBS=f, PWR_OUT=out, PYTHONPATH="scripts", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    if direct:
        env["PWR_DIRECT"] = "1"
    return subprocess.call([sys.executable, "-m", "pytest", "-q", "-p", "xdist.plugin", "-p", "pwr_rec", "-n", str(jobs),
                            "--dist", "worksteal", "-p", "no:cacheprovider", "--tb=line"] + sorted(nodes), cwd=ROOT, env=env)


def edges(rec):
    # edges of all pads but the host link in the window
    a, b = rec["win"]
    n, last = 0, None
    for t, ui, uio, uo, out, oe in rec["pads"]:
        if t >= b:
            break
        lv = (ui & 0xF7) | uio << 8 | (uo & 0xCF) << 16 | (out & oe) << 24 | oe << 32
        if last is not None and t >= a:
            n += bin(lv ^ last).count("1")
        last = lv
    return n


def activity(run):
    r = pickle.load(open(path(run, True), "rb"))
    a, b = r["win"]
    k = 10000.0 / max(1, b - a)
    n = edges(r)
    return dict(ok=r["ok"], err=r["err"], clocks=b - a, run=r["run"], pads=round(n * k), bytes=round(r["bytes"] * k),
                fires=round(sum(map(len, r["fires"])) * k), reads=round(sum(a <= t < b for t in r["reads"]) * k))


CORE = ("uart-tx-8n1-1m", "uart-rx-8n1-1m", "spi-ctrl-mode0", "spi-tgt-mode0", "i2c-ctrl-400k", "i2c-tgt-400k", "can-2a-500k",
        "usb-dev-in", "eth-tx-40m")
DIMS = (("pads", 1), ("bytes", 5), ("fires", 1), ("reads", 1))       # a host byte is about 5 edges on its line
NEAR, REL, CHECKS = 200, 0.25, 8


def distance(x, lead):
    # 1 = the limit: 200 events per 10 000 clocks, or 25 % of the workload's own value where that is more
    return max(abs(int(x[d]) - int(lead[d])) * w / max(NEAR, REL * int(lead[d]) * w) for d, w in DIMS)


def group():
    # core protocols lead their own workload; then the longest windows first; a scenario joins the nearest workload in reach
    act = {r["id"]: r for r in csv.DictReader(open(os.path.join(cycles.SCN, "ACTIVITY.csv")))}
    clk = {r["id"]: r["clock"] for r in scn_load.rows()}
    use, lead = runs(), {}

    def replayable(i):
        p = path(use[i])
        return os.path.exists(p) and pickle.load(open(p, "rb"))["ok"]
    good = {i for i in act if replayable(i)}
    for i in list(CORE) + sorted((i for i in act if i not in CORE), key=lambda i: (i not in good, -int(act[i]["clocks"]))):
        near = [] if i in CORE else sorted((distance(act[i], act[g]), g) for g in lead if clk[g] == clk[i] and g in good)
        if near and near[0][0] <= 1:
            lead[near[0][1]].append((i, near[0][0]))
        else:
            lead[i] = []
    bad = [i for i in lead if i not in good]
    assert not bad, "no workload near and no run over the link: " + " ".join(bad)
    o = ["# power workloads (docs/spec/power_matrix_design.md), made by scripts/power_scn.py group from ACTIVITY.csv; scenario: the one that",
         "# is replayed; members: the scenarios it stands for; far: largest distance of a member, 1 = the limit",
         "load-uart: {scenario: multi-uart-echo, window: load, members: [chip-load-uart], far: 0}"]
    for g, m in lead.items():
        o.append("%s: {scenario: %s, members: [%s], far: %.2f}" % (g, g, ", ".join(x for x, _ in m), max([d for _, d in m] or [0])))
    # the farthest members get their own run, to see what the grouping costs in mW
    far = sorted(((d, x, g) for g, m in lead.items() for x, d in m if x in good), reverse=True)[:CHECKS]
    o += ["check-%s: {scenario: %s, stands_in: %s, members: [], far: %.2f}" % (x, x, g, d) for d, x, g in far]
    open(LOADS, "w").write("\n".join(o) + "\n")
    print(len(lead) + 1, "workloads for", len(act), "scenarios,", len(far), "members checked")


def workloads():
    return yaml.safe_load(open(LOADS))


def period_ps(sid, rows={}):
    if not rows:
        rows.update({r["id"]: r for r in scn_load.rows()})
    return 2 * round(5e11 / cycles.hz(rows[sid]))


def replay(jobs, shard, only=()):
    # one simulation per workload; make must have built test/sim_build/gl_power/sim.vvp
    k, n = shard
    w = [x for x in workloads().items() if not only or x[0] in only][k - 1::n]
    assert w, "no workload selected"
    record(jobs, [v["scenario"] for _, v in w])
    use = runs()
    for name, v in w:
        assert pickle.load(open(path(use[v["scenario"]]), "rb"))["ok"], name + ": the test failed"
    os.makedirs(VCD, exist_ok=True)

    def one(a):
        name, v = a
        raw, log = os.path.join(VCD, name + ".raw"), os.path.join(VCD, name + ".log")
        env = dict(os.environ, PWD=os.path.join(ROOT, "test"), REPLAY=path(use[v["scenario"]]), WINDOW=v.get("window", "traffic"),
                   PERIOD_PS=str(period_ps(v["scenario"])), COCOTB_PLUSARGS="+vcd=" + raw,
                   COCOTB_RESULTS_FILE=os.path.join(VCD, name + ".xml"))
        subprocess.call(["make", "-s", "-C", "test"] + os.environ["GL_MAKE"].split(), cwd=ROOT, env=env, stdout=open(log, "w"),
                        stderr=subprocess.STDOUT)
        m = re.search(r"replay: (\d+) clocks equal, window (\d+)", open(log).read())
        ok = m and subprocess.call([sys.executable, "scripts/vcd_window.py", raw, os.path.join(VCD, name + ".vcd")], cwd=ROOT,
                                   stdout=subprocess.DEVNULL) == 0
        if os.path.exists(raw):
            os.remove(raw)
        print("%-24s %s" % (name, "%s clocks equal, window %s" % m.groups() if ok else "FAILED: " + log), flush=True)
        return [name, period_ps(v["scenario"]) / 1000.0, m.group(1), m.group(2)] if ok else None
    with ThreadPoolExecutor(jobs) as ex:
        out = list(ex.map(one, w))
    with open(os.path.join(VCD, "windows.csv"), "w") as f:
        for x in filter(None, out):
            f.write(",".join(map(str, x)) + "\n")
    return int(None in out)


def table(d):
    import power_table
    bad, out = [], []
    for name in workloads():
        row = [name]
        for c in CORNERS:
            p = os.path.join(d, "%s_%s.rpt" % (name, c))
            if not os.path.exists(p):
                bad.append("no report " + p)
                break
            g, t = power_table.groups(p)
            v, u = (int(re.search(r"(?m)^%s\s+(\d+)" % k, t).group(1)) for k in ("vcd", "unannotated"))
            if v < 0.99 * (v + u):
                bad.append("%s %s: only %d of %d pins annotated" % (name, c, v, v + u))
            row.append("%.3f" % g["Total"][3])
            if c == "typ":
                parts = ["%.3f" % g[k][3] for k in power_table.GROUPS[:4]]
        else:
            out.append(row + parts)
    cycles.write_csv(os.path.join(d, "POWER.csv"), ["workload"] + list(CORNERS) + ["typ_" + k.lower() for k in power_table.GROUPS[:4]], out)
    print("| Workload | Slow | Typical | Fast |\n|---|---|---|---|")
    for x in out:
        print("| %s | %s | %s | %s |" % tuple(x[:4]))
    print("\n".join("ERROR: " + b for b in bad))
    return int(bool(bad))


if __name__ == "__main__":
    a = sys.argv[1:]
    j = int(a.pop(a.index("-j") + 1)) if "-j" in a else 8
    a = [x for x in a if x != "-j"]
    if a[0] in ("record", "direct"):
        sys.exit(record(j, a[1:], a[0] == "direct"))
    if a[0] == "activity":
        keys = ["clocks", "run", "pads", "bytes", "fires", "reads"]
        out = []
        for i, r in runs().items():
            if os.path.exists(path(r, True)):
                x = activity(r)
                if not x["ok"]:
                    print(i, x["err"])
                    continue
                out.append([i] + [x[k] for k in keys])
        cycles.write_csv(os.path.join(cycles.SCN, "ACTIVITY.csv"), ["id"] + keys, out)
        print(len(out), "scenarios")
    if a[0] == "group":
        group()
    if a[0] == "replay":
        sys.exit(replay(j, [int(x) for x in a[a.index("--shard") + 1].split("/")] if "--shard" in a else (1, 1),
                        os.environ.get("ONLY", "").split()))
    if a[0] == "table":
        sys.exit(table(a[1]))
