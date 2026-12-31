# External circuits as SPICE files: every circuit of spice_circuits.py becomes a netlist (.cir), an LTspice schematic (.asc), a plot
# (light and dark SVG) and its text in docs/07_wiring.md.
# usage: spice.py [--check | --write | --plots DIR] [circuit ...]     NGSPICE = path of ngspice
#   --check  the files equal the data, every .asc is valid and has the nets of its .cir, ngspice gives the expected values (default)
#   --write  write .cir, .asc, results.csv, the plots and the text of docs/07_wiring.md
#   --plots  draw the plots into a folder
# Everything but the plots needs the standard library and ngspice only.
import csv
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

GEN = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(GEN))
OUT = os.path.join(REPO, "diagrams", "06_schematics", "spice")
PADS = ("typical", "slow", "fast")

# LTspice standard symbols: file name, prefix, pins (x, y) in netlist order
SYMS = {
    "R": ("res", "R", [(16, 16), (16, 96)]), "C": ("cap", "C", [(16, 0), (16, 64)]), "L": ("ind", "L", [(16, 16), (16, 96)]),
    "V": ("voltage", "V", [(0, 16), (0, 96)]), "I": ("current", "I", [(0, 0), (0, 80)]), "D": ("diode", "D", [(16, 0), (16, 64)]),
    "LED": ("LED", "D", [(16, 0), (16, 64)]), "Z": ("zener", "D", [(16, 0), (16, 64)]),
    "BV": ("bv", "B", [(0, 16), (0, 96)]), "BI": ("bi", "B", [(0, 0), (0, 80)]),
    "Q": ("npn", "Q", [(64, 0), (0, 48), (64, 96)]), "M": ("nmos", "M", [(48, 0), (0, 80), (48, 96)]),
    "S": ("sw", "S", [(0, 16), (0, 96), (-48, 80), (-48, 32)]), "E": ("e", "E", [(0, 16), (0, 96), (-48, 32), (-48, 80)]),
    "T": ("tline", "T", [(-48, -16), (-48, 16), (48, -16), (48, 16)]),
}
BY_SYM = {v[0]: k for k, v in SYMS.items()}
MAIN = {"Q": (0, 2), "M": (0, 2), "T": (0, 2)}  # the two pins on the drawn path; the others get a net name
ROT = {"R0": lambda x, y: (x, y), "R270": lambda x, y: (y, -x)}


def pin(kind, k, rot="R0", at=(0, 0)):
    x, y = ROT[rot](*SYMS[kind][2][k])
    return at[0] + x, at[1] + y


# ---- one description -> parts with nets, and a drawing

def nets(c):
    # [(kind, name, [nets], value)] and, per row, the items with the nets filled in
    n, parts, rows = 0, [], []

    def auto():
        nonlocal n
        n += 1
        return "n%d" % n

    def add(p, a, b):
        kind, name, value, extra = p
        t = [a, b]
        if kind in ("Q", "M"):
            t = [a, extra[0], b]
        elif kind == "T":
            t = [a, extra[0], b, extra[1]]
        elif extra:
            t += list(extra)
        parts.append((kind, name, t, value))

    for row in c["rows"]:
        segs, cur = [], []
        for it in row:                      # a node of the path ends at a horizontal part or a gap
            if it[0] in ("h", "gap"):
                segs.append((cur, it))
                cur = []
            else:
                cur.append(it)
        segs.append((cur, ("end",)))
        done, left = [], None
        names = [next((i[1] for i in s if i[0] == "n"), None) or auto() for s, _ in segs]
        for k, (s, sep) in enumerate(segs):
            for it in s:
                if it[0] in ("dn", "up"):
                    chain = it[1] if it[0] == "dn" else it[1][::-1]
                    top, bot = (names[k], it[2]) if it[0] == "dn" else (it[2], names[k])
                    a, inner = top, [auto() for _ in chain[1:]] + [bot]
                    for p, b in zip(chain, inner):
                        add(p, a, b)
                        a = b
            if sep[0] == "h":
                add(sep[1], names[k], names[k + 1])
        rows.append(list(zip(names, segs)))
    return parts, rows


def ascii7(t):
    return t.replace("Ω", "ohm").replace("µ", "u")


def steps(c):
    # what is swept: the resistance of the pad (typical, slow, fast), then the parameter of the circuit
    return ([("Rpad", c["pads"])] if c["pads"] else []) + ([c["step"]] if c["step"] else [])


def cir(c):
    parts, _ = nets(c)
    o = ["* " + ascii7(c["title"]), "* " + ascii7(c["question"]), "* Circuit and numbers: docs/07_wiring.md. Run: ngspice -b %s.cir" % c["name"]]
    if c["pads"]:
        o.append("* Cleo pad: %s ohm" % ", ".join("%s %s" % (n, v) for n, v in zip(PADS, c["pads"])))
    o += [".param %s=%s" % kv for kv in c["params"]] + [".param %s=%s" % (n, v[0]) for n, v in steps(c)]
    for kind, name, t, v in parts:
        o.append(" ".join([name] + t + (["0"] if kind == "Q" else [t[2]] if kind == "M" else []) + [v]))
    o += c["cards"]
    o += [check_line(k) for k in checks(c)]
    o += [".control", "set wr_singlescale", "set filetype=ascii"]
    body = ["tran %s %s 0 %s" % (c["tran"][1], c["tran"][0], c["tran"][1])] + ["meas tran %s %s" % m for m in c["meas"]]
    vec = " ".join("v(%s)" % v for v in c["vec"])
    st = steps(c)
    if st:
        for i, (n, v) in enumerate(st):
            o += ["  " * i + "foreach v%d %s" % (i, " ".join(v)), "  " * i + "  alterparam %s=$v%d" % (n, i)]
        tag = " ".join("$v%d" % i for i in range(len(st)))
        o += ["  reset", "  echo step " + tag] + ["  " + l for l in body]
        o += ["  wrdata %s+%s %s" % (c["name"], tag.replace(" ", "+"), vec)] + ["end"] * len(st)
    else:
        o += body + ["wrdata %s %s" % (c["name"], vec)]
    return "\n".join(o + ["if $?batchmode", "  quit", "end", "plot " + vec, ".endc", ".end"]) + "\n"


def checks(c):
    # one check per corner of the pad; expect may be a formula of the pad's resistance
    out = []
    for k in c["checks"]:
        for p in c["pads"] or [None]:
            e = k["expect"]
            out.append(dict(k, pad=p, expect=e(float(p)) if callable(e) else e))
    return out


def check_line(k):
    o = "*check " + k["meas"]
    for f in ("pad", "step", "expect", "tol", "min", "max"):
        if k[f] is not None:
            o += " %s=%s" % (f, k[f] if f in ("pad", "step") else "%.4g" % k[f])
    return o


def asc(c):
    _, rows = nets(c)
    wires, flags, syms, y0, right = [], [], [], 0, 0

    def wire(a, b):
        if a != b:
            wires.append((a, b))

    def place(kind, name, value, at, rot="R0"):
        syms.append((SYMS[kind][0], at, rot, name, value))

    def vertical(chain, x, y, up, net):
        y1 = y
        for kind, name, value, extra in chain:
            a, b = MAIN.get(kind, (0, 1))
            (ax, ay), (bx, by) = pin(kind, a), pin(kind, b)
            h = by - ay
            top = y1 - 16 - h if up else y1 + 16
            at = (x - ax, top - ay)
            place(kind, name, value, at)
            wire((x, y1), (x, top + h if up else top))
            y1 = top if up else top + h
            for k, net2 in zip([k for k in range(len(SYMS[kind][2])) if k not in (a, b)], extra or ()):
                p = pin(kind, k, "R0", at)
                q = (p[0] - 16, p[1])
                wire(q, p)
                flags.append((q, net2))
        end = (x, y1 - 16 if up else y1 + 16)
        wire((x, y1), end)
        flags.append((end, net))

    for row in rows:
        ups = max([sum(1 for _ in it[1]) for _, (s, _) in row for it in s if it[0] == "up"] + [0])
        dns = max([sum(1 for _ in it[1]) for _, (s, _) in row for it in s if it[0] == "dn"] + [1])
        y = y0 + ups * 112 + 32
        x = 0
        for name, (s, sep) in row:
            xs = [x]
            for it in s:
                if it[0] == "n":
                    flags.append(((x, y), it[1]))
                    x += 32
                    xs.append(x)
                else:
                    vertical(it[1], x, y, it[0] == "up", it[2])
                    xs.append(x)
                    x += max(144, 64 + 9 * max(len(p[2]) for p in it[1]) + (32 if any(p[3] for p in it[1]) else 0))
                    x += -x % 16
            if sep[0] == "h":
                kind, nm, value, extra = sep[1]
                a, b = MAIN.get(kind, (0, 1))
                rot = "R0" if kind == "T" else "R270"
                (ax, ay), (bx, by) = pin(kind, a, rot), pin(kind, b, rot)
                x += 32
                at = (x - ax, y - ay)
                place(kind, nm, value, at, rot)
                wire((xs[0], y), (x, y))
                for k, net2 in zip([k for k in range(len(SYMS[kind][2])) if k not in (a, b)], extra or ()):
                    p = pin(kind, k, rot, at)
                    wire(p, (p[0], p[1] + 16))
                    flags.append(((p[0], p[1] + 16), net2))
                x += bx - ax
                wire((x, y), (x + 32, y))
                x += 32
            else:
                wire((xs[0], y), (max(xs), y))
                x += 64
        right = max(right, x)
        y0 = y + dns * 112 + 64
    o = ["Version 4", "SHEET 1 %d %d" % (max(880, right + 200), max(680, y0 + 420))]
    o += ["WIRE %d %d %d %d" % (*a, *b) for a, b in wires] + ["FLAG %d %d %s" % (*p, n) for p, n in dict.fromkeys(flags)]
    for sym, at, rot, name, value in syms:
        o.append("SYMBOL %s %d %d %s" % (sym, *at, rot))
        if rot == "R270":
            o += ["WINDOW 0 32 56 VTop 2", "WINDOW 3 0 56 VBottom 2"]
        if sym == "tline":  # both texts above the cable, the nets of the return wire stand below
            o += ["WINDOW 0 0 -40 Bottom 2", "WINDOW 3 0 -16 Bottom 2"]
        o += ["SYMATTR InstName " + name, "SYMATTR Value " + value]
    text = ["!.param %s=%s" % kv for kv in c["params"]] + ["!.step param %s list %s" % (n, " ".join(v)) for n, v in steps(c)]
    text += ["!" + l for l in c["cards"]] + ["!.tran 0 %s 0 %s" % c["tran"]] + ["!.meas tran %s %s" % m for m in c["meas"]]
    text += [";" + ascii7(c["title"]), ";" + ascii7(c["question"])]
    for k, t in enumerate(text):
        o.append("TEXT 0 %d Left 2 %s" % (y0 + 32 * k, t))
    return "\n".join(o) + "\n"


# ---- reading the files back

NUM = r"-?\d+"
ASC = [r"Version 4", rf"SHEET 1 \d+ \d+", rf"WIRE {NUM} {NUM} {NUM} {NUM}", rf"FLAG {NUM} {NUM} \w+", rf"SYMBOL [\w]+ {NUM} {NUM} R(0|270)",
       rf"WINDOW \d+ {NUM} {NUM} (VTop|VBottom|Bottom|Left) 2", r"SYMATTR (InstName|Value) \S.*", rf"TEXT {NUM} {NUM} Left 2 [!;]\S.*"]


def read_asc(text):
    # ({part: (kind, value, [net groups])}, directives, errors); nets come from the geometry: pins, wire ends and wires that end on a wire
    bad, lines = [], text.split("\n")
    if lines[0] != "Version 4" or not re.fullmatch(ASC[1], lines[1]):
        bad.append("header is not 'Version 4' and 'SHEET 1 w h'")
    wires, flags, syms, cards = [], [], [], []
    for n, l in enumerate(lines[:-1], 1):
        if not any(re.fullmatch(p, l) for p in ASC):
            bad.append("line %d is not LTspice format: %s" % (n, l[:60]))
            continue
        w = l.split()
        if w[0] == "WIRE":
            a, b = (int(w[1]), int(w[2])), (int(w[3]), int(w[4]))
            wires.append((a, b))
            if a[0] != b[0] and a[1] != b[1]:
                bad.append("line %d: slanted wire" % n)
        elif w[0] == "FLAG":
            flags.append(((int(w[1]), int(w[2])), w[3]))
        elif w[0] == "SYMBOL":
            if w[1] not in BY_SYM:
                bad.append("line %d: %s is not one of the standard symbols" % (n, w[1]))
            syms.append([w[1], (int(w[2]), int(w[3])), w[4], None, None])
        elif w[0] == "SYMATTR":
            syms[-1][3 if w[1] == "InstName" else 4] = l.split(" ", 2)[2]
        elif w[0] == "TEXT" and w[5][0] == "!":
            cards.append(l.split(" ", 5)[5][1:])
    if any(v % 16 for a, b in wires for v in a + b):
        bad.append("a wire is off the 16 unit grid")
    pts = {}

    def root(p):
        while pts.setdefault(p, p) != p:
            p = pts[p]
        return p

    ends = [p for w in wires for p in w] + [p for p, _ in flags]
    pins = {}
    for sym, at, rot, name, value in syms:
        if sym in BY_SYM:
            k = BY_SYM[sym]
            if not name or not name.startswith(SYMS[k][1]) or name in pins or not value:
                bad.append("part %s: name or value missing, double or with the wrong first letter" % name)
            pins[name] = (k, value, [pin(k, i, rot, at) for i in range(len(SYMS[k][2]))])
            ends += pins[name][2]
    on = lambda p, a, b: min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
    for a, b in wires:
        for p in ends:
            if on(p, a, b):
                pts[root(p)] = root(a)
    first = {}
    for p, name in flags:
        if name in first:
            pts[root(p)] = root(first[name])
        first.setdefault(name, p)
    label = {root(p): n for n, p in first.items()}
    used = [root(p) for v in pins.values() for p in v[2]]
    for name, (k, v, ps) in pins.items():
        bad += ["pin %d of %s is not connected" % (i + 1, name) for i, p in enumerate(ps) if used.count(root(p)) < 2 and root(p) not in label]
    return {n: (k, v, [label.get(root(p), root(p)) for p in ps]) for n, (k, v, ps) in pins.items()}, cards, bad


def read_cir(text):
    parts, checks, cards = {}, [], []
    for l in text.split(".control")[0].split("\n")[3:]:
        w = l.split()
        if l.startswith("*check "):
            checks.append(dict([("meas", w[1])] + [(k, v if k in ("pad", "step") else float(v)) for k, v in (x.split("=") for x in w[2:])]))
        elif l[:1] in (".", "K"):
            cards.append(l)
        elif w and l[0] != "*":
            n = {"B": 2, "Q": 4, "M": 4, "S": 4, "E": 4, "T": 4}.get(l[0], 2)
            t = w[1:1 + n]
            if l[0] in "QM":
                t = t[:3]
            parts[w[0]] = (" ".join(w[1 + n:]), t)
    return parts, checks, cards


def compare(name, a, c):
    # the schematic and the netlist have the same parts, values, nets and directives
    pa, ca, bad = read_asc(a)
    pc, _, cc = read_cir(c)
    if set(pa) != set(pc):
        return bad + ["parts differ: %s" % sorted(set(pa) ^ set(pc))]
    m = {}
    for n, (k, v, t) in pa.items():
        if v != pc[n][0]:
            bad.append("%s: value %s in the .asc, %s in the .cir" % (n, v, pc[n][0]))
        for x, y in zip(t, pc[n][1]):
            if m.setdefault(x, y) != y:
                bad.append("%s: net %s in the .cir is %s in the .asc" % (n, y, x))
    if len(set(m.values())) != len(m):
        bad.append("two nets of the .asc are one net in the .cir")
    keep = lambda t: sorted(l for l in t if not l.startswith((".tran", ".meas", ".step")))
    step = [l.split()[2] for l in ca if l.startswith(".step")]
    if keep(ca) != keep(l for l in cc if not any(l.startswith(".param %s=" % s) for s in step)):
        bad.append("models or parameters differ")
    return bad


# ---- running

def run(path):
    # {(measurement, sweep values): value}, {sweep values: rows}
    name = os.path.basename(path)[:-4]
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([os.environ.get("NGSPICE", "ngspice"), "-b", os.path.abspath(path)], cwd=d, capture_output=True, text=True, timeout=120)
        got, step = {}, None
        for l in r.stdout.splitlines():
            m = re.match(r"step (\S.*)", l)
            if m:
                step = "+".join(m.group(1).split())
            m = re.match(r"(\w+)\s+=\s+([-+.\deE]+)", l)
            if m:
                got[m.group(1), step] = float(m.group(2))
        data = {}
        for f in sorted(os.listdir(d)):
            if f.startswith(name):
                data[f[len(name) + 1:] or None] = [[float(v) for v in l.split()] for l in open(os.path.join(d, f)) if re.match(r"\s*[-+\d]", l)]
        if r.returncode or not data:
            print("%s: ngspice failed: %s" % (name, (r.stdout + r.stderr)[-400:]))
    return got, data


def sweep(k):
    return "+".join(v for v in (k.get("pad"), k.get("step")) if v) or None


def judge(name, checks, got):
    bad = []
    for k in checks:
        v = got.get((k["meas"], sweep(k)))
        what = "%s %s%s" % (name, k["meas"], " at %s" % sweep(k) if sweep(k) else "")
        if v is None:
            bad.append(what + ": no result")
            continue
        if k.get("expect") is not None and abs(v - k["expect"]) > k["tol"] / 100 * abs(k["expect"]):
            bad.append("%s: %.4g, expected %.4g within %g %%" % (what, v, k["expect"], k["tol"]))
        if k.get("min") is not None and v < k["min"] or k.get("max") is not None and v > k["max"]:
            bad.append("%s: %.4g is outside the limit %s" % (what, v, k.get("min", k.get("max"))))
    return bad


def results(cs, got):
    return [[c["name"], k["meas"], k["pad"] or "", k["step"] or "", "%.4g" % k["expect"] if k["expect"] is not None else "", "%.3g" % got[c["name"]][0][k["meas"], sweep(k)]]
            for c in cs for k in checks(c)]


def write_text(p, t):
    open(p, "w", encoding="ascii", newline="\n").write(t)


def main():
    a = sys.argv[1:]
    mode = a.pop(0) if a and a[0].startswith("--") else "--check"
    plots = a.pop(0) if mode == "--plots" else OUT
    sys.path[:0] = [GEN]
    import spice_circuits
    cs = [c for c in spice_circuits.CIRCUITS if not a or c["name"] in a]
    p = lambda c, x: os.path.join(OUT, "%s.%s" % (c["name"], x))
    bad = []
    if mode == "--write":
        os.makedirs(OUT, exist_ok=True)
        for c in cs:
            write_text(p(c, "cir"), cir(c))
            write_text(p(c, "asc"), asc(c))
    lost = [f for c in cs for f in (p(c, "cir"), p(c, "asc")) if not os.path.exists(f)]
    if lost:
        print("\n".join("%s: missing, run spice.py --write" % os.path.basename(f) for f in lost))
        return 1
    for c in cs:
        for x, f in (("cir", cir), ("asc", asc)):
            if open(p(c, x)).read() != f(c):
                bad.append("%s.%s: differs from spice_circuits.py, run spice.py --write" % (c["name"], x))
        bad += ["%s: %s" % (c["name"], b) for b in compare(c["name"], open(p(c, "asc")).read(), open(p(c, "cir")).read())]
    with ThreadPoolExecutor(min(8, os.cpu_count())) as ex:
        got = dict(zip([c["name"] for c in cs], ex.map(lambda c: run(p(c, "cir")), cs)))
    n = 0
    for c in cs:
        ks = read_cir(open(p(c, "cir")).read())[1]
        n += len(ks)
        bad += judge(c["name"], ks, got[c["name"]][0])
    table = os.path.join(OUT, "results.csv")
    if mode == "--write" and not bad and not a:
        csv.writer(open(table, "w", newline=""), lineterminator="\n").writerows([["circuit", "measurement", "pad", "step", "expected", "simulated"]] + results(cs, got))
    if mode != "--write" and not a:
        extra = {f.split(".")[0] for f in os.listdir(OUT)} - {c["name"] for c in cs} - {"results"}
        bad += ["%s: file without a circuit" % e for e in sorted(extra)]
        old = list(csv.reader(open(table)))[1:]
        new = results(cs, got) if not bad else old
        for o, w in zip(old, new):
            if o[:5] != w[:5] or abs(float(o[5]) - float(w[5])) > 0.02 * abs(float(w[5])) + 1e-12:
                bad.append("results.csv: %s is %s now" % (",".join(o), w[5]))
        if len(old) != len(new):
            bad.append("results.csv: %d rows, %d checks" % (len(old), len(new)))
    if mode in ("--write", "--plots") and not bad:
        import spice_plot
        spice_plot.draw(cs, got, plots)
    if not bad and not a and mode != "--plots":
        import spice_text
        bad += spice_text.wiring(cs, list(csv.reader(open(table)))[1:], mode == "--write")
    print("\n".join(bad + ["spice: %d circuits, %d values checked, %d findings" % (len(cs), n, len(bad))]))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
