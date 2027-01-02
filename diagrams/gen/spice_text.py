# Writes the circuit blocks (section 9) and the table (section 11) of docs/18_wiring.md from spice_circuits.py and results.csv, or compares them.
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
PAGE = os.path.join(ROOT, "docs", "18_wiring.md")
sys.path.insert(1, os.path.join(ROOT, "scripts"))
import mdblock
import spice
from parts import ROWS

DIR = "../diagrams/06_schematics/spice/"
UNITS = r"(?<=\d) (?=(?:[pnµmkM]?(?:V|A|s|F|H|Ω|Hz|m|W)|%|kbit/s|Mbit/s|kbaud|V/µs|mm)\b|%)"


def nb(t):
    return re.sub(UNITS, "\u00a0", t)


def num(v, unit):
    if v is None:
        return ""
    a, x = abs(v), 1.0
    if unit == "V" and a < 0.5e-3:
        return "0\u00a0V"
    if unit == "s":
        x, unit = (1e9, "ns") if a < 0.9995e-6 else (1e6, "µs")
    elif unit == "V" and a < 0.0995:
        x, unit = 1e3, "mV"
    t = "%.3g" % (v * x)
    return "%s\u00a0%s" % ("%.0f" % (v * x) if "e" in t else t, unit)


def limit(k):
    lo, hi, u = k["min"], k["max"], k["unit"]
    if lo is None and hi is None:
        return k["src"] or "none"
    r = num(lo, u) + " to " + num(hi, u) if lo is not None and hi is not None else "at least " + num(lo, u) if hi is None else "at most " + num(hi, u)
    return r if not k["src"] or re.fullmatch(r"[-\d. to]+(V|mA)", k["src"]) else "%s (%s)" % (r, k["src"])


def margin(k, vs):
    d = [x for v in vs for x in (v - k["min"] if k["min"] is not None else None, k["max"] - v if k["max"] is not None else None) if x is not None]
    return num(min(d), k["unit"]) if d else "none"


def block(c, res):
    n = c["name"]
    o = ["Circuit: %s. %s" % (c["title"], c["question"]), "",
         "- Files: [%s.asc](%s%s.asc) for LTspice, [%s.cir](%s%s.cir) for ngspice." % (n, DIR, n, n, DIR, n)]
    o += ["- " + w for w in c["why"]] + ["- Basis: %s." % c["basis"].replace("[verify", "**[verify").replace("]", "]**") if "[verify" in c["basis"] else "- Basis: %s." % c["basis"], ""]
    o += ["<picture>", '  <source media="(prefers-color-scheme: dark)" srcset="%s%s.dark.svg">' % (DIR, n), '  <img alt="%s: simulated curves" src="%s%s.light.svg">' % (c["title"], DIR, n), "</picture>", "",
          "*%s, simulated with ngspice.*" % c["title"], ""]
    pads = c["pads"] or [None]
    heads = ["Simulated,<br>%s pad" % p for p in spice.PADS[:len(pads)]] if c["pads"] else ["Simulated"]
    t = ["| Quantity | Calculated%s | %s | Limit | Margin |" % (",<br>typical pad" if c["pads"] else "", " | ".join(heads)), "|---" * (4 + len(pads)) + "|"]
    for k in c["checks"]:
        vs = [res[n, k["meas"], p or "", k["step"] or ""] for p in pads]
        e = k["expect"](float(pads[0])) if callable(k["expect"]) else k["expect"]
        t.append("| %s | %s | %s | %s | %s |" % (k["label"], num(e, k["unit"]) or "limit only", " | ".join(num(v, k["unit"]) for v in vs), limit(k), margin(k, vs)))
    return mdblock.fit_tables(nb("\n".join(o + t))) + "\n"


def table(cs):
    name = {r["key"]: r["proto"] for r in ROWS}
    o = ["| Circuit | Protocols | Files | Key values | Why |", "|---|---|---|---|---|"]
    for c in cs:
        n = c["name"]
        o.append("| [%s](#spice-%s) | %s | [.asc](%s%s.asc)<br>[.cir](%s%s.cir)<br>[plot](%s%s.light.svg) | %s | %s |"
                 % (c["title"].split(":")[0], n, "<br>".join(name[k] for k in c["keys"]), DIR, n, DIR, n, DIR, n, c["key"], c["short"]))
    return mdblock.fit_tables(nb("\n".join(o))) + "\n"


def wiring(cs, rows, write):
    res = {(a, b, p, s): float(v) for a, b, p, s, _, v in rows}
    keys = {r["key"] for r in ROWS}
    bad = ["parts.py: %s has no circuit" % k for k in sorted(keys - {k for c in cs for k in c["keys"]})]
    text = old = open(PAGE, encoding="utf-8").read()
    want = {"spice-" + c["name"]: block(c, res) for c in cs}
    want["spice-table"] = table(cs)
    for n, t in want.items():
        a, b = mdblock.marks(n)
        if text.count(a) != 1 or text.count(b) != 1:
            bad.append("docs/18_wiring.md: no block %s" % n)
            continue
        i, j = text.index(a) + len(a), text.index(b)
        text = text[:i] + t + text[j:]
        if text != old and not write:
            bad.append("docs/18_wiring.md: block %s differs, run spice.py --write" % n)
            text = old
    if write and text != old:
        open(PAGE, "w", encoding="utf-8").write(text)
    return bad
