#!/usr/bin/env python3
# usage: formal_prog.py [--check]   (D636)
# Program and init words of the program proven in formal/uart_tx.sby, assembled from docs/spec/programs/uart_tx.s:
# writes formal/uart_tx_prog.vh, or compares it (make check), so the proof is about the shipped source
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "sw"))
from jspe_asm import assemble                                       # noqa: E402

PROG, DEFS, OUT = "docs/spec/programs/uart_tx.s", {"BAUD": "4545454"}, "formal/uart_tx_prog.vh"


def text():
    img = assemble([os.path.join(ROOT, PROG)], DEFS)
    code = [img.words[a] for a in range(len(img.words))]            # one block from address 0
    init = [w for w, _, _ in img.engines[0]["init"]]

    def table(name, ws):
        rows = ["      3'd%d: %s = 16'h%04X;" % (k, name, w) for k, w in enumerate(ws[:-1])]
        return ["  function [15:0] %s(input [2:0] k);" % name, "    case (k)", *rows,
                "      default: %s = 16'h%04X;" % (name, ws[-1]), "    endcase", "  endfunction"]
    assert len(code) <= 8 and len(init) <= 8 and img.engines[0]["entry"] == 0
    return "\n".join(["  // %s, -D %s, 50 MHz: written by scripts/formal_prog.py, do not edit" % (
        PROG, " ".join("%s=%s" % x for x in DEFS.items())),
        "  localparam BIT = %d, N_PROG = %d, N_INIT = %d;" % (img.equ[os.path.join(ROOT, PROG)]["BIT"], len(code), len(init)),
        *table("prog_word", code), *table("init_word", init)]) + "\n"


if __name__ == "__main__":
    path = os.path.join(ROOT, OUT)
    if sys.argv[1:] == ["--check"]:
        ok = open(path).read() == text()
        print("%s: %s" % (OUT, "as assembled" if ok else "out of date, run scripts/formal_prog.py"))
        sys.exit(not ok)
    new = text()
    open(path, "w").write(new)
