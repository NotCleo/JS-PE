# SPDX-License-Identifier: Apache-2.0
# The simulations of the FPGA prototype: the wrapper alone, both boards together in every demo and with wiring faults and
# disturbances, and a replay of every capture in the reference simulator.
# usage: run.py <build dir> [-j jobs] [--shard k/n] [case ...]; --list prints the cases; exit code 1 on a failure
import glob
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(R, "fpga", "tools"))
from gen_rom import demos                                        # noqa: E402

LIMIT = 1800                                                     # seconds for one simulation
P, F, S = "PASS", "FAIL", "SKIP"
# name: (plusargs, verdicts of board A in order, verdict lines of board B, text that must appear, captures)
CASES = {
    "core": None,
    "d0": ("+demo=0", [(0, P)], [(0, P)], [], "ab"),
    "d0_real": ("+demo=0 real", [(0, P)], [(0, P)], [], ""),     # board link and delays as on the boards
    "d0_slow": ("+demo=0 slow", [(0, P)], [(0, P)], [], ""),     # as real, and wires that rise in 1 us with spikes
    "d6_slow": ("+demo=6 +skip0 slow", [(6, P)], [(6, P)], ["26.5 C"], "ab"),
    "d7_slow": ("+demo=7 +skip0 slow", [(7, P)], [(7, P)], [], "ab"),
    "d9_slow": ("+demo=9 +skip0 +kbd slow", [(9, P)], [(9, P)], [], "b"),
    "d0_open3": ("+demo=0 +open=3", [(0, F)], [(0, P)], ["JA4  SDA           FAIL", "but board A reports FAIL"], ""),
    "d0_open9": ("+demo=0 +open=9", [(0, F)], [(0, P)], ["JB2  SWDIO         FAIL"], ""),
    "d0_swap": ("+demo=0 +swap", [(0, F)], [(0, P)], ["JA7  CS            FAIL", "JA8  MOSI          FAIL"], ""),
    "d1": ("+demo=1 +skip0", [(1, P)], [(1, P)], ["  Hi"], "ab"),
    "d2": ("+demo=2 +skip0", [(2, P)], [(2, P)], ["DPIDR reads 0C001001", "20000000: CLEO"], "ab"),
    "d3": ("+demo=3 +skip0", [(3, P)], [(3, P)], ["UART, SPI, I2C and Joybus partners"], "ab"),
    "d3_slow": ("+demo=3 +skip0 slow", [(3, P)], [(3, P)], [], "ab"),
    "d4": ("+demo=4 +skip0", [(4, P)], [(4, P)], ["OLED 0 |HELLO FROM CLEO |", "OLED 1 |SPI AT 6.25 MHZ |"], "b"),
    "d5": ("+demo=5 +skip0", [(5, P)], [(5, P)], [], "ab"),
    "d6": ("+demo=6 +skip0", [(6, P)], [(6, P)], ["ADAU1761 at 3B", "26.5 C"], "ab"),
    "d7": ("+demo=7 +skip0", [(7, P)], [(7, P)], ["bus freed by the recovery step"], "ab"),
    "d8": ("+demo=8 +skip0", [(8, P)], [(8, P)], ["took all 20 settings"], "b"),
    "d9": ("+demo=9 +skip0", [(9, S)], [(9, S)], ["no keyboard answers"], "b"),
    "d9_kbd": ("+demo=9 +skip0 +kbd", [(9, P)], [(9, P)], ["OLED 3 |CLEO"], "b"),
    "d10": ("+demo=10 +skip0", [(10, P)], [(10, P)], ["ID 001C C915"], "b"),
    "d11": ("+demo=11 +skip0", [(11, S)], [(11, S)], ["no card answers"], "b"),
    "d11_card": ("+demo=11 +skip0 +card", [(11, P)], [(11, P)], ["CRC-16 good"], "b"),
    "chsw": ("+demo=5 +skip0 +chsw", [(1, P)], [(1, P)], [], ""),
    "rstb": ("+demo=1 +skip0 +rstb", [(1, P)], [(1, P)], ["A   stopped"], ""),
    "cut": ("+demo=5 +skip0 +cut", [(0, P), (5, P)], [(0, P), (5, P)],
            ["CUT: drivers on 0000000000 0000000000, link 0 0"], ""),
    "d15": ("+demo=15 +limit=300", None, None, [], ""),
}


REAL = ["PEER_BIT=128", "PEER_WD=250000"]


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def build(out):
    src = [os.path.join(R, "src", v) for v in re.findall(r'^\s+- "(\w+\.v)"', open(os.path.join(R, "info.yaml")).read(), re.M)
           if not v.startswith("RM_IHPSG13")]
    v = sorted(glob.glob(os.path.join(R, "fpga", "rtl", "*.v"))) + sorted(glob.glob(os.path.join(R, "fpga", "sim", "*.v")))
    for d, top, sim, par in (("sim", "tb_two_boards", ["--sim"], []), ("sim", "tb_core", ["--sim"], []),
                             ("real", "tb_two_boards", [], REAL), ("slow", "tb_two_boards", [], REAL)):
        o = os.path.join(out, d)
        r = sh([sys.executable, os.path.join(R, "fpga", "tools", "gen_rom.py"), o] + sim)
        if r.returncode:
            sys.exit(r.stdout + r.stderr)
        r = sh(["iverilog", "-g2012", "-DSIM"] + ["-DSLOW_PULL"] * (d == "slow") + ["-I" + os.path.join(R, "src"), "-o", os.path.join(o, top + ".vvp"), "-s", top]
               + ["-P%s.%s" % (top, x) for x in par] + v + src)
        if r.returncode:
            sys.exit(r.stdout + r.stderr)


def verdicts(text, board):
    # "[D05] PASS" at the end of a demo; board B's lines are indented
    return [(int(a), b) for a, b in re.findall(r"^%s \[D(\d\d)\] (PASS|FAIL|SKIP)$" % (" +B" if board == "b" else "A"), text, re.M)]


def tone(path):
    # the codec's samples: 48 samples per period, by zero crossings, then the line input (a ramp) through Cleo
    s = [int(x) for x in open(path).read().split()]
    ramp = next((i for i in range(len(s) - 20) if all(s[k + 1] - s[k] == 2 for k in range(i, i + 20))), None)
    if ramp is None:
        return "the line input does not come back"
    s = s[:ramp]
    x = [i for i, (a, b) in enumerate(zip(s, s[1:])) if (a < 0) != (b < 0)]
    if len(x) < 2 or max(s) < 4000:
        return "no tone in %d samples" % len(s)
    half = (x[-1] - x[0]) / (len(x) - 1)                         # 24 samples of 48.83 kHz are 1,017 Hz
    return "" if abs(half - 24) * (len(x) - 1) <= 1 else "half a period is %.1f samples, expected 24" % half


def one(out, name):
    t = time.time()
    c = CASES[name]
    if c is None:
        r = sh(["vvp", "tb_core.vvp"], cwd=os.path.join(out, "sim"), timeout=LIMIT)
        bad = [x for x in r.stdout.splitlines() if x.startswith("FAIL")]
        n = r.stdout.count("\nok ") + r.stdout.startswith("ok ")
        if "\n0 checks failed" not in r.stdout:
            bad.append("no result line")
        return name, bad, "%d checks" % n, time.time() - t, r.stdout
    d = os.path.join(out, "res", name)
    os.makedirs(d, exist_ok=True)
    args = c[0].split()
    where = args[-1] if args[-1] in ("real", "slow") else "sim"
    with open(os.path.join(d, "log"), "w") as f:
        try:
            subprocess.run(["vvp", "tb_two_boards.vvp", "+dir=" + os.path.abspath(d)] + [a for a in args if a != where],
                           cwd=os.path.join(out, where), stdout=f, stderr=subprocess.STDOUT, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            f.write("more than %d s\n" % LIMIT)
    text = open(os.path.join(d, "log")).read()
    bad, note = [], ""
    a, b = verdicts(text, "a"), verdicts(text, "b")
    want_a, want_b = c[1], c[2]
    if name == "d15":
        want_a = want_b = [(k, S if k in (9, 11) else P) for k in sorted(demos.DEMOS)]
    if a != want_a:
        bad.append("board A: %s, expected %s" % (a, want_a))
    if b != want_b:
        bad.append("board B: %s, expected %s" % (b, want_b))
    bad += ["missing: " + x for x in c[3] if x not in text]
    m = re.search(r"END at (\d+) us, (\d+) clashes", text)
    if not m:
        bad.append("no end")
    elif m[2] != "0":
        bad.append(m[2] + " clashes on the wires")
    if name == "d8":
        bad += [x for x in [tone(os.path.join(d, "audio.txt"))] if x]
    for x in c[4]:
        r = sh([sys.executable, os.path.join(R, "fpga", "tools", "check_ila.py"), os.path.join(d, x + ".hex")])
        if r.returncode:
            bad.append(r.stdout.strip() or r.stderr[-300:])
        else:
            k = re.search(r"in (\d+) clocks", r.stdout)
            note += " replay %s: %s clocks equal" % (x.upper(), k[1])
    return name, bad, note.strip(), time.time() - t, text


def main(argv):
    if "--list" in argv:
        print(" ".join(CASES))
        return 0
    jobs, shard = 4, None
    for o in ("-j", "--shard"):
        if o in argv:
            k = argv.index(o)
            v = argv[k + 1]
            del argv[k:k + 2]
            if o == "-j":
                jobs = int(v)
            else:
                shard = tuple(map(int, v.split("/")))
    out = os.path.abspath(argv[0])
    names = argv[1:] or list(CASES)
    if shard:
        names = names[shard[0]::shard[1]]
    os.makedirs(out, exist_ok=True)
    build(out)
    fails = 0
    with ThreadPoolExecutor(jobs) as ex:
        for f in as_completed([ex.submit(one, out, n) for n in names]):
            name, bad, note, dt, text = f.result()
            print("%s %-9s %4d s  %s" % ("FAIL" if bad else "PASS", name, dt, note), flush=True)
            for x in bad:
                print("     " + x)
            if bad:
                fails += 1
                print("\n".join("     | " + x for x in text.splitlines()[-25:]))
    print("%d of %d cases passed" % (len(names) - fails, len(names)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
