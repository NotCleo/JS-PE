#!/usr/bin/env python3
# Which tests belong to a protocol program, read from the family tables of docs/07_protocols.md 3 (ISS and RTL test files);
# a program made with sw/trial/new_protocol.py has the test files of its name, also as <name>_<role>.s. For cleo.sh.
# usage: program_tests.py <program> iss|rtl|sigrok   one test file (iss) or test module (rtl, sigrok) per line, the program's own first
#        program_tests.py <program> formal           the proof blocks of formal/ that the program uses, from its source
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# every program passes through these blocks; the others by what stands in the source
ALWAYS = ["arb", "epins", "feed", "fifo", "link", "mem", "pins", "seq", "timer", "top"]
USES = {"alu": r"\b(add|adc|sub|cmp|and|or|xor|tst|shl|shr|rlc|rrc|li|lih|mov)\b", "lfsr": r"\b(LFSR_\w+|POLY_\w+|LFCFG)\b",
        "shift": r"\b(out|shin|q|pull|pullh|SHCFG)\b", "sig": r"\b(sset|sclr|SIG)\b"}


def program(name):
    path = os.path.join(ROOT, "docs", "spec", "programs", name + ".s")
    if not re.fullmatch(r"\w+", name) or not os.path.exists(path):
        near = sorted(os.path.basename(p)[:-2] for p in glob.glob(os.path.join(ROOT, "docs/spec/programs", name[:3] + "*.s")))
        sys.exit("no program docs/spec/programs/%s.s%s" % (name, "; similar: " + ", ".join(near) if near else ""))
    return path


def tests(name):
    # {"iss": [files], "rtl": [files]} of every family row that names the program, in the order of the tables
    for n in (name, name.split("_")[0]):
        own = {"iss": "sw/tests/test_trial_%s.py" % n, "rtl": "test/test_trial_%s.py" % n}
        if all(os.path.exists(os.path.join(ROOT, p)) for p in own.values()):
            return {k: [p] for k, p in own.items()}
    got = {"iss": [], "rtl": []}
    text = open(os.path.join(ROOT, "docs", "07_protocols.md"), encoding="utf-8").read()
    rows = [line for line in text.split("\n") if "| ISS: " in line and "(spec/programs/%s.s" % name in line]
    for line in sorted(rows, key=lambda x: "| uses " in x):            # rows of presets built from the program come last
        for p in re.findall(r"\(\.\./((?:sw/tests|test)/\w+\.py)", line):
            kind = "iss" if p.startswith("sw/") else "rtl"
            if p not in got[kind]:
                got[kind].append(p)
    named = ["test_%s.py" % name, "test_%s.py" % name.split("_")[0]]
    for files in got.values():                                         # the file named after the program or the protocol first
        files.sort(key=lambda p: (named + [os.path.basename(p)]).index(os.path.basename(p)))
    return got


def formal(name):
    src = re.sub(r";.*", "", open(program(name), encoding="utf-8").read())
    blocks = ALWAYS + [b for b, rx in USES.items() if re.search(rx, src)]
    if any("eth_rx" in p for p in tests(name)["rtl"]):
        blocks.append("eth_rx")
    return sorted(blocks)


def main(argv):
    if len(argv) != 2 or argv[1] not in ("iss", "rtl", "sigrok", "formal"):
        sys.exit("usage: program_tests.py <program> iss|rtl|sigrok|formal")
    name, kind = argv
    program(name)
    if kind == "formal":
        out = formal(name)
    elif kind == "iss":
        out = tests(name)["iss"]
    else:
        out = [os.path.basename(p)[:-3] for p in tests(name)["rtl"]
               if kind == "rtl" or "sigrok_hook" in open(os.path.join(ROOT, p), encoding="utf-8").read()]
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1:])
