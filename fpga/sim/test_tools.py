# SPDX-License-Identifier: Apache-2.0
# Tests of the scripts around the boards, without Vivado: board.tcl against a stand-in for the hardware commands,
# run.sh with a stand-in for Vivado, check_ila.py on a CSV in Vivado's layout and with planted errors, redact.py on a made-up log.
# usage: test_tools.py <capture.hex of a simulation>
import os
import shutil
import socket
import subprocess
import sys
import tempfile

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(R, "tools"))
import check_ila                                                 # noqa: E402
import redact                                                    # noqa: E402

STUB = r'''
set TEST 1
set PAUSE 10
proc noise {args} {}
foreach p {open_hw_manager connect_hw_server open_hw_target close_hw_target current_hw_device refresh_hw_device
           program_hw_devices set_property run_hw_ila wait_on_hw_ila} { interp alias {} $p {} noise }
set now ""
proc current_hw_target {t} { set ::now $t }
proc get_hw_targets {args} { return {localhost:3121/xilinx_tcf/Digilent/AAA localhost:3121/xilinx_tcf/Digilent/BBB} }
proc get_hw_devices {args} { if {[string match *AAA $::now]} { return xc7a200t_0 } else { return xc7a100t_0 } }
proc get_property {p d} { return [expr {$p eq "PART" ? [string range $d 0 end-2] : 1}] }
set opens 0
if {[info exists ::env(BUSY)]} {                                  # the first BUSY looks find every cable busy
  proc open_hw_target {args} { incr ::opens; if {$::opens <= $::env(BUSY) && $args eq ""} { error "ERROR: in use by another program" } }
  proc get_property {p d} {
    if {$p eq "IS_OPENED"} { return [expr {$::opens > $::env(BUSY)}] }
    return [expr {$p eq "PART" ? [string range $d 0 end-2] : 1}]
  }
}
if {[info exists ::env(NOSTART)]} {                               # the board of this kind does not start
  proc program_hw_devices {d} { if {[string match $::env(NOSTART) $d]} { error "End of startup status: LOW" } }
}
if {[info exists ::env(DARK)]} {                                  # programmed, but DONE stays 0
  proc get_property {p d} { return [expr {$p eq "PART" ? [string range $d 0 end-2] : [string match *DONE* $p] ? 0 : 1}] }
}
proc get_hw_ilas {args} { return hw_ila_1 }
proc get_hw_probes {args} { return p }
set saves 0
proc upload_hw_ila_data {args} { if {[incr ::saves] > 2} { error "stub: enough" }; return data }
proc write_hw_ila_data {args} {
  if {[lsearch $args -csv_file] >= 0} { file copy -force $::csv [lindex $args end-1] } else { close [open [lindex $args end-1] w] }
}
'''


def tcl(d, csv, args):
    s = 'set csv {%s}\n%s\nsource {%s}\nif {[catch {main {%s}} e]} { puts "ERROR $e" }\n' % (
        csv, STUB, os.path.join(R, "vivado", "board.tcl"), args)
    return subprocess.run(["tclsh"], input=s, capture_output=True, text=True, cwd=d).stdout


def run_sh(top, csv, demo):
    d = os.path.join(top, "fpga")
    shutil.copytree(R, d, ignore=shutil.ignore_patterns("bits", "captures", "constr", "rtl", "sim", "formal"))
    for n in ("bin", "bits", "ports"):
        os.mkdir(os.path.join(d, n))
    for n in ("arty.bit", "arty.ltx", "nexys_video.bit", "nexys_video.ltx"):
        with open(os.path.join(d, "bits", n), "w") as f:
            f.write(n)
    with open(d + "/SHA256SUMS", "w") as f:
        f.write(subprocess.run("sha256sum *", shell=True, cwd=d + "/bits", capture_output=True, text=True).stdout)
    for n in ("usb-Digilent_Digilent_USB_Device_AAA-if01-port0", "usb-Digilent_Digilent_USB_Device_BBB-if01-port0",
              "usb-FTDI_FT232R_USB_UART_X-if00-port0"):
        open(os.path.join(d, "ports", n), "w").close()
    # stands for vivado -mode batch -nojournal -log <log> -source <script> -tclargs <arguments>
    with open(d + "/bin/vivado_lab", "w") as f:
        f.write('#!/bin/bash\nlog=$5; src=$7; shift 8\n{ cat "%s/stub.tcl"; echo "source {$src}"; echo "if {[catch {main {$*}} e]} {"\n'
                'echo \'puts [expr {[string match ERROR* $e] ? $e : "ERROR: $e"}]; exit 1 }\'; } | tclsh 2>&1 | tee "$log"\n'
                'exit ${PIPESTATUS[1]}\n' % d)
    with open(d + "/stub.tcl", "w") as f:
        f.write("set csv {%s}\n%s" % (csv, STUB))
    os.chmod(d + "/bin/vivado_lab", 0o755)
    srv = socket.socket()                                        # where hw_server would listen
    srv.bind(("localhost", 0))
    srv.listen(50)

    def run(*a, **e):
        env = dict(os.environ, PATH=d + "/bin:" + os.environ["PATH"], HW_PORT=str(srv.getsockname()[1]), SERIAL_DIR=d + "/ports", **e)
        r = subprocess.run(["bash", d + "/run.sh", *a], capture_output=True, text=True, env=env, timeout=60)
        return r.returncode, r.stdout + r.stderr

    c, t = run("list")
    assert c == 0 and "CONSOLE A  %s/ports/usb-Digilent_Digilent_USB_Device_BBB" % d in t and "FT232R" in t, t
    c, t = run("program")
    assert c == 0 and t.count("PROGRAMMED DONE=1") == 2 and "Both boards" in t, t
    c, t = run("program", BUSY="3")                              # busy at first, then free
    assert c == 0 and "looking again" in t and t.count("PROGRAMMED DONE=1") == 2, t
    c, t = run("program", BUSY="999")
    assert c == 1 and "in use by another program" in t and "BOARD B" not in t, t
    c, t = run("program", NOSTART="xc7a100t*")
    assert c == 1 and "ERROR: End of startup status: LOW" in t and "board B was left alone" in t and "BOARD B" not in t, t
    c, t = run("program", NOSTART="xc7a200t*")
    assert c == 1 and t.count("PROGRAMMED DONE=1") == 1 and "board B was not programmed" in t, t
    c, t = run("program", DARK="1")
    assert c == 1 and "PROGRAMMED DONE=0" in t and "BOARD B" not in t, t
    c, t = run("program", "BBB", "WRONG")
    assert c == 1 and "BOARD A" in t and "0 cables fit" in t, t
    c, t = run("record", "BBB", "AAA")                           # the stand-in ends after two captures per board
    assert t.index("READY board A") < t.index("BOARD B") and t.count("SAVED") == 4, t
    assert "d%02d_a_2.csv" % demo in os.listdir(d + "/captures"), os.listdir(d + "/captures")
    c, t = run("record", "WRONG", "AAA")
    assert c == 1 and "board A does not record" in t and "BOARD B" not in t, t
    os.remove(d + "/bits/arty.ltx")
    c, t = run("program")
    assert c == 1 and "missing or damaged" in t and "BOARD" not in t, t

    cap = d + "/captures"
    with open(cap + "/notes.txt", "w") as f:
        f.write("read /home/someone/x\n")
    open(cap + "/big.mp4", "w").close()
    c, t = run("pack")
    assert c == 0 and "NOTE left out" in t and "NOTE no capture" in t and "send: " in t, t
    t = subprocess.run(["tar", "-tzf", d + "/cleo_fpga_results.tgz"], capture_output=True, text=True).stdout
    assert "notes.txt" in t and "big.mp4" not in t, t
    assert "someone" not in open(cap + "/notes.txt").read()
    os.mkdir(cap + "/photos")
    open(cap + "/photos/wiring_A.jpg", "w").close()
    with open(d + "/bin/exiftool", "w") as f:
        f.write('#!/bin/bash\necho "$*" > "%s/exif.txt"\n' % d)
    os.chmod(d + "/bin/exiftool", 0o755)
    c, t = run("pack")
    assert c == 0 and "-all=" in open(d + "/exif.txt").read() and "wiring_A.jpg" in open(d + "/exif.txt").read(), t
    print("PASS run.sh: list, busy cable, board that fails, DONE=0, record, damaged file, pack")


def main(cap):
    words = open(cap).read().split()
    with tempfile.TemporaryDirectory() as d:
        def path(n, ws):
            p = os.path.join(d, n)
            with open(p, "w") as f:
                f.write("Sample in Buffer,Sample in Window,TRIGGER,u_core/ila_data[79:0],u_core/ila_trig,u_core/ila_valid\n"
                        "Radix - UNSIGNED,UNSIGNED,UNSIGNED,HEX,HEX,HEX\n")
                f.writelines("%d,%d,%d,%s,%d,1\n" % (i, i, i == 0, w, i == 0) for i, w in enumerate(ws))
            return p
        end = "%020x" % (int(words[-1], 16) + (1 << 48) | 1 << 41)    # fill samples follow the demo
        good = path("good.csv", words + [end])
        r = check_ila.check(good)
        assert r[1], r
        two = check_ila.check(path("two.csv", words[:500] + words))          # the buffer of a stopped demo and the next
        assert two[1] and "500 samples" in two[2], two
        k = len(words) // 2
        for bit in (16, 24, 32, 0):                              # an output bit, or an input bit that Cleo reacts to
            ws = list(words)
            for i in range(k, len(ws) if bit == 0 else k + 1):
                ws[i] = "%020x" % (int(ws[i], 16) ^ 1 << (3 if bit == 0 else bit))
            assert not check_ila.check(path("bad.csv", ws))[1], "planted error in bit %d not found" % bit
        print("PASS check_ila: CSV read, 4 planted errors found")

        for n in ("arty", "nexys_video"):
            for e in ("bit", "ltx"):
                open(os.path.join(d, n + "." + e), "w").close()
        demo = check_ila.fields(int(words[0], 16))[1]
        t = tcl(d, good, "list")
        assert "CABLE AAA  xc7a200t" in t and "CABLE BBB  xc7a100t" in t, t
        t = tcl(d, good, "program a " + d)
        assert "BOARD A arty, cable BBB" in t and "PROGRAMMED DONE=1" in t, t
        t = tcl(d, good, "record b %s %s/out" % (d, d))
        assert "BOARD B nexys_video, cable AAA" in t and t.count("SAVED") == 2 and "stub: enough" in t, t
        assert sorted(os.listdir(d + "/out")) == ["d%02d_b%s" % (demo, x) for x in (".csv", ".vcd", "_2.csv", "_2.vcd")], \
            os.listdir(d + "/out")                               # the second run does not replace the first
        t = tcl(d, good, "program a %s ZZZ" % d)
        assert "0 cables fit" in t and "no cable" in t, t
        print("PASS board.tcl: list, program, record, no overwriting, wrong serial")
        run_sh(d, good, demo)

    s = "# Process ID: 77\n# Log file: /home/someone/x/a.log\n| Host         : box running 64-bit\nWNS 0.5\n" \
        "read /home/someone/x/src/a.v\nlocalhost:3121/xilinx_tcf/Digilent/210319ABCDEFA\n"
    t = redact.clean(s)
    assert "someone" not in t and "box" not in t and "77" not in t and "210319" not in t and "WNS 0.5" in t, t
    print("PASS redact")


if __name__ == "__main__":
    main(sys.argv[1])
