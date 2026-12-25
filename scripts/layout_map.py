#!/usr/bin/env python3
# usage: layout_map.py <final.def> [out dir]   (python3 with Pillow)
# Labelled layout (diagrams/layout/layout_map.png): regions of the blocks over the layout picture docs/images/floorplan.jpeg.
# Each placed cell of the DEF is given to its block; a 20 µm tile belongs to the block with the most cells in it.
# DEF: scripts/gds_file.py <run> GDS_logs runs/wokwi/final/def/tt_um_notcleo_jspe.def=<out> (range reads, 4.5 MB)
import collections
import math
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRAM_LEF = "files/00_PDK/01_TECH_LEF/RM_IHPSG13_1P_512x16_c2_bm_bist.lef"
PARTS = ("seq", "timer", "shift", "alu", "epins")
# top-level nets without a hierarchy prefix -> block (outputs of the instances in src/tt_um_notcleo_jspe.v)
TOP = {"filt": "link", "fd_wdata": "link", "l_wdata": "link", "l_slotmap": "link", "l_we": "link", "h_tx": "link",
       "h_rdy": "link", "lvl_raw": "pins", "uo_out": "pins", "uio_out": "pins", "uio_oe": "pins", "mem_wdata": "arb",
       "mem_addr": "arb", "mem_en": "arb", "erx_st": "erx", "erx_s": "erx", "erx_b": "erx", "erx_cfg": "erx",
       "smp_neg": "erx", "fd_len": "feed", "fd_ptr": "feed", "fd_cfg": "feed", "rst_s": "top", "rst_i": "top"}
INST = {"u_link": "link", "u_pins": "pins", "u_erx": "erx", "u_esmp": "erx", "u_lfsr": "lfsr", "u_feed": "feed",
        "u_arb": "arb", "u_sig": "sig", "u_mem": "mem"}
# engine-level wires -> the part that drives them (src/jspe_engine.v)
EWIRE = {**dict.fromkeys("ir pc l cy fire ld_done st_done s_run waiting ovr halted trap xm".split(), "seq"),
         **dict.fromkeys("opb wr_en wr_reg wr_data wb_en wb_reg wb_data maddr z_n cy_n flag_we".split(), "alu"),
         **dict.fromkeys("t p c tick tock t_start".split(), "timer"), **dict.fromkeys("lv rise fall".split(), "epins"),
         **dict.fromkeys("s dcur dact q diff mis fb fpar frun fw loop_end apush_stb apush_data apull_stb".split(), "shift")}
# engine input ports whose name synthesis kept for the driving register or macro
EIN = {"exec_word": "link", "lfsr": "lfsr", "sig": "sig", "mem_rdata": "mem", "rx_rdata": "fifo", "tx_full": "fifo"}
PER_ENG = {"e_stat": (16, "seq"), "e_val": (4, "epins"), "e_oe": (4, "epins"), "e_lf_idx": (3, "seq")}


def block_of(net):  # block (and engine part) named by a net, or None
    n = net.replace("\\", "")
    m = re.match(r"g_eng\[(\d)\]\.u_(eng|rx|tx)\.(?:u_(\w+)\.)?(\w+)", n)
    if m:
        e, u, part, leaf = m.groups()
        if u == "eng" and not part and leaf in EIN:
            return EIN[leaf], None
        return ("fifo", None) if u != "eng" else ("E" + e, part or EWIRE.get(leaf))
    base, _, idx = n.partition("[")
    if base in PER_ENG:
        w, part = PER_ENG[base]
        if base == "e_stat" and int(idx[:-1]) % 16 >= 14:  # ~empty of the engine's FIFOs
            return "fifo", None
        return "E%d" % (int(idx[:-1]) // w), part
    if base in TOP:
        return TOP[base], None
    return (INST[n.split(".")[0]], None) if n.split(".")[0] in INST else None


def kind(name, master):
    if re.search(r"_(fill|decap)_", master):
        return "fill"
    if "antenna" in master:
        return "antenna"
    if master.startswith("RM_"):
        return "macro"
    return "clock" if re.match(r"clkbuf|clkload|delaybuf", name) else "cell"


def read_def(path):
    t = open(path).read()
    die = [int(v) / 1000 for v in re.search(r"DIEAREA \( (\d+) (\d+) \) \( (\d+) (\d+) \)", t).groups()]
    sec = lambda a: t[t.index("\n%s " % a):t.index("\nEND %s" % a)]
    comps = {n: [m, int(x) / 1000, int(y) / 1000] for n, m, x, y in
             re.findall(r"- (\S+) (\S+)[^;]*?(?:PLACED|FIXED) \( (-?\d+) (-?\d+) \) \S+ ;", sec("COMPONENTS"))}
    # rows are full after fill insertion, so a cell's width is the distance to its right neighbour
    rows, width = collections.defaultdict(list), {}
    for m, x, y in comps.values():
        if not m.startswith("RM_"):
            rows[y].append((x, m))
    for r in rows.values():
        r.sort()
        for (x, m), (x2, _) in zip(r, r[1:]):
            width[m] = min(width.get(m, 1e9), round(x2 - x, 3))
    pins = {}
    for n, body in re.findall(r"\n\s*- (\S+) \+ NET ([^;]*);", sec("PINS")):
        p = re.search(r"(?:PLACED|FIXED) \( (-?\d+) (-?\d+) \)", body)
        if "SPECIAL" not in body:
            pins[n] = (int(p.group(1)) / 1000, int(p.group(2)) / 1000)
    stripes = sorted({(net, lay, int(w) / 1000, *(int(v) / 1000 for v in (x1, y1)), x2, y2) for net, body in
                      re.findall(r"\n\s*- (VPWR|VGND) ([^;]*);", sec("SPECIALNETS"))
                      for lay, w, x1, y1, x2, y2 in re.findall(
                          r"(Metal4|TopMetal1) (\d+) \+ SHAPE STRIPE \( (-?\d+) (-?\d+) \) \( (\S+) (\S+) \)", body)})
    nets = {}
    for n, body in re.findall(r"\n\s*- (\S+)([^;+]*)", sec("NETS")):
        nets[n] = re.findall(r"\( (\S+) (\S+) \)", body)
    return die, comps, width, pins, stripes, nets


OUTPIN = {"X", "Y", "Q", "Q_N", "L_HI", "L_LO"}


def assign(comps, nets, hide=()):
    kinds = {n: kind(n, c[0]) for n, c in comps.items()}
    # cells between two clock nets (inverted clock of the falling-edge sampler) belong to the clock tree
    ck = collections.Counter(i for n, pins in nets.items() if n.startswith("clknet") for i, _ in pins)
    logic = {i for n, pins in nets.items() if not re.match(r"clk|delaynet|net\d+$", n) for i, p in pins if p not in ("CLK",)}
    kinds.update({i: "clock" for i in ck if kinds.get(i) == "cell" and "_dfrbpq" not in comps[i][0] and
                  (i not in logic or re.search(r"_(inv|buf)_", comps[i][0]))})
    seed = {}
    for net, pins in nets.items():
        b = block_of(net)
        for inst, pin in pins if b else ():
            if pin in OUTPIN and kinds.get(inst) == "cell" and inst not in hide:
                seed[inst] = b
    for i, k in kinds.items():  # 3 flip-flops lost their name; host-link registers (p_st, op, wr_left) drive all three
        if k == "cell" and "_dfrbpq" in comps[i][0] and i not in seed and i not in hide:
            seed[i] = ("link", None)
    # weighted majority vote over shared nets, repeated: a net counts 1 / (cells on it), clock and wide nets not at all
    links = []
    for net, pins in sorted(nets.items()):
        ins = sorted({i for i, p in pins if kinds.get(i) == "cell" and p not in ("CLK",)} |
                     {i for i, p in pins if kinds.get(i) == "macro"})
        if 2 <= len(ins) <= 64:
            links.append((ins, 1.0 / (len(ins) - 1)))
    vote = {i: {b: 1.0} for i, b in seed.items()}
    vote.update({i: {("mem", None): 1.0} for i, k in kinds.items() if k == "macro"})
    cells = [i for i, k in kinds.items() if k == "cell"]
    for _ in range(24):
        acc = {}
        for ins, w in links:
            tot = {}
            for i in ins:
                for b, v in vote.get(i, {}).items():
                    tot[b] = tot.get(b, 0.0) + v
            for i in ins:
                if i in seed or kinds[i] == "macro":
                    continue
                own, a = vote.get(i, {}), acc.setdefault(i, {})
                for b, v in tot.items():
                    if v - own.get(b, 0.0) > 1e-9:
                        a[b] = a.get(b, 0.0) + w * (v - own.get(b, 0.0))
        for i, a in acc.items():
            top = sorted(a.items(), key=lambda t: (-t[1], str(t[0])))[:6]
            s = sum(v for _, v in top)
            if s:
                vote[i] = {b: v / s for b, v in top}
    out = {}
    for i in cells:
        if i in vote:
            per = collections.defaultdict(float)
            for (b, _), v in vote[i].items():
                per[b] += v
            b = min(per, key=lambda k: (-per[k], k))
            out[i] = max((p for p in vote[i] if p[0] == b), key=lambda p: (vote[i][p], str(p)))
    return kinds, seed, out


# ---------------- drawing ----------------
PICTURE = "docs/images/floorplan.jpeg"  # Tiny Tapeout viewer capture, trimmed by a few µm on every side
T = 20.0  # tile, µm
MIN_TILES = 5
NAMES = {"E0": "Engine E0", "E1": "Engine E1", "E2": "Engine E2", "E3": "Engine E3", "link": "Host link", "fifo": "FIFOs x8",
         "pins": "Pins", "erx": "Ethernet RX", "lfsr": "LFSR", "feed": "Feeder", "arb": "Arbiter", "sig": "Flags",
         "mem": "SRAM macro + pin cells", "top": "Clock tree and reset"}
SHARED = ("lfsr", "feed", "arb", "sig")  # under 1 000 cells each and interleaved
GROUP = {**{b: "shared" for b in SHARED}, "link": "host", "fifo": "host"}
STYLE = {  # region -> label, colour
    "E0": ("Engine E0", "#1F6BFF"), "E1": ("Engine E1", "#00B4FF"), "E2": ("Engine E2", "#5B5BFF"), "E3": ("Engine E3", "#00D0D8"),
    "host": ("Host link + FIFOs", "#FF8A00"), "pins": ("Pins", "#FF2D55"), "erx": ("Ethernet RX", "#F03CFF"),
    "shared": ("Shared logic", "#7BE000"), "mem": ("SRAM 512 x 16", "#FFC400"),
    "fill": ("Filler and decap cells", "#D8DCE2")}
IO = [(("uio_oe", "uio_out"), "uio[7:0] out", "#FF2D55"), (("uo_out",), "uo_out[7:0]", "#FFC400"), (("uio_in",), "uio[7:0] in", "#FF2D55"),
      (("ui_in",), "ui_in[7:0]", "#35E06A"), (("rst_n", "clk", "ena"), "clk / rst_n / ena", "#E8ECF4")]


def num(n):
    return format(n, ",").replace(",", " ")


def register(im, die, stripes, macro):
    # picture pixel = (µm from the die's top left - offset) * scale; x from the Metal4 stripes, y from the cell rows
    W, H = im.size
    px = im.load()
    want = sorted({s[3] for s in stripes if s[3] > 250})
    prof = [sum(px[x, y][2] - px[x, y][0] for y in range(0, H, 2)) * 2 / H for x in range(W)]
    got, x = [], 280
    while x < W:
        bg = sorted(prof[max(0, x - 40):min(W, x + 40)])[20]
        if prof[x] > bg + 45:
            a = x
            while x < W and prof[x] > bg + 45:
                x += 1
            w = [(i + .5, max(0, prof[i] - bg)) for i in range(a - 1, min(W, x + 1))]
            got.append(sum(i * v for i, v in w) / sum(v for _, v in w))
        x += 1
    assert len(got) == len(want), "stripes: %d in the picture, %d in the DEF" % (len(got), len(want))
    ma, mb = sum(want) / len(want), sum(got) / len(got)
    sx = sum((a - ma) * (b - mb) for a, b in zip(want, got)) / sum((a - ma) ** 2 for a in want)
    ox = ma - mb / sx
    err = [abs(b / sx + ox - a) for a, b in zip(want, got)]
    # rows: 3.78 µm pitch seen in the filler area gives scale and phase, the gap under the SRAM picks the row
    lum = [sum(v) / max(1, len(v)) for v in ([sum(px[x, y]) for x in range(1560, W - 5, 3) if px[x, y][2] - px[x, y][0] < 20] for y in range(H))]
    mean = sum(lum) / H

    def wave(s):
        w = 2 * math.pi / (3.78 * s)
        c, q = (sum((v - mean) * f(w * y) for y, v in enumerate(lum)) for f in (math.cos, math.sin))
        return math.hypot(c, q), math.atan2(q, c) / (2 * math.pi) * 3.78
    sy = max((wave(1.05 + i * .0002)[0], 1.05 + i * .0002) for i in range(400))[1]
    row = [sum(sum(px[x, y]) for x in range(5, 95)) for y in range(H)]
    col = [sum(sum(px[x, y]) for y in range(600, 740)) for x in range(W)]
    dark = lambda v, a, b: min(range(a, b), key=lambda i: v[i - 1] + v[i] + v[i + 1]) + .5
    mx, my, mw = macro
    gap_y, gap_x = die[3] - my + 1.89, mx + mw + 1.12  # middle of the empty strips below and right of the macro
    rough = gap_y - dark(row, 735, 760) / sy
    phase = -wave(sy)[1]
    oy = phase + 3.78 * round((rough - phase) / 3.78)
    ey, ex = abs(dark(row, 735, 760) / sy + oy - gap_y), abs(dark(col, 250, 266) / sx + ox - gap_x)
    print("registration: %.4f x %.4f px/µm, offset %.2f, %.2f µm; error: %d stripes max %.2f µm, rms %.2f µm; SRAM right edge %.2f µm, bottom edge %.2f µm" % (
        sx, sy, ox, oy, len(want), max(err), math.sqrt(sum(e * e for e in err) / len(err)), ex, ey))
    assert max(err + [ex, ey]) < 5
    return sx, sy, ox, oy


def tiles(die, comps, out, width, macro_box):
    nx, ny = math.ceil(die[2] / T), math.ceil(die[3] / T)
    votes = collections.defaultdict(collections.Counter)
    cells = collections.defaultdict(collections.Counter)
    for n, (b, _) in out.items():
        m, x, y = comps[n]
        g = GROUP.get(b, b)
        if g in STYLE and g != "mem":
            cells[int((x + width[m] / 2) / T), int((die[3] - y - 1.89) / T)][b] += 1
            votes[int((x + width[m] / 2) / T), int((die[3] - y - 1.89) / T)][g] += 1
    own = {}
    for t, c in votes.items():
        cx, cy = (t[0] + .5) * T, (t[1] + .5) * T
        if sum(c.values()) >= 5 and not (macro_box[0] <= cx <= macro_box[2] and macro_box[1] <= cy <= macro_box[3]):
            own[t] = min(c, key=lambda g: (-c[g], g))
    near = lambda t: [(t[0] + dx, t[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    grid = [(i, j) for j in range(ny) for i in range(nx)]

    def parts():
        seen, res = set(), []
        for t in grid:
            if t not in seen:
                comp, stack = [], [t]
                seen.add(t)
                while stack:
                    p = stack.pop()
                    comp.append(p)
                    for q in near(p):
                        if 0 <= q[0] < nx and 0 <= q[1] < ny and q not in seen and own.get(q) == own.get(t):
                            seen.add(q)
                            stack.append(q)
                res.append((own.get(t), sorted(comp)))
        return res
    for _ in range(2):  # straighten: a tile with 5 or more of its 8 neighbours in one other block joins it
        new = dict(own)
        for t in own:
            c = collections.Counter(own.get((t[0] + dx, t[1] + dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
            c.pop(None, None)
            if c and max(c.values()) >= 5:
                new[t] = min(c, key=lambda g: (-c[g], g))
        own = new
    for _ in range(3):  # small islands and holes go to the block around them
        for g, comp in parts():
            if len(comp) < MIN_TILES:
                c = collections.Counter(own.get(q) for p in comp for q in near(p) if q not in comp)
                c.pop(None, None)
                for p in comp:
                    own.pop(p, None)
                    if c:
                        own[p] = min(c, key=lambda g: (-c[g], g))
    for t in grid:  # the macro's tiles are not filler
        if macro_box[0] <= (t[0] + .5) * T <= macro_box[2] and macro_box[1] <= (t[1] + .5) * T <= macro_box[3]:
            own[t] = "mem"
    empty = max((c for g, c in parts() if g is None), key=len)
    print("filler region: %d tiles, %d of %d logic cells in it" % (len(empty), sum(sum(cells[t].values()) for t in empty), len(out)))
    main = lambda c: sum((cells[t] for t in c), collections.Counter()).most_common(1)[0][0]
    return [(g, c, main(c)) for g, c in parts() if g not in (None, "mem") and len(c) >= MIN_TILES] + [("fill", empty, "fill")]


def open_rect(comp):  # largest rectangle of tiles inside a region, wide ones preferred
    s, best = set(comp), (0, None)
    for x, y in comp:
        w = 99
        for h in range(1, 40):
            if (x, y + h - 1) not in s:
                break
            k = 0
            while k < w and (x + k, y + h - 1) in s:
                k += 1
            w = k
            if min(w, 2.5 * h) * h > best[0]:
                best = (min(w, 2.5 * h) * h, (x, y, x + w, y + h))
    return best[1]


def draw(die, comps, width, pins, stripes, out, stat):
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
    sys.path.insert(0, os.path.join(ROOT, "diagrams", "gen"))
    import dg
    A, W, MX, TOPY = 2, 1800, 36, 92  # A = supersampling
    S = (W - 2 * MX) / die[2]
    H = int(TOPY + die[3] * S + 52)
    bold = os.path.join(os.path.dirname(dg.FONT_BOLD), "Inter-Bold.otf")
    fnt = lambda z, b=False: ImageFont.truetype(bold if b and os.path.exists(bold) else dg.FONT_BOLD if b else dg.FONT_REGULAR, round(z * A))
    X, Y = lambda x: round((MX + x * S) * A), lambda y: round((TOPY + y * S) * A)  # µm from the top left of the die
    rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    lef = open(os.path.join(ROOT, SRAM_LEF)).read()
    sw, sh = (float(v) for v in re.search(r"SIZE ([\d.]+) BY ([\d.]+)", lef).groups())
    mx, my = next((c[1], c[2]) for c in comps.values() if c[0].startswith("RM_"))
    box = (mx, die[3] - my - sh, mx + sw, die[3] - my)
    pic = Image.open(os.path.join(ROOT, PICTURE)).convert("RGB")
    sx, sy, ox, oy = register(pic, die, stripes, (mx, my, sw))
    im = Image.new("RGB", (W * A, H * A), "#0D0F12")
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = X(ox), Y(oy), X(ox + pic.width / sx), Y(oy + pic.height / sy)
    d.rectangle([X(0), Y(0), X(die[2]), Y(die[3])], fill="#2A2420")
    im.paste(pic.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))

    regions = [(g, comp, None, b) for g, comp, b in tiles(die, comps, out, width, box)] + [("mem", None, box, "mem")]
    text = []

    def region(g, comp, rect):
        mask = Image.new("L", im.size, 0)
        md = ImageDraw.Draw(mask)
        for r in [rect] if rect else [(i * T, j * T, (i + 1) * T, (j + 1) * T) for i, j in comp]:
            q = [min(max(v, 0), die[2 + k % 2]) for k, v in enumerate(r)]
            if not rect and q[1] < box[3] and q[3] > box[1] and q[0] < box[2]:  # tiles stop at the macro
                q = [q[0], q[1], q[2], box[1] - 1] if q[1] < box[1] else [box[2] + 1, *q[1:]]
            if q[2] > q[0] and q[3] > q[1]:
                md.rectangle([X(q[0]), Y(q[1]), X(q[2]) - 1, Y(q[3]) - 1], fill=255)
        inner = mask.filter(ImageFilter.MinFilter(3))
        im.paste(Image.new("RGB", im.size, STYLE[g][1]), (0, 0), inner.point(lambda v: v * 51 // 255))
        im.paste(Image.new("RGB", im.size, STYLE[g][1]), (0, 0), ImageChops.subtract(inner, inner.filter(ImageFilter.MinFilter(7))))
    for r in regions:
        region(*r[:3])

    def label(cx, cy, lines, turn=False):  # white text with a thin dark halo
        hs = [f.size * 1.18 for _, f in lines]
        w = max(f.getlength(t) for t, f in lines) + 12 * A
        t = Image.new("RGBA", (round(w), round(sum(hs) + 8 * A)), (0, 0, 0, 0))
        td, y = ImageDraw.Draw(t), 4 * A
        for (s, f), h in zip(lines, hs):
            td.text((t.width / 2, y + h / 2), s, font=f, fill="#FFFFFF", anchor="mm", stroke_width=round(1.6 * A), stroke_fill=(8, 10, 14, 235))
            y += h
        if turn:
            t = t.rotate(90, expand=True)
        p = (round(cx - t.width / 2), round(cy - t.height / 2))
        b = (*p, p[0] + t.width, p[1] + t.height)
        for q in text:
            assert b[2] <= q[0] or q[2] <= b[0] or b[3] <= q[1] or q[3] <= b[1], "label %s overlaps another" % lines[0][0]
        text.append(b)
        im.paste(t, p, t)
        return b
    cells = {"host": stat["link"][0] + stat["fifo"][0], "shared": sum(stat[b][0] for b in SHARED), **{b: c for b, (c, _) in stat.items()}}
    first = set()
    for g, comp, rect, b in sorted(regions, key=lambda r: -len(r[1] or ())):
        r = rect or [v * T for v in open_rect(comp)]
        cx, cy, rw, rh = (X(r[0]) + X(r[2])) / 2, (Y(r[1]) + Y(r[3])) / 2, X(r[2]) - X(r[0]), Y(r[3]) - Y(r[1])
        name = STYLE[g][0]
        small = {"shared": ", ".join(NAMES[b] if b == "lfsr" else NAMES[b].lower() for b in SHARED), "mem": "program and tables", "fill": "no logic"}.get(g) or num(cells[g]) + " cells"
        print("region %-7s %3d tiles, label area %d x %d px" % (g, len(comp or ()), rw / A, rh / A))
        z = 24 if g[0] == "E" else 18
        if g in first:  # further pieces of a region: the name of the block that fills them
            z, name = 14, NAMES[b].replace(" x8", "")
        while fnt(z, True).getlength(name) > rw - 8 * A and z > 11:
            z -= 1
        label(cx, cy, [(name, fnt(z, True))] + ([] if g in first else [(small, fnt(14 if z > 20 else 12))]))
        first.add(g)
    # pins: band on the die edge at the real positions
    assert {p[1] for p in pins.values()} == {710.14}, "a pin is not on the top edge"
    for names, name, c in IO:
        xs = [p[0] for n, p in pins.items() if n.split("[")[0] in names]
        a, b = X(min(xs) - 1.92), X(max(xs) + 1.92)
        d.rectangle([a, Y(0), b - 1, Y(0) + 9 * A], fill=c, outline="#0D0F12", width=1)
        f = fnt(11.5 if b - a > 20 * A else 10.5, True)
        label((a + b) / 2, Y(0) + 11 * A + (f.getlength(name) + 12 * A) / 2, [(name, f)], turn=True)
    d.text((X(0), 34 * A), "Cleo: where each block sits", font=fnt(26, True), fill="#F4F6FA", anchor="lm")
    d.text((X(0), 66 * A), "GDS of the final sign-off run; RTL frozen at tag rtl-freeze", font=fnt(15), fill="#B9C0CC", anchor="lm")
    by = (TOPY + die[3] * S + 26) * A
    d.line([X(0), by, X(200), by], fill="#F4F6FA", width=2 * A)
    for v in (0, 100, 200):
        d.line([X(v), by - 5 * A, X(v), by + 5 * A], fill="#F4F6FA", width=2 * A)
    d.text((X(200) + 10 * A, by), "200 µm", font=fnt(13), fill="#F4F6FA", anchor="lm")
    d.text((X(die[2]), by), "die %.0f x %.0f µm" % (die[2], die[3]), font=fnt(13), fill="#B9C0CC", anchor="rm")
    return im.resize((W, H), Image.LANCZOS)


def tables(stat):  # the two tables of docs/ARCHITECTURE.md 3; shares of the assigned logic cells, rounded so that they add up to 100.0
    tot = sum(c for c, _ in stat.values())
    raw = {b: 1000 * c / tot for b, (c, _) in stat.items()}
    share = {b: int(v) for b, v in raw.items()}
    for b in sorted(raw, key=lambda b: share[b] - raw[b])[:1000 - sum(share.values())]:
        share[b] += 1
    pc = lambda b: "%.1f %%" % (share[b] / 10)
    print("| Engine | Cells | FFs | Share of logic cells |\n|---|---|---|---|")
    for b in ("E0", "E1", "E2", "E3"):
        print("| %s | %s | %d | %s |" % (b, num(stat[b][0]), stat[b][1], pc(b)))
    print("\n| Block | Cells (FFs) | Share |\n|---|---|---|")
    for b in ("link", "fifo", "pins", "erx", "lfsr", "feed", "arb", "sig", "mem", "top"):
        print("| %s | %s (%d) | %s |" % (NAMES[b], num(stat[b][0]), stat[b][1], pc(b)))
    print("total %s cells, %s FFs, %.1f %%" % (num(tot), num(sum(f for _, f in stat.values())), sum(share.values()) / 10))


def main():
    path = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "diagrams", "layout")
    os.makedirs(dst, exist_ok=True)
    die, comps, width, pins, stripes, nets = read_def(path)
    kinds, seed, out = assign(comps, nets)
    ff = lambda n: "_dfrbpq" in comps[n][0]
    n = collections.Counter(kinds.values())
    stat = {b: [sum(v[0] == b for v in out.values()), sum(v[0] == b and ff(i) for i, v in out.items())] for b in NAMES}
    stat["top"][0] += n["clock"]
    tables(stat)
    print("= %d standard cells - %d antenna diodes; macro %d; fill and decap %d; components %d" % (
        len(comps) - n["fill"] - n["macro"], n["antenna"], n["macro"], n["fill"], len(comps)))
    f = os.path.join(dst, "layout_map.png")
    im = draw(die, comps, width, pins, stripes, out, stat)
    from PIL import Image
    keep = sorted({c for _, c in STYLE.values()} | {c for _, _, c in IO} | {"#FFFFFF", "#0D0F12"})  # exact outline colours
    pal = im.quantize(COLOURS - len(keep), Image.MEDIANCUT, kmeans=1).getpalette()[:3 * (COLOURS - len(keep))]
    table = Image.new("P", (1, 1))
    table.putpalette(pal + [int(c[i:i + 2], 16) for c in keep for i in (1, 3, 5)])
    im.quantize(palette=table, dither=Image.NONE).save(f, optimize=True)
    print("%s: %d bytes" % (f, os.path.getsize(f)))


COLOURS = 64
if __name__ == "__main__":
    main()
