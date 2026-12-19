#!/usr/bin/env python3
# Artwork preview (D479): art/art.png as Metal4 squares in the empty right part of the die. Preview only: the GDS of a gds
# run is the input, the submitted GDS is never changed. usage: merge_art.py <in.gds> <out.gds> [out.png <tt-support-tools dir>]
import os
import sys
import klayout.db as kdb
from PIL import Image

PIX = 565                                  # nm, one bitmap pixel
LEFT, TOP, TUNE = 1382.0, 288.1, 4000      # um from the die's left and top edge; nm the art may move sideways to miss the straps
CLEAR = 1000                               # nm to other Metal4
WIDTH, SPACE, GRID = 200, 210, 5           # nm, Metal4 rules of sg13cmos5l_tech.lef and the manufacturing grid
DIE = (1724160, 710640)                    # nm
M4, PINS, BOUNDARY = (50, 0), (50, 2), (189, 4)


def bitmap(path):
    # merged squares, origin at the bitmap's top left, y up
    im = Image.open(path).convert("1")
    w, h = im.size
    px, r = im.load(), kdb.Region()
    for y in range(h):
        x = 0
        while x < w:
            n = x
            while n < w and not px[n, y]:
                n += 1
            if n > x:
                r.insert(kdb.Box(x * PIX, -(y + 1) * PIX, n * PIX, -y * PIX))
            x = n + 1
    return r.merged()


def kissing(r):
    # polygons that touch in a corner only: joined or split depending on the merge mode
    a, b = r.dup(), r.dup()
    a.min_coherence, b.min_coherence = False, True
    return b.merged().count() - a.merged().count()


def check(art, other, die):
    pts = [p for q in art.each_merged() for e in q.each_edge() for p in (e.p1.x, e.p1.y)]
    return {"width < %.2f um" % (WIDTH / 1000): art.width_check(WIDTH).count(),
            "spacing < %.2f um" % (SPACE / 1000): art.space_check(SPACE).count(),
            "corner-only touches": kissing(art),
            "off the %d nm grid" % GRID: sum(p % GRID != 0 for p in pts),
            "closer than %.2f um to other Metal4" % (CLEAR / 1000): (art.sized(CLEAR) & other).count(),
            "outside the die": (art - kdb.Region(die)).count()}


def merge(src, dst):
    ly = kdb.Layout()
    ly.read(src)
    assert abs(ly.dbu - 0.001) < 1e-9, "dbu %g" % ly.dbu
    top = ly.top_cell()
    die = top.bbox_per_layer(ly.layer(*BOUNDARY))
    assert (die.width(), die.height()) == DIE, "die boundary %s" % die
    x0, y0 = die.left + round(LEFT * 1000), die.top - round(TOP * 1000)
    raw = bitmap(os.path.join(os.path.dirname(os.path.abspath(__file__)), "art.png")).moved(x0, y0)
    near = raw.bbox().enlarged(TUNE + 2 * CLEAR, 2 * CLEAR)
    other = kdb.Region()
    for layer in (M4, PINS):
        other += kdb.Region(top.begin_shapes_rec_touching(ly.layer(*layer), near))
    other.merge()
    keep = kdb.Region(die) - other.sized(CLEAR)
    dx = max(range(-TUNE, TUNE + 1, 100), key=lambda d: ((raw.moved(d, 0) & keep).area(), -abs(d)))
    art = raw.moved(dx, 0) & keep
    art = art.sized(-WIDTH // 2 - GRID).sized(WIDTH // 2 + GRID) & art        # no slivers where a strap cuts the art
    art.merge()
    cell = ly.create_cell("ART_PREVIEW")
    cell.shapes(ly.layer(*M4)).insert(art)
    top.insert(kdb.CellInstArray(cell.cell_index(), kdb.Trans()))
    ly.write(dst)
    print("art: %d polygons, %s um, moved %.1f um, %.1f %% of its area cut by straps" % (
        art.count(), art.bbox().to_dtype(ly.dbu), dx / 1000, 100 - 100 * art.area() / raw.area()))
    res = check(art, other, die)
    for k, n in res.items():
        print("DRC %-40s %s" % (k, n or "ok"))
    print("DRC basic Metal4 checks on the art: %s" % ("FAIL" if any(res.values()) else "PASS"))
    return not any(res.values())


def render(gds, png, tools):
    # Tiny Tapeout's own renderer, as the README layout image (D458), scaled down
    sys.path.insert(0, tools)
    import render_utils
    Image.MAX_IMAGE_PIXELS = None
    render_utils.render_svg(gds, "art_full.svg", pad=0, filter_text=True, scramble_cells="sg13cmos5l_")
    # the renderer draws cells in file order and hides the art under the fill cells; Metal4 is above them, so draw it last
    lines = open("art_full.svg").read().splitlines(True)
    art = [i for i, l in enumerate(lines) if l.startswith("<use ") and 'href="#ART_PREVIEW"' in l]
    end = max(i for i, l in enumerate(lines) if l.strip() == "</g>")
    assert len(art) == 1 and art[0] < end, "unexpected SVG: %s %d" % (art, end)
    lines.insert(end - 1, lines.pop(art[0]))
    open("art_full.svg", "w").writelines(lines)
    render_utils.convert_svg_to_png("art_full.svg", "art_full.png")
    im = Image.open("art_full.png").convert("RGBA")
    bg = Image.new("RGBA", im.size, "white")
    bg.alpha_composite(im)
    w = 1600
    bg.convert("RGB").resize((w, round(w * im.height / im.width)), Image.LANCZOS).save(png, optimize=True)
    print("render %dx%d -> %s" % (im.width, im.height, png))


if __name__ == "__main__":
    ok = merge(sys.argv[1], sys.argv[2])
    if ok and len(sys.argv) > 3:
        render(sys.argv[2], sys.argv[3], sys.argv[4])
    sys.exit(0 if ok else 1)
