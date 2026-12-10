#!/usr/bin/env python3
# make equiv: sequential equivalence of src/ at REF (gold) vs working src/ (gate, formal/equiv_ties.txt nets tied).
# Both sides flattened, SRAM macro everted to shared ports. (1) yosys equiv_make/simple/induct: unbounded, matched-name
# registers. (2) SBY miter bmc from reset, all flops zero-init (formal/equiv.sby). usage: equiv.py [REF] [GATE_DIR]
import os, re, shutil, subprocess, sys, tarfile, io, time

REF = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else "dc6012e"
GATE = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else "src"
B = "build/equiv"
SRAM = "RM_IHPSG13_1P_512x16_c2_bm_bist"
SRAM_PORTS = ["A_CLK", "A_MEN", "A_WEN", "A_REN", "A_ADDR", "A_DIN", "A_DLY", "A_DOUT", "A_BM", "A_BIST_CLK",
              "A_BIST_EN", "A_BIST_MEN", "A_BIST_WEN", "A_BIST_REN", "A_BIST_ADDR", "A_BIST_DIN", "A_BIST_BM"]


def sources(info):
    m = re.search(r"source_files:\s*\n((?:\s+-\s*\"[^\"]+\"\s*\n)+)", info)
    return re.findall(r"\"([^\"]+)\"", m.group(1))


def ties():
    out = []
    for ln in open("formal/equiv_ties.txt"):
        ln = ln.split("#", 1)[0].split()
        if ln:
            out.append((ln[0], ln[1] if len(ln) > 1 else "1'b0"))
    return out


def prep(name, d, files, tie):
    s = [f"read_verilog -sv -I{d} " + " ".join(f"{d}/{f}" for f in files),
         "hierarchy -check -top tt_um_notcleo_jspe", "proc", "flatten", "opt_clean"]   # merge aliases first:
    s += [f"connect -set \\{n} {v}" for n, v in tie]                     # a tie on an alias name is lost
    s += ["memory", "opt_clean", f"expose -evert t:{SRAM}"]
    s += ["cd tt_um_notcleo_jspe"] + [f"rename \\u_mem.u_sram.{p} sram_{p}" for p in SRAM_PORTS]
    s += ["cd ..", "opt_clean", f"rename tt_um_notcleo_jspe {name}", f"write_rtlil {B}/{name}.il"]
    return s


def yosys(script, log):
    open(f"{B}/{log}.ys", "w").write("\n".join(script) + "\n")
    r = subprocess.run(["yosys", "-l", f"{B}/{log}.log", "-q", "-s", f"{B}/{log}.ys"], capture_output=True, text=True)
    return r.returncode == 0


def tail(log, pat=r"ERROR|Unproven|Found \d+ unproven"):
    return list(dict.fromkeys(l.strip() for l in open(f"{B}/{log}.log") if re.search(pat, l)))[:8]


def main():
    shutil.rmtree(B, ignore_errors=True)
    os.makedirs(f"{B}/gold")
    t0 = time.time()
    tar = subprocess.run(["git", "archive", REF, "src", "info.yaml"], capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(f"{B}/gold", filter="data")
    gold_files = sources(open(f"{B}/gold/info.yaml").read())
    gate_files = sources(open("info.yaml").read())
    tie = ties()
    if not yosys(prep("gold", f"{B}/gold/src", gold_files, []) + ["design -reset"] +
                 prep("gate", GATE, gate_files, tie), "prep"):
        print("equiv: prep FAILED", *tail("prep"), sep="\n  ")
        return 1
    il = open(f"{B}/gate.il").read()
    # a tie whose wire survived must still hold; yosys 0.33 writes "wire $pub@N  # \\n", newer "wire width W \\n"
    kept = [(n, v) for n, v in tie if re.search(r"^\s*wire\b.*\s\\" + re.escape(n) + "$", il, re.M)]
    if kept and not yosys([f"read_rtlil {B}/gate.il"] + [f"sat -prove {n} {v} -seq 1 -set-init-zero -verify"
                                                          for n, v in kept], "ties"):
        print("equiv: tie check FAILED", *tail("ties", r"ERROR|FAIL"), sep="\n  ")
        return 1
    print(f"equiv: gold {REF} ({len(gold_files)} files), gate {GATE} ({len(gate_files)}), ties {len(tie)} ({len(kept)} proven to hold)")
    ok = yosys([f"read_rtlil {B}/gold.il", f"read_rtlil {B}/gate.il", "equiv_make gold gate equiv",
                "hierarchy -top equiv", "equiv_simple -seq 5", "equiv_induct -seq 5",
                f"tee -o {B}/status.txt equiv_status", "equiv_status -assert"], "induct")
    st = open(f"{B}/status.txt").read() if os.path.exists(f"{B}/status.txt") else ""
    m = re.search(r"Found (\d+) \$equiv cells", st)
    n = m.group(1) if m else "?"
    print(f"  induct: {'PROVEN' if ok else 'NOT PROVEN'} ({n} $equiv cells, equiv_simple -seq 5 + equiv_induct)")
    if not ok:
        print(*tail("induct", r"ERROR|Unproven \$equiv"), sep="\n    ")
    if not yosys([f"read_rtlil {B}/gold.il", f"read_rtlil {B}/gate.il", "splitcells", "opt_clean",
                  "zinit -all gold gate",                       # split: a tie may make some Q bits of a flop constant
                  "miter -equiv -flatten -make_assert gold gate miter", "hierarchy -top miter",
                  f"write_rtlil {B}/miter.il"], "miter"):
        print("  miter: FAILED", *tail("miter"), sep="\n    ")
        return 1
    r = subprocess.run(["sby", "-f", "--prefix", f"../{B}/bmc", "equiv.sby"], cwd="formal", capture_output=True, text=True)
    open(f"{B}/bmc.log", "w").write(r.stdout + r.stderr)
    depth = re.search(r"depth (\d+)", open("formal/equiv.sby").read()).group(1)
    st = "PASS" if "DONE (PASS" in r.stdout else ("FAIL" if "DONE (FAIL" in r.stdout else "ERROR")
    print(f"  bmc: {st} (depth {depth} from reset, zero-init)")
    if st != "PASS":
        print(*[l.split("] ", 1)[-1] for l in r.stdout.splitlines() if re.search(r"Assert failed|ERROR", l)][:6],
              sep="\n    ")
    print(f"  {time.time() - t0:.0f} s, logs {B}/")
    return 0 if ok and st == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
