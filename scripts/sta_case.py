# CI, gds job after Build GDS (prefetch.md 4, D431): post-route STA at the slow corner of runs/wokwi, clock scaled to
# PERIOD ns (IO delays kept absolute: pad and TT mux budgets do not shrink), MODE pfm = 1 by case analysis on the pfm flop. Reuses the run's own env, netlist, SPEF and resolved SDC.
# usage: sta_case.py [PERIOD] [CORNER]  -> build/sta_case.rpt; exit 1 on negative setup or hold slack
import glob
import os
import re
import subprocess
import sys

PERIOD = float(sys.argv[1]) if len(sys.argv) > 1 else 17.5
CORNER = sys.argv[2] if len(sys.argv) > 2 else "nom_slow_1p08V_125C"
RUN = "runs/wokwi"


def main():
    step = sorted(glob.glob(RUN + "/*-openroad-stapostpnr"))[-1]
    envtcl = sorted(glob.glob("%s/%s/_env_*.tcl" % (step, CORNER)))[0]
    nl = glob.glob(RUN + "/final/nl/*.nl.v")[0]
    sdc = open("%s/%s/resolved.sdc" % (step, CORNER)).read()
    sdc, n = re.subn(r"(create_clock .*-period )([\d.]+)", lambda m: m.group(1) + "%.4f" % PERIOD, sdc)
    if n != 1:
        print("sta_case: %d create_clock lines in resolved.sdc, expected 1" % n)
        return 2
    os.makedirs("build", exist_ok=True)
    open("build/sta_case.sdc", "w").write(sdc)
    c = CORNER
    tcl = ["source %s" % envtcl,
           "foreach {pat p} $::env(CELL_LIBS) { if {[string match $pat %s]} { read_liberty $p } }" % c,
           "dict for {name m} $::env(MACROS) { if {[dict exists $m lib]} { foreach {pat p} [dict get $m lib] "
           "{ if {[string match $pat %s]} { read_liberty $p } } } }" % c,
           "read_verilog %s" % nl, "link_design $::env(DESIGN_NAME)",
           "set ns 0",
           "foreach {pat p} $::env(CURRENT_SPEF) { if {[string match $pat %s]} { read_spef $p; incr ns } }" % c,
           "if {$ns != 1} { puts \"sta_case: $ns SPEF files for the corner, expected 1\"; exit 2 }",
           "read_sdc build/sta_case.sdc", "set_propagated_clock [all_clocks]",
           "set per [get_property [get_clocks clk] period]",
           "if {abs($per - %.4f) > 0.001} { puts \"sta_case: clock period $per\"; exit 2 }" % PERIOD,
           "report_parasitic_annotation",
           # the MODE flop's Q net is named after one of its loads: trace every *pfm* net back through buffers
           "proc root {n} { set d [get_pins -of_objects $n -filter {direction == output}]; "
           "if {[llength $d] != 1} { return {} }; set c [get_cells -of_objects $d]; "
           "if {[string match *buf* [get_property $c ref_name]]} "
           "{ return [root [get_nets -of_objects [get_pins -of_objects $c -filter {direction == input}]]] }; return $d }",
           "set roots {}",
           "foreach n [get_nets *pfm*] { set r [root $n]; if {$r ne {}} { lappend roots [get_full_name $r] } }",
           "set roots [lsort -unique $roots]",
           "if {[llength $roots] != 1} { puts \"sta_case: pfm drivers $roots (nets [get_full_name [get_nets *pfm*]]), "
           "expected 1\"; exit 2 }",
           "set q [get_pins [lindex $roots 0]]",
           "if {![string match *df* [get_property [get_cells -of_objects $q] ref_name]]} "
           "{ puts \"sta_case: pfm driver [get_full_name $q] is not a flop\"; exit 2 }",
           "puts \"sta_case: case analysis pfm = 1 on [get_full_name $q], period %.2f ns, corner %s\"" % (PERIOD, CORNER),
           "set_case_analysis 1 $q",
           "report_checks -path_delay max -format full_clock_expanded -digits 3",
           "report_checks -path_delay min -format full_clock_expanded -digits 3",
           "report_worst_slack -max -digits 3", "report_worst_slack -min -digits 3"]
    open("build/sta_case.tcl", "w").write("\n".join(tcl) + "\n")
    img = subprocess.run(["docker", "images", "--format", "{{.Repository}}:{{.Tag}}"], capture_output=True,
                         text=True).stdout.split()
    img = [i for i in img if "librelane" in i]
    home, cwd = os.path.expanduser("~"), os.getcwd()
    cmd = ["sta", "-no_splash", "-exit", "build/sta_case.tcl"]
    if img:
        cmd = ["docker", "run", "--rm", "-v", "%s:%s" % (home, home), "-v", "%s:%s" % (cwd, cwd), "-w", cwd,
               img[0]] + cmd
    r = subprocess.run(cmd, capture_output=True, text=True)
    open("build/sta_case.rpt", "w").write(r.stdout + r.stderr)
    # report_worst_slack prints "worst slack max|min <ns>" (max = setup, min = hold)
    ws = re.findall(r"^worst slack (max|min) (-?[\d.]+)", r.stdout, re.M)
    lines = [l for l in (r.stdout + r.stderr).splitlines() if l.startswith("sta_case:")]
    lines += ["sta_case: %s worst slack %s ns" % ("setup" if k == "max" else "hold", v) for k, v in ws]
    print("\n".join(lines) or (r.stdout + r.stderr)[-2000:])
    if r.returncode or len(ws) != 2:
        return 2
    return 0 if all(float(v) >= 0 for _, v in ws) else 1


if __name__ == "__main__":
    sys.exit(main())
