# SPDX-License-Identifier: Apache-2.0
# Tests of the scripts around the boards, without Vivado: board.tcl against a stand-in for the hardware commands,
# check_ila.py on a CSV in Vivado's layout and with planted errors, redact.py on a made-up log.
# usage: test_tools.py <capture.hex of a simulation>
import os
import subprocess
import sys
import tempfile

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(R, "tools"))
import check_ila                                                 # noqa: E402
import redact                                                    # noqa: E402

STUB = r'''
set TEST 1
proc noise {args} {}
foreach p {open_hw_manager connect_hw_server open_hw_target close_hw_target current_hw_device refresh_hw_device
           program_hw_devices set_property run_hw_ila wait_on_hw_ila} { interp alias {} $p {} noise }
set now ""
proc current_hw_target {t} { set ::now $t }
proc get_hw_targets {args} { return {localhost:3121/xilinx_tcf/Digilent/AAA localhost:3121/xilinx_tcf/Digilent/BBB} }
proc get_hw_devices {args} { if {[string match *AAA $::now]} { return xc7a200t_0 } else { return xc7a100t_0 } }
proc get_property {p d} { return [expr {$p eq "PART" ? [string range $d 0 end-2] : 1}] }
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
        assert sorted(os.listdir(d + "/out")) == ["d%02d_b.csv" % demo, "d%02d_b.vcd" % demo], os.listdir(d + "/out")
        t = tcl(d, good, "program a %s ZZZ" % d)
        assert "0 cables fit" in t, t
        print("PASS board.tcl: list, program, record, wrong serial")

    s = "# Process ID: 77\n# Log file: /home/someone/x/a.log\n| Host         : box running 64-bit\nWNS 0.5\n" \
        "read /home/someone/x/src/a.v\nlocalhost:3121/xilinx_tcf/Digilent/210319ABCDEFA\n"
    t = redact.clean(s)
    assert "someone" not in t and "box" not in t and "77" not in t and "210319" not in t and "WNS 0.5" in t, t
    print("PASS redact")


if __name__ == "__main__":
    main(sys.argv[1])
