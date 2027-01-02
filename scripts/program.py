#!/usr/bin/env python3
# ./cleo.sh assemble and ./cleo.sh simulate: the assembler and the simulator of sw/ with a help text, hints for a typing error and a picture
# of the pads. Both tools stay as they are (docs/12_limits.md lists what these commands make up for).
import argparse, ast, difflib, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "sw")]
try:
    import yaml  # noqa: E402
except ImportError:
    sys.exit("error: the Python package PyYAML is missing. Everything at once: ./cleo.sh setup; only this: python3 -m pip install pyyaml")
import jspe_asm  # noqa: E402

PROG = os.path.join(ROOT, "docs", "spec", "programs")
HOST_PADS = (4, 5)                          # uo_out[4] and uo_out[5] belong to the host link


def find(name):
    for p in (name, os.path.join(PROG, name), os.path.join(PROG, name + ".s")):
        if os.path.isfile(p):
            return p
    near = difflib.get_close_matches(name, [f[:-2] for f in os.listdir(PROG) if f.endswith(".s")], 3)
    sys.exit("error: no file %s and no program of that name in docs/spec/programs/%s" % (name, "; similar: " + ", ".join(near) if near else ""))


def words():                                # every word the assembler knows: the strings in its source, and the names in isa.yaml
    src = ast.parse(open(jspe_asm.__file__, encoding="utf-8").read())
    w = {x for n in ast.walk(src) if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 40 for x in re.findall(r"[A-Za-z_]\w*", n.value)}
    isa = yaml.safe_load(open(os.path.join(ROOT, "docs/spec/isa.yaml"), encoding="utf-8"))
    return w | {i["name"] for i in isa["instructions"]} | {c["name"] for c in isa["cregs"]} | {r for e in isa["enums"].values() for r in map(str, e)}


def hint(msg, files):                       # the word in the line of the error that neither the assembler nor the program knows
    m = re.match(r"(?:.*/)?([^/:]+):(\d+): ", msg)
    f = m and next((p for p in files if os.path.basename(p) == m.group(1)), None)
    if not f:
        return []
    text = [l.split(";")[0] for l in open(f, encoding="utf-8").read().split("\n")]
    line = text[int(m.group(2)) - 1]
    own = set(re.findall(r"(?m)^\s*(\w+)\s*:", "\n".join(text))) | set(re.findall(r"(?m)^\s*\.(?:equ|reserve)\s+(\w+)", "\n".join(text)))
    know = words() | own
    out = ["  line %s: %s" % (m.group(2), line.strip())]
    for w in re.findall(r"(?<![\w.#@])[A-Za-z_]\w*|(?<=@)\w+|(?<=#)[A-Za-z_]\w*", line):
        if w not in know and not re.match(r"(?i)([rp]\d|ui\d|uo\d|uio\d|0x[0-9a-f]+)$", w):
            near = difflib.get_close_matches(w, sorted(know), 1, 0.5)
            out.append("  hint: '%s' is not a word of the assembler or a name in this file%s" % (w, "; did you mean '%s'?" % near[0] if near else ""))
    return out


def plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def build(a):
    files, defs = [find(p) for p in a.program], {}
    for d in a.D + (["CLK_HZ=%d" % a.clk] if a.clk else []):
        if "=" not in d:
            sys.exit("error: -D %s: write -D NAME=value" % d)
        n, v = d.split("=", 1)
        defs[n] = v
    try:
        img = jspe_asm.assemble(files, defs)
    except jspe_asm.AsmError as e:
        print("error: %s" % e)
        print("\n".join(hint(str(e), files)))
        print("  instructions and directives: docs/03_isa.md, on one page: docs/03_isa_card.pdf")
        sys.exit(1)
    print("%s: %s of 512, %s, %s ok" % (" + ".join(os.path.basename(f) for f in files), plural(len(img.words), "word"), plural(len(img.engines), "engine"), plural(len(img.deadlines), "deadline")))
    return files, img


def assemble(a):
    files, img = build(a)
    base = a.o or os.path.join(os.path.relpath(ROOT), "build", os.path.basename(files[0])[:-2])
    os.makedirs(os.path.dirname(base) or ".", exist_ok=True)
    for ext, mode, data in ((".hex", "w", img.hex_text()), (".bin", "wb", img.bin_bytes()), (".lst", "w", img.lst_text())):
        with open(base + ext, mode) as f:
            f.write(data)
    for l in img.lst_text().split("\n"):
        m = re.match(r"deadline (\S+)\s+n=(\d+) bound=(\d+)", l)
        if m:
            print("  timing, %s: %s clocks allowed, %s needed at most" % m.groups())
    if not img.deadlines:
        print("  timing: this program has no .deadline, so nothing was checked")
    print("  wrote %s.lst (the listing), .bin (what the host loads), .hex" % base)


def pad(name):                              # ui7 -> (input port, bit)
    m = re.match(r"(ui|uo|uio)(?:_in|_out)?\[?([0-7])\]?$", name)
    return (m.group(1), int(m.group(2))) if m else sys.exit("error: '%s' is no pad; write ui0 to ui7, uo0 to uo7, uio0 to uio7" % name)


def simulate(a):
    from jspe_iss import Chip
    files, img = build(a)
    hz, first, send = a.clk or 50000000, min(img.engines), []
    for s in a.send:
        e, _, h = s.rpartition(":")
        try:
            send += [(int(e or first), int(x, 16)) for x in h.replace(",", " ").split()]
        except ValueError:
            sys.exit('error: --send "%s": write bytes in hexadecimal, such as --send "48 69", or for engine 1 --send "1:48 69"' % s)
    send += [(first, b) for b in (a.text or "").encode()]
    wires = [(pad(x), pad(y)) for x, _, y in (w.partition(":") for w in a.wire)]
    if any(x[0] == "ui" or y[0] == "uo" for x, y in wires):
        sys.exit("error: --wire goes from an output to an input, such as --wire uo0:ui7")
    level = {"ui": 0x08, "uio": 0xFF}       # H_RX rests high; uio lines have pull-ups
    for s in a.set:
        (port, bit), v = pad(s.partition("=")[0]), s.partition("=")[2]
        level[port] = level[port] & ~(1 << bit) | int(v or 1) << bit
    c = Chip()
    c.boot(img)
    for e, b in send:
        c.host_in[e].append(b)
    t0, last, now, edges = c.cycle, c.cycle, None, []

    def pads():                             # level of every pad as a partner sees it; a released uio pad is high
        return c.uo & 0xCF | ((c.uio_out & c.uio_oe | ~c.uio_oe & 0xFF & level["uio"]) << 8)
    while c.cycle - t0 < (a.clocks or 1000000):
        new = pads()
        if new != now or any(c.host_in):
            last = c.cycle
        if new != now:
            edges.append((c.cycle - t0, new))
            now = new
        if not a.clocks and c.cycle - last > 5000:
            break
        inp = dict(level)
        for (p, b), (q, d) in wires:
            v = now >> (b + (8 if p == "uio" else 0)) & 1
            inp[q] = inp[q] & ~(1 << d) | v << d
        c.step(inp["ui"], inp["uio"])
    end = a.clocks or last - t0 + 1
    print("  %s to the chip: %s" % (plural(len(send), "byte"), " ".join("%02x" % b for _, b in send) or "none; give some with --send or --text"))
    moved = [k for k in range(16) if len({v >> k & 1 for _, v in edges}) > 1]
    gaps = [y[0] - x[0] for x, y in zip(edges[1:], edges[2:]) if y[0] - x[0] > 1]
    step = a.step or (min(gaps) if gaps else 1)
    name = lambda k: "uo_out[%d]" % k if k < 8 else "uio[%d]" % (k - 8)
    if not moved:
        print("  no output pad changed in %d clocks" % (c.cycle - t0))
    else:
        start = edges[1][0]
        n = (edges[-1][0] - start) // step + 3
        print("  pads: %s. One character is %s = %.3g us at %g MHz, _ is 0, ‾ is 1" % (plural(len(edges) - 1, "change"), plural(step, "clock"), step * 1e6 / hz, hz / 1e6))
        for k in moved:
            row, i = "", 0
            for x in range(min(n, a.width)):
                t = start + (x - 1) * step + step // 2
                while i + 1 < len(edges) and edges[i + 1][0] <= t:
                    i += 1
                row += "‾" if edges[i][1] >> k & 1 else "_"
            print("    %-9s %s%s" % (name(k), row, " ... (--width %d shows all)" % n if n > a.width else ""))
    if a.edges:
        for (_, old), (t, v) in zip(edges, edges[1:]):
            print("    clock %6d  %9.3f us  %s" % (t, t * 1e6 / hz, ", ".join("%s = %d" % (name(k), v >> k & 1) for k in moved if (old ^ v) >> k & 1)))
    for e in sorted(img.engines):
        got = ["%02x" % v if not v & 0x100 else "event %d" % (v & 0x3F) for _, v in c.host_out[e]]
        g = c.eng[e]
        state = [w for w, x in (("OVERRUN: an event came twice before the program took it", g.ovr), ("TRAP: the program reached a word that is no instruction", g.trap)) if x]
        print("  engine %d: %s to the host; %s; ended at address %03x" % (e, " ".join(got) or "nothing", "; ".join(state) or "no error", g.PC))


def main():
    p = argparse.ArgumentParser(prog="./cleo.sh", description="Assemble a program, or run it on the simulator.", add_help=True)
    sub = p.add_subparsers(dest="cmd", required=True)
    for cmd, text, more in (
        ("assemble", "Turn a program into the words of the chip and check its timing.",
         "examples:\n  ./cleo.sh assemble uart_tx                      a program of docs/spec/programs/\n  ./cleo.sh assemble build/tutorial/hello.s       your own file\n"
         "  ./cleo.sh assemble uart_tx -D BAUD=115200        another value for an .equ of the program\n\n"
         "Two programs in one image: ./cleo.sh fit finds the engines and addresses for them."),
        ("simulate", "Assemble a program, run it on the cycle-accurate simulator, and show what its pads do and what the host gets.",
         "examples:\n  ./cleo.sh simulate build/tutorial/hello.s --text Hi\n  ./cleo.sh simulate build/tutorial/hello.s --send \"48 69\" --edges\n"
         "  ./cleo.sh simulate build/tutorial/hello.s build/tutorial/listen.s --text Cleo --wire uo0:ui7\n\n"
         "For a partner that answers, and a result of PASS or FAIL, describe a test in YAML: ./cleo.sh scenario SCENARIO=<file>.")):
        s = sub.add_parser(cmd, description=text, epilog=more, formatter_class=argparse.RawDescriptionHelpFormatter)
        s.add_argument("program", nargs="+", help="a .s file, or a name from docs/spec/programs/ without .s")
        s.add_argument("-D", action="append", default=[], metavar="NAME=value", help="replace the value of an .equ; for one of several files: -D file.s:NAME=value")
        s.add_argument("--clk", type=int, metavar="HZ", help="clock of the chip: sets CLK_HZ of the program")
        if cmd == "assemble":
            s.add_argument("-o", metavar="base", help="name of the output files without ending, default build/<program>")
        else:
            s.add_argument("--send", action="append", default=[], metavar='"48 69"', help="bytes from the host, hexadecimal; \"1:48 69\" sends to engine 1")
            s.add_argument("--text", help="the same as text, to the first engine")
            s.add_argument("--wire", action="append", default=[], metavar="uo0:ui7", help="connect an output pad to an input pad")
            s.add_argument("--set", action="append", default=[], metavar="ui0=1", help="hold an input pad at a level; without it ui pads are 0 and uio pads 1")
            s.add_argument("--clocks", type=int, help="how long to run; default: until nothing has happened for 5000 clocks")
            s.add_argument("--edges", action="store_true", help="list every change of a pad with its clock and time")
            s.add_argument("--step", type=int, metavar="CLOCKS", help="clocks per character of the picture; default: the shortest pulse")
            s.add_argument("--width", type=int, default=100, metavar="N", help="longest row of the picture, default 100")
    a = p.parse_args()
    {"assemble": assemble, "simulate": simulate}[a.cmd](a)


if __name__ == "__main__":
    main()
