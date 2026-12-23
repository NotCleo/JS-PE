# Cycle counts per scenario, ISS (docs/spec/cycles_design.md). Steps, in this order:
#   cycles.py record [-j N] [id-prefix ...]   run the tests of docs/scenarios/RUNS.yaml, keep the pads and host bytes
#   cycles.py measure [-j N]                  recordings -> docs/scenarios/CYCLES.csv, loading -> docs/scenarios/LOADING.csv
#   cycles.py doc                             both CSV files -> docs/CYCLES.md
import csv, glob, hashlib, json, os, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "scripts"), os.path.join(ROOT, "sw")]
import yaml                                          # noqa: E402
import cyc_measures                                  # noqa: E402
import scn_load                                      # noqa: E402
from scn_wave import Rec                             # noqa: E402

SCN = os.path.join(ROOT, "docs", "scenarios")
REC = os.path.join(ROOT, "build", "scn", "rec")
RUNS = os.path.join(SCN, "RUNS.yaml")
STAGES = ["sync", "rate", "stop", "write", "read", "config", "init", "pads_on", "run"]


def runs():
    return yaml.safe_load(open(RUNS))


def digest(img):
    return hashlib.sha1(img.bin_bytes()).hexdigest()


def options(row):
    return dict(x.split("=") for x in re.sub(r"\[[^]]*\]", "", row["options"]).split())


def hz(row):
    return float(row["clock"].split()[0]) * 1e6


# ---- record
def record(jobs, only):
    r = {k: v for k, v in runs().items() if not only or k.startswith(tuple(only))}
    os.makedirs(REC, exist_ok=True)
    want = {}
    for row in scn_load.rows():
        if row["id"] in r:
            want.setdefault(digest(scn_load.image(row)), []).append(row["id"])
    json.dump(want, open(os.path.join(REC, "want.json"), "w"))
    env = dict(os.environ, SCN_WANT=os.path.join(REC, "want.json"), SCN_OUT=REC, PYTHONPATH="scripts",
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    nodes = sorted({v["test"] for v in r.values()})
    return subprocess.call([sys.executable, "-m", "pytest", "-q", "-p", "xdist.plugin", "-p", "scn_rec", "-n", str(jobs),
                            "--dist", "worksteal", "-p", "no:cacheprovider"] + nodes, cwd=ROOT, env=env)


# ---- measure
def rec_path(node, sha, k):
    name = re.sub(r"[^A-Za-z0-9_.-]+", "_", node.split("/")[-1])
    return os.path.join(REC, "%s__%s__%d.pkl" % (sha[:10], name, k))


def measure(a):
    row, run = a
    R = Rec(rec_path(run["test"], digest(scn_load.image(row)), run.get("chip", 0)))
    assert R.r["ok"], (row["id"], "the test failed")
    R.sid = row["id"]
    return [(row["id"], l, v[0], v[1], v[2]) for l, v in cyc_measures.find(row["id"])(R, options(row), hz(row)) if v]


def loaded(sid):
    # the link synchronised, the scenario's image loaded and running
    h = scn_load.Host()
    h.op(bytes([scn_load.ESC, 0x74]), 4)
    for r in scn_load.play_bin(scn_load.image(next(r for r in scn_load.rows() if r["id"] == sid)).bin_bytes()):
        h.op(r)
    for _ in range(2000):
        h.step()
    assert any(e.run for e in h.c.eng)
    return h


def chip_rows():
    # start-up scenarios without a program: the host-link model alone
    from jspe_iss import ESC
    H, out = scn_load.Host, []

    def add(i, label, v):
        out.append((i, label, v, v, 1))
    h = H()
    end, last = h.op(bytes([ESC, 0x74]), 4)
    add("chip-sync", "SYNC, 2 bytes at 16 clocks per bit", end)
    add("chip-sync", "SYNC start bit to the ID reply (its last stop bit sampled)", last)
    for B in (16, 8, 4):
        h, i = H(), "chip-link-%d" % B
        h.op(bytes([ESC, 0x74]), 4)
        if B != 16:
            add(i, "Link speed write, 5 bytes at 16 clocks per bit", h.rate(B)[0])
        add(i, "SYNC start bit to the ID reply, at this speed", h.op(bytes([ESC, 0x74]), 4)[1])
        add(i, "One byte, 10 bits", h.op(b"\x00")[0])
    for i, label, cmd in (("chip-stop-rst", "STOP", 0x2F), ("chip-stop-rst", "RST", 0x5F)):
        h = loaded("chip-load-uart")
        h.h.send(bytes([ESC, cmd]))
        t0, t = h.c.cycle, None
        while t is None:
            h.step()
            t = None if any(e.run for e in h.c.eng) else h.c.cycle - t0
        while not h.h.idle():
            h.step()
        add(i, label + " frame, 2 bytes at 16 clocks per bit", h.c.cycle - t0)
        add(i, label + " start bit to all engines stopped", t)
    h = H()
    h.op(bytes([ESC, 0x74]), 4)
    for label, a, v in (("slot map", 0x02, 0xE4), ("filter", 0x04, 0), ("pad", 0x10, 0)):
        add("chip-config", "Register write, %s, 5 bytes at 16 clocks per bit" % label, h.op(bytes([ESC, 0x72, a, v, 0]))[0])
    for i in ("idle-reset", "idle-sync"):
        h = H()
        if i == "idle-sync":
            h.op(bytes([ESC, 0x74]), 4)
        n = len(h.c.pad_trace)
        for _ in range(100000):
            h.step()
        add(i, "Pad changes in 100 000 clocks", len(h.c.pad_trace) - n)
    h = loaded("idle-loaded")
    n = len(h.c.pad_trace)
    for _ in range(100000):
        h.step()
    assert all(h.c.eng[e].run for e in (0, 1))
    add("idle-loaded", "Pad changes in 100 000 clocks, two engines waiting", len(h.c.pad_trace) - n)
    return out


def write_csv(path, head, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def measures(jobs):
    r, rows = runs(), scn_load.rows()
    todo = [(x, r[x["id"]]) for x in rows if x["id"] in r]
    out = chip_rows()
    with ProcessPoolExecutor(jobs) as ex:
        for v in ex.map(measure, todo):
            out += v
    order = {x["id"]: k for k, x in enumerate(rows)}
    out.sort(key=lambda x: order[x[0]])
    write_csv(os.path.join(SCN, "CYCLES.csv"), ["id", "measure", "least", "most", "samples"], out)
    print(len(out), "measures of", len({x[0] for x in out}), "scenarios")


def loading(jobs, path):
    if not os.path.exists(path):
        subprocess.check_call([sys.executable, os.path.join(ROOT, "scripts", "scn_load.py"), path, "-j", str(jobs)])
    d, out = json.load(open(path)), []
    for row in scn_load.rows():
        for B in ("16", "8", "4") if row["id"] in d else ():
            x = d[row["id"]][B]
            out.append([row["id"], x["words"], x["bytes"], B] + [x["t"].get(s, 0) for s in STAGES]
                       + [x["total"], x["running"], x.get("first_edge", "")])
    write_csv(os.path.join(SCN, "LOADING.csv"), ["id", "words", "bytes", "clk_per_bit"] + STAGES
              + ["total", "running", "first_edge"], out)
    print(len(out), "load rows")


if __name__ == "__main__":
    a = sys.argv[1:]
    j = int(a.pop(a.index("-j") + 1)) if "-j" in a else 8
    a = [x for x in a if x != "-j"]
    if a[0] == "record":
        sys.exit(record(j, a[1:]))
    if a[0] == "measure":
        measures(j)
        loading(j, os.path.join(ROOT, "build", "scn", "load.json"))
    if a[0] == "doc":
        import cyc_doc
        cyc_doc.write()
