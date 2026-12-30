#!/usr/bin/env python3
# usage: sdf_prep.py <in.sdf> <netlist.v> <sram model.v> <out dir> [min|max]   (D454): <out dir>/top.sdf, checks.v, net.v, sram.v
# Three gaps of Icarus Verilog closed outside the simulator: (1) an unconditional IOPATH overwrites every COND IOPATH in
# front of it, so it is moved before them; (2) IOPATH to a bit of a bus is a syntax error (SRAM
# A_DOUT[k]), so the 16 entries become one with the slowest (min: the fastest, D635) value of each edge; (3) TIMINGCHECK is ignored, so every SETUP / HOLD / WIDTH entry of a live
# pin becomes a checker instance on the annotated pins (test/sdf_check.v). Negative limits count as 0.
# The SRAM model loses its timing checks (newer Icarus rejects $setuphold on a bus); its *_DELAY nets become the pins.
# For speed (annotation searches every instance): INTERCONNECT entries of 0.000 ns and the filler / decap cells are dropped.
import re
import sys

src, net, sram, d = sys.argv[1:5]
COL = min if sys.argv[5:] == ["min"] else max         # min: fast corner, hold is the question; limits stay the largest
out, chk = d + "/top.sdf", d + "/checks.v"
NUM = r"\(([-\d.]+):([-\d.]+):([-\d.]+)\)"
ARG = r"(?:\(COND (\w+) )?\(?(posedge |negedge |)([\w\[\]]+)\)?\)?"
PAIR = re.compile(r"\((SETUP|HOLD|RECOVERY|REMOVAL) %s %s %s\)" % (ARG, r"(?:\(COND \w+ )?\(posedge (\w+)\)\)?", NUM))
WIDTH = re.compile(r"\(WIDTH \((posedge|negedge) (\w+)\) %s\)" % NUM)
ACC = {"A_MEN": "{i}.A_MEN", "A_W_ACCESS": "({i}.A_MEN & {i}.A_WEN)", "A_RW_ACCESS": "({i}.A_MEN & ({i}.A_WEN | {i}.A_REN))"}

cell, inst, held, dout, tc = None, None, [], [], False
checks, widths, n = {}, {}, {"moved": 0, "entries": 0, "wires": 0, "zero": 0}


def vname(i):                                            # SDF instance -> Verilog name (escaped when not simple)
    i = i.replace("\\", "")
    return i if re.fullmatch(r"[A-Za-z_]\w*", i) else "\\%s " % i


with open(src) as f, open(out, "w") as o:
    it = iter(f)
    for ln in it:
        s = ln.strip()
        if s.startswith("(CELLTYPE"):
            cell = s.split('"')[1]
        elif s.startswith("(INSTANCE"):
            inst = s[len("(INSTANCE"):-1].strip()
        if s.startswith("(INTERCONNECT"):
            n["wires"] += 1
            if not re.search(r"[1-9]", s.split("(", 2)[2]):
                n["zero"] += 1
                continue
        m = re.fullmatch(r"\(IOPATH A_CLK A_DOUT\[\d+\] %s %s\)" % (NUM, NUM), s)
        if m:                                            # no bit selects in Icarus' IOPATH: one entry, slowest bit
            dout.append([float(x) for x in m.groups()])
            continue
        if dout:
            o.write("    (IOPATH A_CLK A_DOUT (%.3f:%.3f:%.3f) (%.3f:%.3f:%.3f))\n" % tuple(map(COL, zip(*dout))))
            dout = []
        if s.startswith("(COND") and not s.startswith("(COND A_"):
            held.append(ln + next(it))
            continue
        if held:
            if s.startswith("(IOPATH"):
                o.write(ln)
                n["moved"] += 1
                continue
            o.write("".join(held))
            held = []
        if s == "(TIMINGCHECK":                              # ignored or a syntax error (COND) in Icarus
            o.write("".join(held))
            held, tc = [], True
        if not tc:
            o.write(ln)
        elif s == ")":
            tc = False
        if s.startswith(("(SETUP", "(HOLD", "(RECOVERY", "(REMOVAL")):
            m = PAIR.fullmatch(s)
            assert m, s
            kind, cond, edge, pin, clk, *v = m.groups()
            if "BIST" in pin or pin == "RESET_B":        # BIST port and every RESET_B tied (synchronous reset)
                continue
            n["entries"] += 1
            lim = max(map(float, v))
            e = checks.setdefault((inst, pin, clk, cond), {})
            k = "S" if kind in ("SETUP", "RECOVERY") else "H"
            for x in ("R", "F"):
                if (edge, x) not in (("posedge ", "F"), ("negedge ", "R")):
                    e[k + x] = max(lim, e.get(k + x, 0.0), 0.0)
        elif s.startswith("(WIDTH"):
            m = WIDTH.fullmatch(s)
            assert m, s
            edge, pin, *v = m.groups()
            if "BIST" in pin or pin == "RESET_B":
                continue
            n["entries"] += 1
            widths.setdefault((inst, pin), {})["H" if edge == "posedge" else "L"] = max(map(float, v))

# registers fed straight from an input pin (buffers only): the test bench, not the clock, times their data, so their
# violations count but their margins are left out
cells = {m[2].strip().replace("\\", ""): (m[1], dict(re.findall(r"\.(\w+)\(([^(){}]+?)\s*\)", m[3])))
         for m in re.finditer(r"^ (sg13cmos5l_\w+) (\\\S+ |\w+) \((.*?)\);", open(net).read(), re.S | re.M)}
drv = {p["X"]: p["A"] for t, p in cells.values() if "X" in p and re.search(r"_(buf|dlygate\w*)_\d+$", t)}


def from_pin(i):
    b = cells[i][1]["D"] if i in cells else ""
    while b in drv:
        b = drv[b]
    return bool(re.fullmatch(r"rst_n|ena|(ui_in|uio_in)\[\d\]", b))


pins = {k[0] for k in checks if from_pin(k[0].replace("\\", ""))}
with open(chk, "w") as o:
    o.write("// generated by scripts/sdf_prep.py\nmodule jspe_sdf_checks;\n")
    for k, ((i, pin, clk, cond), e) in enumerate(sorted(checks.items(), key=str)):
        p = "tb.user_project." + vname(i)
        en = ACC[cond].format(i=p) if cond else "1'b1"
        o.write("  jspe_tchk #(%s, %d, \"%s/%s\") t%d (.c(%s.%s), .d(%s.%s), .en(%s));\n" % (
            ", ".join("%.3f" % e.get(x, 0.0) for x in ("SR", "SF", "HR", "HF")), i in pins, i.replace("\\", ""), pin, k,
            p, clk, p, pin, en))
    for k, ((i, pin), e) in enumerate(sorted(widths.items())):
        o.write("  jspe_twid #(%.3f, %.3f, \"%s/%s\") w%d (.c(tb.user_project.%s.%s));\n" % (
            e.get("H", 0.0), e.get("L", 0.0), i.replace("\\", ""), pin, k, vname(i), pin))
    o.write("endmodule\n")
FILL = re.compile(r" *sg13cmos5l_(decap|fill)_\d+ \S+ \(\);\n")
with open(net) as f, open(d + "/net.v", "w") as o:
    ls = f.readlines()
    keep = [x for x in ls if not FILL.fullmatch(x)]
    o.writelines(keep)
with open(sram) as f, open(d + "/sram.v", "w") as o:
    t, k = re.subn(r"(?m)^\s*\$(setuphold|width)\(.*\n", "", f.read())
    dly = sorted(set(re.findall(r"wire\s*(?:\[[\d:]+\])?\s*(\w+)_DELAY;", t)))
    assert k > 20 and len(dly) == 14 and t.count("    specify\n") == 1, (k, dly)
    o.write(t.replace("    specify\n", "".join("    assign %s_DELAY = %s;\n" % (x, x) for x in dly) + "    specify\n"))
assert len(checks) > 1000 and n["moved"] > 100, (len(checks), n)
print("%d registers fed from an input pin" % len(pins))
assert 18 <= len(pins) <= 24, pins
print("%d timing-check entries -> %d setup/hold pairs, %d width checks; %d unconditional IOPATH moved; "
      "%d of %d INTERCONNECT are 0.000 ns (dropped); %d filler / decap cells dropped" % (
          n["entries"], len(checks), len(widths), n["moved"], n["zero"], n["wires"], len(ls) - len(keep)))
