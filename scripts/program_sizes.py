#!/usr/bin/env python3
# Size and load time of every program, written to docs/spec/programs/README.md. Sizes: the assembler, default build. Load
# time: the bytes that Link.load() of host/jspe.py moves for the image, counted at its port. usage: program_sizes.py [--check]
import glob, os, re, struct, sys, tempfile, types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path[:0] = ["sw", "host"]
from jspe_asm import assemble  # noqa: E402
from mdblock import nb_tables  # noqa: E402

DOC = "docs/spec/programs/README.md"
CLK, RATES = 50_000_000, (16, 4)
ESC = 0x1B


def load_jspe():
    # host/jspe.py is MicroPython: only its clock functions are needed here
    import time
    t = types.ModuleType("time")
    t.ticks_ms, t.ticks_diff, t.sleep_ms = lambda: int(time.monotonic() * 1000), lambda a, b: a - b, lambda n: None
    old, sys.modules["time"] = sys.modules["time"], t
    try:
        import jspe
    finally:
        sys.modules["time"] = old
    return jspe


class Port:
    # counts the bytes each way and answers like a chip fresh from reset
    def __init__(self):
        self.sent = self.got = 0
        self.mem, self.out, self.addr, self.idle = [0] * 512, b"", None, True

    def cmd(self, b):
        self.sent += len(b)
        if self.addr is not None:                        # words of the WRMEM before
            w = struct.unpack("<%dH" % (len(b) // 2), b)
            self.mem[self.addr:self.addr + len(w)] = w
            self.addr = None
        elif b[1] == 0x70:
            self.addr = b[2] | b[3] << 8
        elif b[1] == 0x71:
            a, n = b[2] | b[3] << 8, b[4] + 1
            self.out += bytes((ESC, 0xC1)) + struct.pack("<%dH" % n, *self.mem[a:a + n])
        elif b[1] == 0x73:
            self.out += bytes((ESC, 0xC3, 0, 0))

    def read(self):
        b, self.out = self.out, b""
        self.got += len(b)
        return b

    def flow(self, on):
        pass

    def txdone(self):
        return True


def wire_bytes(jspe, img):
    link = object.__new__(jspe.Link)
    jspe.Parser.__init__(link)
    link.port, link.B, link.pads, link.idle, link.loaded = Port(), 16, None, {}, 0
    d = img.bin_bytes()
    clk = [struct.unpack("<I", p)[0] for t, p in jspe.records(d) if t == 6]
    link.clk_hz = clk[0] if clk else CLK
    with tempfile.NamedTemporaryFile() as f:
        f.write(d)
        f.flush()
        link.load(f.name)
    return link.port.sent + link.port.got


def names():
    # program -> (protocol, role) pairs of the table in docs/05_protocols.md 2; presets of other programs are no programs
    out = {}
    text = open("docs/05_protocols.md", encoding="utf-8").read().split("\n## 2. Every protocol", 1)[1].split("\n## 3. ", 1)[0]
    for line in text.splitlines():
        c = [x.strip() for x in line.split("|")[1:-1]]
        if len(c) < 12 or c[2].startswith("preset"):
            continue
        for p in re.findall(r"spec/programs/(\w+)\.s", c[2]):
            out.setdefault(p, []).append((c[0], c[1]))
    return out


def label(rows):
    by = {}
    for proto, role in rows:
        by.setdefault(proto, []).append(role)
    s = ["%s: %s" % (re.sub(r" \([^)]*\)", "", p), ", ".join(dict.fromkeys(re.sub(r" \([^)]*\)", "", x) for x in r))) for p, r in by.items()]
    return s[0] + (" and %d more" % (len(s) - 1) if s[1:] else "")


def page():
    jspe, rows, known = load_jspe(), [], names()
    for path in sorted(glob.glob("docs/spec/programs/*.s")):
        p = os.path.basename(path)[:-2]
        if p not in known:
            sys.exit("program_sizes: %s.s has no row in docs/05_protocols.md 2" % p)
        img = assemble([path], {})
        n = wire_bytes(jspe, img)
        ms = ["%.2f" % (n * 10 * b / CLK * 1000) for b in RATES]
        rows.append("| %s | [%s.s](%s.s) | %d | %d | %d | %s | %s |" % (label(known[p]), p, p, len(img.words), len(img.bin_bytes()), n, *ms))
    return """# Program sizes and load times

One row for each of the %d protocol programs in this folder, built with its default options: the 112 of the submitted set and `joybus_dev.s`, the [demo of a new protocol](../../10_demo_new_protocol.md).
What each program does: [05_protocols.md](../../05_protocols.md).

- Words: 16-bit words of program memory, out of 512. An option (`-D`) can change them.
- `.bin`: the image file in bytes, with its header, the register settings and the start-up instructions.
- Link bytes: all bytes on the host link during `load()` of [host/jspe.py](../../../host/jspe.py) into a chip fresh from reset, in both directions: command headers, program words, the read-back of every word, settings and start.
- Load time = link bytes x 10 bits x clocks per bit / 50 MHz. The link starts at 16 clocks per bit; 4 is its fastest setting and needs the PIO port of the loader.
- The table of measured load times in [06_timing.md](../../06_timing.md#load-time-of-every-program) differs by a few bytes: it includes a `SYNC` and the chip's answer times, and leaves out the four state registers that `load()` reads first.
- The time leaves out what the RP2350 spends in Python between commands. Nothing has been measured on a board.

| Protocol (mode) | File | Words | `.bin` bytes | Link bytes | Load, 16 clk/bit (ms) | Load, 4 clk/bit (ms) |
|---|---|---|---|---|---|---|
%s
""" % (len(rows), "\n".join(rows))


if __name__ == "__main__":
    t = nb_tables(page())
    if "--check" in sys.argv:
        if not os.path.exists(DOC) or open(DOC, encoding="utf-8").read() != t:
            sys.exit("program_sizes: %s is out of date, run scripts/program_sizes.py" % DOC)
        print("program_sizes: %d programs, 0 out of date" % t.count(".s]("))
    else:
        open(DOC, "w", encoding="utf-8").write(t)
        print("wrote", DOC)
