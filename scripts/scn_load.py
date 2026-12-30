# Loading of every scenario image through the host-link model of the ISS (docs/spec/cycles_design.md 4), exact clocks.
# usage: scn_load.py <out.json> [-j N]    or: scn_load.py check   (build every program and every scenario: one CRC/LFSR user per
# chip, no code in the data region of docs/spec/memmap.md next to another program, no open drain on uo_out, and no program with
# times for 50 MHz next to one built for another clock)
import csv, glob, json, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "sw"), os.path.join(ROOT, "host")]
from jspe_asm import Assembler, AsmError, decode     # noqa: E402
from jspe_iss import Chip, HostLink, play_bin, ESC   # noqa: E402
import image_rules                                   # noqa: E402

CSV = os.path.join(ROOT, "docs", "scenarios", "scenarios.csv")
PROG = os.path.join(ROOT, "docs", "spec", "programs")
LFSR_RULE = "one CRC/LFSR user per chip at a time; the assembler does not check this"
# builds that reach the data region, allowed only alone in an image (docs/spec/memmap.md, "Exception")
ALONE = {"lpc.s", "maple.s", "uart_mon.s", "spi_tgt.s"}


def rows():
    return list(csv.DictReader(open(CSV)))


def lfsr_users(img):
    # program files whose built words use the shared LFSR: a write or read of its registers, or TAPCFG with lfen (bit 3)
    code = [(img.file[a], w) for a, w in sorted(img.words.items())]
    init = [(f, w) for e in img.engines.values() for w, f, _ in e["init"]]
    out = set()
    for seq in (init, code):
        low = {}                                      # last li per file and register
        for f, w in seq:
            i, q = decode(w)
            m = i and i["name"]
            if m == "li":
                low[f, q["rd"]] = q["imm"]
            elif m in ("wcfg", "rcfg") and (16 <= q["creg"] <= 20 or m == "wcfg" and q["creg"] == 1 and low.get((f, q["rs"]), 0) & 8):
                out.add(os.path.basename(f))
    return sorted(out)


def mem_data():
    return int(re.search(r"(?m)^\.equ MEM_DATA, *(\d+)", open(os.path.join(PROG, "cleo_mem.inc")).read())[1])


def above(img, limit):
    # findings: words at or above the data limit that their program did not .reserve
    hit = {}
    for a in sorted(img.words):
        if a >= limit and a not in img.reserved:          # the assembler refuses a word that another program reserved
            hit.setdefault(os.path.basename(img.file[a]), []).append(a)
    alone = len(set(img.file.values())) == 1
    return ["%s has code at %d to %d, the data region starts at %d%s" % (f, v[0], v[-1], limit, "" if alone else ", with another program in the image")
            for f, v in hit.items() if not (alone and f in ALONE)]


def check():
    # every program and every scenario builds and keeps both rules; an image that breaks a rule is found
    limit, bad = mem_data(), []
    progs, own = sorted(glob.glob(os.path.join(PROG, "*.s"))), {}
    for p in progs:
        g = Assembler([(p, open(p).read())], {}).run()
        own[os.path.basename(p)] = g.clk
        bad += ["program: " + x for x in above(g, limit) + image_rules.uo_open_drain(g)]
    names = {p for p, c in own.items() if c is None}
    if names != set(image_rules.IN_CLOCKS):
        bad.append("host/image_rules.py IN_CLOCKS is not the list of programs without CLK_HZ: %s" % sorted(names ^ set(image_rules.IN_CLOCKS)))

    def clocks(r, g):
        return image_rules.mixed_clock({p: own[p] for p in r["program"].split()}, options(r), g.clk)
    imgs = {r["id"]: image(r) for r in rows()}
    bad += ["scenario %s: %s" % (i, x) for i, g in imgs.items() if g for x in above(g, limit) + image_rules.uo_open_drain(g)]
    bad += ["scenario %s: %s" % (r["id"], x) for r in rows() if imgs[r["id"]] for x in clocks(r, imgs[r["id"]])]
    try:
        image({"id": "self-test", "program": "uart_frm.s uart_gap.s", "options": "uart_frm.s:CRC=1 uart_gap.s:MODBUS=1"})
        bad.append("self-test: two LFSR users were not refused")
    except AsmError as e:
        if LFSR_RULE not in str(e):
            raise
    for prog, opts in (("uart_tx.s", "uart_tx.s:ORG=%d" % limit), ("maple.s uart_tx.s", "uart_tx.s:ENG=1")):
        if not above(image({"id": "self-test", "program": prog, "options": opts}), limit):
            bad.append("self-test: code above the data limit was not found: " + prog)
    od = Assembler([("od.s", ".engine 0\n.pad uo2, p0, od\n.entry a\na: jmp a\n")], {}).run()
    if not image_rules.uo_open_drain(od):
        bad.append("self-test: open drain on uo_out was not found")
    r = {"id": "self-test", "program": "uart_tx.s pwm.s", "options": "uart_tx.s:CLK_HZ=40000000 pwm.s:ENG=1 pwm.s:ORG=200"}
    if not clocks(r, image(r)) or clocks(dict(r, options=r["options"] + " pwm.s:PERIOD=800"), image(r)):
        bad.append("self-test: a program with times for 50 MHz in a 40 MHz image was not found, or refused with its times set")
    n = sum(g is not None for g in imgs.values())
    print("\n".join(bad) or "%d programs and %d scenario images built: one LFSR user each, no code at or above word %d next to another program, "
          "no open drain on uo_out, no mixed clocks"
          % (len(progs), n, limit))
    return bool(bad)


def options(row):
    return dict(x.split("=", 1) for x in re.sub(r"\[[^]]*\]", "", row["options"]).split())


def image(row):
    # the scenario's image: program files, -D options, and a pad move given as [pads: file.s uioA=uioB ...]
    if row["program"] == "none":
        return None
    defs = options(row)
    mv = re.search(r"\[pads: (\S+) ([^]]*)\]", row["options"])
    src = []
    for p in row["program"].split():
        t = open(os.path.join(PROG, p)).read()
        if mv and p == mv.group(1):
            for q in mv.group(2).split():
                a, b = q.split("=")
                t = re.sub(r"\.pad( +)%s\b" % a, r".pad\1" + b, t)
                t = re.sub(r"\b%d\b(?=[^\n]*BIND01)" % (8 + int(a[3:])), str(8 + int(b[3:])), t)
        if "[host: inv" in row["options"]:            # Manchester: pad inverted, receiver bind inverted
            t = t.replace(".pad uo3, p0", ".pad uo3, p0, inv").replace("li    R0, #4  ", "li    R0, #0x24")
        src.append((os.path.join(PROG, p), t))
    img = Assembler(src, defs).run()
    if len(lfsr_users(img)) > 1:
        raise AsmError("%s: %s: %s" % (row.get("id", "image"), " and ".join(lfsr_users(img)), LFSR_RULE))
    return img


class Host:
    # sends without gaps; clock of each command's first start bit and of its last stop bit's end
    def __init__(self, B=16):
        self.c, self.B = Chip(direct=False), B
        self.h = HostLink(16)
        self.wire = 0
        self.uo = []

    def step(self):
        lv = self.h.level(self.c)
        self.c.step(0x08 if lv else 0, 0)
        self.h.sample(self.c)

    def op(self, data, reply=0, limit=2000000):
        # send; wait for `reply` bytes; returns (clocks to the end of the last stop bit, clocks to the last reply byte)
        t0, n0 = self.c.cycle, len(self.h.got)
        self.h.send(data)
        self.wire += len(data)
        while not self.h.idle():
            self.step()
        t1 = self.c.cycle
        while len(self.h.got) < n0 + reply:
            self.step()
            if self.c.cycle - t1 > limit:
                raise RuntimeError("no reply")
        while reply and self.h.rx_state != "idle":
            self.step()
        return t1 - t0, self.c.cycle - t0

    def rate(self, B):
        r = self.op(bytes([ESC, 0x72, 0x01, {16: 0, 8: 1, 4: 2}[B], 0]))
        for _ in range(20):
            self.step()
        self.h.B = B
        return r


def reads(rec):
    # WRMEM command of play_bin -> the read-back command and its reply length: ESC C1, then 2n raw bytes
    a, n = rec[2] | rec[3] << 8, rec[4] + 1
    return bytes([ESC, 0x71, a & 255, a >> 8, n - 1]), 2 + 2 * n


def load(img, B):
    h = Host()
    out = {"B": B, "bytes": 0, "t": {}}
    t = out["t"]
    t["sync"] = h.op(bytes([ESC, 0x74]), 4)[1]
    assert h.h.got[-2:] == [0x10, 0x4A], h.h.got
    t["rate"] = 0
    if B != 16:
        c0 = h.c.cycle
        h.rate(B)
        h.op(bytes([ESC, 0x74]), 4)
        t["rate"] = h.c.cycle - c0
    h.wire, stage = 0, None
    recs = play_bin(img.bin_bytes())
    seen_exec = False
    for r in recs:
        code = r[1]
        if code == 0x70:
            k = "write"
        elif code == 0x72 and seen_exec:
            k = "pads_on"
        elif code == 0x72:
            k = "config" if "write" in t else "stop"
        elif code & 0xF0 == 0x60:
            k, seen_exec = "init", True
        elif code & 0xF0 == 0x30:
            k = "run"
        else:
            k = "stop"
        c0 = h.c.cycle
        if k == "run":
            h.op(r)
            t["run"] = h.c.cycle - c0
            break
        h.op(r)
        t[k] = t.get(k, 0) + h.c.cycle - c0
        if k == "write":
            c0 = h.c.cycle
            q, n = reads(r)
            h.op(q, n)
            t["read"] = t.get("read", 0) + h.c.cycle - c0
            data = h.h.got[-(n - 2):]
            assert bytes(data) == r[5:], "read-back differs"
    out["bytes"] = h.wire
    out["total"] = sum(v for k, v in t.items())
    t1, uo, n = h.c.cycle, (h.c.uo & ~0x30, h.c.uio_out, h.c.uio_oe), len(h.c.pad_trace)
    on = None
    for _ in range(3000):
        h.step()
        if on is None and any(e.run for e in h.c.eng):
            on = h.c.cycle
        now = (h.c.uo & ~0x30, h.c.uio_out, h.c.uio_oe)
        if now != uo:
            out["first_edge"] = h.c.cycle - t1
            break
    out["running"] = None if on is None else on - t1
    out["words"] = len(img.words)
    return out


def job(a):
    row, B = a
    t = time.time()
    r = load(image(row), B)
    return row["id"], dict(r, secs=round(time.time() - t, 2))


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        sys.exit(check())
    n = int(sys.argv[sys.argv.index("-j") + 1]) if "-j" in sys.argv else os.cpu_count()
    first, same = {}, {}
    for r in rows():
        i = image(r)
        if i:
            k = i.bin_bytes()
            first.setdefault(k, r)
            same[r["id"]] = first[k]["id"]
    res = {}
    with ProcessPoolExecutor(n) as ex:
        for i, d in ex.map(job, [(r, B) for B in (16, 8, 4) for r in first.values()], chunksize=4):
            res.setdefault(i, {})[str(d["B"])] = d
    json.dump({k: res[v] for k, v in same.items()}, open(sys.argv[1], "w"), indent=0)
    print(len(first), "images,", len(same), "scenarios")
