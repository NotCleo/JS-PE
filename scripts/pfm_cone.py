# make cone: with MODE pfm = 1 the engine's memory request (req, we, addr, wdata) depends on no input but rst (prefetch.md 5)
import os
import subprocess
import sys
import tempfile

SRC = ["jspe_engine.v", "jspe_seq.v", "jspe_pfsel.v", "jspe_alu.v", "jspe_timer.v", "jspe_shift.v", "jspe_epins.v"]
FF = "$dff,$sdff,$adff,$dffe,$sdffe,$sdffce,$aldff,$adffe,$dffsr"


def cone(pfm, sigs="w:req w:we w:addr w:wdata %u %u %u", top="jspe_engine"):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "cone.txt")
        script = ["read_verilog -I src " + " ".join("src/" + f for f in SRC), "hierarchy -top " + top, "proc",
                  "flatten", "opt_clean"] + (["connect -set pfm 1'b1"] if pfm else []) + [
                  "opt -full", "opt_clean", "tee -q -o %s select -list %s %%ci*:-%s i:* %%i" % (out, sigs, FF)]
        subprocess.run(["yosys", "-q", "-p", "; ".join(script)], check=True)
        return {l.strip().split("/")[-1] for l in open(out) if l.strip()} - {"req", "we", "addr", "wdata"}


def main():
    # the pfm = 1 request (*_p, before the jspe_pfsel mux) must exclude pfm, pins and flags structurally, pfm left free:
    # STA case analysis can then cut every pfm = 0 path at the mux S pin in the flattened netlist (D435)
    side = cone(False, "w:req_p w:we_p w:addr_p %u %u", "jspe_seq")
    print("cone: pfm = 1 request side inputs %s" % sorted(side))
    if side & {"pfm", "lv", "lvl", "sig", "rise", "fall", "tick", "tock", "mis", "hrx", "htx"}:
        print("cone: FAIL")
        return 1
    on, off = cone(True), cone(False)
    print("cone: pfm = 1 inputs %s; pfm free inputs %s" % (sorted(on), sorted(off)))
    if on != {"rst"} or not {"lvl", "sig"} <= off:
        print("cone: FAIL")
        return 1
    print("cone: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
