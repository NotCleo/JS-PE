import hashlib, os, re, sys
from xml.sax.saxutils import escape
import yaml

# ISA reference card from docs/spec/isa.yaml (D550): formats figure, docs/ISA_CARD.md, README 5.2 block, PDF.
# Bits, opcodes, fields, flags and enums come from isa.yaml; the text dicts below must cover it exactly.
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
YAML = "docs/spec/isa.yaml"
SVG = "diagrams/isa/formats.{}.svg"
MD = "docs/ISA_CARD.md"
PDF = "docs/ISA_CARD.pdf"
README = "README.md"
BEGIN, END = "<!-- isa_card.py: begin (generated, edit scripts/isa_card.py) -->", "<!-- isa_card.py: end -->"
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
    "jlo": "if pK == 0: PC <- PC + 1 + sext(rel7)", "jhi": "if pK == 1: PC <- PC + 1 + sext(rel7)",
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
        return ("if " + t + ": " if t else "") + "PC <- PC + 1 + sext(rel7)"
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
    L = ["# Cleo ISA reference card", "",
         f"Generated by [scripts/isa_card.py]({GH}scripts/isa_card.py) from [docs/spec/isa.yaml]({GH}docs/spec/isa.yaml); "
         f"`python3 scripts/isa_card.py --check` (in `make check` and the docs workflow) fails if this file, the figure, "
         f"README section 5.2 or [ISA_CARD.pdf](ISA_CARD.pdf) differ from isa.yaml. "
         f"{n} instructions, {nf} formats, {len(y['enums']['guard'])} guards, {nc} configuration registers, "
         f"{y['word_bits']}-bit words, {y['addr_bits']}-bit addresses. Prose: [ISA_REFERENCE](ISA_REFERENCE.md); "
         f"normative text: [spec/ISA.md](spec/ISA.md).", "",
         '<picture>',
         '  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/isa/formats.dark.svg">',
         '  <img alt="Cleo instruction formats: bit fields of every encoding" src="../diagrams/isa/formats.light.svg">',
         '</picture>', "",
         "## Table 1. Instructions by opcode", "",
         "op = the format's fixed top bits; function bits = the other fixed bits; every other bit is a field.", "",
         "| op | function bits | format | assembly | description | operation | flags |", "|---|---|---|---|---|---|---|"]
    for i in ins:
        L.append(f"| `{op_bits(y, i)}` | {code(funct(y, i))} | {i['format']} | {code(asm(i))} | {cell(desc(y, i))} | "
                 f"{code(oper(y, i))} | {flags(i)} |")
    und = "; ".join(f"`{u['value']:#06x}` under mask `{u['mask']:#06x}` ({cell(u['doc'])})" for u in y["undefined"])
    L += ["", f"Every word that matches no row traps the engine (halts it with the trap flag and notifies the host), "
              f"and so do these words inside a row: {und}.", "",
          "## Table 2. Guards", "", "Formats " + ", ".join(f for f, d in y["formats"].items() if d["guarded"]) +
          " carry the guard in bits [3:0]; the others act as `@always`.", "",
          "| encoding | syntax | meaning |", "|---|---|---|"]
    for g, v in y["enums"]["guard"].items():
        m = re.fullmatch(r"(rise|fall)_p(\d)", g)
        syn = f"@{m[1]} p{m[2]}" if m else ("(none) or @always" if g == "always" else "@" + g)
        L.append(f"| `{v:04b}` ({v}) | `{syn}` | {GUARD[m[1]].format(m[2]) if m else GUARD[g]} |")
    L += ["", "## Table 3. Registers and configuration registers", "",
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
    L += ["", "## Table 4. Modes and options", "", "Field encodings that select a mode. The run-time modes (slot "
          "map, pads, input filter, host link, memory build) are in [ISA_REFERENCE section 11]"
          "(ISA_REFERENCE.md#11-modes-at-a-glance).", "",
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
    L += ["", "## Notation", ""] + [f"- {b}" for b in notation(y)] + ["", "## Aliases", ""] + \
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
        "`imm8` = 8-bit immediate (zero-extended); `simm8` = signed; `rel7` = label - (PC + 1), -64..+63; `addr9` = "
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
        "assembler; `.deadline n` fails the assembly if it exceeds n ([ISA_REFERENCE section 8]"
        "(ISA_REFERENCE.md#8-static-arming-bound)).",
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


def readme_block(y):
    by = {i["name"]: i for i in y["instructions"]}
    jf = [i for i in y["instructions"] if i["format"] == "JF"]
    L = [BEGIN, "",
         f"16-bit instructions, {len(y['formats'])} formats, {len(by)} instructions, {len(y['cregs'])} configuration "
         "registers. One file, [isa.yaml](docs/spec/isa.yaml), generates the assembler tables, the ISS tables and "
         "`src/jspe_isa.vh`, and a formal check proves that the RTL decoder matches it. These tables, the figure and "
         "the [one-page card](docs/ISA_CARD.md) ([PDF](docs/ISA_CARD.pdf)) are generated from it by "
         "[isa_card.py](scripts/isa_card.py), and `--check` fails on any difference. Full reference: "
         "[ISA_REFERENCE](docs/ISA_REFERENCE.md). Normative text: [spec/ISA.md](docs/spec/ISA.md).", "",
         '<picture>',
         '  <source media="(prefers-color-scheme: dark)" srcset="diagrams/isa/formats.dark.svg">',
         '  <img alt="Cleo instruction formats: bit fields of every encoding" src="diagrams/isa/formats.light.svg">',
         '</picture>', ""]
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
    L += ["Notation:", ""] + [f"- {b}" for b in notation(y)[:6]] + [
          "", "Guards, registers, configuration registers, modes, the rest of the notation and the aliases: "
          "[ISA_CARD](docs/ISA_CARD.md) (one landscape page: [PDF](docs/ISA_CARD.pdf)).", "",
          "**Assembler directives** that matter most: `.engine n`, `.init` (initialisation sent as host-injected "
          "instructions, using no memory), `.pad`, `.slots`, `.deadline n` (assembly fails if the next guard on that "
          "path can be armed later than n clocks) and `.assume armed m`. The complete default UART transmitter is 8 "
          "words: [uart_tx.s](docs/spec/programs/uart_tx.s), walked through in the "
          "[write-up](docs/WRITEUP.md#isa).", "", END]
    return "\n".join(L)


def splice(text, block):
    a, b = text.find(BEGIN), text.find(END)
    if a < 0 or b < a:
        sys.exit(f"isa_card: {README} has no {BEGIN} ... {END} block")
    return text[:a] + block + text[b + len(END):]


# ---------- PDF ----------

def digest(outs):
    h = hashlib.sha256()
    for p in sorted(outs):
        h.update(p.encode() + b"\0" + outs[p].encode() + b"\0")
    return h.hexdigest()


def pdf(y, path, tag):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    fd = os.environ.get("DEJAVU_DIR", "/usr/share/fonts/truetype/dejavu/")
    for n, f in (("S", "DejaVuSans.ttf"), ("SB", "DejaVuSans-Bold.ttf"), ("M", "DejaVuSansMono.ttf")):
        pdfmetrics.registerFont(TTFont(n, fd + f))
    PW, PH = landscape(A4)
    c = canvas.Canvas(path, pagesize=(PW, PH), invariant=1)
    c.setTitle("Cleo ISA reference card")
    c.setAuthor("NotCleo/JS-PE")
    c.setSubject("Generated by scripts/isa_card.py from docs/spec/isa.yaml")
    c.setKeywords("isa_card-sha256:" + tag)
    th = THEMES["light"]
    M = 18

    def rgb(h):
        return tuple(int(h[k:k + 2], 16) / 255 for k in (1, 3, 5))

    def fit(t, font, size, w):
        while size > 3.6 and pdfmetrics.stringWidth(t, font, size) > w:
            size -= 0.1
        return size

    c.setFont("SB", 13)
    c.setFillColorRGB(*rgb(th["text"]))
    c.drawString(M, PH - M - 10, "Cleo ISA reference card")
    c.setFont("S", 6.5)
    c.setFillColorRGB(*rgb(th["sub"]))
    c.drawString(M + pdfmetrics.stringWidth("Cleo ISA reference card", "SB", 13) + 12, PH - M - 10, f"{len(y['instructions'])} instructions, {len(y['formats'])} formats, "
                 f"{y['word_bits']}-bit words; generated from docs/spec/isa.yaml by scripts/isa_card.py "
                 "(github.com/NotCleo/JS-PE, docs/ISA_CARD.md)")
    # figure, top left
    W, H, prim = figure(y)
    fw = 340
    s = fw / W
    ox, oy = M, PH - M - 20
    for p in prim:
        if p[0] == "rect":
            fill, stroke, _ = th["roles"][p[5]]
            c.setFillColorRGB(*rgb(fill))
            c.setStrokeColorRGB(*rgb(stroke))
            c.setLineWidth(0.5)
            c.roundRect(ox + p[1] * s, oy - (p[2] + p[4]) * s, p[3] * s, p[4] * s, 1, stroke=1, fill=1)
        elif p[0] == "line":
            c.setStrokeColorRGB(*rgb(th["roles"][p[5]][1]))
            c.setLineWidth(0.3)
            c.line(ox + p[1] * s, oy - p[2] * s, ox + p[3] * s, oy - p[4] * s)
        else:
            _, x, yy, t, size, wt, anc, col = p
            c.setFillColorRGB(*rgb(th["roles"][col][2] if col in th["roles"] else th[col]))
            c.setFont("SB" if wt >= 500 else "S", size * s)
            X, Y = ox + x * s, oy - yy * s - size * s * 0.35
            (c.drawCentredString if anc == "middle" else c.drawString)(X, Y, t)
    # notation, under the figure
    from reportlab.lib.utils import simpleSplit
    ny = oy - H * s - 10
    c.setFont("SB", 7)
    c.setFillColorRGB(*rgb(th["text"]))
    c.drawString(M, ny, "Notation")
    ny -= 8
    c.setFillColorRGB(*rgb(th["sub"]))
    for b in notation(y) + aliases(y):
        b = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", b).replace("`", "")
        lines = simpleSplit(b, "S", 5.6, fw - 8)
        for k, ln in enumerate(lines):
            c.setFont("S", 5.6)
            if not k:
                c.drawString(M, ny, "•")
            c.drawString(M + 7, ny, ln)
            ny -= 6.6
        ny -= 0.8
    if ny < M:
        sys.exit("isa_card: PDF notation does not fit")
    # Table 1, right
    tx = M + fw + 14
    cols = [("op", 24, "M"), ("function bits", 62, "M"), ("fmt", 17, "S"), ("assembly", 88, "M"),
            ("description", 108, "S"), ("operation", 124, "M"), ("flags", 38, "S")]
    tw = PW - M - tx
    scale = tw / sum(w for _, w, _ in cols)
    cols = [(n, w * scale, f) for n, w, f in cols]
    ins = sorted(y["instructions"], key=lambda i: i["value"])
    rh = (PH - 2 * M - 22) / (len(ins) + 1)
    ty = PH - M - 20
    c.setFillColorRGB(*rgb(th["roles"]["op"][0]))
    c.rect(tx, ty - rh, tw, rh, stroke=0, fill=1)
    x = tx
    c.setFillColorRGB(*rgb(th["roles"]["op"][2]))
    for n, w, _ in cols:
        c.setFont("SB", 5.8)
        c.drawString(x + 1.5, ty - rh + rh * 0.3, n)
        x += w
    for k, i in enumerate(ins):
        top = ty - (k + 1) * rh
        if k % 2:
            c.setFillColorRGB(0.965, 0.96, 0.945)
            c.rect(tx, top - rh, tw, rh, stroke=0, fill=1)
        row = [op_bits(y, i), funct(y, i), i["format"], asm(i), desc(y, i), oper(y, i), flags(i)]
        x = tx
        for (n, w, f), t in zip(cols, row):
            size = fit(t, f, 5.6, w - 3)
            c.setFont(f, size)
            c.setFillColorRGB(*rgb(th["text"] if n != "flags" else th["sub"]))
            c.drawString(x + 1.5, top - rh + rh * 0.3, t)
            x += w
    c.setStrokeColorRGB(*rgb(th["frame"]))
    c.setLineWidth(0.4)
    c.line(tx, ty - rh, tx + tw, ty - rh)
    c.line(tx, ty - (len(ins) + 1) * rh, tx + tw, ty - (len(ins) + 1) * rh)
    c.showPage()
    c.save()


# ---------- main ----------

def outputs(y):
    return {SVG.format("light"): svg(y, "light"), SVG.format("dark"): svg(y, "dark"), MD: card_md(y),
            README: splice(open(os.path.join(ROOT, README)).read(), readme_block(y))}


def main():
    y = load()
    outs = outputs(y)
    tag = digest({k: v for k, v in outs.items() if k != README} | {"readme": readme_block(y)})
    if "--check" in sys.argv:
        bad = [p for p, t in outs.items() if not os.path.exists(os.path.join(ROOT, p)) or open(os.path.join(ROOT, p)).read() != t]
        p = os.path.join(ROOT, PDF)
        if not os.path.exists(p) or ("isa_card-sha256:" + tag).encode() not in open(p, "rb").read():
            bad.append(PDF)
        for b in bad:
            print(f"{b}: differs from {YAML}; run python3 scripts/isa_card.py")
        print(f"isa_card: {len(y['instructions'])} instructions, {len(bad)} outputs out of date")
        return 1 if bad else 0
    for p, t in outs.items():
        os.makedirs(os.path.dirname(os.path.join(ROOT, p)) or ROOT, exist_ok=True)
        open(os.path.join(ROOT, p), "w").write(t)
    pdf(y, os.path.join(ROOT, PDF), tag)
    print(f"isa_card: {len(y['instructions'])} instructions; wrote {', '.join(sorted(outs))}, {PDF}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
