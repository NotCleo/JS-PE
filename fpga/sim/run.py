# SPDX-License-Identifier: Apache-2.0
# The simulations of the FPGA prototype: the whole block design with models of the board's parts in every demo and with
# disturbances, and a replay of the captures in the reference simulator.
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

LIMIT = 5400                                                     # seconds for one simulation
P, F, S = "PASS", "FAIL", "SKIP"
B = "    B "
# name: (plusargs, verdicts in order, text that must appear, captures to replay)
CASES = {
    "d0": ("+demo=0", [(0, P)], ["OLED 1 |D00 SELF-TEST   |", "OLED 2 |PASS", B + "  audio codec ADAU1761 answers",
                                 B + "  Ethernet PHY RTL8211E answers", "Cleo A answers with ID 4A10"], "ab"),
    "d0_real": ("+demo=0 real", [(0, P)], [], ""),               # the link between the hosts as slow as in the FPGA
    "d0_phase": ("+demo=0 phase", [(0, P)], [], ""),             # the same with other frame times, so that the phases differ
    "d1": ("+demo=1", [(1, P)], ["  Hi"], "ab"),
    "d1_btn": ("+demo=1 +btn +uart", [(1, P)], ["  Hi"], ""),    # switches, BTNC and the USB-UART instead of JTAG
    "d2": ("+demo=2", [(2, P)], ["DPIDR reads 0C001001", "20000000: CLEO"], "ab"),
    "d3": ("+demo=3", [(3, P)], ["UART, SPI, I2C and Joybus partners"], "ab"),
    "d4": ("+demo=4", [(4, P)], ["OLED 0 |HELLO FROM CLEO |", "OLED 1 |SPI AT 6.25 MHZ |"], "b"),
    "d5": ("+demo=5", [(5, P)], ["8 rounds"], "ab"),
    "d6": ("+demo=6", [(6, P)], ["ADAU1761 at 3B", "26.5 C"], "ab"),
    "d7": ("+demo=7", [(7, P)], ["bus freed by the recovery step"], "ab"),
    "d8": ("+demo=8", [(8, P)], ["took all 20 settings"], "b"),
    "d9": ("+demo=9", [(9, S)], ["no keyboard answers"], "b"),
    "d9_kbd": ("+demo=9 +kbd", [(9, P)], ["OLED 3 |CLEO", "keyboard ID AB 83"], "b"),
    "d10": ("+demo=10", [(10, P)], ["ID 001C C915"], "b"),
    "d11": ("+demo=11", [(11, S)], ["no card answers"], "b"),
    "d11_card": ("+demo=11 +card", [(11, P)], ["CRC-16 good"], "b"),
    "none": ("+demo=13 +nodemo", [], ["There is no demo with this number"], ""),
    "chg": ("+demo=5 +chg", [(1, P)], ["stopped"], ""),
    "rst": ("+demo=5 +rst", [(0, P)], [], ""),
    "unlock": ("+demo=5 +unlock", [(0, P)], ["UNLOCK: reset 0 0"], ""),
    "cut": ("+demo=5 +cut", [(0, P)], ["CUT: link 0, routes 0 0"], ""),
    "d9_remote": ("+demo=9 +kbd +remote", [(0, P), (9, P)], ["keyboard ID AB 83"], "b"),
    # every demo started on its own by the script, while switches, button and USB-UART are never quiet
    "remote": ("+demo=15 +remote +limit=400", [(0, P)] + [(k, S if k in (9, 11) else P) for k in range(12)],
               ["no keyboard answers", "no card answers", "There is no demo with this number"], "all"),
    "d15": ("+demo=15 +btn +kbd +card +limit=400", [(k, P) for k in range(12)], ["[D15] summary"], ""),
}
# builds: parameters of the testbench
BUILDS = {"sim": [], "real": ["PEER_BIT=128", "PEER_WD=250000"], "phase": ["PEER_BIT=113", "PEER_WD=250000"]}


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def build(out):
    src = [os.path.join(R, "src", v) for v in re.findall(r'^\s+- "(\w+\.v)"', open(os.path.join(R, "info.yaml")).read(), re.M)
           if not v.startswith("RM_IHPSG13")]
    v = sorted(glob.glob(os.path.join(R, "fpga", "rtl", "*.v"))) + sorted(glob.glob(os.path.join(R, "fpga", "sim", "*.v")))

    def one_build(d):
        o = os.path.join(out, d)
        r = sh([sys.executable, os.path.join(R, "fpga", "tools", "gen_rom.py"), o] + ["--sim"] * (d == "sim"))
        if r.returncode == 0:
            r = sh(["iverilog", "-g2012", "-DSIM", "-I" + os.path.join(R, "src"), "-o", os.path.join(o, "tb.vvp"), "-s", "tb_board"]
                   + ["-Ptb_board." + x for x in BUILDS[d]] + v + src)
        return r.stdout + r.stderr if r.returncode else ""
    with ThreadPoolExecutor(3) as ex:
        bad = "".join(ex.map(one_build, BUILDS))
    if bad:
        sys.exit(bad)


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
    args, want, texts, caps = CASES[name]
    d = os.path.join(out, "res", name)
    os.makedirs(d, exist_ok=True)
    args = args.split()
    where = args[-1] if args[-1] in BUILDS else "sim"
    with open(os.path.join(d, "log"), "w") as f:
        try:
            subprocess.run(["vvp", "tb.vvp", "+dir=" + os.path.abspath(d)] + [a for a in args if a != where],
                           cwd=os.path.join(out, where), stdout=f, stderr=subprocess.STDOUT, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            f.write("more than %d s\n" % LIMIT)
    text = open(os.path.join(d, "log")).read()
    bad, note = [], ""
    got = [(int(a), b) for a, b in re.findall(r"^T \[D(\d\d)\] (PASS|FAIL|SKIP)$", text, re.M)]
    if got != want:
        bad.append("results %s, expected %s" % (got, want))
    bad += ["missing: " + x for x in texts if x not in text]
    bad += [x for x in text.splitlines() if x.startswith(("BAD", "TIME LIMIT"))]
    m = re.search(r"END at (\d+) us, clash (\d)", text)
    if not m:
        bad.append("no end")
    elif m[2] != "0":
        bad.append("both sides drove a wire")
    con, uart = (open(os.path.join(d, x + ".txt"), "rb").read() for x in ("console", "uart"))
    if con != uart and where == "sim":
        bad.append("console over JTAG (%d characters) and USB-UART (%d) differ" % (len(con), len(uart)))
    if name == "d8":
        bad += [x for x in [tone(os.path.join(d, "audio.txt"))] if x]
    files = sorted(glob.glob(os.path.join(d, "d??_?.hex"))) if caps == "all" else [os.path.join(d, x + ".hex") for x in caps]
    if caps == "all" and len(files) != 24:
        bad.append("%d captures, expected 24" % len(files))
    if files:
        r = sh([sys.executable, os.path.join(R, "fpga", "tools", "check_ila.py"), "-j", "4"] + files)
        k = re.findall(r"in (\d+) clocks", r.stdout)
        note = "replay of %d captures: %d clocks equal" % (len(k), sum(map(int, k)))
        if r.returncode or len(k) != len(files):
            bad.append(r.stdout.strip() or r.stderr[-300:])
    return name, bad, note, time.time() - t, text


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
