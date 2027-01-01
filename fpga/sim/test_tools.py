# SPDX-License-Identifier: Apache-2.0
# Tests of the scripts around the board, without Vivado and without a board: capture.tcl against a stand-in for the hardware
# commands, check_ila.py on a CSV in Vivado's layout and with planted errors, redact.py on a made-up log.
# usage: test_tools.py <capture.hex of a simulation>
import getpass
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(R, "tools"))
import check_ila                                                 # noqa: E402
import redact                                                    # noqa: E402

# The stand-in: 12 demos with one text each, a 64 KB ring, registers, two ILAs that must be armed before "go"
STUB = r'''
proc on {n} { return [info exists ::env($n)] }
foreach p {open_hw_manager connect_hw_server close_hw_target current_hw_target current_hw_device refresh_hw_device} { proc $p {args} {} }
proc current_hw_server {args} { return localhost:3121 }
proc current_project {} { error "no project" }
proc get_hw_targets {args} { if {[on NOCABLE]} { error "no targets" }; return localhost:3121/xilinx_tcf/Digilent/210276ABCDEF }
proc open_hw_target {args} { if {[on BUSY]} { error "in use by another program" } }
proc get_hw_devices {args} { return [expr {[on DARK] ? "" : [on WRONG] ? "xc7a100t_0" : "xc7a200t_0"}] }
proc get_property {p o} {
  if {$p eq "PART"} { return [string range $o 0 end-2] }
  if {$p eq "DATA"} { return $::data }
  error "stand-in: property $p"
}
proc set_property {args} {}
proc program_hw_devices {d} { if {[on NOSTART]} { error "End of startup status: LOW" } }
proc get_hw_axis {args} { return [expr {[on NOCORE] ? "" : "hw_axi_1"}] }
proc get_hw_ilas {args} { return [expr {[string match *ila_a* $args] ? "ila_a" : "ila_b"}] }
proc get_hw_probes {args} { return $args }
array set armed {ila_a 0 ila_b 0}
proc run_hw_ila {args} { set ::armed([lindex $args end]) 1 }
proc wait_on_hw_ila {args} {}
proc upload_hw_ila_data {i} { set ::armed($i) 0; return $i }
proc write_hw_ila_data {args} {
  set f [lindex $args end-1]
  if {[lsearch $args -csv_file] >= 0} { file copy $::csv([lindex $args end]) $f } else { close [open $f w] }
}
set all [string repeat "earlier text\r\n" 4680]                   ;# the ring wraps after the first lines
set run 1
set state 3
set waiting 0
set k -1
proc byte {a} {                                                   ;# the newest character at this place in the ring
  set p [expr {([string length $::all] - 1 - $a) / 65536 * 65536 + $a}]
  return [expr {$p < [string length $::all] && $a < [string length $::all] ? [scan [string index $::all $p] %c] : 0}]
}
proc word {a} {
  if {[on UNPLUGGED] && $::k == 2} { return 00000000 }
  switch [format %X $a] {
    10000 { return 434C4531 } 10004 { return 00ABCDEF } 10008 { return [format %08X [string length $::all]] }
    1000C { return [format %08X [expr {$::run % 16 << 12 | $::state << 16 | $::state << 20 | 3 << 24}]] }
    10010 { return FF010000 }
  }
  if {$a >= 0x10000} { return 00000000 }
  return [format %02X%02X%02X%02X [byte [expr {$a + 3}]] [byte [expr {$a + 2}]] [byte [expr {$a + 1}]] [byte $a]]
}
proc create_hw_axi_txn {args} {
  set i [lsearch $args -type]
  set ::t [list [lindex $args $i+1] [expr {"0x[lindex $args [lsearch $args -address]+1]"}] [lindex $args [lsearch $args -len]+1]]
  set d [lsearch $args -data]
  if {$d >= 0} { lappend ::t [lindex $args $d+1] }
}
proc get_hw_axi_txns {n} { return $n }
proc run_hw_axi {args} {
  lassign $::t type a n d
  if {$type eq "read"} {
    if {$a % 1024 + 4 * $n > 1024 || $n > 256} { puts "STAND-IN: burst too long" }
    set w {}
    for {set i 0} {$i < $n} {incr i} { lappend w [word [expr {$a + 4 * $i}]] }
    if {![on UPWARDS]} { set w [lreverse $w] }
    set ::data [join $w ""]
    return
  }
  scan $d %x v
  if {$a == 0x10014 && ($v & 0x100)} { set ::state 0; set ::waiting 1 }
  if {$a == 0x10014 && ($v & 0x400)} {
    incr ::k
    if {!$::armed(ila_a) || !$::armed(ila_b)} { puts "STAND-IN: demo $::k started before the ILAs were armed" }
    if {[on HANG] && $::k == 2} { return }
    if {[on RESTART] && $::k == 2} { set ::all "" }
    append ::all "\[D[format %02d $::k]\] text\r\n" [expr {$::k == 3 && [on LOSS] ? [string repeat "x" 70000] : ""}] "\[D[format %02d $::k]\] PASS\r\n"
    incr ::run
    set ::state 3
  }
  if {$a == 0x10400} { append ::all [expr {$v == 13 ? "\r\n" : [format %c $v]}] }
}
'''


def check_csv(path, words, side="a"):
    # one column per probe, the numbers in the formats Vivado uses
    with open(path, "w") as f:
        names = [("time", "[31:0]", 48, 32), ("demo", "[3:0]", 44, 4), ("state", "[2:0]", 0, 0), ("fill", "", 41, 1), ("rst_n", "", 40, 1),
                 ("ui_in", "[7:0]", 0, 8), ("uio_in", "[7:0]", 8, 8), ("uo_out", "[7:0]", 16, 8), ("uio_out", "[7:0]", 24, 8),
                 ("uio_oe", "[7:0]", 32, 8)]
        f.write("Sample in Buffer,Sample in Window,TRIGGER,%s,cleo_nexys_i/%s_valid,cleo_nexys_i/%s_trig\n" % (
            ",".join("cleo_nexys_i/%s_%s%s" % (side, n, w) for n, w, _, _ in names), side, side))
        f.write("Radix - UNSIGNED,UNSIGNED,UNSIGNED,%s,HEX,HEX\n" % ",".join("HEX" for _ in names))
        for i, w in enumerate(words):
            f.write("%d,%d,%d,%s,1,%d\n" % (i, i, i == 0, ",".join("%0*x" % (max(1, b // 4), w >> s & (1 << b) - 1) for _, _, s, b in names), i == 0))
    return path


def capture(top, words):
    def one(job):
        name, flags, code, texts = job
        d = os.path.join(top, name, "with a space") if name == "good" else os.path.join(top, name)
        os.makedirs(d)
        for n in ("cleo_nexys.bit", "cleo_nexys.ltx"):
            open(os.path.join(d, n), "w").write(n)
        open(os.path.join(d, "SHA256SUMS"), "w").write(
            subprocess.run(["sha256sum", "cleo_nexys.bit", "cleo_nexys.ltx"], cwd=d, capture_output=True, text=True).stdout)
        shutil.copy(os.path.join(R, "vivado", "capture.tcl"), d)
        if name in ("good", "upwards"):
            for n in ("tools/check_ila.py", "../sw/jspe_iss.py", "../sw/jspe_asm.py", "../sw/jspe_lint.py", "../sw/isa_def.py"):
                shutil.copy(os.path.join(R, n), d)
        if name == "damaged":
            open(os.path.join(d, "cleo_nexys.bit"), "a").write("x")
        if name == "missing":
            os.remove(os.path.join(d, "cleo_nexys.ltx"))
        for s in "ab":
            check_csv(os.path.join(d, s + ".csv"), words[s], s)
        open(os.path.join(d, "vivado.log"), "w").write("# Host        : %s running\n# Process ID: 4711\nopen %s/x by %s, cable Digilent/210276ABCDEF\n"
                                                       % (socket.gethostname(), os.path.expanduser("~"), getpass.getuser()))
        s = STUB + "set csv(ila_a) a.csv\nset csv(ila_b) b.csv\n"
        src = open(os.path.join(d, "capture.tcl")).read()
        if name == "hang":
            open(os.path.join(d, "capture.tcl"), "w").write(src.replace("finish $run 45", "finish $run 2"))
        if name == "commands":
            s += "set cleo_no_run 1\n"
        s += "if {[catch {source capture.tcl} e]} { puts $e; exit 1 }\n"
        if name == "commands":
            s += "cleo_say hello\ncleo_esc\ncleo_watch 1\nif {[catch {cleo_demo 99} e]} { puts $e }\n"
        open(os.path.join(d, "stub.tcl"), "w").write(s)
        r = subprocess.run(["tclsh", "stub.tcl"], cwd=d, capture_output=True, text=True, timeout=200, env=dict(os.environ, CLEO_QUICK="1", **flags))
        t = r.stdout + r.stderr
        bad = [x for x in texts if x not in t] + (["exit code %d" % r.returncode] if r.returncode != code else [])
        bad += [x for x in t.splitlines() if "STAND-IN" in x]
        z = [f for f in os.listdir(d) if f.endswith(".zip")]
        if name in ("good", "upwards", "hang", "loss", "unplugged", "restart"):
            if len(z) != 1:
                return name, bad + ["%d zip files" % len(z)], t
            with zipfile.ZipFile(os.path.join(d, z[0])) as f:
                n = [os.path.basename(x) for x in f.namelist()]
                rd = {os.path.basename(x): f.read(x).decode() for x in f.namelist() if x.endswith(".txt")}
            want = (2 if name in ("hang", "unplugged") else 12) * 2
            bad += [e + " files: %d" % sum(x.endswith(e) for x in n) for e in (".csv", ".vcd") if sum(x.endswith(e) for x in n) != want]
            for x in (socket.gethostname(), getpass.getuser(), "210276", "4711"):
                if x not in ("user", "host", "root") and any(x in v for v in rd.values()):
                    bad.append("a private word is in the zip file")
            if name == "unplugged" and ("passed" in rd["results.txt"] or "D0   self-test              not run" not in rd["results.txt"]):
                bad.append("results of a dead connection: " + rd["results.txt"])
            if "vivado.log.txt" not in n or (name not in ("hang", "unplugged") and "D8   I2S audio              FAILED" not in rd["results.txt"]):
                bad.append("log or results are missing: %s" % rd.get("results.txt"))
            con = [x for x in rd["console.txt"].splitlines() if x.startswith("[D")]
            if name != "loss" and con != ["[D%02d] %s" % (k, x) for k in range(want // 2) for x in ("text", "PASS")]:
                bad.append("console: %s" % con)
        elif z:
            bad.append("a zip file without captures")
        return name, bad, t

    jobs = [("good", {}, 0, ["all captures are equal to the simulator", "D3   hot swap", "demo 11 of 11"]),
            ("upwards", {"UPWARDS": "1"}, 0, ["all captures are equal to the simulator"]),
            ("loss", {"LOSS": "1"}, 0, ["characters lost", "check_ila.py is in the project archive"]),
            ("restart", {"RESTART": "1"}, 0, ["started again", "[D02] PASS", "[D11] PASS"]), ("hang", {"HANG": "1"}, 1, ["demo 2 did not end"]), ("unplugged", {"UNPLUGGED": "1"}, 1, ["the connection to the FPGA is gone"]),
            ("commands", {}, 0, ["hello", "numbers 0 to 11"]),
            ("nocable", {"NOCABLE": "1"}, 1, ["no board found"]), ("busy", {"BUSY": "1"}, 1, ["the cable is busy"]),
            ("dark", {"DARK": "1"}, 1, ["no FPGA answers"]), ("wrong", {"WRONG": "1"}, 1, ["the board has xc7a100t, but"]),
            ("nostart", {"NOSTART": "1"}, 1, ["JP4"]), ("nocore", {"NOCORE": "1"}, 1, ["debug cores do not answer"]),
            ("damaged", {}, 1, ["cleo_nexys.bit is damaged"]), ("missing", {}, 1, ["is missing"])]
    fails = 0
    with ThreadPoolExecutor(6) as ex:
        for name, bad, t in ex.map(one, jobs):
            print("%s capture.tcl: %s" % ("FAIL" if bad else "PASS", name))
            if bad:
                fails += 1
                print("\n".join(["     " + str(x) for x in bad] + ["     | " + x for x in t.splitlines()[-25:]]))
    return fails


def main(cap):
    words = [int(x, 16) for x in open(cap).read().split()]
    with tempfile.TemporaryDirectory() as d:
        def chk(ws, limit=0):
            return check_ila.check((check_csv(os.path.join(d, "x.csv"), ws), limit))
        end = words[-1] + (1 << 48) | 1 << 41                    # fill samples follow the demo
        r = chk(words + [end])
        assert r[1], r
        r = chk(words[:500] + words)                             # the buffer of a stopped demo and the next
        assert r[1] and "500 samples" in r[2], r
        r = chk(words, 5000)
        assert r[1] and "in 5000 clocks" in r[2] and "the first" in r[2], r
        k = len(words) // 2
        for bit in (16, 24, 32, 0):                              # an output bit, or an input bit that Cleo reacts to
            ws = list(words)
            n = k
            if bit == 0:                                         # the clock input of the host link, for one sample
                n, bit = next(((i, b) for i in range(k, len(ws) - 1) for b in range(16) if (ws[i] ^ ws[i - 1]) >> b & 1), (k, 0))
            ws[n] ^= 1 << bit
            r = chk(ws)
            assert not r[1], (bit, r)
        open(os.path.join(d, "x.csv"), "w").write("a,b\n1,2\n")
        r = check_ila.check((os.path.join(d, "x.csv"), 0))
        assert not r[1] and "cannot be read" in r[2], r
        print("PASS check_ila.py: fill, two demos, limit, planted errors, wrong file")
        log = "# Host        : somehost running\n# Process ID: 1\nread /home/someone/x\ncable Digilent/210276ABCDEF\n"
        s = redact.clean(log)
        assert not any(x in s for x in ("somehost", "someone", "210276")), s
        print("PASS redact.py")
        n = next((i for i, w in enumerate(words) if i > 200 and w >> 40 & 1), 200)
        bad = capture(d, {"a": words[:n + 300] + [words[n + 299] + (1 << 48) | 1 << 41], "b": words[:n + 200]})
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
