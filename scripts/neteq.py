#!/usr/bin/env python3
# usage: neteq.py <netlist.v> <liberty> [cell models .v ...]   (D455, neteq.yaml)
# Post-route netlist = RTL, as one combinational proof: both sides become next-state and output functions of the same
# inputs (pins, SRAM read data, register state), compared by ABC cec. Registers pair by name; the state machines yosys
# re-encoded pair through MAP below, whose relation is an induction hypothesis checked on the next state and, in a
# second proof, established by reset from any power-up state. Clock pins: traced through buffers and inverters.
import json
import os
import random
import re
import subprocess
import sys

NET, LIB = sys.argv[1:3]
MODELS, SRC = sys.argv[3:], "src"
TOP, SRAM, MACRO = "tt_um_notcleo_jspe", "u_mem.u_sram", "RM_IHPSG13_1P_512x16_c2_bm_bist"
B = os.environ.get("NETEQ_DIR", "build/neteq")
RST = "rst_i"

# RTL 2-bit state registers: netlist register (net, or <instance>.Q when unnamed) -> RTL states in which it is 1
FSM = {"u_erx.fs": {"u_erx.framing": None, "u_erx.closing": None},
       "u_link.cur": {"u_link.cur[0]": [0], "u_link.cur[1]": [2], "u_link.cur[2]": [1], "u_link.cur[3]": [3],
                      "_58291_.Q": [1, 3], "_58292_.Q": [2, 3]},
       "u_link.p_st": {"u_link.p_st[0]": [0], "u_link.p_st[1]": [2], "u_link.p_st[2]": [1], "u_link.p_st[3]": [3],
                       "_58286_.Q": [2, 3]},
       "u_link.rx_st": {"u_link.rx_st[0]": [0], "u_link.rx_st[1]": [2], "u_link.rx_st[2]": [1]}}
# RTL registers without a netlist partner: never reset, only ever loaded with this value, so synthesis chose it as the
# power-up value too. Checked: the value is kept (proof 1). Not a reset claim
CONST = {"u_link.tx_sh[8]": 1}
ILLEGAL = {"u_erx.fs": 3, "u_link.rx_st": 3}             # states the RTL never reaches: part of the hypothesis


def run(cmd, log):
    r = subprocess.run(cmd, capture_output=True, text=True)
    open("%s/%s" % (B, log), "w").write(r.stdout + r.stderr)
    return r


def yosys(name, lines):
    open("%s/%s.ys" % (B, name), "w").write("\n".join(lines) + "\n")
    if run(["yosys", "-l", "%s/%s.log" % (B, name), "-s", "%s/%s.ys" % (B, name)], name + ".out").returncode:
        sys.exit("neteq: yosys %s failed, see %s/%s.log" % (name, B, name))


class Side:
    def __init__(self, name):
        m = json.load(open("%s/%s.json" % (B, name)))["modules"][TOP]
        self.name, self.ports, self.cells = name, m["ports"], m["cells"]
        self.drv, self.ff, self.sram, self.names = {}, [], None, {}
        for n, c in self.cells.items():
            t, k = c["type"], c["connections"]
            if t in ("$_AND_", "$_NOT_"):
                self.drv[k["Y"][0]] = c
            elif t in ("$_DFF_P_", "$_DFF_N_"):
                self.ff.append(c)
            elif t == MACRO:
                assert self.sram is None
                self.sram = k
            else:
                assert t == "$scopeinfo", (name, n, t)
        for n, v in m["netnames"].items():
            for i, b in enumerate(v["bits"]):
                s = n if len(v["bits"]) == 1 else "%s[%d]" % (n, i + v.get("offset", 0))
                self.names.setdefault(b, set()).add(s)

    def root(self, b, gates=False):                          # (net behind inverters, inverted)
        inv = False
        while b in self.drv:
            c = self.drv[b]
            if c["type"] != "$_NOT_":
                assert gates, "%s: gate in the clock path" % self.name
                break
            b, inv = c["connections"]["A"][0], not inv
        return b, inv


SWAP = {"nand2_1": "nor2_1", "nor2_1": "nand2_1", "and2_1": "or2_1", "or2_1": "and2_1", "xor2_1": "xnor2_1",
        "xnor2_1": "xor2_1", "nand3_1": "nor3_1", "nor3_1": "nand3_1", "a21oi_1": "o21ai_1", "o21ai_1": "a21oi_1"}


def mutate(seed):                                            # NETEQ_MUT=<seed>: one random gate replaced, must fail
    t = open(NET).read()
    ms = list(re.finditer(r"sg13cmos5l_(%s) (\S+)" % "|".join(SWAP), t))
    m = random.Random(seed).choice(ms)
    open(B + "/mutant.v", "w").write(t[:m.start(1)] + SWAP[m.group(1)] + t[m.end(1):])
    print("mutant %s: %s %s -> %s" % (seed, m.group(2), m.group(1), SWAP[m.group(1)]))
    return B + "/mutant.v"


def cells():
    # liberty function (used by the proof) = Verilog model (used by gate-level simulation), every input pattern
    used = sorted(set(re.findall(r"^ (sg13cmos5l_\w+) ", open(NET).read(), re.M)))
    yosys("cells", ["read_liberty -ignore_miss_func " + LIB, "write_json %s/cells.json" % B] +
          ["rename %s lib_%s" % (c, c) for c in used] + ["select lib_*", "write_verilog -noattr -selected %s/lib_cells.v" % B])
    mods = json.load(open(B + "/cells.json"))["modules"]
    tb, n = ["module t; reg [7:0] v; integer bad = 0;"], []
    for c in used:
        ports = mods[c]["ports"]
        ins = sorted(p for p, v in ports.items() if v["direction"] == "input")
        outs = sorted(p for p, v in ports.items() if v["direction"] == "output")
        if not outs or "CLK" in ins:                         # fill, decap, antenna; the flop is compared on a clock below
            continue
        n.append(c)
        k = len(n)
        io = ", ".join(".%s(v[%d])" % (p, i) for i, p in enumerate(ins))
        for s in ("lib", "ver"):
            tb.append("  wire [%d:0] %s%d; %s%s u%s%d (%s);" % (len(outs) - 1, s, k, "lib_" if s == "lib" else "", c, s, k,
                      ", ".join(filter(None, [io] + [".%s(%s%d[%d])" % (p, s, k, i) for i, p in enumerate(outs)]))))
    tb.append("  reg ck = 0, d = 0, r = 1; wire q0, q1; integer i;\n"
              "  lib_sg13cmos5l_dfrbpq_1 f0 (.CLK(ck), .D(d), .RESET_B(r), .Q(q0));\n"
              "  sg13cmos5l_dfrbpq_1 f1 (.CLK(ck), .D(d), .RESET_B(r), .Q(q1));\n  initial begin")
    tb.append("    for (i = 0; i < 256; i = i + 1) begin v = i; #1;")
    tb += ["      if (lib%d !== ver%d) begin bad = bad + 1; $display(\"differs: %s v=%%b\", v); end" % (k + 1, k + 1, c)
           for k, c in enumerate(n)]
    tb.append("    end\n    #1 r = 0; #1 r = 1;\n    for (i = 0; i < 400; i = i + 1) begin {r, d} = {i % 13 != 5, $random} ; #1 ck = ~ck; #1;"
              " if (q0 !== q1) begin bad = bad + 1; $display(\"differs: flop\"); end end\n"
              "    $display(\"cells: %0d differences\", bad);\n  end\nendmodule")
    open(B + "/cells_tb.v", "w").write("\n".join(tb) + "\n")
    r = run(["iverilog", "-g2012", "-s", "t", "-o", B + "/cells.vvp", B + "/cells_tb.v", B + "/lib_cells.v", *MODELS], "cells_iv.log")
    r = r if r.returncode else run(["vvp", "-n", B + "/cells.vvp"], "cells_sim.log")
    good = "cells: 0 differences" in r.stdout
    print("cell models: %d combinational types and the flop, liberty function %s Verilog model" % (len(n), "=" if good else "DIFFERS FROM"))
    if not good:
        print((r.stdout + r.stderr)[-1500:])
    return good


def main():
    global NET
    os.makedirs(B, exist_ok=True)
    if os.environ.get("NETEQ_MUT"):
        NET = mutate(os.environ["NETEQ_MUT"])
    files = re.findall(r'"(\w+\.v)"', open("info.yaml").read())
    end = ["aigmap", "opt_clean", "write_json %s/%%s.json" % B]
    yosys("gold", ["read_verilog -sv -I%s %s" % (SRC, " ".join("%s/%s" % (SRC, f) for f in files)),
                   "hierarchy -check -top " + TOP, "proc", "flatten", "opt_clean", "memory", "opt_clean", "simplemap",
                   "techmap", "dfflegalize -cell $_DFF_P_ x -cell $_DFF_N_ x", "setundef -undriven -zero"]
          + [x.replace("%s", "gold") for x in end])
    yosys("gate", ["read_liberty -ignore_miss_func " + LIB, "read_verilog %s/%s_bb.v" % (SRC, MACRO), "read_verilog " + NET,
                   "hierarchy -check -top " + TOP, "flatten", "simplemap", "opt_expr", "async2sync", "opt_expr",
                   "dfflegalize -cell $_DFF_P_ x -cell $_DFF_N_ x"] + [x.replace("%s", "gate") for x in end])
    gold, gate = Side("gold"), Side("gate")
    q = lambda c: c["connections"]["Q"][0]
    edge = lambda s, c: (s.root(c["connections"]["C"][0])[1] ^ (c["type"] == "$_DFF_N_"))
    fsm_gold = {"%s[%d]" % (f, k) for f in FSM for k in (0, 1)}
    fsm_gate = {n: (f, codes) for f, d in FSM.items() for n, codes in d.items()}
    isa = open(SRC + "/jspe_eth_rx.v").read()
    for n, w in (("u_erx.framing", "FS_FRAME"), ("u_erx.closing", "FS_CLOSE")):
        fsm_gate[n] = ("u_erx.fs", [int(re.search(w + r"\s*=\s*2'd(\d)", isa).group(1))])

    # pair the registers
    qs, by = {q(c): c for c in gold.ff}, {}                  # RTL net name -> (register, stored inverted)
    for b, ns in gold.names.items():
        r, inv = gold.root(b, True)
        if r in qs:
            by.update((n, (qs[r], inv)) for n in ns)
    pair, mapped, used, nots, errs = [], [], set(), set(), []
    for c in gate.ff:
        ns = {re.sub(r"\s", "", n) for n in gate.names[q(c)]}
        hit = [n for n in ns if n in fsm_gate]
        if hit:
            mapped.append((hit[0], c))
            continue
        g = {id(by[n][0]): (n, *by[n]) for n in ns if n in by and n not in fsm_gold}
        if len(g) != 1:
            errs.append("netlist register %s: %d RTL registers" % ([n for n in sorted(ns) if not re.match(r"_|net|hold|wire|place|max|fanout|load", n)] or sorted(ns)[:3], len(g)))
            continue
        n, gc, inv = list(g.values())[0]
        if id(gc) in used:
            errs.append("RTL register %s paired twice" % n)
        used.add(id(gc))
        if inv:
            nots.add(n)
        pair.append((n, gc, c))
    left = [sorted(gold.names[q(c)])[0] for c in gold.ff
            if id(c) not in used and not gold.names[q(c)] & fsm_gold]
    const = {n: c for c in gold.ff for n in gold.names[q(c)] & set(CONST)}
    if set(const) != set(CONST) or len(left) != len(CONST) or any(id(c) in used for c in const.values()):
        errs.append("RTL registers without a partner: %s" % left)
    fs = {n: c for c in gold.ff for n in gold.names[q(c)] & fsm_gold}
    if set(fs) != fsm_gold or {n for n, _ in mapped} != set(fsm_gate):
        errs.append("state machine registers not found: %s" % sorted((fsm_gold - set(fs)) | (set(fsm_gate) - {n for n, _ in mapped})))

    # clocks: every register and the macro on clk, same edge on both sides
    for s in (gold, gate):
        ck = s.ports["clk"]["bits"][0]
        for c in s.ff:
            if s.root(c["connections"]["C"][0])[0] != ck:
                errs.append("%s: %s not clocked by clk" % (s.name, sorted(s.names[q(c)])[0]))
        if s.root(s.sram["A_CLK"][0]) != (ck, False):
            errs.append("%s: SRAM clock" % s.name)
    neg = [n for n, g, c in pair if edge(gate, c)]
    errs += ["clock edge differs: %s" % n for n, g, c in pair if edge(gold, g) != edge(gate, c)]
    errs += ["clock edge differs: %s" % n for n, c in mapped if edge(gate, c)]
    if errs:
        print("neteq: FAILED before the proof", *errs[:20], sep="\n  ")
        return 1
    print("registers: RTL %d, netlist %d: %d paired by name (%d stored inverted), %d netlist registers for the 4 re-encoded state machines; "
          "falling-edge: %s; unreset RTL registers fixed by synthesis: %s" % (len(gold.ff), len(gate.ff), len(pair), len(nots), len(mapped), neg, sorted(const)))

    def blif(s, proof):
        # proof 1: every output and next state under the state relation. proof 2: next state of the state machines in
        # reset, netlist state machine registers free
        out, ins, lines, nm = [], [], [], {}
        w = lambda b: {"0": "c0", "1": "c1", "x": "c0"}.get(b) or nm.get(b) or "n%s" % b

        def inp(b, n):
            ins.append(n)
            nm[b] = n
        for p, v in sorted(s.ports.items()):
            if v["direction"] == "input":
                for i, b in enumerate(v["bits"]):
                    inp(b, "pi_%s_%d" % (p, i))
        for i, b in enumerate(s.sram["A_DOUT"]):
            inp(b, "dout_%d" % i)
        me = 0 if s is gold else 1
        for n, *cs in pair:
            b = q(cs[me])
            if proof == 2 and n == RST:
                nm[b] = "c0"
                continue
            inp(b, "q_" + n)
            if s is gate and n in nots:                      # stored inverted in the netlist (reset value 1)
                nm[b] = "i_" + n
                lines.append(".names q_%s i_%s\n0 1\n" % (n, n))
        st = ["fsm_%s[%d]" % (f, k) for f in FSM for k in (0, 1)]
        ins += st

        def fn(y, f, codes, a1, a0):                         # y = 1 in the listed states
            lines.append(".names %s %s %s\n%s" % (a1, a0, y, "".join("%d%d 1\n" % (x >> 1, x & 1) for x in codes)))
        for f in FSM:                                        # legal states only: 3 is folded to 2 where it is unreachable
            a1, a0 = "fsm_%s[1]" % f, "fsm_%s[0]" % f
            fn("s1_" + f, f, [2, 3], a1, a0)
            fn("s0_" + f, f, [1] if f in ILLEGAL else [1, 3], a1, a0)
        if s is gold:
            for f in FSM:
                for k in (0, 1):
                    nm[q(fs["%s[%d]" % (f, k)])] = "s%d_%s" % (k, f)
            for n, c in const.items():                       # proof 2: free before reset, as at power-up
                nm[q(c)] = "c%d" % CONST[n] if proof == 1 else "fc_" + n
        if proof == 2:
            ins += ["fc_" + n for n in CONST]
        free = ["free_" + n for n, _ in sorted(mapped, key=lambda x: x[0])] if proof == 2 else []
        ins += free
        for n, c in mapped if s is gate else ():
            f, codes = fsm_gate[n]
            nm[q(c)] = "m_" + n
            if proof == 2:
                lines.append(".names free_%s m_%s\n1 1\n" % (n, n))
            else:
                fn("m_" + n, f, codes, "s1_" + f, "s0_" + f)

        def po(n, b, inv=False):
            out.append(n)
            lines.append(".names %s %s\n%d 1\n" % (w(b), n, not inv))
        if proof == 1:
            for p, v in sorted(s.ports.items()):
                if v["direction"] == "output":
                    for i, b in enumerate(v["bits"]):
                        po("po_%s_%d" % (p, i), b)
            for p, bits in sorted(s.sram.items()):
                if p not in ("A_DOUT", "A_CLK"):
                    for i, b in enumerate(bits):
                        po("sram_%s_%d" % (p, i), b)
            for n, *cs in pair:
                po("d_" + n, cs[me]["connections"]["D"][0], s is gate and n in nots)
        for n, c in sorted(mapped, key=lambda x: x[0]):
            f, codes = fsm_gate[n]
            if s is gate:
                po("map_" + n, c["connections"]["D"][0])
            else:
                fn("map_" + n, f, codes, *(w(fs["%s[%d]" % (f, k)]["connections"]["D"][0]) for k in (1, 0)))
                out.append("map_" + n)
        for n, v in CONST.items() if proof == 1 else ():     # the constant registers keep their value
            po("const_" + n, const[n]["connections"]["D"][0] if s is gold else str(v))
        for f, bad in sorted(ILLEGAL.items()):               # the RTL never enters the unreachable state
            out.append("legal_" + f)
            if s is gold:
                fn("legal_" + f, f, [bad], *(w(fs["%s[%d]" % (f, k)]["connections"]["D"][0]) for k in (1, 0)))
            else:
                lines.append(".names legal_%s\n" % f)
        for y, c in s.drv.items():
            k = c["connections"]
            if c["type"] == "$_AND_":
                lines.append(".names %s %s n%s\n11 1\n" % (w(k["A"][0]), w(k["B"][0]), y))
            else:
                lines.append(".names %s n%s\n0 1\n" % (w(k["A"][0]), y))
        path = "%s/%s%d.blif" % (B, s.name, proof)
        with open(path, "w") as o:
            o.write(".model top\n.inputs %s\n.outputs %s\n.names c0\n.names c1\n1\n%s.end\n" % (
                " ".join(sorted(ins)), " ".join(sorted(out)), "".join(lines)))
        return path, out

    ok = cells() if MODELS else True
    for proof, what in ((1, "every output, SRAM input and next state"), (2, "state machines after one clock of reset, any power-up state")):
        a, outs = blif(gold, proof)
        b, outs2 = blif(gate, proof)
        assert sorted(outs) == sorted(outs2)
        r = run(["yosys-abc", "-c", "cec -n %s %s" % (a, b)], "cec%d.log" % proof)
        good = "Networks are equivalent" in r.stdout
        ok &= good
        print("proof %d, %s: %s (%d functions)" % (proof, what, "EQUIVALENT" if good else "NOT EQUIVALENT", len(outs)))
        if not good:
            print("  " + "\n  ".join(x for x in r.stdout.splitlines() if x.strip())[-1500:])
    return 0 if ok else 1


sys.exit(main())
