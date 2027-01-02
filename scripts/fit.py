#!/usr/bin/env python3
# Do these programs fit on the chip together? Builds each one with the assembler, reads what it uses, looks for free engines and
# addresses, then assembles the whole image. No rule here changes the assembler. docs/09_budgets.md explains the result.
# usage: fit.py prog ... [-D [file.s:]NAME=v] [--slots 0,1,0,1] [--clk HZ] [--wired uio0,ui1] [--fixed] [-o build/name]
#   prog: a name in docs/spec/programs or a path to a .s file; --wired: pads that two programs share on purpose;
#   --fixed: engines and addresses stay as they are written. Exit status: 0 fits, 1 does not fit, 2 wrong call
import itertools, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("sw", "host", "scripts")]
from jspe_asm import Assembler, AsmError, CREG, FORMATS, decode, pad_index, slot_chain, slot_gap, slot_lead  # noqa: E402
import image_rules  # noqa: E402
import scn_load  # noqa: E402

PROG = os.path.join(ROOT, "docs", "spec", "programs")
DEFAULT = 0xE4                                       # slot s belongs to engine s
FEEDER = {"eth_tx.s", "spw_tx.s"}                    # the host streams their data through the one memory feeder
ONLY_CLK = {"usb_ls.s": [48000000], "usb_hc.s": [48000000], "usb_sniff.s": [48000000]}  # headers; no .assert says so
OWN_MAP = {"usb_ls.s", "usb_hc.s", "usb_sniff.s"}    # SLOTS=0 only leaves the .slots line to another file: the map is still needed
# programs written to work as one: they share signal flags and pads on purpose
TEAMS = [{"spi_hd.s", "spi_dsmp.s"}, {"spi_hd.s", "qspi_smp.s"}, {"i2c_mc.s", "i2c_busw.s"}]
CLOCKS = (50000000, 48000000, 40000000, 20000000)
HOST = {"ui3", "uo4", "uo5"}
KINDS = {"engines": "e", "slots": "s", "clock": "c", "words": "m", "deadline": "d", "CRC unit": "l", "feeder": "f", "flags": "g",
         "pads": "p", "wiring": "w", "build": "b"}   # kind of clash -> its letter in docs/budget_pairs.csv, the hardest first


def opt(p, name):
    return p.equ.get(name, 0)


# what no count shows: program -> (holds if, text)
ADVICE = {
    "can2b.s": (lambda p: not opt(p, "SLOTS"), "SLOTS=0 needs longer bits: BIT 67 or more as a node, 64 with LISTEN=1, up to 140 with every option (header)"),
    "i2s.s": (lambda p: opt(p, "DUPLEX") and slot_gap(p.map, p.engines[0]) > 2,
              "with DUPLEX=1 at 48 kHz this map leaves no time for the codec's own delay: give the engine two slots, --slots 0,1,0,1"),
    "spi_tgt.s": (lambda p: True, "the controller must wait 8 clocks or more (160 ns at 50 MHz) from CS low to its first SCK edge"),
    "spi_mon.s": (lambda p: True, "CS must rise 2 clocks or more (40 ns at 50 MHz) after the last SCK edge"),
    "eth_tx.s": (lambda p: True, "the feeder reads memory only in slots that no engine uses: next to busy engines a frame can break off"),
    "spw_tx.s": (lambda p: True, "the feeder reads memory only in slots that no engine uses"),
}


class NoFit(Exception):
    pass


def mapname(m):
    return ",".join(str(m >> 2 * s & 3) for s in range(4))


def padname(i):
    return "uo%d" % i if i < 8 else "uio%d" % (i - 8)


class Build(Assembler):
    # the assembler as it is, with a slot map from outside and every .deadline reported instead of the first late one
    def __init__(self, sources, defines, slots=None):
        super().__init__(sources, defines)
        self.check, self.given, self.own = False, slots, {}

    def directive(self, d, args, raw):
        super().directive(d, args, raw)
        if d == ".slots":
            self.own[self.fc.path] = self.img.slotmap

    def analyse(self):
        if self.given is not None:
            self.img.slotmap = self.given
        super().analyse()


S_FROM = ("mov", "push", "pushh", "tset", "add", "adc", "sub", "cmp", "and", "or", "xor", "tst", "shl", "shr", "rlc", "rrc", "wcfg")
S_BOTH = ("addi", "cmpi", "add", "adc", "sub", "cmp", "and", "or", "xor", "tst")


def constants(ws):
    # (creg, value or None) of every wcfg: the value from the last li / lih of that register before it
    reg, out = {}, []
    for w in ws:
        i, f = decode(w)
        n = i["name"] if i else None
        if n == "li":
            reg[f["rd"]] = f["imm"]
        elif n == "lih" and f["rd"] in reg:
            reg[f["rd"]] = reg[f["rd"]] & 0xFF | f["imm"] << 8
        elif n == "wcfg":
            out.append((f["creg"], reg.get(f["rs"])))
        elif n in ("addi", "pull", "pullh", "ld", "rcfg") or n in S_BOTH + S_FROM and "rd" in f:
            reg.pop(f["rd"], None)                   # changed at run time
    return out


def field(creg, name, v):
    hi, lo = CREG[creg]["fields"][name]
    return v >> lo & (1 << hi - lo + 1) - 1


def engine_use(ws, drives=()):
    # what the words of one engine use: logical pins read, bindings, flags, FIFO directions; drives: its pins with a pad
    idx = {c["index"]: n for n, c in CREG.items()}
    conf = {n: {c["reset"]} for n, c in CREG.items() if c["scope"] == "engine"}
    unknown = set()
    for c, v in constants(ws):
        if v is None:
            unknown.add(idx.get(c))
        elif idx.get(c) in conf:
            conf[idx[c]].add(v)
    if len(conf["SHCFG"]) > 1:                       # the reset value counts only if nothing replaces it
        conf["SHCFG"].discard(CREG["SHCFG"]["reset"])
    told = {idx.get(c): {v for c2, v in constants(ws) if c2 == c and v is not None} for c, _ in constants(ws)}
    bound = {p: {field(b, "p%d_src" % p, v) for v in told.get(b, ())} for p in range(4) for b in ["BIND01" if p < 2 else "BIND23"]}
    for p, v in bound.items():                       # ui0 = 0 in half of a BIND write that sets the other pin
        if p in drives or len(v) > 1:
            v.discard(0)
    names = [(decode(w)[0] or {}).get("name") for w in ws]
    keeps = any(n in ("jb", "jnb", "jpar", "jnpar", "jrun", "jnrun") or n in S_FROM and decode(w)[1].get("rs") == 3 or n in S_BOTH and
                decode(w)[1].get("rd") == 3 or n in ("ld", "st") and (decode(w)[1]["mode"] > 1 or decode(w)[1].get("rs") == 3) for n, w in zip(names, ws)) \
        or any(field("SHCFG", "apush", v) for v in conf["SHCFG"]) or any(field("TAPCFG", "lfen", v) for v in conf["TAPCFG"]) \
        or any(field("CC0", "sel_a", v) == 14 or field("CC0", "sel_b", v) == 14 for c in ("CC0", "CC1") for v in conf[c]) or "jmis" in names or "jnmis" in names
    pins, sets, reads, fin, fout, cells, shifts = set(), set(), set(), False, False, set(), False
    for w in ws:
        i, f = decode(w)
        if i is None:
            continue
        n, g = i["name"], f.get("g", 0) if FORMATS[i["format"]]["guarded"] else 0
        if g >= 8:
            pins.add(g & 3)
        cells |= {5: {"CC0"}, 6: {"CC1"}}.get(g, set())
        fin |= g == 3 or n in ("pull", "pullh", "jrx", "jnrx")
        fout |= g == 4 or n in ("push", "pushh", "evt")
        if n in ("jhi", "jlo"):
            pins.add(f["pin"])
        elif n in ("jc0", "jnc0", "jc1", "jnc1"):
            cells.add("CC" + n[-1])
        elif n == "watch":
            cells |= {"CC%d" % k for k in range(2) if f["m"] >> k & 1}
        elif n == "smp" or n == "pin" and f["s"] and keeps:
            pins |= {field("SHCFG", "inpin", v) for v in conf["SHCFG"]}
            shifts = True
        elif n in ("sset", "sclr"):
            sets.add(f["n"])
        elif n == "rcfg" and f["creg"] == CREG["SIG"]["index"]:
            reads |= set(range(8))
    for v in conf["SHCFG"]:
        fin, fout = fin | bool(field("SHCFG", "apull", v)), fout | bool(field("SHCFG", "apush", v))
    for c in cells:
        for v in conf[c]:
            lut = field(c, "lut", v)                 # bit (b << 1 | a): an input counts only if the result depends on it
            pins |= {s & 3 for s, k in ((field(c, "sel_a", v), 1), (field(c, "sel_b", v), 2))
                     if s < 12 and any(lut >> x & 1 != lut >> (x ^ k) & 1 for x in range(4))}
    pins |= {field("TCFG", "spin", v) for v in conf["TCFG"] if field("TCFG", "sedge", v)}
    if shifts and "SHCFG" in unknown:                # the pin is computed: every pin bound on purpose may be it
        pins |= {p for p in range(4) if bound[p] - {0}}
    src = set().union(*(bound[p] for p in pins))
    return {"in": {("ui%d" % s if s < 8 else "uio%d" % (s - 8)) for s in src if s < 16}, "sets": sets,
            "reads": reads | {s - 16 for s in src if 16 <= s < 24}, "fin": fin, "fout": fout, "unknown": unknown - {None}}


class Use:
    # one program, built alone: everything that another program could take from it
    def __init__(self, path, defs=None, slots=None):
        self.path, self.file, self.defs = path, os.path.basename(path), dict(defs or {})
        a = Build([(path, open(path, encoding="utf-8").read())], self.defs, slots)
        img = a.run()
        self.equ, self.own = img.equ[path], a.own.get(path)
        self.map, self.clk, self.reserved = img.slots(), img.clk, set(img.reserved)
        self.wrong = image_rules.uo_open_drain(img)
        n, self.lines = {}, {}                       # (file, line, n-th word of the line) -> address
        for x in sorted(img.words):
            k = img.src[x][:2]
            n[k] = n.get(k, -1) + 1
            self.lines[k + (n[k],)] = x
        self.engines = sorted(img.engines)
        self.words, self.data = set(img.words), set(img.reserved) - set(img.words)
        # two engines may run the same code, stored under one of them
        code = [x for x in sorted(img.words) if not re.match(r"\s*(?:\w+\s*:)?\s*\.(?:word|space)\b", img.src[x][2], re.I)]
        ws = {e: [w for w, _, _ in d["init"]] + [img.words[x] for x in code if img.owner[x] == e or img.owner.get(d["entry"]) != e]
              for e, d in img.engines.items()}
        lp = {(c >> 2 & 3, c & 3) for d in img.engines.values() for c in d["pads"].values()}
        self.use = {e: engine_use(w, {p for e2, p in lp if e2 == e}) for e, w in ws.items()}
        pads = {padname(i): bool(c & 0x20) for d in img.engines.values() for i, c in d["pads"].items()}
        self.out = pads                              # pad -> open drain
        self.inp = set().union(*(u["in"] for u in self.use.values()))
        self.sets = set().union(*(u["sets"] for u in self.use.values()))
        self.reads = set().union(*(u["reads"] for u in self.use.values()))
        self.lfsr = bool(scn_load.lfsr_users(img))
        self.filt = {padname(i) if i >= 8 else "ui%d" % i for i in range(16) if img.filt >> i & 1}
        self.late = [d for d in img.deadlines if d["bound"] > d["n"]]
        self.margin = min(((d["n"] - d["bound"], d["n"]) for d in img.deadlines), default=None)

    def drops(self):
        # -D SLOTS=0 gives slots back and the program still works
        return bool(opt(self, "SLOTS")) and self.file not in OWN_MAP

    def ref(self):
        # the slot map this program was written for
        if self.own is None and self.file in OWN_MAP and "SLOTS" in self.equ:
            return use(self.path, dict(self.defs, SLOTS="1"), self.map).own
        return DEFAULT if self.own is None else self.own

    def slots_worse(self):
        # engines whose longest wait for memory is longer than in the map the program was written for
        ref = self.ref()

        def need(f, e):                              # an engine without a slot there: as the engines that have one
            return f(ref, e) if f(ref, e) is not None else min(f(ref, x) for x in range(4) if f(ref, x) is not None)
        return [e for e in self.engines if any(f(self.map, e) is not None and f(self.map, e) > need(f, e) for f in (slot_gap, slot_chain, slot_lead))]


_cache, _text = {}, {}


def use(path, defs, slots=None):
    k = path, tuple(sorted(defs.items())), slots
    if k not in _cache:
        try:
            _cache[k] = Use(path, defs, slots)
        except AsmError as x:
            _cache[k] = x
    if isinstance(_cache[k], AsmError):
        raise _cache[k]
    return _cache[k]


def options(path, word):
    # names after .engine or .org that are plain numbers in the file: -D moves them
    if path not in _text:
        _text[path] = open(path, encoding="utf-8").read()
    t = _text[path]
    names = dict.fromkeys(re.findall(r"(?m)^\s*\.%s +(\w+)\b" % word, t))
    return [n for n in names if re.search(r"(?m)^\s*\.equ +%s, *\d+(?: *\+ *\d+ *\* *\w+)? *(?:;|$)" % n, t)
            or n == "ORG" and re.search(r"(?m)^\s*\.equ +ORG,", t)]


def for_file(path, defs):
    # options that reach this program: "file.s:NAME", or "NAME" if it has that .equ
    f, out = os.path.basename(path), {}
    if path not in _text:
        _text[path] = open(path, encoding="utf-8").read()
    for k, v in defs.items():
        a, _, n = k.rpartition(":")
        if a == f or not a and re.search(r"(?m)^\s*\.equ +%s," % re.escape(n), _text[path]):
            out[n] = str(v)
    return out


def clash_words(a, b):
    return (a.words | a.data) & (b.words | b.data)


def limit():
    return scn_load.mem_data()


def outside(u, n):
    # code in the fixed data words: allowed only alone in an image (docs/spec/memmap.md)
    return bool(n > 1 and [x for x in u.words if x >= limit() and x not in u.reserved])


def pads_text(paths):
    names = [n for p in paths for n in re.findall(r"(?m)^\s*\.equ +(\w*PIN\w*|DIO\w*),", _text.get(p, ""))]
    return " Options for pins: %s." % ", ".join(dict.fromkeys(names)) if names else ""


def team(a, b):
    return any({a.file, b.file} == t for t in TEAMS)


def pad_rules(us, wired):
    # one pad, one wire: a pad that two programs name needs a word from the user
    bad = []
    for a, b in itertools.combinations(us, 2):
        both = sorted(set(a.out) & set(b.out))
        if both:
            bad.append(("pads", "%s: %s and %s both drive this, and a pad has one owner. Change the .pad line in a copy of one.%s"
                        % (", ".join(both), a.file, b.file, pads_text([a.path, b.path]))))
        if team(a, b):
            continue
        for x, y in ((a, b), (b, a)):
            ps = sorted((set(x.out) & y.inp) - set(y.out) - wired)
            if ps:
                bad.append(("wiring", "%s: %s drives this and %s listens there, so it hears %s and not the outside. If you want that: "
                            "--wired %s.%s" % (", ".join(ps), x.file, y.file, x.file, ",".join(ps), pads_text([x.path, y.path]))))
        ps = sorted((a.inp & b.inp) - set(a.out) - set(b.out) - wired)
        if ps:
            bad.append(("wiring", "%s: %s and %s both listen there, so they get the same signal. If you want that: --wired %s.%s"
                        % (", ".join(ps), a.file, b.file, ",".join(ps), pads_text([a.path, b.path]))))
    return bad


def shared_rules(us):
    # parts of the chip that exist once
    bad = []
    crc = [u.file for u in us if u.lfsr]
    if len(crc) > 1:
        bad.append(("CRC unit", "%s all use the one CRC unit (LFSR): both checksums would be wrong" % " and ".join(crc)))
    fed = [u.file for u in us if u.file in FEEDER]
    if len(fed) > 1:
        bad.append(("feeder", "%s both need the one memory feeder" % " and ".join(fed)))
    for a, b in itertools.combinations(us, 2):
        g = a.sets & (b.sets | b.reads) | b.sets & (a.sets | a.reads)
        if g and not team(a, b):
            bad.append(("flags", "%s and %s both use signal flag %s: renumber it in one of them, its name is an .equ near the top"
                        % (a.file, b.file, ", ".join(map(str, sorted(g))))))
    return bad


def slot_rules(us, m):
    bad = []
    for u in us:
        for e in u.engines:
            if slot_gap(m, e) is None:
                who = [x for x in us if x.own is not None and x is not u]
                bad.append(("slots", "E%d (%s) has no memory slot in the map %s%s, so it cannot run" % (
                    e, u.file, mapname(m), " that %s sets" % who[0].file if who and who[0].own == m else "")
                    + (". Option: -D %s:SLOTS=0, see its header" % who[0].file if who and who[0].drops() else "")))
        if u.slots_worse():
            e, ref = u.slots_worse()[0], u.ref()
            hint = " Option: -D %s:SLOTS=0, see its header." % u.file if u.drops() else ""
            bad.append(("slots", "%s was written for the slot map %s, where E%d gets memory every %d clocks at worst; in %s it is every %d.%s"
                        % (u.file, mapname(ref), e, slot_gap(ref, e) or slot_gap(ref, ref & 3), mapname(m), slot_gap(m, e), hint)))
        for d in u.late:
            bad.append(("deadline", "%s line %d: .deadline %d, but the path needs %d clocks in the slot map %s"
                        % (u.file, d["line"], d["n"], d["bound"], mapname(m))))
    return bad


def engine_sets(path, fixed):
    # engine options of a program: list of {name: engine}, the written ones first
    names = [] if fixed else options(path, "engine")
    return [dict(zip(names, map(str, c))) for c in itertools.permutations(range(4), len(names))] if names else [{}]


def starts(taken, size):
    # addresses for a block, low first: after each used stretch, at a multiple of 16 if that fits (or 8: some tables need it)
    out = []
    for x in [0] + sorted(x + 1 for x in taken if x + 1 not in taken):
        for at in dict.fromkeys(((x + 15) // 16 * 16, (x + 7) // 8 * 8, x)):
            if at + size <= limit() and not any(y in taken for y in range(at, at + size)):
                out.append(at)
                break
    return out + [at for at in range(0, limit() - size + 1, 32) if at not in out and not any(y in taken for y in range(at, at + size))]


def move(u, others, slots):
    # the program at other addresses, clear of the others, or None
    names = options(u.path, "org")
    taken = set().union(*(o.words | o.data for o in others)) if others else set()
    if len(u.words) + len(taken & set(range(limit()))) > limit():
        return None
    if u.data & taken:                               # its data region first: TOP is the end of it, BUF its start
        d = dict(u.defs)
        opts = [("TOP", min([x for o in others for x in o.data] or [limit()]))] if "TOP" in u.equ else \
            [("BUF", x) for x in starts(taken, len(u.data))[-2:]] if "BUF" in u.equ else []
        for k, v in opts:
            try:
                w = use(u.path, dict(d, **{k: str(v)}), slots)
            except AsmError:
                continue
            if not w.data & taken:
                return w if not any(clash_words(w, o) for o in others) and not outside(w, 2) else move(w, others, slots)
        return None
    if not names:
        return None
    size = groups(u, names, slots)

    def go(left, d, busy):
        if not left:
            try:
                v = use(u.path, d, slots)
            except AsmError:
                return None
            return None if any(clash_words(v, o) for o in others) or outside(v, 2) else v
        n = left[0]
        for at in starts(busy, size[n]):
            v = go(left[1:], dict(d, **{n: str(at)}), busy | set(range(at, at + size[n])))
            if v:
                return v
        return None
    return go(names, dict(u.defs), taken)


def place(us, defs, slots, fixed):
    # addresses: programs stay where they are if they can, the largest first; if that fails, everything is packed from word 0
    bad = None
    for pack in (False,) if fixed else (False, True):
        done = {}
        for k in sorted(range(len(us)), key=lambda k: (bool(options(us[k].path, "org")), -len(us[k].words) - len(us[k].data))):
            u, others = us[k], list(done.values())
            stays = not any(clash_words(u, o) for o in others) and not outside(u, len(us))
            v = u if stays and not (pack and options(u.path, "org")) else None if fixed else move(u, others, slots) or (u if stays else None)
            if v is None:
                break
            done[k] = v
        else:
            return [done[k] for k in range(len(us))]
        bad = bad or (u, next((o for o in others if clash_words(u, o)), None))
    u, o = bad
    need, room = sum(len(x.words | x.data) for x in us), limit()
    text = "%d words needed (%s), and words 0-%d are open to programs" % (
        need, ", ".join("%s %d%s" % (x.file, len(x.words | x.data), " of them %d data" % len(x.data) if x.data else "") for x in us), room - 1)
    if o:
        text += "; %s and %s meet at word %d" % (u.file, o.file, min(clash_words(u, o)))
        if not options(u.path, "org"):
            text += ", and %s has no ORG option to move it" % u.file
    raise NoFit("words", text + "." + data_text(us))


def data_text(us):
    out = []
    for u in us:
        names = [n for x in re.findall(r"(?m)^\s*\.reserve +([^;\n]+)", _text.get(u.path, "")) for n in re.findall(r"[A-Z]\w+", x)]
        names += [n for n in ("TOP", "SIZE", "PAGE", "NREG", "FBUF") if n in u.equ]
        names = [n for n in dict.fromkeys(names) if n in u.equ and re.search(r"(?m)^\.equ +%s," % n, _text.get(u.path, ""))]
        if u.data and names:
            out.append(" Data size of %s: %s." % (u.file, ", ".join(names)))
    return "".join(out)


def groups(u, names, slots):
    # .org option -> number of words that move with it
    if len(names) == 1:
        own = [x for x in u.words if x not in u.reserved]
        return {names[0]: max(own) - min(own) + 1}
    out = {}
    for n in names:
        try:
            v = use(u.path, dict(u.defs, **{n: str(int(u.equ[n]) + 1)}), slots).lines
        except AsmError:
            v = {}
        mv = [x for k, x in u.lines.items() if v.get(k, x) != x]
        out[n] = max(mv) - min(mv) + 1 if mv else len(u.words)
    return out


def clocks(paths, defs, clk):
    # clock -> options of each program, for every clock at which all of them build
    out, why = {}, []
    alone = [use(p, for_file(p, defs)) for p in paths]
    cand = [clk] if clk else list(dict.fromkeys([u.clk for u in alone if u.clk] + list(CLOCKS)))
    if not clk and all(u.clk in (None, 50000000) for u in alone):
        cand = [50000000]
    for c in cand:
        ds, bad = [], []
        for p, u in zip(paths, alone):
            d = for_file(p, defs)
            if c not in ONLY_CLK.get(u.file, [c]):
                bad.append("%s runs at %g MHz only" % (u.file, ONLY_CLK[u.file][0] / 1e6))
            if u.clk is not None and u.clk != c:
                if "CLK_HZ" in d:
                    bad.append("%s is set to %g MHz" % (u.file, u.clk / 1e6))
                d["CLK_HZ"] = str(c)
            try:
                use(p, d)
            except AsmError as x:
                bad.append("%s at %g MHz: %s" % (u.file, c / 1e6, x))
            bad += [x.split(": ", 1)[1] for x in image_rules.mixed_clock({p: u.clk}, {"%s:%s" % (u.file, k): v for k, v in d.items()}, c)]
            ds.append(d)
        if bad:
            why.append((len(set(bad)), "%s%s" % ("" if clk else "nearest is %g MHz: " % (c / 1e6), "; ".join(dict.fromkeys(bad)))))
        else:
            out[c] = ds
    return out, why


def fit(paths, defs=None, slots=None, clk=None, wired=(), fixed=False, brief=False):
    # -> (list of Use as placed, []) or (None, [(kind, text), ...]); brief: no search for addresses once something else is wrong
    defs, wired = defs or {}, set(wired)
    try:
        alone = [use(p, for_file(p, defs)) for p in paths]
    except AsmError as x:
        return None, [("build", str(x))]
    bad = [("build", x) for u in alone for x in u.wrong]
    bad += pad_rules(alone, wired) + shared_rules(alone)
    n = sum(len(u.engines) for u in alone)
    if n > 4:
        bad.append(("engines", "%d engines needed (%s), the chip has 4" % (n, ", ".join("%s %d" % (u.file, len(u.engines)) for u in alone))))
    try:
        by_clk, why = clocks(paths, defs, clk)
    except AsmError as x:
        return None, [("build", str(x))]
    if not by_clk:
        bad.append(("clock", ("" if clk else "no clock suits all; ") + min(why, key=lambda t: t[0])[1]))
    best = None
    for c, ds in by_clk.items():
        if n > 4:
            break
        sets = [engine_sets(p, fixed) for p in paths]
        choices = [[{k: v for k, v in s.items()} for s in ss if all(k not in for_file(p, defs) or for_file(p, defs)[k] == v for k, v in s.items())] or [{}]
                   for p, ss in zip(paths, sets)]
        written = [{k: str(u.equ[k]) for k in (cs[0] if cs else {})} for u, cs in zip(alone, choices)]
        combos = sorted(itertools.product(*choices), key=lambda t: sum(x != w for x, w in zip(t, written)))
        for combo in combos:
            try:
                us = [use(p, dict(d, **{k: v for k, v in s.items() if v != w.get(k) or k in d}), slots) for p, d, s, w in zip(paths, ds, combo, written)]
            except AsmError:
                continue
            used = [e for u in us for e in u.engines]
            if len(used) != len(set(used)):
                e = next(e for e in used if used.count(e) > 1)
                got = [("engines", "E%d: %s both run on it%s" % (e, " and ".join(u.file for u in us if e in u.engines),
                                                               "" if fixed else ", and no other choice of engines is free"))]
            else:
                own = [u for u in us if u.own is not None]
                m = slots if slots is not None else own[0].own if own else DEFAULT
                try:
                    us = [use(u.path, u.defs, m) if u.map != m else u for u in us]
                    got = slot_rules(us, m)
                    if not got and not (brief and bad):
                        us = place(us, defs, m, fixed)
                        if not bad:
                            return us, []
                except NoFit as x:
                    got = [x.args]
                except AsmError as x:
                    got = [("build", str(x))]
            rank = (min("engines words build slots deadline".split().index(k) if k in ("engines", "words", "build") else 9 for k, _ in got) if got else 10, -len(got))
            if best is None or rank > best[0]:
                best = rank, got
            if not got:
                break
    if best:
        bad += best[1]
    return None, list(dict.fromkeys(bad))


def changes(us):
    # -D options that differ from the files, with the file name in front
    return ["%s:%s=%s" % (u.file, k, v) for u in us for k, v in u.defs.items()]


def whole(us, out=None):
    # the image, by the assembler itself: this is the proof
    own = [u for u in us if u.own is not None]
    src = [(u.path, open(u.path, encoding="utf-8").read()) for u in us]
    m = us[0].map
    if m != (own[0].own if own else DEFAULT):
        src = [(p, re.sub(r"(?m)^(\s*)\.slots\b", r"\1; .slots", t)) for p, t in src] + [("slots.s", ".slots %s\n" % mapname(m))]
    img = Assembler(src, dict(x.split("=", 1) for x in changes(us))).run()
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        for ext, data in (("hex", img.hex_text()), ("lst", img.lst_text()), ("bin", img.bin_bytes())):
            with open("%s.%s" % (out, ext), "wb" if ext == "bin" else "w") as f:
                f.write(data)
    return img


def spans(s):
    out = []
    for x in sorted(s):
        if out and out[-1][1] == x - 1:
            out[-1][1] = x
        else:
            out.append([x, x])
    return ", ".join("%d-%d" % (a, b) if a != b else str(a) for a, b in out)


def pads(u):
    # "uo0" output, "uio5 od" open drain, "ui1 in" input; a pad that is driven and read back appears once
    k = lambda p: (p.startswith("uio"), not p.startswith("uo"), p)
    return ([p + (" od" if u.out[p] else "") for p in sorted(u.out, key=k)] + [p + " in" for p in sorted(u.inp - set(u.out), key=k)])


def report(us):
    lines, m = [], us[0].map
    for u in us:
        gap = max(slot_gap(m, e) for e in u.engines)
        lines.append("  %-18s %s  words %s%s  pads %s  memory every %d clk%s" % (
            u.file, "+".join("E%d" % e for e in u.engines), spans(u.words), ", data %s" % spans(u.data) if u.data else "",
            ", ".join(pads(u)), gap, "  deadline margin %d clk" % u.margin[0] if u.margin else "  no .deadline"))
    n = sum(len(u.words) + len(u.data) for u in us)
    taken = set().union(*(set(u.out) | u.inp for u in us)) | HOST
    free = [p for p in ["uo%d" % i for i in range(8)] + ["uio%d" % i for i in range(8)] + ["ui%d" % i for i in range(8)] if p not in taken]
    clk = next((u.clk for u in us if u.clk), None)
    lines.append("  in all: %d of 4 engines, %d of 512 words, slot map %s, clock %s" % (
        sum(len(u.engines) for u in us), n, mapname(m), "%g MHz" % (clk / 1e6) if clk else "50 MHz, or as the times in the program say"))
    lines.append("  free pads: %s" % " ".join(free))
    return lines


def advice(us):
    out = [u.file + ": " + ADVICE[u.file][1] for u in us if u.file in ADVICE and ADVICE[u.file][0](u)]
    out += ["%s: no .deadline in the program, so its reaction time is covered by its tests and not by this check" % u.file for u in us if u.margin is None]
    for a, b in itertools.permutations(us, 2):
        out += ["%s: the input filter that %s switches on delays this pad for %s too, by 2 clocks" % (p, a.file, b.file) for p in sorted(a.filt & b.inp)]
    return out


def find(name):
    for p in (name, os.path.join(PROG, name), os.path.join(PROG, name + ".s")):
        if p.endswith(".s") and os.path.isfile(p):
            return p
    raise ValueError("no program '%s' in docs/spec/programs, and no such .s file" % name)


def slotmap(s):
    e = s.replace(" ", "").split(",")
    if len(e) != 4 or any(x not in ("0", "1", "2", "3") for x in e):
        raise ValueError("--slots takes the owners of the four slots, for example 0,1,0,1")
    return sum(int(x) << 2 * k for k, x in enumerate(e))


def main(argv):
    names, defs, slots, clk, wired, fixed, out = [], {}, None, None, set(), False, None
    try:
        it = iter(argv)
        for a in it:
            if a == "-D" or a.startswith("-D"):
                k, eq, v = (next(it) if a == "-D" else a[2:]).partition("=")
                if not eq:
                    raise ValueError("-D takes NAME=value or file.s:NAME=value")
                defs[k] = v
            elif a == "--slots":
                slots = slotmap(next(it))
            elif a == "--clk":
                clk = int(next(it))
            elif a == "--wired":
                wired |= set(next(it).split(","))
            elif a == "--fixed":
                fixed = True
            elif a == "-o":
                out = next(it)
            elif a.startswith("-"):
                raise ValueError("unknown option %s" % a)
            else:
                names.append(a)
        for w in wired:
            pad_index(w)
        paths = [find(n) for n in names]
        if not paths:
            raise ValueError("name the programs, for example: fit.py uart_tx spi_ctrl")
        if len({os.path.basename(p) for p in paths}) < len(paths):
            raise ValueError("a program is listed twice: make a copy with another name and give the copy too")
        for k in defs:
            if not any(k.rpartition(":")[2] in for_file(p, {k: 0}) for p in paths):
                raise ValueError("-D %s matches no .equ of these programs" % k)
    except (ValueError, AsmError, StopIteration) as x:
        print("fit: %s" % (x if str(x) else "an option without its value"))
        return 2
    us, bad = fit(paths, defs, slots, clk, wired, fixed)
    if not bad:
        try:
            whole(us, out)
        except AsmError as x:
            bad = [("build", str(x))]
    if bad:
        print("DOES NOT FIT")
        print("\n".join("  %s: %s" % b for b in bad))
        return 1
    print("FITS")
    print("\n".join(report(us)))
    ch, m, own = changes(us), us[0].map, [u.own for u in us if u.own is not None]
    print("  assemble: python3 sw/jspe_asm.py %s-o build/image" % "".join(
        ["-D %s " % x for x in ch] + ["%s " % (os.path.relpath(p, ROOT) if p.startswith(ROOT) else p) for p in paths]))
    if m != (own[0] if own else DEFAULT):
        print("  slot map: add the line  .slots %s  to one of the files" % mapname(m).replace(",", ", "))
    if out:
        print("  image: %s.bin" % out)
    for x in advice(us):
        print("  note: " + x)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
