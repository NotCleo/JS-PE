# The word counts in every program header of docs/spec/programs equal the assembler, default build and stated options.
import glob
import os
import re
import sys
import pytest
from harness import PROG, ROOT
from jspe_asm import AsmError, assemble

sys.path.insert(0, os.path.join(ROOT, "sw", "trial"))
from draw import POOL  # noqa: E402

# headers that give the default build as parts or in a table
PARTS = {
    "bridge_i2c_uart": r"words: (\d+) code \([^)]*\) \+ (\d+) mailbox",
    "bridge_uart_spi": r"words: (\d+) code \([^)]*\) \+ (\d+) ring",
    "can": r"words: RX (\d+), TX (\d+) \(",
    "can2b": r"node \(default\) +(\d+) ",
    "manchester": r"words: TX (\d+), RX (\d+) ",
    "mii_tx": r"words: (\d+) \(ENGA\) \+ (\d+) \(ENGB\) \+ 2 x NW",
    "spi_3wt": r"words: (\d+) \+ NREG data words",
    "spi_ssit": r"words: TX = 1: (\d+) ",
    "spi_tgt": r"words: (\d+) \+ table",
    "swd_dp": r"words: (\d+) \+ (\d+) box",
    "usb_ls": r"512 words \(SRAM, default, D204\) .*?-> (\d+) words",
}
TABLE = 8                                        # spi_tgt.s register table
DATA = {"mii_tx": lambda e: 2 * e["NW"], "spi_3wt": lambda e: e["NREG"], "spi_tgt": lambda e: TABLE}  # words in the image
PLAIN = r"\bwords: (\d+)(?= *(?:\(|\||,|$))"     # N; "N (..) + data": the data is written by the host at run time
OPTION = r"\b([A-Z][A-Z0-9]*) ?= ?(\d+): (\d+)(?: \+ (\d+))?( \+ table)?( \+ fault word)?(?=[;,)/ ]|$)(?! less)"
NAMES = sorted(os.path.basename(p)[:-2] for p in glob.glob(os.path.join(PROG, "*.s")))


def header(name):
    lines = []
    for line in open(os.path.join(PROG, name + ".s")):
        if not line.startswith(";"):
            break
        lines.append(line[1:].strip("\n"))
    return " ".join(lines)


def build(name, **defs):
    img = assemble([os.path.join(PROG, name + ".s")], defs)
    return len(img.words), next(v for k, v in img.equ.items() if os.path.basename(k) == name + ".s")


def stated(text, name, equ):
    rx = PARTS.get(name, PLAIN)
    m = re.search(rx, text)
    assert m, "%s.s: header has no 'words: N' in a known form (PARTS lists the others)" % name
    return sum(int(g) for g in m.groups()) + (DATA[name](equ) if name in DATA else 0)


# trial programs are left out: the trial's rules and gates were fixed before the draw (FLEXIBILITY_TRIAL.md)
@pytest.mark.parametrize("name", [n for n in NAMES if n not in POOL])
def test_header_words(name):
    words, equ = build(name)
    assert stated(header(name), name, equ) == words


def test_header_option_words():
    n, bad = 0, []
    for name in NAMES:
        if name in POOL:
            continue
        m = re.search(r"\bwords: (.*?)(?: \| |$)", header(name))
        for opt, val, code, box, table, fault in re.findall(OPTION, m.group(1)) if m else []:
            words = build(name, **{opt: val})[0]
            want = int(code) + int(box or 0) + (TABLE if table else 0) + bool(fault)
            n += 1
            if want != words:
                bad.append("%s.s %s=%s: header %d, assembler %d" % (name, opt, val, want, words))
    assert not bad and n >= 18, (n, bad)


@pytest.mark.parametrize("name, ok, bad, said", [
    ("uart_md", dict(CLK_HZ=47000000), dict(CLK_HZ=46000000), "BIT >= 47"),
    ("uart_md", dict(CLK_HZ=47000000), dict(CLK_HZ=40000000), "BIT >= 47"),
    ("uart_md", dict(CLK_HZ=40000000, BAUD=850000), dict(CLK_HZ=40000000, BAUD=870000), "BIT >= 47"),
    ("swim", dict(CLK_HZ=40000000), dict(CLK_HZ=38000000), "at least 40 MHz"),
    ("swim", dict(CLK_HZ=46000000, HS=1), dict(CLK_HZ=44000000, HS=1), "HS = 1 46 MHz"),
])
def test_clock_limits_are_named(name, ok, bad, said):
    # a clock that is too slow ends in the program's own message, not in a deadline of some line
    build(name, **{k: str(v) for k, v in ok.items()})
    with pytest.raises(AsmError, match=said):
        build(name, **{k: str(v) for k, v in bad.items()})
