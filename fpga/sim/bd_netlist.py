# SPDX-License-Identifier: Apache-2.0
# The block design as plain Verilog, so that it can be simulated without Vivado: takes the netlist Vivado writes for the
# block design and puts our modules in place of Vivado's wrappers, with the parameters set there. AMD's IPs keep their
# instance names; sim/ip_models.v has the models.
# usage: bd_netlist.py <project folder>      writes sim/bd_netlist.v
#        bd_netlist.py --check               the block design script has not changed since
import hashlib
import os
import re
import sys

F = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(F, "sim", "bd_netlist.v")


def stamp():
    s = open(os.path.join(F, "vivado", "create_project.tcl")).read()
    a, b = s.index("# ---------------- block design"), s.index("regenerate_bd_layout")
    return hashlib.sha256(s[a:b].encode()).hexdigest()[:16]


def inst(bd, cell):
    # (module, parameters) inside Vivado's wrapper of a module reference, or None for an IP
    s = open(os.path.join(bd, "ip", cell, "synth", cell + ".v")).read() if os.path.exists(
        os.path.join(bd, "ip", cell, "synth", cell + ".v")) else ""
    m = re.search(r"^  (tt_um_\w+|cleo_fpga_\w+) (?:#\((.*?)\n  \) )?inst \(", s, re.M | re.S)
    if not m:
        return None
    par = [p for p in re.findall(r"\.(\w+)\(([^)]*)\)", m[2] or "") if p[0] != "BUILD_ID"]
    return m[1], ", ".join(".%s(%s)" % p for p in par)


def main(argv):
    if argv == ["--check"]:
        ok = "of the block design: " + stamp() in open(OUT).read()
        print("block design netlist: %s" % ("fits create_project.tcl" if ok else "older than create_project.tcl, run bd_netlist.py"))
        return 0 if ok else 1
    bd = os.path.join(argv[0], "cleo_nexys.gen", "sources_1", "bd", "cleo_nexys")
    s = open(os.path.join(bd, "synth", "cleo_nexys.v")).read()
    s = s[s.index("module cleo_nexys"):]
    s = re.sub(r"\(\*.*?\*\) ?", "", s)

    def cell(m):
        i = inst(bd, m[1])
        if i:
            return "  %s %s%s" % (i[0], "#(%s) " % i[1] if i[1] else "", m[2])
        w = os.path.join(bd, "ip", m[1], m[1] + "_clk_wiz.v")
        if os.path.exists(w):                                    # the dividers Vivado really uses
            t = open(w).read()
            d = [(n, v) for n, v in re.findall(r"\.(DIVCLK_DIVIDE|CLKFBOUT_MULT_F|CLKOUT\d_DIVIDE(?:_F)?)\s*\(([\d.]+)\)", t)]
            return "  m_wiz #(%s) %s" % (", ".join(".%s(%s)" % p for p in d), m[2])
        c = os.path.join(bd, "ip", m[1], "synth", m[1] + ".v")
        k = re.search(r"\.CONST_WIDTH\((\d+)\),\s*\.CONST_VAL\(([^)]*)\)", open(c).read()) if os.path.exists(c) else None
        if k:
            return "  m_const #(.W(%s), .V(%s)) %s" % (k[1], k[2], m[2])
        k = re.search(r"\.C_DATA_DEPTH\((\d+)\)", open(c).read()) if os.path.exists(c) else None
        return "  m_%s %s%s" % (re.sub(r"_[ab]$", "", m[2]), "#(.DEPTH(%s)) " % k[1] if k else "", m[2])
    s = re.sub(r"^  (cleo_nexys_\w+) (\w+)$", cell, s, flags=re.M)
    with open(OUT, "w") as f:
        f.write("// Written by fpga/sim/bd_netlist.py from Vivado's netlist %s\n"
                "`default_nettype wire\n`timescale 1ps / 1ps\n%s" % ("of the block design: " + stamp(), s))
    print("wrote " + OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
