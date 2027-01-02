# SPDX-License-Identifier: Apache-2.0
# Tests of the scripts around the board, without Vivado and without a board: run.tcl against a stand-in for the hardware
# commands, check_ila.py on a CSV in Vivado's layout and with planted errors, redact.py on a made-up log.
# usage: test_tools.py <capture.hex of a simulation>
import getpass
import os
import re
import socket
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor

N = 13                                                           # demos

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(R, "tools"))
import check_ila                                                 # noqa: E402
import redact                                                    # noqa: E402

# The stand-in: cables, one text per demo, a 64 KB ring, registers, two ILAs that must be armed before a demo starts.
# CABLES: serial number, then the part behind it, "busy" or "off"
STUB = r'''
proc on {n} { return [info exists ::env($n)] }
namespace eval rdi {}
set rdi::mode [expr {[on GUI] ? "gui" : "batch"}]
set argv [expr {[on SERIAL] ? $env(SERIAL) : ""}]
rename source source_
rename puts puts_                                                 ;# Vivado writes what a script says into its log
proc puts {args} {
  if {[llength $args] == 1 && [file exists vivado.log]} { set f [open vivado.log a]; puts_ $f [lindex $args 0]; close $f }
  puts_ {*}$args
}
proc source {args} { uplevel 1 [list source_ [lindex $args end]] }
foreach p {open_hw_manager close_hw_target current_hw_device refresh_hw_device disconnect_hw_server wait_on_hw_ila set_property} { proc $p {args} {} }
proc current_hw_server {args} {}
proc socket {args} { if {[on DEADPORT]} { return [open "|sleep 20" r+] }; error "connection refused" }
proc connect_hw_server {args} { if {[on NOSERVER]} { error "failed due to earlier errors" }; return localhost:3121 }
array set cables [expr {[on CABLES] ? $env(CABLES) : "210276ABCDEF xc7a200t"}]
proc get_hw_targets {args} { set l {}; foreach c [lsort [array names ::cables]] { lappend l localhost:3121/xilinx_tcf/Digilent/$c }; return $l }
proc current_hw_target {args} { if {[lindex $args 0] ne "-quiet"} { set ::target [lindex [split $args /] end] }; return localhost:3121/xilinx_tcf/Digilent/$::target }
proc open_hw_target {t} {
  if {$::cables($::target) eq "busy"} { error "failed due to earlier errors" }
  if {[on SERIAL] && $::target ne $::env(SERIAL)} { puts "STAND-IN: another cable was opened" }
}
proc get_hw_devices {args} { return [expr {$::cables($::target) eq "off" ? "" : "$::cables($::target)_0"}] }
proc get_property {p o} {
  if {$p eq "PART"} { return [string range $o 0 end-2] }
  if {$p eq "DATA"} { return $::data }
  error "stand-in: property $p"
}
proc program_hw_devices {d} { if {[on NOSTART]} { error "End of startup status: LOW" }; puts "STAND-IN programmed $::target" }
proc get_hw_axis {args} { return [expr {[on NOCORE] ? "" : "hw_axi_1"}] }
proc get_hw_ilas {args} { return [expr {[on NOILA] ? "" : [string match *ila_a* $args] ? "ila_a" : "ila_b"}] }
proc get_hw_probes {args} { return $args }
array set armed {ila_a 0 ila_b 0}
proc run_hw_ila {args} { set ::armed([lindex $args end]) 1; if {$::starts == 0 && $::run == 0} { puts_ "STAND-IN armed before the first run" } }
proc upload_hw_ila_data {i} { set ::armed($i) 0; return $i }
proc write_hw_ila_data {args} {
  set f [lindex $args end-1]
  file copy -force [lindex $args end][file extension $f] $f
}
set all [string repeat "earlier text\r\n" 4680]                   ;# the ring wraps after the first lines
set run [expr {[on EARLY] ? 1 : 0}]
set state [expr {[on EARLY] ? 3 : 0}]
set k 0
set starts 0
set soak 0
set res 0xFFFFFFFF
proc byte {a} {                                                   ;# the newest character at this place in the ring
  set p [expr {([string length $::all] - 1 - $a) / 65536 * 65536 + $a}]
  return [expr {$p < [string length $::all] && $a < [string length $::all] ? [scan [string index $::all $p] %c] : 0}]
}
proc word {a} {
  if {[on UNPLUGGED] && $::starts == 3} { return 00000000 }
  switch [format %X $a] {
    10000 { return 434C4531 } 10004 { return 00ABCDEF } 10008 { return [format %08X [string length $::all]] }
    1000C { return [format %08X [expr {$::run % 16 << 12 | $::state << 16 | $::state << 20 | 3 << 24 | $::k << 8}]] }
    10010 { return [format %08X $::res] }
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
set remote 0
# one demo: its text, verdict v (0 PASS, 1 FAIL, 2 SKIP) and register
proc demo {k v} {
  incr ::run
  set ::k $k
  set n [format %02d $k]
  append ::all "\[D$n\] text\r\n  UART stopped, the normal way\r\n" [expr {$k == 3 && [on LOSS] && $::starts == 5 ? "[string repeat x 70000]\r\n" : ""}]
  if {$v == 1} { append ::all "\r\n  CHECK FAILED at 0123, expected 0041, got 0042\r\n" }
  if {$v == 2} { append ::all "    B   nothing answers: skipped\r\n" }
  append ::all "\[D$n\] [lindex {PASS FAIL SKIP} $v]\r\n"
  if {[on LIAR] && $k == 6} { set v 1 }
  set ::res [expr {$::res & ~(3 << 2 * $k) | $v << 2 * $k}]
  set ::state 3
}
proc verdict {k} { return [expr {$k == 9 || $k == 11 ? 2 : $k == 5 && [on BAD] ? 1 : 0}] }
if {[on EARLY]} { demo 0 0 }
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
  if {$a == 0x10014 && ($v & 0x40)} { set ::remote 0 }
  if {$a == 0x10014 && ($v & 0x20)} { set ::remote 1 }
  if {$a == 0x10014 && ($v & 0x80) && $::run == 0} { incr ::starts; demo 0 [on FIRST] }
  if {$a == 0x10014 && ($v & 0x10)} {
    incr ::starts
    set ::k [expr {$v & 15}]
    if {!$::remote} { puts "STAND-IN: demo $::k waits for a person" }
    if {$v >> 8 && $::k != 8} { puts "STAND-IN: a late recording of demo $::k" }
    if {$::k == 15} {
      for {set i 0} {$i < 13} {incr i} { if {$i < 7 || ![on SHORT15]} { demo $i [verdict $i] } }
      if {![on SHORT15]} { append ::all "\[D15\] summary\r\n  D00  PASS\r\n\[D15\] end\r\n" }
      return
    }
    if {(!$::armed(ila_a) || !$::armed(ila_b)) && !([on SOAK] && $::soak > 1)} { puts "STAND-IN: demo $::k started before the ILAs were armed" }
    if {[on HANG] && $::starts == 4} { incr ::run; set ::state 2; append ::all "\[D02\] text\r\n  last words\r\n"; return }
    if {[on RESTART] && $::starts == 4} { set ::all "" }
    if {$::starts > 18} { incr ::soak }
    demo $::k [expr {$::k == 3 && [on SOAK] && ($::soak == 2 || $::soak == 4) ? 1 : [verdict $::k]}]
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


OURS = (socket.gethostname(), getpass.getuser(), "210276", "4711")
SKIPS = {9: "SKIP", 11: "SKIP"}


def packed(name, z, want):
    # the zip file: every file is there, every run is in the table with its reason, and no name is in it
    bad = []
    with zipfile.ZipFile(z) as f:
        b = {x: f.read(x) for x in f.namelist()}
    t = {x[8:]: y.decode() for x, y in b.items() if x.endswith((".txt", ".log"))}
    for x in OURS:
        if x not in ("user", "host", "root"):
            bad += ["%s is in %s" % (x, n) for n, v in b.items() if x.encode().lower() in v.lower()]
    full = want == N
    caps = (["first_demo00_a", "first_demo00_b"] if want else []) + ["demo%02d_%s" % (k, c) for k in range(want) for c in "ab"]
    caps += ["demo08_mid_b"] * full + ["soak_demo03_a", "soak_demo03_b"] * (name == "soakbad")
    for e in ("csv", "vcd", "ila"):
        have = sorted(x[8:-4] for x in b if x.endswith("." + e))
        if have != (sorted(caps) if e != "ila" else []):
            bad.append("%d .%s files: %s" % (len(have), e, have))
    if not {"console.txt", "vivado.log", "results.txt"} <= set(t):
        return bad + ["files are missing: %s" % sorted(b)]
    for x in ("SHA-256 of cleo.bit: ",) + ("build ID read from the FPGA: 00ABCDEF",) * full:
        bad += ["%s has no %s" % (n, x) for n in ("results.txt", "vivado.log") if x not in t[n]]
    rows = re.findall(r"^ *(first|single|D15 \d|soak) +D(\d+) +\w.*? {2,}(PASS|FAIL|SKIP|not run) +(\d) +(\S.*)$", t["results.txt"], re.M)
    if rows != re.findall(r"^ *(first|single|D15 \d|soak) +D(\d+) +\w.*? {2,}(PASS|FAIL|SKIP|not run) +(\d) +(\S.*)$", t["vivado.log"], re.M):
        bad.append("the table in vivado.log is not that of results.txt")
    got = [(r, int(k), v, int(n)) for r, k, v, n, _ in rows]
    res = {k: SKIPS.get(k, "PASS") for k in range(N)}
    res.update({"hang": {2: "FAIL"}, "fail": {5: "FAIL"}, "liar": {6: "FAIL"}}.get(name, {}))
    exp = [("first", 0, "FAIL" if name == "firstbad" else "PASS", 4)] * bool(want) + [("single", k, res[k], 4) for k in range(want)]
    if full:
        exp += [("single", 8, "PASS", 2)]
        exp += [("D15 %d" % p, k, res[k] if name != "short15" or k < 7 else "not run", 0) for p in range(1, 2 if name == "short15" else 4)
                for k in range(N)]
        exp += [("soak", 3, *(("FAIL", 4) if name == "soakbad" else ("PASS", 0)))] * (name != "short15")
    if got != exp:
        bad.append("results: %s" % t["results.txt"])
    for _, k, v, _, why in rows:
        if v == "FAIL" and not re.search("CHECK FAILED at 0123|did not end" if name != "liar" else ".", why) or "normal way" in why:
            bad.append("reason of D%s: %s" % (k, why))
        if v == "SKIP" and "nothing answers: skipped" not in why:
            bad.append("reason of D%s: %s" % (k, why))
    return bad


def board(top, words):
    def one(job):
        name, flags, code, want, texts = job
        flags = dict(flags)
        d = os.path.join(top, name, "with a space") if name == "good" else os.path.join(top, name)
        os.makedirs(d)
        for n in ("cleo.bit", "cleo.ltx", "README.txt"):
            open(os.path.join(d, n), "w").write(n)
        src = open(os.path.join(R, "vivado", "run.tcl")).read()
        src = src.replace("soak_s 60", "soak_s 1").replace("120000", "3000")
        for a, b in {"hang": [("finish $n $k 45", "finish $n $k 2")], "toobig": [("limit 100", "limit 0")]}.get(name, []):
            assert a in src
            src = src.replace(a, b)
        open(os.path.join(d, "run.tcl"), "w").write(src)
        open(os.path.join(d, "SHA256SUMS"), "w").write(subprocess.run(
            ["sha256sum", "run.tcl", "cleo.bit", "cleo.ltx", "README.txt"], cwd=d, capture_output=True, text=True).stdout)
        if name == "damaged":
            open(os.path.join(d, "cleo.bit"), "a").write("x")
        if name == "missing":
            os.remove(os.path.join(d, "cleo.ltx"))
        if name == "again":
            os.makedirs(os.path.join(d, "results"))
            open(os.path.join(d, "results", "old"), "w").close()
        for c in "ab":
            p = os.path.join(d, "ila_" + c)
            check_csv(p + ".csv", words[c], c)
            open(p + ".vcd", "w").write("$date %s $end\n" % socket.gethostname())
        open(os.path.join(d, "vivado.log"), "w").write(
            "# Running On: %s, OS: Linux\n# Process ID: 4711\n# Command line: vivado -source run.tcl\nopen %s/x and %s/y by %s, cable Digilent/210276ABCDEF\n"
            % (socket.gethostname(), os.path.expanduser("~"), d, getpass.getuser()))
        s = STUB + ("set cleo_no_run 1\n" if name == "commands" else "") + "source run.tcl\n"
        if name == "commands":
            s += "cleo_say hello\ncleo_esc\ncleo_watch 1\nif {[catch {cleo_demo 99} e]} { puts $e }\n"
        open(os.path.join(d, "stub.tcl"), "w").write(s)
        before = set(os.listdir(d))
        r = subprocess.run(["tclsh", "stub.tcl"], cwd=d, capture_output=True, text=True, timeout=200, stdin=subprocess.DEVNULL,
                           env=dict(os.environ, **flags))
        t = r.stdout + r.stderr
        bad = ["missing: " + x for x in texts if x not in t] + (["exit code %d" % r.returncode] if r.returncode != code else [])
        bad += [x for x in t.splitlines() if "STAND-IN:" in x or "while executing" in x or "unexpected" in x]
        new = set(os.listdir(d)) - before
        exp = {"commands": set(), "toobig": {"results"}, "again": {"results.zip", "results_old_1"}}.get(name, {"results", "results.zip"})
        if new != exp:
            bad.append("new files: %s" % sorted(new))
        if "programmed" in t and want is None and name not in ("nostart", "noila", "nocore", "toobig", "commands"):
            bad.append("a board was programmed")
        z = os.path.join(d, "results.zip")
        if os.path.exists(z):
            bad += packed(name, z, want or 0)
        return name, bad, t

    two = "210276AAAAAA xc7a200t 210276BBBBBB xc7a200t 210319CCCCCC xc7a35t"
    none = "no xc7a200t found"
    jobs = [("good", {}, 0, N, ["demo 12 of 12", "armed before the first run", "rounds in 1 s, 0 failed", "not seen: remote run", "not heard: remote run", "the file to send back: "]),
            ("upwards", {"UPWARDS": "1"}, 0, N, []), ("gui", {"GUI": "1"}, 0, N, ["look at the small display", "please listen yourself"]),
            ("loss", {"LOSS": "1"}, 0, N, ["characters lost"]), ("again", {}, 0, N, ["are now results_old_1"]),
            ("restart", {"RESTART": "1"}, 0, N, ["started again"]),
            ("fail", {"BAD": "1"}, 1, N, ["CHECK FAILED at 0123, expected 0041, got 0042"]),
            ("liar", {"LIAR": "1"}, 1, N, ["the result register says FAIL, the text says PASS"]),
            ("firstbad", {"FIRST": "1"}, 1, N, ["CHECK FAILED at 0123"]), ("soakbad", {"SOAK": "1"}, 1, N, ["2 failed; round 2: "]),
            ("short15", {"SHORT15": "1"}, 2, N, ["D15 did not end within 2 minutes"]),
            ("early", {"EARLY": "1"}, 0, N, ["the self-test had started before the recorders were ready"]),
            ("hang", {"HANG": "1"}, 2, 3, ["demo 2 did not end", "the last it said: last words"]),
            ("unplugged", {"UNPLUGGED": "1"}, 2, 1, ["the connection to the FPGA is gone"]),
            ("toobig", {}, 2, None, ["more than the 0 MB"]),
            ("commands", {"GUI": "1"}, 0, None, ["hello", "numbers 0 to 12"]),
            ("nocable", {"CABLES": ""}, 2, None, [none + ": there is no JTAG cable"]),
            ("noserver", {"NOSERVER": "1"}, 2, None, ["hw_server does not start"]),
            ("deadport", {"DEADPORT": "1"}, 2, None, ["port 3121 of this machine is taken"]),
            ("busy", {"CABLES": "210276ABCDEF busy"}, 2, None, [none + ", but 1 of the cables cannot be opened"]),
            ("dark", {"CABLES": "210276ABCDEF off"}, 2, None, ["no FPGA answers", none]),
            ("wrong", {"CABLES": "210319ABCDEF xc7a100t"}, 2, None, ["210319ABCDEF  xc7a100t", none]),
            ("two", {"CABLES": two}, 2, None, ["2 boards with an xc7a200t found", "-tclargs 210276AAAAAA", "xc7a35t"]),
            ("maybe", {"CABLES": "210276ABCDEF xc7a200t 210276BBBBBB busy"}, 2, None, ["not sure that this is the right board"]),
            ("named", {"CABLES": two, "SERIAL": "210276BBBBBB"}, 0, N, ["programmed 210276BBBBBB"]),
            ("unknown", {"CABLES": two, "SERIAL": "210276DDDDDD"}, 2, None, ["no cable has the serial number 210276DDDDDD"]),
            ("nostart", {"NOSTART": "1"}, 2, None, ["programming failed"]), ("noila", {"NOILA": "1"}, 2, None, ["no ILA found"]),
            ("nocore", {"NOCORE": "1"}, 2, None, ["console over JTAG does not answer"]),
            ("damaged", {}, 2, None, ["cleo.bit is damaged"]), ("missing", {}, 2, None, ["cleo.ltx is missing"])]
    fails = 0
    with ThreadPoolExecutor(8) as ex:
        for name, bad, t in ex.map(one, jobs):
            print("%s run.tcl: %s" % ("FAIL" if bad else "PASS", name))
            if bad:
                fails += 1
                print("\n".join(["     " + str(x) for x in bad] + ["     | " + x for x in t.splitlines()[-25:]]))
    return fails


def main(cap):
    words = [int(x, 16) for x in open(cap).read().split()]
    with tempfile.TemporaryDirectory() as d:
        def chk(ws, limit=0):
            r = check_ila.check((check_csv(os.path.join(d, "x.csv"), ws), limit))
            return r[0], r[1] == check_ila.GOOD, r[2]
        end = words.pop()                                        # a sample of the time after the demo
        assert end >> 41 & 1
        r = chk(words + [end])
        assert r[1] and "covers the whole demo" in r[2], r
        r = chk(words)
        assert r[1] and "covers the first " in r[2], r
        r = check_ila.check((check_csv(os.path.join(d, "x.csv"), [words[0] & ~(1 << 40), end & ~(1 << 40)]), 0))
        assert r[1] == check_ila.UNUSED, r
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
        assert r[1] == check_ila.BAD and "cannot be read" in r[2], r
        print("PASS check_ila.py: covered part, unused Cleo, two demos, limit, planted errors, wrong file")
        log = "# Host        : somehost running\n# Process ID: 1\nread /home/someone/x\ncable Digilent/210276ABCDEF\n"
        s = redact.clean(log)
        assert not any(x in s for x in ("somehost", "someone", "210276")), s
        print("PASS redact.py")
        n = next((i for i, w in enumerate(words) if i > 200 and w >> 40 & 1), 200)
        bad = board(d, {"a": words[:n + 300] + [words[n + 299] + (1 << 48) | 1 << 41], "b": words[:n + 200]})
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
