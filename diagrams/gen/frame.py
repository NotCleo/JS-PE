from dg import D, tw

W = 960
LINK_X, LINK_W = 40, 170
FIFO_X, FIFO_W = 250, 130
ENG_X, ENG_W = 420, 230
PAD_X, PAD_W = 700, 220
EXT_X, EXT_W = 720, 220
PADLINE_X0, PADLINE_DX = 744, 42
DIRS = {"out": "out", "in": "in", "bi": "in/out", "od": "open-drain"}


def cleo_frame(d, engines, pads, target, pmod=None, mem=False, badges=None, faded=(), host=None, pc=None,
               chip_label="Cleo chip", chip_sub="tt_um_notcleo_jspe", link_sub=None, pad_note=None):
    """engines: list of dict(name, prog, lines, rx=True, tx=True)
    pads: list of dict(sig, pad, dir, eng, kind) dir in out/in/bi/od; kind = path kind on the wire
    target/pmod: (title, [subs], role)
    badges: dict path_name -> list of (n, seg, side, frac)"""
    B = badges or {}
    P = {}

    def bd(name):
        return B.get(name, [])

    def op(name):
        return 0.22 if name in faded else 1.0

    top0 = 20
    h_title, h_subs = host or ("RP2350", ["Runs your host script"])
    d.box(40, top0, 200, 66, h_title, h_subs, role="host")
    pt, ps = pc or ("PC", ["USB cable"])
    d.box(290, top0, 150, 66, pt, ps, role="host")
    d.arrow([(242, top0 + 33), (288, top0 + 33)], "out", both=True, badges=bd("usb"), opacity=op("usb"))
    t_title, t_subs, t_role = target
    d.box(EXT_X, top0, EXT_W, 66, t_title, t_subs, role=t_role, dashed=(t_role in ("ghost", "ext")))
    ext_bottom = top0 + 66
    if pmod:
        p_title, p_subs, p_role = pmod[:3]
        px_, pw_ = pmod[3:5] if len(pmod) > 3 else (EXT_X, EXT_W)
        py = 116
        d.box(px_, py, pw_, 66, p_title, p_subs, role=p_role, dashed=True)
        top = 216
    else:
        top = 126
    y0 = top + 60

    # engines
    eng_rows = []
    y = y0
    for i, e in enumerate(engines):
        epads = [p for p in pads if p["eng"] == i]
        start = 46 if i == 0 else 24
        h = max(112, start + 30 * len(epads) + 4)
        eng_rows.append((y, h, start, epads))
        y += h + 22
    eng_end = y - 22
    body_end = eng_end
    if mem:
        arb_y = eng_end + 34
        body_end = arb_y + (92 if mem == "feed" else 58)
    # host link
    link_lines = link_sub or ["jspe_link · UART 8N1", "H_RX  ui_in[3]", "H_TX  uo_out[4]", "H_RDY  uo_out[5]"]
    d.box(LINK_X, y0, LINK_W, body_end - y0, "Host link", link_lines, role="cleo", title_dy=22)
    # pads box
    d.box(PAD_X, y0, PAD_W, eng_end - y0, "Pads", [], role="cleo", title_dy=20)
    d.text(PAD_X + PAD_W / 2 + tw("Pads", 14, True) / 2 + 6, y0 + 20, "jspe_pins", 12, color="sub")
    for i, e in enumerate(engines):
        ey, eh, start, epads = eng_rows[i]
        rx, tx = e.get("rx", True), e.get("tx", True)
        en = e.get("eng", i)
        if e.get("fifos", True):
            d.box(FIFO_X, ey + 6, FIFO_W, 42, f"RX FIFO E{en}", [], role="cleo", opacity=1 if rx else 0.35)
            d.box(FIFO_X, ey + eh - 48, FIFO_W, 42, f"TX FIFO E{en}", [], role="cleo", opacity=1 if tx else 0.35)
        d.box(ENG_X, ey, ENG_W, eh, e["name"], [e["prog"]] + e.get("lines", []), role="cleo")
        ry, ty = ey + 27, ey + eh - 27
        if not e.get("fifos", True):
            rx = tx = False
            for kk in (f"rx{i}", f"rxe{i}", f"tx{i}", f"txl{i}"):
                B.pop(kk, None)
        if e.get("fifos", True):
          d.arrow([(LINK_X + LINK_W, ry), (FIFO_X - 2, ry)], "out", badges=bd(f"rx{i}"), opacity=op(f"rx{i}") if rx else 0.2)
          d.arrow([(FIFO_X + FIFO_W, ry), (ENG_X - 2, ry)], "out", badges=bd(f"rxe{i}"), opacity=op(f"rxe{i}") if rx else 0.2)
          d.arrow([(ENG_X, ty), (FIFO_X + FIFO_W + 2, ty)], "ret", badges=bd(f"tx{i}"), opacity=op(f"tx{i}") if tx else 0.2)
          d.arrow([(FIFO_X, ty), (LINK_X + LINK_W + 2, ty)], "ret", badges=bd(f"txl{i}"), opacity=op(f"txl{i}") if tx else 0.2)
        for k, p in enumerate(epads):
            py_ = ey + start + 30 * k + 6
            p["_y"] = py_
            d.text(PAD_X + 14, py_, p["pad"], 12, bold=True, color="text")
            d.text(PAD_X + 82, py_, p["sig"], 12, color="text")
            d.text(PAD_X + PAD_W - 12, py_, DIRS[p["dir"]], 11.5, anchor="end", color="sub")
            kind = p.get("ikind", p["kind"])
            a, b = (ENG_X + ENG_W, py_), (PAD_X - 2, py_)
            if p["dir"] == "in":
                a, b = (PAD_X, py_), (ENG_X + ENG_W + 2, py_)
            d.arrow([a, b], kind, both=p["dir"] in ("bi", "od"), badges=bd("pe:" + p["sig"]), opacity=op("pe:" + p["sig"]))
    # external lines
    tgt_bottom = ext_bottom
    for k, p in enumerate(pads):
        if p.get("noext"):
            continue
        x = PADLINE_X0 + PADLINE_DX * k
        lower_top = (116 + 66) if pmod and not p.get("nopmod") else tgt_bottom
        a, b = (x, y0), (x, lower_top + 2)
        if p["dir"] == "in":
            a, b = (x, lower_top), (x, y0 - 2)
        both = p["dir"] in ("bi", "od")
        d.arrow([a, b], p["kind"], both=both, badges=bd("px:" + p["sig"]), opacity=op("px:" + p["sig"]))
        d.text(x + 6, lower_top + 16, p["sig"], 11, color="sub")
        if pmod and not p.get("pmod_only") and not p.get("nopmod"):
            a, b = (x, 116), (x, tgt_bottom + 2)
            if p["dir"] == "in":
                a, b = (x, tgt_bottom), (x, 114)
            d.arrow([a, b], p.get("wkind", p["kind"]), both=both, badges=bd("pm:" + p["sig"]), opacity=op("pm:" + p["sig"]))
    # host pins
    d.arrow([(70, top0 + 66), (70, y0 - 2)], "out", badges=bd("h_rx"), opacity=op("h_rx"))
    d.arrow([(110, y0), (110, top0 + 68)], "ret", badges=bd("h_tx"), opacity=op("h_tx"))
    d.arrow([(150, y0), (150, top0 + 68)], "ctl", badges=bd("h_rdy"), opacity=op("h_rdy"))
    # control: link -> pads config, link -> engine run control
    d.arrow([(180, y0), (180, top + 34), (PAD_X + 24, top + 34), (PAD_X + 24, y0 - 2)], "ctl",
            badges=bd("ctl_pad"), opacity=op("ctl_pad"))
    d.arrow([(200, y0), (200, top + 46), (ENG_X + 40, top + 46), (ENG_X + 40, y0 - 2)], "ctl",
            badges=bd("ctl_eng"), opacity=op("ctl_eng"))
    if mem == "feed":
        d.box(FIFO_X, arb_y, FIFO_W, 58, "Feeder", ["jspe_feed"], role="cleo")
        d.box(ENG_X, arb_y, ENG_W, 58, "Arbiter", ["jspe_arb · slots: engines, then host"], role="cleo")
        d.box(PAD_X, arb_y, PAD_W, 58, "Program memory", ["jspe_mem · SRAM 512 × 16"], role="mem")
        by = arb_y + 76
        d.arrow([(LINK_X + LINK_W, by), (400, by), (400, arb_y + 40), (ENG_X - 2, arb_y + 40)], "out", both=True, badges=bd("l2a"), opacity=op("l2a"))
        d.arrow([(ENG_X, arb_y + 18), (FIFO_X + FIFO_W + 2, arb_y + 18)], "mem", badges=bd("a2f"), opacity=op("a2f"))
        ey0, eh0, _, _ = eng_rows[0]
        d.arrow([(FIFO_X, arb_y + 29), (230, arb_y + 29), (230, ey0 + 40), (FIFO_X - 2, ey0 + 40)], "mem", badges=bd("f2rx"), opacity=op("f2rx"))
    elif mem:
        d.box(FIFO_X, arb_y, ENG_X + ENG_W - FIFO_X, 58, "Arbiter", ["jspe_arb · one memory slot per engine, free slots to host"], role="cleo")
        d.box(PAD_X, arb_y, PAD_W, 58, "Program memory", ["jspe_mem · SRAM 512 × 16"], role="mem")
    if mem:
        ly = arb_y + 29
        if mem != "feed":
            d.arrow([(LINK_X + LINK_W, ly), (FIFO_X - 2, ly)], "out", both=True, badges=bd("l2a"), opacity=op("l2a"))
        d.arrow([(ENG_X + ENG_W, arb_y + 18), (PAD_X - 2, arb_y + 18)], "mem", badges=bd("a2m"), opacity=op("a2m"))
        d.arrow([(PAD_X, arb_y + 40), (ENG_X + ENG_W + 2, arb_y + 40)], "mem", badges=bd("m2a"), opacity=op("m2a"))
        ey, eh, _, _ = eng_rows[-1]
        d.arrow([(ENG_X + 90, ey + eh), (ENG_X + 90, arb_y - 2)], "mem", badges=bd("freq"), opacity=op("freq"))
        d.arrow([(ENG_X + 150, arb_y), (ENG_X + 150, ey + eh + 2)], "mem", badges=bd("fetch"), opacity=op("fetch"))
    chip_bottom = body_end + 44
    d.container(20, top, W - 40, chip_bottom - top, "", sub=None)
    d.text(36, chip_bottom - 20, chip_label, 13, bold=True, color="text")
    from dg import tw as _tw
    d.text(36 + _tw(chip_label, 13, True) + 10, chip_bottom - 20, chip_sub, 12, color="sub")
    if pad_note:
        pass
    P.update(top=top, y0=y0, eng_rows=eng_rows, chip_bottom=chip_bottom, arb_y=arb_y if mem else None)
    return P


STD_LEGEND = [("ctl", "Control, clock, strobe"), ("out", "Outgoing data"),
              ("ret", "Returning data"), ("badge", "Step")]
