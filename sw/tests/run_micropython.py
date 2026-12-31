#!/usr/bin/env python3
# host/ under the real MicroPython interpreter (D647): the Unix build runs host/jspe.py, coldstart.py and scenario_board.py;
# only the board's hardware is a stub (sw/tests/micropython/), served from here by the ISS and sw/tests/fake_rp2.py.
# python3 sw/tests/run_micropython.py [-j N] [case ...]; MICROPYTHON = interpreter. Not a pytest: needs micropython installed.
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness                                                        # noqa: E402,F401 (paths)
import fake_rp2                                                       # noqa: E402
import test_uart_link as U                                            # noqa: E402
from jspe_iss import Chip                                             # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
HOST = os.path.join(ROOT, "host")
STUBS = os.path.join(HERE, "micropython")
PC_ONLY = {"scenario.py"}                                             # runs on the PC, not on the board


class Board:
    # what the stub modules call by name
    Pin, UART, PWM = fake_rp2.Pin, fake_rp2.UART, fake_rp2.PWM
    StateMachine, DMA = fake_rp2.StateMachine, fake_rp2.DMA

    def __init__(self, w, b, c, r=None):
        self.w, self.b, self.c, self.r = w, b, c, r

    def gpio_base(self, n, *a):
        return int(fake_rp2.PIO(n).gpio_base(*a))

    def pio_names(self):
        return [[k, v] for k, v in fake_rp2.CONST.items()]

    def assemble(self, rec, **kw):
        a = fake_rp2._Asm()
        for _ in range(2):                                            # pass 1 resolves forward labels
            a.words, ns = [], a.ns()
            for name, args, delay, side in rec:
                i = ns[name](*args)
                if delay is not None:
                    i[delay]
                if side is not None:
                    i.side(side)
        return fake_rp2.Prog(a.words, kw, a.wrap_target, a.wrap, a.sides)

    def demoboard(self):
        return self.b

    def check_pins(self, ui, uio, high):
        p = self.b.pins
        got = [sum(getattr(p, k % n).driven() << n for n in range(8)) for k in ("ui_in%d", "uio%d")]
        lv = sum((getattr(p, "ui_in%d" % n).driven() and getattr(p, "ui_in%d" % n).raw_pin.v) << n for n in range(8))
        assert got == [ui, uio] and lv == high, (got, lv)
        assert self.w.hold == (ui == 0)                               # released pins: the chip is back in reset

    def outside(self, name):
        p = getattr(self.b.pins, name)
        p.__class__ = type("Held", (type(p),), {"__call__": lambda s: 1})

    def loaded(self):
        assert any(e.run for e in self.c.eng) and not self.w.uart.q   # D258
        self.r.t0 = self.c.cycle


class Server:
    def __init__(self, board):
        self.obj, self.board, self.dma, self.calls, self.bad = [], board, {}, 0, []
        w = board.w
        self.names = {"board": board, "world": w, "time": w.time, "mem32": sys.modules["machine"].mem32}
        w.mem_at = lambda a: (self.dma, 0)                            # DMA bytes travel with the next answer

    def dec(self, v):
        if isinstance(v, list):
            return [self.dec(x) for x in v]
        if isinstance(v, dict):
            return (bytes.fromhex(v["b"]) if "b" in v else self.obj[v["o"]] if "o" in v else
                    {k: self.dec(x) for k, x in v["d"].items()})
        return v

    def enc(self, v):
        if isinstance(v, (bytes, bytearray)):
            return {"b": v.hex()}
        if v is None or type(v) in (bool, int, float, str, list):
            return v
        self.obj.append(v)
        return {"o": len(self.obj) - 1}

    def answer(self, line):
        self.calls += 1
        try:
            tgt, name, a, k = json.loads(line)
            o = self.obj[tgt] if isinstance(tgt, int) else self.names[tgt]
            a, k = self.dec(a), {n: self.dec(v) for n, v in k.items()}
            if name == "()":
                r = o(*a, **k)
            elif name[:4] == "get ":
                r = getattr(o, name[4:])
            elif name[:4] == "set ":
                r = setattr(o, name[4:], a[0])
            else:
                r = getattr(o, name)(*a, **k)
            out = {"r": self.enc(r)}
        except Exception as e:
            if not isinstance(e, (OSError, ValueError)):
                self.bad.append("%s: %s" % (type(e).__name__, e))
            out = {"x": [type(e).__name__, str(e)]}
        if self.dma:
            runs = []
            for at in sorted(self.dma):
                if not runs or at != runs[-1][0] + len(runs[-1][1]):
                    runs.append((at, bytearray()))
                runs[-1][1].append(self.dma[at])
            out["dma"] = [[at, bytes(d).hex()] for at, d in runs]
            self.dma.clear()
        return (json.dumps(out) + "\n").encode()


def play(board, args, tmp):
    # one MicroPython process -> (exit code, its output, number of calls served)
    s = Server(board)
    r1, w1 = os.pipe()
    r2, w2 = os.pipe()
    env = dict(os.environ, WIRE_R=str(r1), WIRE_W=str(w2), MICROPYPATH=STUBS + ":" + HOST)
    log = os.path.join(tmp, "out.txt")
    with open(log, "wb") as f:
        cmd = [os.environ.get("MICROPYTHON", "micropython"), "-X", "heapsize=4m", os.path.join(STUBS, "cases.py")]
        p = subprocess.Popen(cmd + args, env=env, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, pass_fds=(r1, w2))
    os.close(r1)
    os.close(w2)
    with open(r2, "rb") as rd, open(w1, "wb") as wr:
        for line in rd:
            wr.write(s.answer(line))
            wr.flush()
    p.wait()
    out = open(log, errors="replace").read()
    if s.bad:
        out += "simulator side: " + "; ".join(s.bad) + "\n"
    return p.returncode or bool(s.bad), out, s.calls


def run_case(case):
    # -> (case, fault or None, seconds, calls, notes)
    t, notes = time.time(), []
    kind, _, arg = case.partition(":")
    with tempfile.TemporaryDirectory() as tmp:
        c = Chip(direct=False)
        if kind == "scenario":
            plan, c, w, b, _, r = U.scenario_world(tmp, arg)
            rc, out, n = play(Board(w, b, c, r), ["scenario", os.path.join(tmp, arg + ".json")], tmp)
            part = any("skip" in x for x in plan["expect"]) or any("operator" in s for s in plan["steps"])
            want = "WORD " + ("INCOMPLETE" if part else "PASS")
            judged = [x for x in out.splitlines() if x.split(" ", 1)[0] in ("PASS", "FAIL", "SKIP") and x != "PASS " + arg]
            ok = want in out.splitlines() and len(judged) == len(plan["expect"]) and "FAIL" not in out
            notes.append(want[5:])
        else:
            w, b, _ = fake_rp2.install_board(c, U.CLK, ui=lambda c: (c.uo & 1) << 7)
            args = {"files": ["files", HOST], "cold": ["cold", str(U.CLK)]}.get(kind)
            if kind == "link":
                b.reset_project(False)
                w.run(200)
                args = ["link"] + arg.split(":") + [str(U.CLK), U.write_bin(tmp, U.loop_img().bin_bytes())]
            rc, out, n = play(Board(w, b, c), args, tmp)
            ok = "DONE " + kind in out
            if kind == "files":
                rows = [x.split(" ", 3)[1:] for x in out.splitlines() if x.startswith("FILE ")]
                rej = {x[0]: " ".join(x[1:]) for x in rows if x[1] != "ok"}
                ok = ok and set(rej) == PC_ONLY and len(rows) > 25
                notes.append("%d files accepted, rejected: %s" % (len(rows) - len(rej), rej))
    return case, None if ok and not rc else out[-3000:], time.time() - t, n, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-j", type=int, default=os.cpu_count())
    ap.add_argument("cases", nargs="*")
    a = ap.parse_args()
    exe = os.environ.get("MICROPYTHON", "micropython")
    if not shutil.which(exe):
        sys.exit("run_micropython: no %s (Ubuntu: sudo apt install micropython, or set MICROPYTHON)" % exe)
    v = subprocess.run([exe, "-c", "import sys; print(sys.version, sys.platform)"], capture_output=True, text=True)
    print("MicroPython:", v.stdout.strip() or v.stderr.strip())
    links = ["link:%s:%d" % (p, B) for p in ("uart", "pio") for B in (16, 8, 4)]
    cases = a.cases or ["files", "cold"] + links + ["scenario:" + n for n in U.SCENARIOS if n not in U.SLOW]
    bad = 0
    with ProcessPoolExecutor(a.j) as ex:
        for case, fault, sec, n, notes in ex.map(run_case, cases):
            bad += fault is not None
            print("%-4s %-28s %5.1f s %6d calls  %s" % ("FAIL" if fault else "PASS", case, sec, n, "; ".join(notes)))
            if fault:
                print(fault)
    print("%d of %d cases passed under MicroPython" % (len(cases) - bad, len(cases)))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
