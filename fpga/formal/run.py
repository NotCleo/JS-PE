# SPDX-License-Identifier: Apache-2.0
# Proof that the block-RAM stand-in equals IHP's model of the SRAM macro, with a planted error that must be found.
# The IHP file is taken from test/ihp_sram as it is; only a read-only observation port is added for the proof.
import os
import subprocess
import sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def patch(s, pairs):
    for a, b in pairs:
        assert s.count(a) == 1, (s.count(a), a)
        s = s.replace(a, b)
    return s


def main(out):
    os.makedirs(out, exist_ok=True)
    ihp = open(os.path.join(R, "test", "ihp_sram", "RM_IHPSG13_1P_core_behavioral_bm_bist.v")).read()
    ihp = patch(ihp, [("bm_bist (A_ADDR,", "bm_bist (fv_a, fv_w, A_ADDR,"),
                      ("reg [P_DATA_WIDTH-1:0]    dr_r;", "reg [P_DATA_WIDTH-1:0]    dr_r;\ninput wire [P_ADDR_WIDTH-1:0]"
                       " fv_a;\noutput wire [P_DATA_WIDTH-1:0] fv_w;\nassign fv_w = memory[fv_a];")])
    bram = open(os.path.join(R, "fpga", "rtl", "cleo_sram_bram.v")).read()
    bad = patch(bram, [("if (A_WEN) mem[A_ADDR]", "if (A_WEN) mem[A_ADDR ^ {8'd0, A_DIN == 16'h1234}]")])
    fv = open(os.path.join(R, "fpga", "formal", "fv_sram_eq.v")).read()
    ok = True
    for task, mode, mem, want in (("prove", "prove", bram, "PASS"), ("cover", "cover", bram, "PASS"),
                                  ("planted", "prove", bad, "FAIL")):
        d = os.path.join(out, task + "_src")
        os.makedirs(d, exist_ok=True)
        for n, s in (("ihp.v", ihp), ("mem.v", mem), ("fv.v", fv)):
            open(os.path.join(d, n), "w").write(s)
        sby = os.path.join(out, task + ".sby")
        open(sby, "w").write("[options]\nmode %s\ndepth 6\n[engines]\nsmtbmc yices\n[script]\nread -formal ihp.v mem.v\n"
                             "read -formal -sv fv.v\nprep -top fv_sram_eq\nflatten\nopt\n[files]\n%s\n"
                             % (mode, "\n".join(os.path.join(os.path.abspath(d), n) for n in ("ihp.v", "mem.v", "fv.v"))))
        r = subprocess.run(["sby", "-f", task + ".sby"], cwd=out, capture_output=True, text=True)
        got = "PASS" if "DONE (PASS" in r.stdout else "FAIL" if "DONE (FAIL" in r.stdout else "ERROR"
        print("sram %s: %s%s" % (task, got, "" if got == want else ", expected " + want))
        if got != want:
            ok = False
            print(r.stdout[-2000:])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(os.path.abspath(sys.argv[1])))
