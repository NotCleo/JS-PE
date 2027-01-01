# SPDX-License-Identifier: Apache-2.0
# Writes rom_a.mem, rom_b.mem (player programs), font.mem and rom_a.map, rom_b.map (ROM address -> demo) into a directory.
import os
import sys

import font
from player import *                                             # noqa: F401,F403
import demos                                                     # noqa: E402

D = demos.DEMOS


def FRAME():
    return demos.FRAME


def safe(p, role):
    p.ctl(9, 0)
    p.ctl(2, 0)
    p.ctl(0, 0)
    p.ctl(1, 0)
    if role == "a":
        p.ctl(3, 0)
        p.ctl(4, 0)
    p.ctl(5, SAFE)


def vectors(p):
    p.jmp("main")
    p.jmp("fail")
    p.jmp("abort")
    p.org(32)
    for d in range(16):
        p.jmp("demo%d" % d if d in D else "fail")


def wait(p, cond, imm, ms, late):
    # until the condition holds, at most ms; then on to `late`
    loop, ok = p.new("w"), p.new("ok")
    p.setr(0, ms)
    p.at(loop)
    p.jmp(ok, cond, imm)
    p.ms(1)
    p.again(loop, 0)
    p.jmp(late)
    p.at(ok)


def fail_text(p):
    p.puts("\r\n  CHECK FAILED at ")
    p.hex(1)
    p.puts(", expected ")
    p.hex(2)
    p.puts(", got ")
    p.hex(3)
    p.puts("\r\n")
    p.ctl(2, 0)
    p.ctl(7, FAIL)
    p.jmp("done")


def main_a(p):
    p.where = "main"
    p.at("main")
    safe(p, "a")
    p.puts("\r\n\r\nCleo on an FPGA, functional prototype, not the chip. Nexys Video, build ")
    p.hex(6)
    p.puts("\r\n")
    p.at("boot")                                                 # after power-on, CPU RESET or a lost link: the self-test
    p.ctl(14, 0x20)
    p.ctl(10, 0)
    p.jmp("wait")
    p.at("select")                                               # BTNC or the script: demo number from the switches
    p.ctl(14, 0x00)
    p.ctl(10, 0)
    for d in range(16):
        if d not in D and d != 15:
            p.jmp("none", DEMO_IS, d)
    p.jmp("all", DEMO_IS, 15)
    p.jmp("wait")
    p.at("none")
    p.puts("\r\nThere is no demo with this number\r\n")
    p.jmp("idle")
    p.at("all")
    p.ctl(10, 1)                                                 # all demos in a row
    p.ctl(14, 0x20)
    p.at("hold")                                                 # the script arms both ILAs first
    p.jmp("select", FLAG, CHANGED)
    p.jmp("hold", NOFLAG, GO)

    p.at("wait")
    safe(p, "a")
    p.setr(0, 1000)
    p.at("wait1")
    p.jmp("start", FLAG, LINK)
    p.ms(1)
    p.again("wait1", 0)
    p.puts("\r\nCleo B's side does not answer: press CPU RESET\r\n")
    p.at("wait2")
    p.jmp("wait2", NOFLAG, LINK)

    p.at("start")
    safe(p, "a")
    p.us(FRAME())                                                # B sees "safe" in between
    p.ctl(6)
    p.puts("\r\n[D")
    p.hex(8)
    p.puts("] ")
    for d in sorted(D):
        no, yes = p.new("t"), p.new("t")
        p.jmp(yes, DEMO_IS, d)
        p.jmp(no)
        p.at(yes)
        p.puts(D[d][0])
        p.at(no)
    p.puts("\r\n")
    p.ctl(5, READY)
    wait(p, FLAG, FOLLOWS, 200, "deaf")
    wait(p, PEER_IS, READY, 200, "deaf")
    p.ctl(5, RUN)
    wait(p, PEER_IS, RUN, 200, "deaf")
    p.ctl(9, 1)
    p.op(JTAB)
    p.at("deaf")
    p.puts("  Cleo B's side does not follow\r\n")
    p.jmp("idle")

    p.at("fail")
    fail_text(p)
    p.at("abort")
    safe(p, "a")
    p.puts("\r\n  stopped\r\n")
    p.jmp("select", FLAG, CHANGED)
    p.jmp("boot")

    # ---- the end of a demo: both results
    p.at("done")
    p.ctl(9, 0)
    for r, s in ((PASS, DONE_PASS), (FAIL, DONE_FAIL), (SKIP, DONE_SKIP)):
        no = p.new("r")
        yes = p.new("r")
        p.jmp(yes, RESULT_IS, r)
        p.jmp(no)
        p.at(yes)
        p.ctl(5, s)
        p.at(no)
    wait(p, PEER_GE, DONE_PASS, 1000, "deaf")
    p.us(700)                                                    # both ILAs fill their 32768 samples and stop
    p.jmp("pfail", PEER_IS, DONE_FAIL)
    p.jmp("pskip", PEER_IS, DONE_SKIP)
    p.jmp("verdict")
    p.at("pfail")
    p.us(FRAME())
    p.puts("  Cleo B's side: CHECK FAILED at ")
    p.hex(7)
    p.puts("\r\n")
    p.ctl(7, FAIL)
    p.jmp("verdict")
    p.at("pskip")
    p.jmp("verdict", RESULT_IS, FAIL)
    p.ctl(7, SKIP)
    p.at("verdict")
    p.puts("[D")
    p.hex(8)
    p.puts("] ")
    for r, t in ((PASS, "PASS"), (FAIL, "FAIL"), (SKIP, "SKIP")):
        no, yes = p.new("v"), p.new("v")
        p.jmp(yes, RESULT_IS, r)
        p.jmp(no)
        p.at(yes)
        p.puts(t + "\r\n")
        p.ctl(7, 4 | r)
        p.at(no)

    # ---- next: the list of D15, or wait
    p.jmp("list", FLAG, UF0)
    p.at("idle")
    p.puts("\r\nSwitches SW3-SW0 choose a demo, BTNC starts it. Keys: v version, ? list\r\n")
    p.at("idle2")
    p.jmp("boot", NOFLAG, LINK)
    p.jmp("select", FLAG, CHANGED)
    p.jmp("idle2", NOFLAG, Q[5])
    p.get(5)
    p.jmp("help", ACC_IS, ord("?"))
    p.jmp("version", ACC_IS, ord("v"))
    p.jmp("idle2")
    p.at("version")
    p.puts("\r\nbuild ")
    p.hex(6)
    p.puts("\r\n")
    p.jmp("idle2")
    p.at("help")
    p.puts("\r\n")
    for d in sorted(D):
        p.puts("  %d%d%d%d  D%-2d %s\r\n" % (d >> 3 & 1, d >> 2 & 1, d >> 1 & 1, d & 1, d, D[d][0]))
    p.puts("  1111  D15 all of them, with a summary\r\n")
    p.jmp("idle2")

    p.at("list")
    p.jmp("sum", DEMO_IS, demos.LAST)
    p.ctl(14, 0x10)
    p.jmp("hold")
    p.at("sum")
    p.puts("\r\n[D15] summary\r\n")
    p.ctl(14, 0x20)
    p.at("sum1")
    p.puts("  D")
    p.hex(8)
    p.puts("  ")
    for r, t in ((PASS, "PASS"), (FAIL, "FAIL"), (SKIP, "SKIP"), (3, "not run")):
        no, yes = p.new("s"), p.new("s")
        p.jmp(yes, STORED_IS, r)
        p.jmp(no)
        p.at(yes)
        p.puts(t)
        p.at(no)
    p.puts("\r\n")
    p.jmp("sum2", DEMO_IS, demos.LAST)
    p.ctl(14, 0x10)
    p.jmp("sum1")
    p.at("sum2")
    p.ctl(10, 0)
    p.jmp("idle")


def main_b(p):
    p.where = "main"
    p.at("main")
    safe(p, "b")
    p.show(0, "CLEO PROTOTYPE")
    p.show(1, "")
    p.show(2, "")
    p.show(3, "")
    p.at("wait")
    safe(p, "b")
    p.at("w0")
    p.jmp("w0", NOFLAG, LINK)
    p.jmp("w1", PEER_IS, SAFE)
    p.jmp("w0")
    p.at("w1")
    p.jmp("w0", NOFLAG, LINK)
    p.jmp("w2", PEER_IS, READY)
    p.jmp("w1")
    p.at("w2")
    p.chip(0)                                                    # a capture must not begin inside the program of the demo before
    p.ctl(6)
    for d in sorted(D):
        no, yes = p.new("t"), p.new("t")
        p.jmp(yes, DEMO_IS, d)
        p.jmp(no)
        p.at(yes)
        p.show(1, "D%02d %s" % (d, D[d][1]))
        p.at(no)
    p.show(2, "RUNNING")
    p.show(3, "")
    p.ctl(5, READY)
    p.at("w3")
    p.jmp("wait", NOFLAG, LINK)
    p.jmp("wait", PEER_IS, SAFE)
    p.jmp("w4", PEER_IS, RUN)
    p.jmp("w3")
    p.at("w4")
    p.ctl(5, RUN)
    p.ctl(9, 1)
    p.op(JTAB)

    p.at("fail")
    fail_text(p)
    p.at("abort")
    p.puts("  stopped\r\n")
    p.show(2, "STOPPED")
    p.jmp("wait")
    p.at("done")
    p.ctl(9, 0)
    for r, s, t in ((PASS, DONE_PASS, "PASS"), (FAIL, DONE_FAIL, "FAIL"), (SKIP, DONE_SKIP, "SKIP")):
        no, yes = p.new("r"), p.new("r")
        p.jmp(yes, RESULT_IS, r)
        p.jmp(no)
        p.at(yes)
        p.ctl(5, s)
        keep = p.new("r")
        p.jmp(keep, DEMO_IS, 4)                                  # Cleo's own text stays on the display
        p.show(2, t)
        p.at(keep)
        p.at(no)
    p.at("d2")                                                   # the pads stay until A is done too
    p.jmp("wait", NOFLAG, LINK)
    p.jmp("d3", PEER_GE, DONE_PASS)
    p.jmp("d1", PEER_IS, SAFE)
    p.jmp("d2")
    p.at("d3")
    p.jmp("d4", PEER_IS, DONE_FAIL)
    p.at("d5")
    p.ctl(2, 0)
    p.at("d0")
    p.jmp("wait", NOFLAG, LINK)
    p.jmp("d1", PEER_IS, SAFE)
    p.jmp("d0")
    p.at("d4")
    p.jmp("d5", RESULT_IS, FAIL)
    p.show(2, "FAIL")
    p.jmp("d5")
    p.at("d1")
    p.show(3, "")                                                # the status driver takes the display back
    p.jmp("w1")


def build_rom(role):
    p = Prog()
    vectors(p)
    (main_a if role == "a" else main_b)(p)
    for d in sorted(D):
        p.where, p.steps, p.e = "D%d" % d, 0, None
        p.at("demo%d" % d)
        D[d][2 if role == "a" else 3](p)
        p.jmp("done")
    return p


def main(out):
    os.makedirs(out, exist_ok=True)
    for role in "ab":
        p = build_rom(role)
        n = len(p.w)
        w = p.finish()
        with open(os.path.join(out, "rom_%s.mem" % role), "w") as f:
            f.write("\n".join("%04X" % x for x in w) + "\n")
        with open(os.path.join(out, "rom_%s.map" % role), "w") as f:
            last = None
            for a, where in p.map:
                if where != last:
                    f.write("%04X %s\n" % (a, where))
                    last = where
        print("rom_%s: %d of %d words" % (role, n, len(w)))
    with open(os.path.join(out, "font.mem"), "w") as f:
        f.write("\n".join("%02X" % x for x in font.table()) + "\n")


if __name__ == "__main__":
    if "--sim" in sys.argv:                                      # the simulation's host link is 8 times faster
        demos.FRAME = 130
    main(sys.argv[1])
