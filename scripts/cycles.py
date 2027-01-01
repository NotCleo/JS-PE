# Cycle counts per scenario, ISS (docs/spec/cycles_design.md). -j: default every CPU. Steps, in this order:
#   cycles.py record [-j N] [id-prefix ...]   run the tests of docs/scenarios/runs.yaml, keep the pads and host bytes
#   cycles.py measure [-j N]                  recordings -> docs/scenarios/cycles.csv, loading -> docs/scenarios/loading.csv
#   cycles.py doc                             both CSV files -> docs/06_timing.md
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
RUNS = os.path.join(SCN, "runs.yaml")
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
    r = runs()
    os.makedirs(REC, exist_ok=True)
    want = {}                                        # every scenario: a chip's number must not depend on the selection
    for row in scn_load.rows():
        if row["id"] in r:
            want.setdefault(digest(scn_load.image(row)), []).append(row["id"])
    json.dump(want, open(os.path.join(REC, "want.json"), "w"))
    env = dict(os.environ, SCN_WANT=os.path.join(REC, "want.json"), SCN_OUT=REC, PYTHONPATH="scripts",
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", SCN_LIMIT="3000")
    nodes = sorted({v["test"] for k, v in r.items() if not only or k.startswith(tuple(only))})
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


def reload_rows():
    # engine 3 replaced while engine 1 sends and engine 2 receives UART (uo pad wired to ui pad), 16 clocks per bit
    from jspe_iss import ESC
    img = scn_load.image({"program": "uart_tx.s uart_rx.s", "options": "uart_tx.s:ENG=1 uart_rx.s:ENG=2"})
    new = scn_load.image(next(r for r in scn_load.rows() if r["id"] == "chip-reload-running"))
    assert not set(img.words) & set(new.words), "the images overlap"
    h = scn_load.Host()
    c, pads = h.c, []

    def step():
        lv = h.h.level(c)
        c.step((8 if lv else 0) | (c.uo & 1) << 7, 0)
        h.h.sample(c)
        if not pads or pads[-1][1] != c.uo & 1:
            pads.append((c.cycle, c.uo & 1))
    h.step = step
    h.op(bytes([ESC, 0x74]), 4)
    for x in scn_load.play_bin(img.bin_bytes()):
        h.op(x)
    for _ in range(200):
        step()
    sent, n = [], 0

    def feed(k):
        nonlocal n
        v = [(0x40 + (n + j) % 64) for j in range(k)]
        n += k
        sent.extend(v)
        h.h.send(bytes([ESC, 1]))
        h.h.send(bytes(v), is_data=True)
    feed(3)
    t0, wire, reads = c.cycle, 0, []
    for x in scn_load.play_bin(new.bin_bytes()):
        cmds = [(x, 0)]
        if x[1] == 0x70:                             # read-back of at most 4 words (hostif.md 8, D088)
            a, w = x[2] | x[3] << 8, x[4] + 1
            for k in range(0, w, 4):
                m = min(4, w - k)
                cmds.append((bytes([ESC, 0x71, (a + k) & 255, (a + k) >> 8, m - 1]), 2 + 2 * m))
        for data, reply in cmds:
            feed(1)
            if reply:
                reads.append(reply - 2)
            h.h.send(data)
            wire += len(data)
            while not h.h.idle() or (reply and streams(h.h.got, reads)[1] < len(reads)):
                step()
            assert c.eng[1].run and c.eng[2].run
    t1 = c.cycle
    while not c.eng[3].run:
        step()
    for _ in range(12000):
        step()
    got = [v for e, v in streams(h.h.got, reads)[0] if e == 2]
    assert got == sent, (len(got), len(sent))
    edges = [t for t, _ in pads[1:]]
    d = [b - a for a, b in zip(edges, edges[1:]) if b - a < 600]
    assert all(x % 50 == 0 for x in d), d
    i = "chip-reload-running"
    return [(i, "Reload of engine 3 with read-back, %d bytes for it and %d UART bytes on the same link" % (wire, len(sent)), t1 - t0, t1 - t0, 1),
            (i, "UART bit of engine 1 during the reload", min(d), min(d), sum(x == 50 for x in d)),
            (i, "UART bytes sent by engine 1 and received by engine 2 without an error", len(got), len(got), 1)]


def streams(raw, reads):
    # H_TX bytes -> [(engine, value)] and the number of finished RDMEM replies (their data lengths: reads); hostif.md 4
    from jspe_iss import ESC
    out, e, k, done = [], 0, 0, 0
    while k + 1 < len(raw):
        if raw[k] != ESC:
            out.append((e, raw[k]))
            k += 1
            continue
        op, k = raw[k + 1], k + 2
        if op == ESC:
            out.append((e, ESC))
        elif op < 4:
            e = op
        elif op == 0xC1:
            k += reads[done]
            done += k <= len(raw)
        elif op == 0xC4:
            k += 2
        else:
            raise AssertionError("notice 0x%02x" % op)
    if k < len(raw):
        out.append((e, raw[k]))
    return out, done


def eth_rx_rows():
    # the hardwired 10BASE-T receiver (no program): clean line, 40 MHz, eight phases of the line against the clock
    sys.path.insert(0, os.path.join(ROOT, "sw", "tests"))
    import eth_rx_stim as K
    import test_eth_rx_iss as T
    got = {}

    def put(label, v):
        got.setdefault(label, []).append(v)
    for ph in range(8):
        c, h, ring = T.bench()
        line = K.Line(seed=ph, start=2000.0 + 3.125 * ph, max_len=2 * (ring[1] - 1))
        f = K.arp_request()
        t0, _ = line.frame(f)
        sfd, end = t0 + 6400, t0 + 6400 + 800 * len(f)      # end of the start delimiter, end of the last data bit
        at = lambda ns: -int(-ns // 25)                       # first clock edge at or after the line time
        c.erx.frames, seen, base = [], {}, c.cycle
        w0 = dict(enumerate(c.mem))
        for k, (neg, pos) in enumerate(K.pairs(line.wave())):
            c.step(0x08, pos << 2, neg)
            if c.erx.fs == 1:
                seen.setdefault("sfd", k)
            if "word" not in seen and c.mem[ring[0] + 1] != w0[ring[0] + 1]:
                seen["word"] = k
        assert T.drain(h, ring) == T.want(line.expected)
        put("Last edge of the start delimiter to the frame start in the chip", seen["sfd"] - at(sfd - 50))
        put("End of the start delimiter to the first 2 bytes in memory", seen["word"] - at(sfd))
        put("End of the last data bit to the status word in memory", c.erx.frames[0][0] - base - at(end))
    return [("eth-rx", k, min(v), max(v), len(v)) for k, v in got.items()]


def write_csv(path, head, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def measures(jobs):
    r, rows = runs(), scn_load.rows()
    todo = [(x, r[x["id"]]) for x in rows if x["id"] in r]
    rtl = csv.reader(open(os.path.join(SCN, "rtl_cycles.csv")))       # reset: from the RTL (make cycles-rtl)
    out = [tuple(x[:5]) for x in rtl if x[0] == "chip-reset"]
    out += chip_rows() + reload_rows() + eth_rx_rows()
    with ProcessPoolExecutor(jobs) as ex:
        for v in ex.map(measure, todo):
            out += v
    order = {x["id"]: k for k, x in enumerate(rows)}
    out.sort(key=lambda x: order[x[0]])
    write_csv(os.path.join(SCN, "cycles.csv"), ["id", "measure", "least", "most", "samples"], out)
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
    write_csv(os.path.join(SCN, "loading.csv"), ["id", "words", "bytes", "clk_per_bit"] + STAGES
              + ["total", "running", "first_edge"], out)
    print(len(out), "load rows")


if __name__ == "__main__":
    a = sys.argv[1:]
    j = int(a.pop(a.index("-j") + 1)) if "-j" in a else os.cpu_count()
    a = [x for x in a if x != "-j"]
    if a[0] == "record":
        sys.exit(record(j, a[1:]))
    if a[0] == "measure":
        measures(j)
        loading(j, os.path.join(ROOT, "build", "scn", "load.json"))
    if a[0] == "doc":
        import cyc_doc
        cyc_doc.write()
