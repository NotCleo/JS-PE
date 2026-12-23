#!/usr/bin/env python3
# usage: layout_map.py <final.def> <gds run id> [out dir]   (python3 with Pillow)
# Labelled layout (diagrams/layout/): the placed cells of a GDS run, each given to its block, and a region per block.
# DEF: scripts/gds_file.py <run> GDS_logs runs/wokwi/final/def/tt_um_notcleo_jspe.def=<out> (range reads, 4.5 MB)
import collections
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
BLOCKS = [  # key, name on the map, colour; the number on the map is the position in this list
    ("E0", "Engine E0", "#3D8BFF"), ("E1", "Engine E1", "#27C2F0"), ("E2", "Engine E2", "#7F9BFF"), ("E3", "Engine E3", "#2FD3C8"),
    ("link", "Host link", "#FF9F43"), ("fifo", "FIFOs x8", "#FFD84D"), ("pins", "Pins", "#FF6B6B"),
    ("erx", "Ethernet RX", "#C77DFF"), ("lfsr", "LFSR", "#B8E04A"), ("feed", "Feeder", "#FF8AE2"),
    ("arb", "Arbiter", "#F2F2F2"), ("sig", "Flags", "#C9A27A"), ("mem", "SRAM 512 x 16", "#E8B04B")]
IO = [("uio_oe", "uio_out", "uio[7:0] out and enable", "#FF6B6B"), ("uo_out", "uo_out", "uo_out[7:0]", "#FFB86B"),
      ("uio_in", "uio_in", "uio[7:0] in", "#FF6B6B"), ("ui_in", "ui_in", "ui_in[7:0]", "#7CE38B"),
      ("rst_n", "rst_n", "rst_n", "#C9CDD6"), ("clk", "clk", "clk", "#FFD84D"), ("ena", "ena", "ena", "#8A8F9C")]
# label centre in µm from the top left of the die; a second point = where a leader line ends
LABEL = {"E0": (1180, 330), "E1": (930, 95), "E2": (790, 600), "E3": (354, 590), "link": (428, 165), "fifo": (578, 452),
         "pins": (285, 62), "erx": (118, 200), "lfsr": (872, 410), "feed": (330, 335, 492, 298), "arb": (330, 420, 478, 380),
         "sig": (905, 262, 822, 316), "mem": (121, 600)}
PAGE = {"": ("#FFFFFF", "#1F1E1D", "#5F5E5A"), ".dark": ("#1F1E1D", "#F1EFE8", "#B4B2A9")}
G = 3.0  # µm per density cell


def blur(a, w, h, r):  # three box blurs, close to a gaussian
    for _ in range(3):
        for horizontal in (True, False):
            n, m, st, ln = (w, h, 1, w) if horizontal else (h, w, w, 1)
            b = [0.0] * len(a)
            for j in range(m):
                o, s = j * ln, 0.0
                for i in range(min(r + 1, n)):
                    s += a[o + i * st]
                for i in range(n):
                    b[o + i * st] = s / (2 * r + 1)
                    if i + r + 1 < n:
                        s += a[o + (i + r + 1) * st]
                    if i - r >= 0:
                        s -= a[o + (i - r) * st]
            a = b
    return a


def region(cells, die, share, r):  # density grid scaled so that the level holding `share` of the cell area is 100
    w, h = int(die[2] / G) + 1, int(die[3] / G) + 1
    a = [0.0] * (w * h)
    for x, y, cw in cells:
        a[min(h - 1, int((y + 1.9) / G)) * w + min(w - 1, int((x + cw / 2) / G))] += cw
    d = blur(a, w, h, r)
    order = sorted((i for i in range(w * h) if a[i]), key=lambda i: -d[i])
    tot, acc, lev = sum(a), 0.0, 0.0
    for i in order:
        acc += a[i]
        if acc >= share * tot:
            lev = d[i]
            break
    back, stack = [False] * (w * h), [i for i in range(w * h) if (i < w or i >= w * h - w or i % w in (0, w - 1)) and d[i] < lev]
    while stack:  # outside of the region from the die edge; density dips inside are filled
        p = stack.pop()
        if not back[p]:
            back[p] = True
            stack += [q for q in (p - 1 if p % w else -1, p + 1 if p % w < w - 1 else -1, p - w, p + w)
                      if 0 <= q < w * h and not back[q] and d[q] < lev]
    d = [v if back[i] else max(v, lev * 1.0001) for i, v in enumerate(d)]
    seen, keep, spots = [False] * (w * h), [0.0] * (w * h), []  # drop islands that hold under 4 % of the block
    for i in range(w * h):
        if d[i] >= lev and not seen[i]:
            seen[i], stack, comp = True, [i], []
            while stack:
                p = stack.pop()
                comp.append(p)
                for q in (p - 1 if p % w else -1, p + 1 if p % w < w - 1 else -1, p - w, p + w):
                    if 0 <= q < w * h and not seen[q] and d[q] >= lev:
                        seen[q] = True
                        stack.append(q)
            if sum(a[p] for p in comp) >= 0.04 * tot:
                cx, cy = (sum(v) / len(comp) for v in zip(*((p % w, p // w) for p in comp)))
                p = min(comp, key=lambda p: (p % w - cx) ** 2 + (p // w - cy) ** 2)
                spots.append(((p % w + .5) * G, (p // w + .5) * G))
                for p in comp:
                    for q in (p, p - 1, p + 1, p - w, p + w):
                        if 0 <= q < w * h:
                            keep[q] = d[q]
    return w, h, [min(255, 100 * v / lev) for v in keep], spots


def num(n):
    return format(n, ",").replace(",", " ")


def contour(d, lev, w, h):  # line segments of the level set (marching squares), grid units
    at = lambda i, j: d[j * w + i] if 0 <= i < w and 0 <= j < h else 0
    out = []
    for j in range(-1, h):
        for i in range(-1, w):
            a, b, c, e = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)
            if (a >= lev) == (b >= lev) == (c >= lev) == (e >= lev) and min(a, b, c, e) >= lev or max(a, b, c, e) < lev:
                continue
            f = lambda p, q: (lev - p) / (q - p)
            pts = []
            if (a >= lev) != (b >= lev):
                pts.append((i + f(a, b), j))
            if (b >= lev) != (c >= lev):
                pts.append((i + 1, j + f(b, c)))
            if (c >= lev) != (e >= lev):
                pts.append((i + f(e, c), j + 1))
            if (e >= lev) != (a >= lev):
                pts.append((i, j + f(a, e)))
            out += [(pts[k], pts[k + 1]) for k in range(0, len(pts) - 1, 2)]
    return out


def draw(run, die, comps, width, pins, stripes, out, stat, theme):
    from PIL import Image, ImageDraw, ImageFont
    sys.path.insert(0, os.path.join(ROOT, "diagrams", "gen"))
    import dg
    bg, fg, sub = PAGE[theme]
    A, W, MX, TOPY = 2, 1800, 40, 176  # A = supersampling
    S = (W - 2 * MX) / die[2]
    H = int(TOPY + die[3] * S + 74)
    fnt = lambda z, b=False: ImageFont.truetype(dg.FONT_BOLD if b else dg.FONT_REGULAR, int(z * A))
    X, Y = lambda x: (MX + x * S) * A, lambda y: (TOPY + y * S) * A  # µm from the top left of the die
    top = die[3]
    im = Image.new("RGB", (W * A, H * A), bg)
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([X(0), Y(0), X(die[2]), Y(top)], fill="#0B0E14")
    rgb = lambda c, a=255: (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), a)
    col = {b: c for b, _, c in BLOCKS}
    cell = lambda n: (comps[n][1], top - comps[n][2] - 3.78, width.get(comps[n][0], 0.48))
    for n, (m, *_) in comps.items():
        x, y, w = cell(n)
        if re.search("_(decap|fill)_", m):
            if "decap" in m:
                d.rectangle([X(x) + 1, Y(y) + 2, X(x + w) - 2, Y(y + 3.78) - 3], fill="#141924")
            continue
        if n in out:
            r, g, b, _ = rgb(col.get(out[n][0], "#8A8F9C"))
            d.rectangle([X(x), Y(y) + 1, X(x + w) - 2, Y(y + 3.78) - 2], fill=(int(r * .62), int(g * .62), int(b * .62)))
        elif not m.startswith("RM_"):
            d.rectangle([X(x), Y(y) + 1, X(x + w) - 2, Y(y + 3.78) - 2], fill="#8B93A5")
    for net, lay, w, x1, y1, x2, y2 in stripes:
        x2 = x1 if x2 == "*" else int(x2) / 1000
        y2 = y1 if y2 == "*" else int(y2) / 1000
        d.line([X(x1), Y(top - y1), X(x2), Y(top - y2)], fill=(255, 255, 255, 20 if net == "VPWR" else 13), width=A)
    lef = open(os.path.join(ROOT, SRAM_LEF)).read()
    sw, sh = (float(v) for v in re.search(r"SIZE ([\d.]+) BY ([\d.]+)", lef).groups())
    mx, my = next((c[1], c[2]) for c in comps.values() if c[0].startswith("RM_"))
    d.rectangle([X(mx), Y(top - my - sh), X(mx + sw), Y(top - my)], fill=rgb(col["mem"], 60), outline=col["mem"], width=2 * A)
    # regions: contour of the smoothed cell density
    spots = []
    for i, (b, _, c) in enumerate(BLOCKS, 1):
        if b == "mem":
            continue
        gw, gh, dens, sp = region([(cell(n)) for n, v in out.items() if v[0] == b], die, SHARE.get(b, 0.9), 4)
        lx, ly = LABEL[b][-2:]  # the island with the label or its leader needs no number
        sp.remove(min(sp, key=lambda p: (p[0] - lx) ** 2 + (p[1] - ly) ** 2))
        spots += [(i, c, x, y) for x, y in sp]
        small = Image.new("L", (gw, gh))
        small.putdata([int(v) for v in dens])
        px = (int(gw * G * S * A), int(gh * G * S * A))
        m = small.resize(px, Image.BICUBIC).point(lambda v: 46 if v >= 100 else 0)
        tint = Image.new("RGB", px, c)
        im.paste(tint, (int(X(0)), int(Y(0))), m)
        for (x1, y1), (x2, y2) in contour(dens, 100, gw, gh):
            q = lambda x, y: (min(max(X((x + .5) * G), X(0) + A), X(die[2]) - A), min(max(Y((y + .5) * G), Y(0) + A), Y(top) - A))
            d.line([q(x1, y1), q(x2, y2)], fill=c, width=int(1.6 * A))
    # labels
    boxes = []
    for i, (b, name, c) in enumerate(BLOCKS, 1):
        x, y, *to = LABEL[b]
        cells, ff = stat[b]
        line = "%s cells, %d FFs" % (num(cells), ff) if b != "mem" else "1 macro + %d cells" % cells
        big = b in ("E0", "E1", "E2", "E3")
        f1, f2 = fnt(19 if big else 14, True), fnt(13 if big else 11.5)
        r = (12 if big else 10) * A
        w1, w2 = f1.getlength(name), f2.getlength(line)
        bw, bh = max(w1 + 2 * r + 7 * A, w2) + 14 * A, (48 if big else 39) * A
        x0, y0 = X(x) - bw / 2, Y(y) - bh / 2
        if to:
            d.line([X(x), Y(y), X(to[0]), Y(to[1])], fill=c, width=int(1.5 * A))
            d.ellipse([X(to[0]) - 3 * A, Y(to[1]) - 3 * A, X(to[0]) + 3 * A, Y(to[1]) + 3 * A], fill=c)
        for q in boxes:
            assert x0 + bw < q[0] or q[2] < x0 or y0 + bh < q[1] or q[3] < y0, "label of %s overlaps another" % b
        boxes.append((x0, y0, x0 + bw, y0 + bh))
        d.rounded_rectangle(boxes[-1], 7 * A, fill=(11, 14, 20, 205), outline=rgb(c, 235), width=A)
        tx = X(x) - (w1 + 2 * r + 7 * A) / 2
        ty = y0 + (17 if big else 14) * A
        d.ellipse([tx, ty - r, tx + 2 * r, ty + r], fill=c)
        d.text((tx + r, ty), str(i), font=fnt(13 if big else 11, True), fill="#0B0E14", anchor="mm")
        d.text((tx + 2 * r + 7 * A, ty), name, font=f1, fill="#FFFFFF", anchor="lm")
        d.text((X(x), y0 + bh - 11 * A), line, font=f2, fill="#D3D8E2", anchor="mm")
    for i, c, x, y in spots:  # islands without a label get the block's number
        r = 10 * A
        if all(X(x) + r < q[0] or q[2] < X(x) - r or Y(y) + r < q[1] or q[3] < Y(y) - r for q in boxes):
            d.ellipse([X(x) - r, Y(y) - r, X(x) + r, Y(y) + r], fill=c, outline="#0B0E14", width=A)
            d.text((X(x), Y(y)), str(i), font=fnt(11, True), fill="#0B0E14", anchor="mm")
    d.text((X(1570), Y(355)), "filler and decap cells only", font=fnt(13), fill="#6C7486", anchor="mm")
    # pins: a band on the die edge and the same edge magnified above it
    assert {p[1] for p in pins.values()} == {710.14}, "a pin is not on the top edge"
    P, K = 3.84, 5  # pin pitch in µm, magnification
    e0, e1 = min(p[0] for p in pins.values()) - P / 2, max(p[0] for p in pins.values()) + P / 2
    zx, z0, z1 = lambda x: MX * A + (x - e0) * K * S * A, (TOPY - 66) * A, (TOPY - 40) * A
    d.polygon([zx(e0), z1, zx(e1), z1, X(e1), Y(0) - 8 * A, X(e0), Y(0) - 8 * A], fill=rgb(sub, 40))
    nx = zx(e1) + 16 * A
    for first, last, name, c in IO:
        xs = [p[0] for n, p in pins.items() if n.split("[")[0] in (first, last)]
        a, b = min(xs) - P / 2, max(xs) + P / 2
        d.rectangle([X(a), Y(0) - 8 * A, X(b), Y(0) - A], fill=c)
        d.rectangle([zx(a), z0, zx(b), z1], fill=c)
        for x in xs:
            d.line([zx(x + P / 2), z1 - 5 * A, zx(x + P / 2), z1], fill=(11, 14, 20, 150), width=A)
        if len(xs) > 1:
            d.text((zx((a + b) / 2), (z0 + z1) / 2), name, font=fnt(12.5, True), fill="#0B0E14", anchor="mm")
    d.text((nx, (z0 + z1) / 2), "rst_n, clk, ena", font=fnt(12.5, True), fill=fg, anchor="lm")
    d.text((nx + fnt(12.5, True).getlength("rst_n, clk, ena") + 22 * A, (z0 + z1) / 2),
           "all 43 signal pins sit on the top edge; strip magnified 5x", font=fnt(12.5), fill=sub, anchor="lm")
    # title, scale bar, legend
    d.text((MX * A, 34 * A), "Cleo: where each block sits", font=fnt(26, True), fill=fg, anchor="lm")
    d.text((MX * A, 66 * A), "placement of gds run %s, src/ = tag rtl-freeze" % run, font=fnt(15), fill=sub, anchor="lm")
    by = (TOPY + die[3] * S + 34) * A
    d.line([X(0), by, X(200), by], fill=fg, width=2 * A)
    for v in (0, 100, 200):
        d.line([X(v), by - 5 * A, X(v), by + 5 * A], fill=fg, width=2 * A)
    d.text((X(200) + 10 * A, by), "200 µm", font=fnt(13), fill=fg, anchor="lm")
    lx = X(200) + 90 * A
    for sw_, txt in (("#3D8BFF", "region: densest 90 % of the block's cells (arbiter 50 %)"),
                     ("#8B93A5", "clock tree cells"), ("#141924", "decap and filler"), ("|", "power stripes (Metal4)")):
        if sw_ == "|":
            d.rectangle([lx, by - 7 * A, lx + 20 * A, by + 7 * A], fill="#0B0E14")
            for k in (6, 13):
                d.line([lx + k * A, by - 7 * A, lx + k * A, by + 7 * A], fill="#7A8090", width=A)
        else:
            d.rounded_rectangle([lx, by - 7 * A, lx + 20 * A, by + 7 * A], 3 * A, fill=sw_, outline=sub, width=1)
        d.text((lx + 28 * A, by), txt, font=fnt(13), fill=sub, anchor="lm")
        lx += 28 * A + fnt(13).getlength(txt) + 26 * A
    d.text(((W - MX) * A, by), "die %.0f x %.0f µm" % (die[2], die[3]), font=fnt(13), fill=sub, anchor="rm")
    im = im.resize((W, H), Image.LANCZOS)
    fixed = [c for _, _, c in BLOCKS] + [c for *_, c in IO] + [bg, fg, sub, "#0B0E14", "#FFFFFF", "#D3D8E2", "#141924", "#8B93A5"]
    pal = [v for c in dict.fromkeys(fixed) for v in rgb(c)[:3]]
    rest = im.quantize(256 - len(pal) // 3, Image.MEDIANCUT, kmeans=2).getpalette()
    p = Image.new("P", (1, 1))
    p.putpalette((pal + rest)[:768])
    return im.quantize(palette=p, dither=Image.NONE)


SHARE = {"arb": 0.5}  # the arbiter's muxes are spread along the memory paths


def main():
    path, run = sys.argv[1:3]
    dst = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, "diagrams", "layout")
    os.makedirs(dst, exist_ok=True)
    die, comps, width, pins, stripes, nets = read_def(path)
    kinds, seed, out = assign(comps, nets)
    ff = lambda n: "_dfrbpq" in comps[n][0]
    stat = {b: (sum(v[0] == b for v in out.values()), sum(v[0] == b and ff(n) for n, v in out.items()))
            for b in [k for k, _, _ in BLOCKS] + ["top"]}
    print("| # | block | cells | FFs |\n|---|---|---|---|")
    for i, (b, name, _) in enumerate(BLOCKS, 1):
        print("| %d | %s | %s | %d |" % (i, name, num(stat[b][0]), stat[b][1]))
    n = collections.Counter(kinds.values())
    print("reset %d cells, %d FFs; clock tree %d; antenna diodes %d; flip-flops with a block from their net name %d of %d" % (
        *stat["top"], n["clock"], n["antenna"], sum(map(ff, {i for m, p in nets.items() if block_of(m) for i, q in p if q == "Q"} & set(comps))),
        sum(map(ff, comps))))
    print("sum %d = %d standard cells - %d antenna diodes; macro %d; fill and decap %d; components %d" % (
        sum(c for c, _ in stat.values()) + n["clock"], len(comps) - n["fill"] - n["macro"], n["antenna"], n["macro"], n["fill"], len(comps)))
    for e in "0123":
        p = collections.Counter(v[1] or "shared" for v in out.values() if v[0] == "E" + e)
        print("E%s parts: %s" % (e, ", ".join("%s %d" % (q, p[q]) for q in PARTS + ("shared",))))
    for theme in PAGE:
        f = os.path.join(dst, "layout_map%s.png" % theme)
        draw(run, die, comps, width, pins, stripes, out, stat, theme).save(f, optimize=True)
        print("%s: %d bytes" % (f, os.path.getsize(f)))


if __name__ == "__main__":
    main()
