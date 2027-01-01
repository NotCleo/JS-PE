import hashlib, os, re, sys
from xml.sax.saxutils import escape
import mdblock
import yaml

# ISA reference card from docs/spec/isa.yaml (D550): formats figure, tables of docs/04_isa.md 12, PDF.
# Bits, opcodes, fields, flags and enums come from isa.yaml; the text dicts below must cover it exactly.
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
YAML = "docs/spec/isa.yaml"
SVG = "diagrams/08_isa/formats.{}.svg"
MD = "docs/04_isa.md"                                  # between <!-- isa_card:begin --> and <!-- isa_card:end -->
PDF = "docs/04_isa_card.pdf"
GH = "https://github.com/NotCleo/JS-PE/blob/main/"

LETTER = {"pa": "p", "aa": "a", "pb": "q", "ab": "b", "s": "s", "rr": "r", "g": "g", "pin": "p", "rel": "r",
          "rd": "d", "rs": "s", "n": "n", "m": "m", "c": "c", "imm": "i", "addr": "a", "rb": "b", "mode": "m",
          "creg": "c"}
KIND = {"pa": "pin", "aa": "pin", "pb": "pin", "ab": "pin", "s": "pin", "rr": "pin", "pin": "pin", "mode": "pin",
        "g": "guard", "rd": "reg", "rs": "reg", "rb": "reg", "creg": "reg",
        "rel": "imm", "imm": "imm", "addr": "imm", "n": "imm", "m": "imm", "c": "imm"}
FLAG = {"z": "Z", "cy": "CY", "b": "B", "par": "PAR", "run": "RUN", "w": "N", "ovr": "OVR"}
OPND = {"pin": "pK", "rel7": "label", "addr9": "label", "imm8": "#imm8", "simm8": "#simm8", "creg": "creg"}

DESC = {
    "pin": "pin actions, shift-in, micro-loop (rr)",
    "jlo": "jump if logical pin pK is 0", "jhi": "jump if logical pin pK is 1",
    "mov": "copy a register; mov rd, T captures the timer",
    "push": "send the low byte to the host", "pushh": "send the high byte to the host",
    "pull": "take a host byte, zero-extended", "pullh": "take a host byte into the high half",
    "tsync": "start the timer, periodic", "tstop": "stop the timer", "tset": "start the timer, one-shot",
    "smp": "sample the input pin, no shift", "wrst": "restart the shifter word",
    "ovclr": "clear the sticky overrun flag", "ret": "return from call or call watcher",
    "halt": "stop the engine, notify the host", "sset": "set signal flag G n", "sclr": "clear signal flag G n",
    "watch": "enable watchers (bit k = watcher k)", "evt": "send event code c in stream order",
    "li": "load low byte", "lih": "load high byte", "addi": "add signed immediate", "cmpi": "compare with immediate",
    "add": "add", "adc": "add with carry", "sub": "subtract (CY = no borrow)", "cmp": "compare (CY = rd >= rs)",
    "and": "bitwise and", "or": "bitwise or", "xor": "bitwise exclusive or", "tst": "test bits",
    "shl": "shift left by one", "shr": "shift right by one (logical)", "rlc": "rotate left through CY",
    "rrc": "rotate right through CY", "jmpa": "absolute jump, folded", "call": "call a subroutine",
    "ld": "load a word", "st": "store a word", "wcfg": "write a configuration register",
    "rcfg": "read a configuration register",
}
OPER = {
    "pin": "pK <- a; pJ <- b; s: S <- shift(S, bin)",
    "jlo": "if pK == 0: PC <- PC + 1 + rel7", "jhi": "if pK == 1: PC <- PC + 1 + rel7",
    "mov": "rd <- rs", "push": "TXF <- rs[7:0]", "pushh": "TXF <- rs[15:8]", "pull": "rd <- zext(RXF)",
    "pullh": "rd[15:8] <- RXF", "tsync": "T <- P; periodic", "tstop": "T holds", "tset": "T <- rs; one-shot",
    "smp": "B, PAR, RUN <- tap(bin)", "wrst": "N <- 0; PAR <- podd; RUN <- 0", "ovclr": "OVR <- 0",
    "ret": "PC <- L", "halt": "halted <- 1", "sset": "G[n] <- 1", "sclr": "G[n] <- 0", "watch": "wen <- m",
    "evt": "TXF <- {1, c}", "li": "rd <- zext(imm8)", "lih": "rd[15:8] <- imm8", "addi": "rd <- rd + sext(imm8)",
    "cmpi": "flags(rd - zext(imm8))", "add": "rd <- rd + rs", "adc": "rd <- rd + rs + CY", "sub": "rd <- rd - rs",
    "cmp": "flags(rd - rs)", "and": "rd <- rd & rs", "or": "rd <- rd | rs", "xor": "rd <- rd ^ rs",
    "tst": "flags(rd & rs)", "shl": "rd <- rs << 1; CY <- rs[15]", "shr": "rd <- rs >> 1; CY <- rs[0]",
    "rlc": "rd <- {rs[14:0], CY}; CY <- rs[15]", "rrc": "rd <- {CY, rs[15:1]}; CY <- rs[0]",
    "jmpa": "PC <- addr9", "call": "L <- PC + 1; PC <- addr9", "ld": "rd <- mem[ea]; wb: rb <- ea",
    "st": "mem[ea] <- rs; wb: rb <- ea", "wcfg": "creg <- rs", "rcfg": "rd <- creg",
}
COND = {"true": ("", ""), "z": ("Z", "Z"), "cy": ("CY", "CY"), "b": ("B", "the last bit B is 1"),
        "par": ("PAR", "parity PAR is 1"), "run": ("RUN", "the run limit is reached"), "w": ("N != 0", "inside a word (N != 0)"),
        "hrx": ("hrx", "a host byte is waiting"), "htx": ("htx", "the TX FIFO has room"),
        "c0": ("cc0", "condition cell 0"), "c1": ("cc1", "condition cell 1"), "ovr": ("OVR", "OVR"),
        "mis": ("MIS", "MIS (input != driven bit)")}
GUARD = {"always": "every clock", "tick": "timer reached 0 (latched)", "tock": "timer equals C (latched)",
         "hrx": "RX FIFO not empty (level)", "htx": "TX FIFO not full (level)", "c0": "condition cell 0 is 1 (level)",
         "c1": "condition cell 1 is 1 (level)", "never": "never: only a watcher or the host ends the wait",
         "rise": "rising edge of logical pin p{} (latched)", "fall": "falling edge of logical pin p{} (latched)"}
REG = {"R0": "general", "R1": "general", "R2": "general", "S": "shifter word", "P": "timer period",
       "C": "timer compare (tock)", "T": "timer count; read-only, a write is ignored", "L": "link register"}
CREG = {"SHCFG": "shifter: word length - 1, LSB first, input pin, invert, differential, auto-push, auto-pull; "
                 "a write also does wrst",
        "TAPCFG": "alternate tap for q, parity start, LFSR step enable, run limit, count ones only",
        "TCFG": "timer fraction (1/256), prescaler, auto-sync edge, sync pin, window mode",
        "BIND01": "logical pins p0, p1: source (Table 4) and invert", "BIND23": "logical pins p2, p3: as BIND01",
        "CC0": "condition cell 0: two selects, 4-entry LUT, watcher mode", "CC1": "condition cell 1: as CC0",
        "WV0": "watcher 0 vector", "WV1": "watcher 1 vector", "LFSR_LO": "LFSR state, low half",
        "LFSR_HI": "LFSR state, high half", "POLY_LO": "LFSR polynomial, low half",
        "POLY_HI": "LFSR polynomial, high half", "LFCFG": "LFSR form: 1 = right-shifting (reflected)",
        "SIG": "signal flags G7..G0; engines change them with sset/sclr only"}
ENUM = {"act_a": ("pin action A", "E aa [12:10]"), "act_b": ("pin action B (p0, p1)", "E ab [8:7]"),
        "loop": ("micro-loop", "E rr [5:4]"), "mem_mode": ("memory addressing", "ld/st mode [2:1]"),
        "cond_src": ("jump condition", "JF cond[4:1] = [11:8]; [7] inverts"), "alu": ("ALU operation", "RX [9:6]"),
        "imm_op": ("immediate operation", "IM [11:10]"), "alt": ("alternate tap (q)", "TAPCFG alt [1:0]"),
        "timer_pre": ("timer prescaler", "TCFG pre [9:8]"), "sync_edge": ("timer auto-sync edge", "TCFG sedge [11:10]"),
        "cc_sel": ("condition cell input", "CCk sel_a [3:0], sel_b [7:4]"), "cc_mode": ("watcher mode", "CCk mode [13:12]"),
        "bind_src": ("logical pin source", "BINDxx pK_src (5 bits)")}
MEMSYN = {"base": "[rb]", "pre1_wb": "[rb+1]!", "idx_s": "[rb+S]", "idx_s_wb": "[rb+S]!"}
CLASSES = [
    ("Pin and shift unit", ["pin", "smp", "wrst"]),
    ("Control flow", ["jlo", "jhi", "JF", "jmpa", "call", "ret"]),
    ("ALU", ["add", "adc", "sub", "cmp", "and", "or", "xor", "tst"]),
    ("Shift and rotate", ["shl", "shr", "rlc", "rrc"]),
    ("Immediate", ["li", "lih", "addi", "cmpi"]),
    ("Move and memory", ["mov", "ld", "st"]),
    ("Host stream", ["push", "pushh", "pull", "pullh", "evt"]),
    ("Timer", ["tsync", "tset", "tstop"]),
    ("System and configuration", ["halt", "ovclr", "watch", "sset", "sclr", "wcfg", "rcfg"]),
]

THEMES = {
    "light": dict(bg="#FFFFFF", text="#1F1E1D", sub="#5F5E5A", muted="#888780", frame="#B4B2A9",
                  roles={"op": ("#E6F1FB", "#185FA5", "#0C447C"), "guard": ("#FAECE7", "#D85A30", "#712B13"),
                         "reg": ("#E1F5EE", "#0F6E56", "#085041"), "imm": ("#EEEDFE", "#534AB7", "#3C3489"),
                         "pin": ("#FAEEDA", "#BA7517", "#633806")}),
    "dark": dict(bg="#1F1E1D", text="#F1EFE8", sub="#B4B2A9", muted="#888780", frame="#5F5E5A",
                 roles={"op": ("#0C447C", "#378ADD", "#E6F1FB"), "guard": ("#4A1B0C", "#D85A30", "#FAECE7"),
                        "reg": ("#085041", "#1D9E75", "#E1F5EE"), "imm": ("#3C3489", "#7F77DD", "#EEEDFE"),
                        "pin": ("#633806", "#BA7517", "#FAEEDA")}),
}
LEGEND = [("op", "opcode and function bits"), ("guard", "guard"), ("reg", "register"),
          ("imm", "immediate, offset, address"), ("pin", "pin action, mode")]


def load():
    y = yaml.safe_load(open(os.path.join(ROOT, YAML)))
    names = [i["name"] for i in y["instructions"]]
    jf = {i["name"] for i in y["instructions"] if i["format"] == "JF"}
    errs = [f"no DESC/OPER for {n}" for n in names if n not in jf and (n not in OPER or n not in DESC)]
    errs += [f"DESC/OPER entry {n} not in isa.yaml" for n in set(DESC) | set(OPER) if n not in names]
    errs += [f"no letter for field {f}" for i in y["instructions"] for f in i["fields"] if f not in LETTER]
    errs += [f"no text for creg {c['name']}" for c in y["cregs"] if c["name"] not in CREG]
    errs += [f"no text for register {r}" for r in y["enums"]["reg"] if r not in REG]
    errs += [f"enum {e} not on the card" for e in y["enums"] if e not in ENUM and e not in ("guard", "reg", "reg2")]
    errs += [f"no text for condition {c}" for c in y["enums"]["cond_src"] if c not in COND]
    listed = [n for _, ns in CLASSES for n in ns]
    errs += [f"class list: {n}" for n in names if y["instructions"][names.index(n)]["format"] != "JF" and listed.count(n) != 1]
    errs += [f"class list: unknown {n}" for n in listed if n != "JF" and n not in names]
    for f, d in y["formats"].items():
        if d["mask"] != (0xFFFF << (16 - bin(d["mask"]).count("1"))) & 0xFFFF:
            errs.append(f"format {f}: mask is not a prefix")
    for i in y["instructions"]:
        cov = {b for lo_hi in i["fields"].values() for b in range(lo_hi[1], lo_hi[0] + 1)}
        if any(i["mask"] >> b & 1 for b in cov) or len(cov) + bin(i["mask"]).count("1") != 16:
            errs.append(f"{i['name']}: mask and fields do not split the 16 bits")
        fm = y["formats"][i["format"]]
        if i["value"] & fm["mask"] != fm["value"]:
            errs.append(f"{i['name']}: value outside its format")
        if i["format"] == "JF":
            src, inv = cond(y, i)
            want = "j" + ("n" if inv else "") + {"true": "mp", "cy": "c", "hrx": "rx", "htx": "tx"}.get(src, src)
            if i["name"] != want:
                errs.append(f"{i['name']}: cond field gives {want}")
        if i["format"] == "RX" and i["mask"] == 0xFFC0:
            op = {v: k for k, v in y["enums"]["alu"].items()}.get(i["value"] >> 6 & 15)
            if op != i["name"]:
                errs.append(f"{i['name']}: ALU op field gives {op}")
        if i["format"] == "IM":
            op = {v: k for k, v in y["enums"]["imm_op"].items()}[i["value"] >> 10 & 3]
            if op != i.get("syntax", i["name"]):
                errs.append(f"{i['name']}: IM op field gives {op}")
        lets = [LETTER.get(f) for f in i["fields"]]
        if len(set(lets)) != len(lets):
            errs.append(f"{i['name']}: two fields share a letter")
    if errs:
        sys.exit("isa_card: " + "; ".join(errs))
    return y


def cond(y, i):
    c = i["value"] >> 7 & 31
    return {v: k for k, v in y["enums"]["cond_src"].items()}[c >> 1], c & 1


def pattern(i):
    out = ""
    for b in range(15, -1, -1):
        if i["mask"] >> b & 1:
            out += str(i["value"] >> b & 1)
        else:
            out += next(LETTER[f] for f, (h, l) in i["fields"].items() if l <= b <= h)
        if b % 4 == 0 and b:
            out += " "
    return out


def runs(mask, lo_excl):
    # contiguous [hi, lo] runs of set bits in mask, below bit lo_excl
    out, b = [], lo_excl - 1
    while b >= 0:
        if mask >> b & 1:
            h = b
            while b >= 0 and mask >> b & 1:
                b -= 1
            out.append((h, b + 1))
        else:
            b -= 1
    return out


def fmt_bits(y, i):
    return 16 - bin(y["formats"][i["format"]]["mask"]).count("1")


def op_bits(y, i):
    n = 16 - fmt_bits(y, i)
    return format(i["value"] >> (16 - n), f"0{n}b")


def funct(y, i):
    rs = runs(i["mask"], fmt_bits(y, i))
    if not rs:
        return "-"
    return ", ".join((f"[{h}:{l}]" if h != l else f"[{h}]") + "=" + format(i["value"] >> l & ((1 << (h - l + 1)) - 1), f"0{h - l + 1}b")
                     for h, l in rs)


def asm(i):
    n = i.get("syntax", i["name"])
    if n == "pin":
        return "pK <- a, pJ <- b, shin"
    ops = []
    for o in i.get("operands", []):
        k = o["kind"]
        if k in ("reg", "reg2"):
            ops.append(o["field"])
        elif k == "uimm":
            ops.append("#" + o["field"])
        elif k == "mem_mode":
            ops[-1] = "[rb]"
        else:
            ops.append(OPND[k])
    return (n + " " + ", ".join(ops)).strip()


def flags(i):
    return " ".join(FLAG[f] for f in i["flags"]) or "-"


def desc(y, i):
    if i["format"] == "JF":
        src, inv = cond(y, i)
        if src == "true":
            return "jump (relative, folded by the prefetcher)"
        return "jump if " + ("not " if inv else "") + COND[src][1]
    d = DESC[i["name"]]
    if "syntax" in i:
        d += f" (isa.yaml: {i['name']})"
    return d


def oper(y, i):
    if i["format"] == "JF":
        src, inv = cond(y, i)
        t = COND[src][0]
        if src == "w" and inv:
            t = "N == 0"
        elif inv:
            t = "!" + t
        return ("if " + t + ": " if t else "") + "PC <- PC + 1 + rel7"
    return OPER[i["name"]]


def code(s):
    return "`" + s.replace("|", "\\|") + "`" if s != "-" else "-"


def cell(s):
    return s.replace("|", "\\|")


# ---------- figure ----------

def groups(y):
    # one row per encoding shape: format + field ranges
    out = []
    for i in y["instructions"]:
        key = (i["format"], tuple(sorted((tuple(v) for v in i["fields"].values()), reverse=True)))
        for g in out:
            if g[0] == key:
                g[1].append(i)
                break
        else:
            out.append((key, [i]))
    return out


def segments(y, fmt, ins):
    fb = 16 - bin(y["formats"][fmt]["mask"]).count("1")
    segs = [("op", 15, fb, format(y["formats"][fmt]["value"] >> fb, f"0{16 - fb}b"))]
    for h, l in runs(ins[0]["mask"], fb):
        vals = {i["value"] >> l & ((1 << (h - l + 1)) - 1) for i in ins}
        segs.append(("op", h, l, format(vals.pop(), f"0{h - l + 1}b") if len(vals) == 1 else None))
    for f, (h, l) in ins[0]["fields"].items():
        names = []
        for i in ins:
            n = next(k for k, v in i["fields"].items() if tuple(v) == (h, l))
            if n not in names:
                names.append(n)
        segs.append((KIND[f], h, l, " / ".join(names)))
    return sorted(segs, key=lambda s: -s[1])


def figure(y):
    # primitives in px: ("rect", x, y, w, h, role) ("text", x, y, s, size, weight, anchor, color) ("line", x1, y1, x2, y2, color)
    W, X0, CW, RH, P = 940, 24, 40, 30, 56
    prim = []
    for b in range(16):
        prim.append(("text", X0 + (15 - b) * CW + CW / 2, 22, str(b), 11, 400, "middle", "muted"))
    prim.append(("text", X0 + 16 * CW + 18, 22, "format, instructions", 11, 400, "start", "muted"))
    yy = 40
    for (fmt, _), ins in groups(y):
        for kind, h, l, lab in segments(y, fmt, ins):
            x, w = X0 + (15 - h) * CW, (h - l + 1) * CW
            prim.append(("rect", x, yy, w, RH, kind))
            if lab is not None and kind == "op" and set(lab) <= {"0", "1"}:
                for k, ch in enumerate(lab):
                    if k:
                        prim.append(("line", x + k * CW, yy + 6, x + k * CW, yy + RH - 6, kind))
                    prim.append(("text", x + k * CW + CW / 2, yy + RH / 2, ch, 13, 500, "middle", kind))
            else:
                for k in range(1, h - l + 1):
                    prim.append(("line", x + k * CW, yy, x + k * CW, yy + 4, kind))
                    prim.append(("line", x + k * CW, yy + RH - 4, x + k * CW, yy + RH, kind))
                t = lab or "funct"
                size = 12.5 if len(t) * 7.2 < w - 8 else 10.5
                prim.append(("text", x + w / 2, yy + RH / 2, t, size, 500, "middle", kind))
            prim.append(("text", x + w / 2, yy + RH + 11, str(h - l + 1), 10.5, 400, "middle", "muted"))
        names = [i.get("syntax", i["name"]) for i in ins]
        lst = " ".join(names)
        if len(lst) > 30:
            lst = " ".join(names[:3]) + " … " + names[-1] + f" ({len(names)})"
        tx = X0 + 16 * CW + 18
        prim.append(("text", tx, yy + 8, fmt, 13, 600, "start", "text"))
        prim.append(("text", tx + 10 + 9 * len(fmt), yy + 8, lst, 12.5, 400, "start", "text"))
        prim.append(("text", tx, yy + 25, "waits on a guard" if y["formats"][fmt]["guarded"] else "never waits",
                     11.5, 400, "start", "sub"))
        yy += P
    yy += 6
    x = X0
    for role, lab in LEGEND:
        prim.append(("rect", x, yy - 7, 22, 14, role))
        prim.append(("text", x + 30, yy, lab, 12, 400, "start", "sub"))
        x += 30 + len(lab) * 6.1 + 22
    return W, int(yy + 22), prim


def svg(y, theme):
    W, H, prim = figure(y)
    th = THEMES[theme]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'font-family="Inter, \'Segoe UI\', Helvetica, Arial, sans-serif">'
         f'<title>Cleo instruction formats</title><desc>Bit fields of every Cleo instruction encoding, from '
         f'docs/spec/isa.yaml: bit positions on top, field names in the boxes, widths underneath, format on the right'
         f'</desc><rect width="100%" height="100%" fill="{th["bg"]}" rx="12"/>']
    for p in prim:
        if p[0] == "rect":
            fill, stroke, _ = th["roles"][p[5]]
            o.append(f'<rect x="{p[1]}" y="{p[2]}" width="{p[3]}" height="{p[4]}" rx="3" fill="{fill}" '
                     f'stroke="{stroke}" stroke-width="1.2"/>')
        elif p[0] == "line":
            o.append(f'<line x1="{p[1]}" y1="{p[2]}" x2="{p[3]}" y2="{p[4]}" stroke="{th["roles"][p[5]][1]}" '
                     f'stroke-width="0.8" opacity="0.6"/>')
        else:
            _, x, yy, s, size, wt, anc, col = p
            c = th["roles"][col][2] if col in th["roles"] else th[col]
            o.append(f'<text x="{x:g}" y="{yy + size * 0.35:.1f}" text-anchor="{anc}" font-size="{size}" '
                     f'font-weight="{wt}" fill="{c}">{escape(s)}</text>')
    return "".join(o) + "</svg>\n"


# ---------- markdown ----------

def card_md(y):
    ins = sorted(y["instructions"], key=lambda i: i["value"])
    n, nf, nc = len(ins), len(y["formats"]), len(y["cregs"])
    L = [f"- {n} instructions, {nf} formats, {len(y['enums']['guard'])} guards, {nc} configuration registers, "
         f"{y['word_bits']}-bit words, {y['addr_bits']}-bit addresses. Normative text: [spec/isa.md](spec/isa.md).",
         "- The same content for printing: [reference card](04_isa_card.pdf), two pages.",
         "- `make check` fails if this section, the figure or the card differ from [isa.yaml](spec/isa.yaml).", "",
         '<picture>',
         '  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/08_isa/formats.dark.svg">',
         '  <img alt="Cleo instruction formats: bit fields of every encoding" src="../diagrams/08_isa/formats.light.svg">',
         '</picture>', "",
         "### Table 1. Instructions by opcode", "",
         "op = the format's fixed top bits; function bits = the other fixed bits; every other bit is a field.", "",
         "| assembly | op | function bits | format | description |", "|---|---|---|---|---|"]
    L += [f"| {code(asm(i))} | `{op_bits(y, i)}` | {code(funct(y, i))} | {i['format']} | {cell(desc(y, i))} |" for i in ins]
    L += ["", "What each one does, in the same order, and the flags it changes:", "",
          "| assembly | operation | flags |", "|---|---|---|"]
    L += [f"| {code(asm(i))} | {code(oper(y, i))} | {flags(i)} |" for i in ins]
    und = "; ".join(f"`{u['value']:#06x}` under mask `{u['mask']:#06x}` ({cell(u['doc'])})" for u in y["undefined"])
    L += ["", f"Every word that matches no row traps the engine (halts it with the trap flag and notifies the host), "
              f"and so do these words inside a row: {und}.", "",
          "### Table 2. Guards", "", "Formats " + ", ".join(f for f, d in y["formats"].items() if d["guarded"]) +
          " carry the guard in bits [3:0]; the others act as `@always`.", "",
          "| encoding | syntax | meaning |", "|---|---|---|"]
    for g, v in y["enums"]["guard"].items():
        m = re.fullmatch(r"(rise|fall)_p(\d)", g)
        syn = f"@{m[1]} p{m[2]}" if m else ("(none) or @always" if g == "always" else "@" + g)
        L.append(f"| `{v:04b}` ({v}) | `{syn}` | {GUARD[m[1]].format(m[2]) if m else GUARD[g]} |")
    L += ["", "### Table 3. Registers and configuration registers", "",
          "Registers are the 3-bit `rd`/`rs` fields; IM and the memory base `rb` use 2 bits (" +
          ", ".join(f"{v} {k}" for k, v in y["enums"]["reg2"].items()) + "). Configuration registers are `creg` of "
          "`wcfg`/`rcfg`; bits not listed are ignored.", "",
          "| index | name | bits | meaning |", "|---|---|---|---|"]
    for r, v in y["enums"]["reg"].items():
        w = y["addr_bits"] if r == "L" else y["word_bits"]
        L.append(f"| reg {v} | {r} | [{w - 1}:0] | {REG[r]} |")
    for c in y["cregs"]:
        fs = " ".join(f"{k}[{h}:{l}]" if h != l else f"{k}[{h}]" for k, (h, l) in c["fields"].items())
        acc = ("read-only" if c.get("writable", True) is False else "read/write") if c["readable"] else "write-only"
        rst = "" if c["reset"] is None else (f", reset {c['reset']:#06x}" if c["reset"] else ", reset 0")
        L.append(f"| creg {c['index']} | {c['name']} | `{fs}` | {CREG[c['name']]} ({c['scope']}, {acc}{rst}) |")
    L += ["", "### Table 4. Modes and options", "", "Field encodings that select a mode. The run-time modes (slot "
          "map, pads, input filter, host link, memory build) are in "
          "[section 11](#11-modes-at-a-glance).", "",
          "| option | field | encodings |", "|---|---|---|"]
    for e, (what, where) in ENUM.items():
        vals = {({False: "off", True: "on"}[k] if isinstance(k, bool) else k): v for k, v in y["enums"][e].items()}
        if e == "mem_mode":
            enc = ", ".join(f"{v} `{MEMSYN[k]}` ({k})" for k, v in vals.items())
        elif e in ("bind_src", "cc_sel") or len(vals) > 12:
            enc = compress(vals)
        else:
            enc = ", ".join(f"{v} {k}" for k, v in vals.items())
        L.append(f"| {what} | {where} | {cell(enc)} |")
    L += by_unit(y)
    L += ["", "### Notation", ""] + [f"- {b}" for b in notation(y)] + ["", "### Aliases", ""] + \
         [f"- {a}" for a in aliases(y)] + [""]
    return "\n".join(L)


def compress(vals):
    # name runs like ui0..ui7 -> "0-7 ui0..ui7"
    items, out = list(vals.items()), []
    k = 0
    while k < len(items):
        m = re.fullmatch(r"(.*?)(\d+)$", items[k][0])
        j = k
        if m:
            while j + 1 < len(items):
                m2 = re.fullmatch(r"(.*?)(\d+)$", items[j + 1][0])
                if not (m2 and m2[1] == m[1] and int(m2[2]) == int(m[2]) + j + 1 - k and items[j + 1][1] == items[k][1] + j + 1 - k):
                    break
                j += 1
        if j > k + 1:
            out.append(f"{items[k][1]}-{items[j][1]} {items[k][0]}..{items[j][0]}")
        else:
            j = k
            out.append(f"{items[k][1]} {items[k][0]}")
        k = j + 1
    return ", ".join(out)


def notation(y):
    return [
        "`<-` = update at the end of the clock in which the instruction fires; `sext`/`zext` = sign/zero extension "
        f"to {y['word_bits']} bits; `{{a, b}}` = concatenation; `flags(x)` = Z and CY from x, result dropped.",
        "`rd`, `rs` = registers R0..L (3 bits; 2 bits = R0, R1, R2, S in IM and `rb`); a write to T is dropped, L keeps "
        f"{y['addr_bits']} bits. Encoding letters, by isa.yaml field: " + letters(y) + ".",
        "`imm8` = 8-bit immediate (zero-extended); `simm8` = signed; `rel7` = label - (PC + 1), signed, -64..+63; `addr9` = "
        f"absolute word address 0..{y['mem_words'] - 1}; `#n`, `#m`, `#c` = small immediates from their field width.",
        "`T` = timer count, `P` = period, `C` = compare; `@tick` when T reaches 0, `@tock` when T equals C.",
        "`Z` = 16-bit result is 0; `CY` = carry out, or for `sub`/`cmp` 1 if there is no borrow (rd >= rs, unsigned). "
        "Flags column: stored flags the instruction can change (N = bit counter of the word, `w` = N != 0).",
        "Guard = bits [3:0] of E, JP, GM: `@guard : op` waits until it is true, then the whole operation runs in one "
        "clock; JF, IM and RX never wait. Guards: " + ", ".join(dict.fromkeys(
            "`@" + re.sub(r"_p\d$", " pK", g) + "`" for g in y["enums"]["guard"])) + ".",
        "`pK`, `pJ` = logical pins p0..p3 (bound to a pad, a signal flag or a constant by BIND01/BIND23); `a`, `b` = "
        "pin actions A (any pin) and B (p0, p1) of Table 4; `shin` = shift the input bit into S; `bin` = sampled "
        "input bit; `tap(t)` = update B, PAR, RUN with bit t; `TXF`/`RXF` = engine-to-host / host-to-engine FIFO; "
        "`G[n]` = signal flag n; `wen` = watcher enables.",
        "`ea` = memory address from `rb` and the mode (Table 4); `wb` = modes with `!` write `ea` back to rb. `ld` "
        "takes 2-5 clocks, `st` 1-4 (one memory slot); every other instruction 1 clock.",
        "Slot = the memory cycle owned by one engine (slot map, default 0xE4: one slot per engine every 4 clocks); "
        "the next instruction is armed 1 clock after the fire if it was prefetched, else 2-5 clocks.",
        "Arming bound = clocks from a guard firing to the next guard being armed, computed per path by the "
        "assembler; `.deadline n` fails the assembly if it exceeds n "
        "([section 8](#8-static-arming-bound)).",
    ]


def letters(y):
    used = {}
    for i in y["instructions"]:
        for f in i["fields"]:
            used.setdefault(LETTER[f], [])
            if f not in used[LETTER[f]]:
                used[LETTER[f]].append(f)
    return "; ".join(f"{k} {', '.join(v)}" for k, v in sorted(used.items()))


def aliases(y):
    al = [f"`{i.get('syntax')} ...` with {'an immediate' if i['format'] == 'IM' else 'a far label'} is isa.yaml "
          f"`{i['name']}`" for i in y["instructions"] if "syntax" in i]
    return al + ["`sub rd, #n` = `add rd, #-n`; `li rd, #v` with v > 255 = `li` + `lih`.",
                 "`jmp label` picks the relative (JF) or absolute (RX) form; `ljmp` forces the absolute form.",
                 "`nop` = `0x0000` (E with no action); `loop { a }` sets rr = rep, `loop { a; b }` head and tail."]


def by_unit(y):
    by = {i["name"]: i for i in y["instructions"]}
    jf = [i for i in y["instructions"] if i["format"] == "JF"]
    L = ["", "### Table 5. Instructions by unit, full encoding", "",
         "Letters are fields, by isa.yaml name in the notation below; a jump and its opposite share a row (bit n).", ""]
    for title, names in CLASSES:
        L += [f"**{title}**", "", "| instruction | encoding | operation | description |", "|---|---|---|---|"]
        for n in names:
            if n != "JF":
                i = by[n]
                L.append(f"| {code(asm(i))} | `{pattern(i)}` | {code(oper(y, i))} | {cell(desc(y, i))} |")
                continue
            for i in jf:
                src, inv = cond(y, i)
                if inv:
                    continue
                neg = next((j for j in jf if j["value"] == i["value"] | 0x80), None)
                if neg is None:
                    L.append(f"| {code(asm(i))} | `{pattern(i)}` | {code(oper(y, i))} | {cell(desc(y, i))} |")
                    continue
                p = pattern(i)
                p = p[:10] + "n" + p[11:]
                t = oper(y, neg).split(":")[0].removeprefix("if ")
                L.append(f"| `{i['name']} / {neg['name']} label` | `{p}` | {code(oper(y, i))}; n = 1 tests `{t}` "
                         f"| {cell(desc(y, i))} (n = 1: if not) |")
        L.append("")
    return L[:-1]


# ---------- PDF ----------

DIRECTIVES = [
    (".equ NAME, expr", "constant; -D NAME=expr overrides it"), (".org addr", "address of the next word"),
    (".word v, ...", "data words"), (".space n", "n zero words"), (".reserve addr, n", "claim a data region"),
    ('.include "file"', "insert a shared file"), (".engine n", "what follows belongs to engine n"),
    (".init / .code", "injected setup / program memory"), (".entry label", "start here after .init"),
    (".pad PIN, pK [, od] [, inv]", "pK drives this pad (uo0..7, uio0..7)"), (".slots a, b, c, d", "slot map: engine of each slot"),
    (".filter PIN ...", "3-sample filter on these inputs"), (".if / .else / .endif", "conditional assembly"),
    ('.assert expr, "text"', "stop with this text if expr is 0"),
    (".assume armed m", "the guard above waits m clocks or more"), (".deadline n [, label]", "next guard armed within n clocks"),
]
PSEUDO = [
    ("nop", "0x0000, E with no action"), ("sub rd, #n", "add rd, #-n"), ("li rd, #v", "li, and lih if v > 255"),
    ("jmp label", "JF if within 64 words, else RX"), ("ljmp label", "always RX"),
    ("loop { a }", "a with rr = rep"), ("loop { a; b }", "a with rr = head, b with rr = tail"),
]
CLOCKS = [
    ("pad edge to pad change", "3 to 4 clk"), ("the same, input filter on", "5 to 6 clk"),
    ("fire to done", "1 clk"), ("ld / st", "2 to 5 / 1 to 4 clk"), ("next guard armed, prefetched", "1 clk"),
    ("next guard armed, not prefetched", "2 to 5 clk"), ("unguarded code, default map", "4 clk per word"),
    ("unguarded code, solo map", "2 clk per word"), ("jmp in the prefetch buffer", "0 clk"),
]
NOTES = [
    "<-  takes effect at the end of the clock in which the instruction fires. {a, b} joins bits; sext / zext extend to 16 bits.",
    "@guard : op  waits until the guard is true, then does the whole operation in that clock. JF, IM and RX never wait.",
    "Latched guards keep an event that came while the engine was busy; a second one sets OVR.",
    "rel7 = label - (PC + 1), -64..+63 words. addr9 = word address 0..511.",
    "Z: result is 0. CY: carry out; for sub and cmp 1 if rd >= rs (unsigned). B: last bit. PAR: parity of the word.",
    "RUN: run limit reached. N: bits so far, w = N != 0. MIS: input differs from the last bit driven.",
    "ea = address from rb and the mode; modes with ! write it back. TXF / RXF: FIFO to / from the host. G: signal flags.",
    "tap(bin) updates B, PAR and RUN with the input bit. T is read-only, L keeps 9 bits.",
    "Any word not listed halts the engine with the trap flag. PC + 1 is the default next address.",
]
FORMAT_NAME = {"E": "pin and shift", "JP": "jump on a pin", "JF": "jump on a flag", "GM": "move, stream, timer, control",
               "IM": "immediate", "RX": "ALU, memory, configuration, far jump"}


def digest(outs):
    h = hashlib.sha256()
    for p in sorted(outs):
        h.update(p.encode() + b"\0" + outs[p].encode() + b"\0")
    h.update(repr((DIRECTIVES, PSEUDO, CLOCKS, NOTES, FORMAT_NAME)).encode())
    return h.hexdigest()


def merged(y, fmt):
    # (assembly, name, pattern, operation, flags) of one format; a flag jump and its opposite share a row
    out = []
    ins = sorted((i for i in y["instructions"] if i["format"] == fmt), key=lambda i: i["value"])
    for i in ins:
        a, d, p, o = asm(i), desc(y, i).split(" (isa.yaml")[0].split(";")[0], pattern(i), oper(y, i)
        if fmt == "JF":
            src, inv = cond(y, i)
            neg = next((j for j in ins if j["value"] == i["value"] | 0x80 and j is not i), None)
            if inv:
                continue
            o = "PC <- PC + 1 + rel7"
            d = {"true": "always (folded)", "cy": "carry", "z": "zero"}.get(src, COND[src][1].split(" (")[0])
            if neg:
                a, p = i["name"] + " / " + neg["name"], p[:10] + "n" + p[11:]
                o = "if " + COND[src][0] + " (n = 1: not)"
        out.append((a, d, p, o, flags(i)))
    return out


def pdf(y, path, tag):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.utils import simpleSplit
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    fd = os.environ.get("DEJAVU_DIR", "/usr/share/fonts/truetype/dejavu/")
    for n, f in (("S", "DejaVuSans.ttf"), ("SB", "DejaVuSans-Bold.ttf"), ("M", "DejaVuSansMono.ttf"), ("MB", "DejaVuSansMono-Bold.ttf")):
        pdfmetrics.registerFont(TTFont(n, fd + f))
    PW, PH = landscape(A4)
    c = canvas.Canvas(path, pagesize=(PW, PH), invariant=1)
    c.setTitle("Cleo ISA reference card")
    c.setAuthor("NotCleo/JS-PE")
    c.setSubject("Instruction set of the Cleo protocol emulator")
    c.setKeywords("isa_card-sha256:" + tag)
    th = THEMES["light"]
    M, FS, RH = 20, 6.5, 9.5
    sw = pdfmetrics.stringWidth

    def ink(h, stroke=False):
        rgb = [int(h[k:k + 2], 16) / 255 for k in (1, 3, 5)]
        (c.setStrokeColorRGB if stroke else c.setFillColorRGB)(*rgb)

    def text(x, y0, t, font="S", size=FS, w=None, col="#1F1E1D", mid=False):
        while w and size > 4.6 and sw(t, font, size) > w:
            size -= 0.1
        if w and sw(t, font, size) > w + 0.5:
            sys.exit(f"isa_card: PDF text does not fit: {t}")
        c.setFont(font, size)
        ink(col)
        (c.drawCentredString if mid else c.drawString)(x, y0, t)

    def rule(x, y0, w, lw=0.4):
        c.setLineWidth(lw)
        ink("#1F1E1D", True)
        c.line(x, y0, x + w, y0)

    def head(x, y0, w, t, sub=""):
        ink("#1F1E1D")
        c.rect(x, y0 - 10, w, 10, stroke=0, fill=1)
        text(x + 4, y0 - 7.6, t, "SB", 7, col="#FFFFFF")
        text(x + 8 + sw(t, "SB", 7), y0 - 7.6, sub, "S", 6, col="#FFFFFF")
        return y0 - 10

    def table(x, y0, w, title, cols, rows, sub=""):
        # cols: (heading, share of the width, font)
        y0 = head(x, y0, w, title, sub) if title else y0
        tot = sum(k[1] for k in cols)
        if any(k[0] for k in cols):
            xx = x
            for h, s, _ in cols:
                text(xx + 2, y0 - RH + 2.2, h, "SB", 5.6)
                xx += w * s / tot
            y0 -= RH
            rule(x, y0, w)
        for k, r in enumerate(rows):
            if k % 2:
                ink("#F3F2EE")
                c.rect(x, y0 - RH, w, RH, stroke=0, fill=1)
            xx = x
            for (h, s, f), t in zip(cols, r):
                text(xx + 2, y0 - RH + 2.2, t, f, FS if f[0] == "S" else 6.1, w * s / tot - 3)
                xx += w * s / tot
            y0 -= RH
        rule(x, y0, w)
        return y0 - 6

    def boxes(x, y0, cw, segs, h=10.5):
        # one encoding as boxes; segs = (kind, hi, lo, label)
        for kind, hi, lo, lab in segs:
            fill, stroke, tc = th["roles"][kind]
            bx, bw = x + (15 - hi) * cw, (hi - lo + 1) * cw
            ink(fill)
            ink(stroke, True)
            c.setLineWidth(0.4)
            c.rect(bx, y0 - h, bw, h, stroke=1, fill=1)
            if lab and set(lab) <= {"0", "1"}:
                for k, ch in enumerate(lab):
                    text(bx + (k + 0.5) * cw, y0 - h + 3.2, ch, "MB", 6, col=tc, mid=True)
            else:
                text(bx + bw / 2, y0 - h + 3.2, lab or "op", "SB", 5.8, bw - 1, tc, True)
        return y0 - h

    def bits(x, y0, cw):
        for b in range(16):
            text(x + (15.5 - b) * cw, y0 - 6, str(b), "S", 4.8, col="#5F5E5A", mid=True)
        return y0 - 8

    def title(page):
        text(M, PH - M - 9, "Cleo", "SB", 15)
        text(M + 46, PH - M - 9, "Instruction set reference card", "S", 10)
        t = f"{len(y['instructions'])} instructions, {len(y['formats'])} formats, {y['word_bits']}-bit words, {y['mem_words']} words of memory, 4 engines     page {page} of 2"
        text(PW - M - sw(t, "S", 6.5), PH - M - 9, t, "S", 6.5, col="#5F5E5A")
        rule(M, PH - M - 14, PW - 2 * M, 1)
        return PH - M - 21

    # page 1: every format with its bit fields and its instructions
    G = 14
    CW = (PW - 2 * M - G) / 2
    top = title(1)
    cols = [("Instruction", 76, "M"), ("Name", 104, "S"), ("Encoding", 76, "M"), ("Operation", 121, "M"), ("Flags", 38, "S")]
    pos = {0: top, 1: top}

    def section(col, fmt):
        x, yy = M + col * (CW + G), pos[col]
        d = y["formats"][fmt]
        yy = head(x, yy, CW, fmt, FORMAT_NAME[fmt] + (": waits on the guard in bits 3 to 0" if d["guarded"] else ": never waits"))
        cw = CW * 0.72 / 16
        yy = bits(x, yy, cw)
        for (f, _), ins in groups(y):
            if f != fmt:
                continue
            names = [i.get("syntax", i["name"]) for i in ins]
            lst = " ".join(names) if len(names) < 5 else " ".join(names[:2]) + " ... " + names[-1]
            boxes(x, yy, cw, segments(y, fmt, ins))
            text(x + 16 * cw + 5, yy - 7.3, lst, "M", 5.7, CW * 0.28 - 6)
            yy -= 12
        pos[col] = table(x, yy - 1, CW, "", cols, merged(y, fmt)) - 2

    for col, fmts in ((0, ("E", "JP", "JF", "IM")), (1, ("GM", "RX"))):
        for f in fmts:
            section(col, f)
    x = M
    pos[0] = table(x, pos[0], CW, "Clocks", [("", 1.5, "S"), ("", 1, "S"), ("", 1.5, "S"), ("", 1, "S")],
                   [CLOCKS[k] + (CLOCKS[k + 1] if k + 1 < len(CLOCKS) else ("", "")) for k in range(0, len(CLOCKS), 2)],
                   "at 50 MHz one clock is 20 ns")
    if min(pos.values()) < M:
        sys.exit(f"isa_card: PDF page 1 does not fit: {pos}")
    c.showPage()

    # page 2: guards, registers, options, assembler
    top = title(2)
    W3 = (PW - 2 * M - 2 * G) / 3
    enum = lambda e: {({False: "off", True: "on"}[k] if isinstance(k, bool) else k): v for k, v in y["enums"][e].items()}
    x, yy = M, top
    gr = []
    for g, v in y["enums"]["guard"].items():
        m = re.fullmatch(r"(rise|fall)_p(\d)", g)
        if m and m[2] != "0":
            continue
        syn = f"@{m[1]} p0..p3" if m else ("(none), @always" if g == "always" else "@" + g)
        gr.append((f"{v}" + (f"..{v + 3}" if m else ""), syn, {"rise": "rising edge of the pin (latched)", "fall": "falling edge of the pin (latched)"}[m[1]] if m else GUARD[g].split(": only")[0]))
    yy = table(x, yy, W3, "Guards", [("gggg", 12, "M"), ("Syntax", 32, "M"), ("True when", 56, "S")], gr, "bits 3 to 0 of E, JP and GM")
    yy = table(x, yy, W3, "Registers", [("No.", 10, "M"), ("Name", 12, "M"), ("Bits", 12, "S"), ("Use", 66, "S")],
               [(str(v), r, str(y["addr_bits"] if r == "L" else y["word_bits"]), REG[r]) for r, v in y["enums"]["reg"].items()], "rd, rs; IM and rb reach R0, R1, R2, S")
    A, B, LP = enum("act_a"), enum("act_b"), enum("loop")
    act = {"none": "no action", "drive0": "drive 0", "drive1": "drive 1", "z": "release the pin", "d": "drive the data bit",
           "out": "drive it and shift", "q": "drive the tap (TAPCFG alt)", "f": "follow the shifter", "t": "toggle"}
    lp = {"none": "run once", "rep": "repeat until the word ends", "head": "first of two", "tail": "second of two"}
    yy = table(x, yy, W3, "Pin actions", [("aa", 8, "M"), ("pK <-", 14, "M"), ("any pin", 78, "S")],
               [(str(v), {"drive0": "0", "drive1": "1", "none": "-"}.get(k, k), act[k]) for k, v in A.items()], "field aa of E; pin number in pa")
    yy = table(x, yy, W3, "", [("ab", 8, "M"), ("pJ <-", 14, "M"), ("p0, p1", 28, "S"), ("rr", 8, "M"), ("loop", 12, "M"), ("", 40, "S")],
               [(str(v), {"drive0": "0", "drive1": "1", "none": "-"}.get(k, k), act[k], str(LP[l]), "-" if l == "none" else l, lp[l])
                for (k, v), l in zip(B.items(), LP)])
    yy = table(x, yy, W3, "Memory addressing", [("mm", 8, "M"), ("Syntax", 20, "M"), ("Address", 72, "S")],
               [(str(v), MEMSYN[k], {"base": "rb", "pre1_wb": "rb + 1, written back to rb", "idx_s": "rb + S", "idx_s_wb": "rb + S, written back to rb"}[k])
                for k, v in enum("mem_mode").items()], "mode of ld and st; rb = R0, R1, R2 or S")
    ends = [yy]

    x, yy = M + W3 + G, top
    yy = head(x, yy, W3, "Configuration registers", "wcfg creg, rs; rcfg reads 16, 17 and 21")
    lw = 47
    cw = (W3 - lw) / 16
    yy = bits(x + lw, yy, cw)
    short = {"apush": "push", "apull": "pull", "sedge": "edge", "inpin": "pin", "podd": "odd", "lfen": "crc", "p0_inv": "inv", "p1_inv": "inv",
             "p2_inv": "inv", "p3_inv": "inv", "right": "R"}
    for r in y["cregs"]:
        text(x + 1, yy - 7.3, f"{r['index']}", "M", 5.7)
        text(x + 11, yy - 7.3, r["name"], "MB", 5.7)
        used, segs = set(), []
        for n, (h, l) in r["fields"].items():
            segs.append(("reg" if h - l > 7 else "pin" if h == l else "imm", h, l, short.get(n, n)))
            used |= set(range(l, h + 1))
        ink("#B4B2A9", True)
        c.setLineWidth(0.3)
        c.rect(x + lw, yy - 10.5, 16 * cw, 10.5, stroke=1, fill=0)
        boxes(x + lw, yy, cw, segs)
        yy -= 13
    yy -= 3
    field = [("SHCFG", "wl = length - 1; lsb = lowest bit first; pin = input; inv; diff; auto push, pull"),
             ("TAPCFG", "alt = source of q; odd parity; crc = step the LFSR; rl = run limit; r1 = ones only"),
             ("TCFG", "frac in 1/256 clock; pre = divide by 1, 16, 256; edge + spin = sync; swin = window"),
             ("BINDxx", "source of each logical pin, below; inv = inverted"),
             ("CCk", "lut picks the output for inputs a, b; mode = watcher; WVk = its target"),
             ("POLY", "LFSR polynomial; LFCFG R = right-shifting (reflected) form")]
    yy = table(x, yy, W3, "", [("", 15, "M"), ("", 85, "S")], field)
    rows = []
    for e, name in (("bind_src", "pin source"), ("cc_sel", "sel_a, sel_b"), ("cc_mode", "watcher mode"), ("alt", "alt (q)"),
                    ("timer_pre", "pre"), ("sync_edge", "edge")):
        t = compress(enum(e)).replace("lvl_p0..lvl_p3", "level p0..p3").replace("rise_p0..rise_p3", "rise p0..p3").replace("fall_p0..fall_p3", "fall p0..p3")
        t = t.replace("8-15 uio0..uio7", "8-15 uio0..7").replace("0-7 ui0..ui7", "0-7 ui0..7").replace("16-23 g0..g7", "16-23 flags g0..7")
        rows += [(name if not k else "", ln) for k, ln in enumerate(simpleSplit(t, "S", FS, W3 * 0.78 - 5))]
    yy = table(x, yy, W3, "Field values", [("", 22, "S"), ("", 78, "S")], rows)
    slot = [(".slots 0, 1, 2, 3", "default: every engine once in 4 clocks"), (".slots 0, 0, 0, 0", "solo: engine 0 in every clock")]
    yy = table(x, yy, W3, "Memory slots", [("", 40, "M"), ("", 60, "S")], slot, "one read or write per slot")
    ends.append(yy)

    x, yy = M + 2 * (W3 + G), top
    yy = table(x, yy, W3, "Assembler directives", [("", 43, "M"), ("", 57, "S")], DIRECTIVES, "[label:] [@guard :] operation [; comment]")
    yy = table(x, yy, W3, "Short forms", [("", 30, "M"), ("", 70, "S")], PSEUDO)
    yy = table(x, yy, W3, "Example", [("", 1, "M")], [(t,) for t in (
        "; send one byte: start bit, 8 data bits, stop bit", "idle:   @hrx  : nop            ; wait for the host",
        "        tsync                  ; start the bit timer", "        pull  S                ; byte to the shifter",
        "        @tick : p0 <- 0        ; start bit", "        loop { @tick : p0 <- out }", "        @tick : p0 <- 1        ; stop bit", "        jmp   idle")])
    yy = head(x, yy, W3, "Notes") - 8
    for b in NOTES:
        for k, ln in enumerate(simpleSplit(b, "S", 6.3, W3 - 10)):
            if not k:
                text(x + 1, yy, "\u2022", "S", 6.3)
            text(x + 7, yy, ln, "S", 6.3)
            yy -= 8.3
        yy -= 1.6
    ends.append(yy)
    if min(ends) < M - 4:
        sys.exit(f"isa_card: PDF page 2 does not fit: {ends}")
    c.showPage()
    c.save()


# ---------- main ----------

def outputs(y):
    return {SVG.format("light"): svg(y, "light"), SVG.format("dark"): svg(y, "dark"), MD: mdblock.fit_tables(card_md(y))}


def current(p):
    f = os.path.join(ROOT, p)
    return mdblock.get(f, "isa_card") if p == MD else open(f).read()


def main():
    y = load()
    outs = outputs(y)
    tag = digest(outs)
    if "--check" in sys.argv:
        bad = [p for p, t in outs.items() if not os.path.exists(os.path.join(ROOT, p)) or current(p) != (t.strip("\n") if p == MD else t)]
        p = os.path.join(ROOT, PDF)
        if not os.path.exists(p) or ("isa_card-sha256:" + tag).encode() not in open(p, "rb").read():
            bad.append(PDF)
        for b in bad:
            print(f"{b}: differs from {YAML}; run python3 scripts/isa_card.py")
        print(f"isa_card: {len(y['instructions'])} instructions, {len(bad)} outputs out of date")
        return 1 if bad else 0
    for p, t in outs.items():
        os.makedirs(os.path.dirname(os.path.join(ROOT, p)) or ROOT, exist_ok=True)
        if p == MD:
            mdblock.put(os.path.join(ROOT, p), "isa_card", t)
        else:
            open(os.path.join(ROOT, p), "w").write(t)
    pdf(y, os.path.join(ROOT, PDF), tag)
    print(f"isa_card: {len(y['instructions'])} instructions; wrote {', '.join(sorted(outs))}, {PDF}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
