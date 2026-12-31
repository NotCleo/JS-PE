# Figure 2: the driver bench. The same Linux stack in a virtual machine, Cleo (simulated) in place of the LM75.
# Facts: docs/09_driver_bench.md, tools/driver_bench, i2c_tgt.s, and Linux v7.0: lm75.c, i2c-core-smbus.c, i2c-algo-bit.c, i2c-gpio.c, gpio-sim.c.
# usage: python3 scripts/diagrams/bench.py [output folder] [--png]
from draw import Fig, main, width, wrap

W, H = 2300, 2042
STEPS = [
    ("0", "irq", "Before the read, the bench writes one fault word into Cleo's memory: NACK, SCL held, not addressed, or SDA held low."),
    ("1", "ctl", "A program in the guest reads hwmon*/temp1_input, as on any Linux machine."),
    ("2", "ctl", "sysfs and the hwmon core call the unmodified lm75 driver."),
    ("3", "ctl", "lm75 calls regmap_read() for register 0x00."),
    ("4", "ctl", "regmap ends in i2c_smbus_read_word_swapped() for client 0x48, command 0x00. (In Linux 7.0 the function between them is in lm75.c.)"),
    ("5", "ctl", "This adapter has no smbus_xfer, so the I2C core builds two plain I2C messages: write 0x00, then read 2 bytes."),
    ("6", "sda", "i2c-algo-bit makes every single edge in software: i2c-gpio switches the line to output (driven low) or to input (released)."),
    ("7", "dat", "The kernel's trace event gpio_direction tells our bridge.py about each change, with a time stamp."),
    ("8", "dat", "bridge.py sends the change as one text line, for example \"E <ns> scl 0\", through the virtio-serial port to the host."),
    ("9", "sda", "The host side combines the guest's lines and the chip's pins as open-drain wires do: a line is high only if nobody pulls it low."),
    ("10", "sda", "Cleo is clocked at least 32 cycles with the new levels; i2c_tgt.s answers on uio[5] and may hold uio[6] low."),
    ("11", "dat", "When a byte is needed, the LM75 model supplies it: 0x19, then 0x80 (25.5 °C, the bench's healthy value)."),
    ("12", "dat", "The new levels go back as \"L <n> <scl> <sda>\"; n says how many of the guest's edges are included."),
    ("13", "sda", "bridge.py sets the pull of each gpio-sim line to up or down, and the driver reads that level; after each release it waits until SCL is high."),
    ("14", "dat", "Steps 6 to 13 repeat for every edge; then the value goes up: 0x1980 >> 7 = 51; (51 × 1000) >> 1 = 25500, text \"25500\\n\"."),
]


def figure(theme):
    F = Fig(W, H, theme)
    T, B, A = F.text, F.box, F.arrow
    kinds = {"stock": ("STOCK LINUX", 213), "qemu": ("STOCK QEMU", 213), "ours": ("OUR HARNESS", 27), "chip": ("SIMULATED CHIP", 293)}

    def tag(xr, y, kind):
        s, h = kinds[kind]
        w = width(s, 12.5, "s", True) + 16
        F.rect(xr - w, y, w, 21, F.hue(h)[1], r=10, layer=F.mid)
        T(xr - w / 2, y + 15, s, 12.5, True, color="badge", anchor="middle")
        return w

    T(40, 60, "The test bench: the same Linux stack, with Cleo in place of the LM75", 36, True)
    T(40, 96, "No controller, no copper and no sensor: a virtual machine moves simulated lines, and a simulated chip answers, with one chosen fault per run.",
      18.5, color="dim")
    x = 40
    for name, c, dash in (("control / call", "ctl", None), ("data / value", "dat", None), ("line change (SCL and SDA)", "sda", None),
                          ("instruction fetch", "ifetch", "7 5"), ("fault", "irq", None)):
        A([(x, 131), (x + 52, 131)], c, 1.8 if dash else 2.8, dash, check=False)
        x += 62 + T(x + 62, 136, name, 15.5, True) + 30
    for k, s in (("stock", "unmodified"), ("ours", "written for the bench"), ("chip", "Cleo, simulated")):
        w = width(kinds[k][0], 12.5, "s", True) + 16
        tag(x + w, 120, k)
        x += w + 8 + T(x + w + 8, 136, s, 15) + 24

    F.rect(24, 162, W - 48, 1454, "board", "boardline", 2, 20)
    T(W - 44, 186, "the laptop; QEMU and the bench process share one Docker container", 15, True, color="dim", anchor="end")

    # ---- virtual machine
    vx, vw = 44, 1180
    B(vx, 194, vw, 1136, 213, "B1", "QEMU virtual machine (the guest)", solid=False, sat=.35, size=19,
      sub="Ubuntu 26.04, kernel 7.0.0-48, 2 virtual CPUs, 2 GB of the laptop's RAM")
    rx, rw = 68, 1132
    dn, up = 104, 600

    def row(y, h, hue, n, t, sub, kind, body, repl=None, w=rw):
        B(rx, y, w, h, hue, n, t, size=16.5, sub=sub)
        tag(rx + w - 10, y + 9, kind)
        T(rx + 12, y + 50, body, 13.5, f="m")
        if repl:
            T(rx + 12, y + 72, repl, 14, True, color="dim")

    def gap(y0, y1, d, u):
        for xx, v in ((dn, d), (up, u)):
            if v:
                num, c, s, arrowdown = v
                A([(xx, y0), (xx, y1)] if arrowdown else [(xx, y1), (xx, y0)], c, 3)
                F.badge(xx + 30, (y0 + y1) / 2, num, c)
                T(xx + 56, (y0 + y1) / 2 + 5, s, 14, f="m")
    row(236, 62, 333, "B2", "The reading program", "user mode", "ours", "op.py: open, read, close on /sys/.../hwmon*/temp1_input")
    gap(298, 346, ("1", "ctl", "read(fd, buf, count)", 1), ("14", "dat", "\"25500\\n\"", 0))
    row(346, 62, 267, "B3", "System call, VFS, sysfs, hwmon core", "kernel mode", "stock", "same part as in the LM75 figure (B9)")
    gap(408, 456, ("2", "ctl", "lm75_read(dev, hwmon_temp, ...)", 1), ("14", "dat", "25500 = (51 * 1000) >> 1", 0))
    row(456, 62, 13, "B4", "lm75.ko", "the driver under test", "stock", "same driver as in the LM75 figure (B10)")
    gap(518, 566, ("3", "ctl", "regmap_read(regmap, 0x00, &regval)", 1), ("14", "dat", "regval = swab16(0x8019) = 0x1980", 0))
    row(566, 62, 80, "B5", "regmap", None, "stock", "same register layer as in the LM75 figure (B12)")
    gap(628, 676, ("4", "ctl", "read word swapped: client 0x48, 0x00", 1), ("14", "dat", "word = 0x8019", 0))
    row(676, 62, 187, "B6", "i2c-core", None, "stock", "i2c_smbus_xfer_emulated(): one SMBus request → two I2C messages")
    gap(738, 786, ("5", "ctl", "messages: write [00], read 2 bytes", 1), ("14", "dat", "bytes 0x19, 0x80", 0))
    mw = 830
    row(786, 86, 240, "B7", "i2c-gpio + i2c-algo-bit", "bit-bang driver", "stock", "setscl(), setsda(), getscl(), getsda(): a core makes every edge",
        "replaces i2c-i801 and the SMBus controller", mw)
    gap(872, 920, ("6", "sda", "each edge: line in or out", 1), ("13", "sda", "level of the line", 0))
    row(920, 86, 147, "B8", "gpio-sim", "two simulated GPIO lines", "stock", "line 0 = SDA, line 1 = SCL",
        "replaces the controller's pins; nothing leaves the RAM", mw)
    B(918, 786, 282, 220, 40, "B9", "cleo_glue.ko", size=16.5)
    tag(1050, 822, "ours")
    F.lines(930, 868, ["Small kernel module: creates", "the i2c-gpio adapter (bus 7)", "and gives it the two", "gpio-sim lines as SDA and SCL.", "It moves no data."], 14, 22)
    for y in (829, 963):
        A([(918, y), (898, y)], "dim", 1.8, size=8)
    gap(1006, 1056, ("7", "dat", "trace event gpio_direction", 1), ("13", "dat", "pull = pull-up or pull-down", 0))
    row(1056, 62, 53, "B10", "bridge.py", "user mode", "ours", "every line change out, every new bus level in")
    gap(1118, 1166, ("8", "dat", "E <ns> <sda|scl> <1|0>", 1), ("12", "dat", "L <n> <scl> <sda>", 0))
    row(1166, 84, 120, "B11", "virtio-serial port org.cleo.bridge", None, "qemu", "guest driver + QEMU device; on the host a UNIX socket",
        "replaces the copper wires, together with B10 and B13")
    T(rx + 4, 1284, "Everything in this frame is code and data in the RAM that QEMU got from the laptop.", 15, True)
    T(rx + 4, 1306, "KVM lets the guest's code run directly on the laptop's cores; it is not simulated instruction by instruction.", 14.5, color="dim")

    # ---- host process
    hx, hw = 1430, 826
    B(hx, 194, hw, 1136, 27, "B12", "Bench process on the host (Python)", solid=False, sat=.35, size=19)
    tag(hx + hw - 12, 204, "ours")
    B(1454, 246, 380, 176, 227, "B15", "LM75 model", size=16.5)
    tag(1824, 255, "ours")
    F.lines(1466, 300, ["0x00 Temp    0x19 0x80 = 25.5 °C", "0x01 Config  0x00", "0x02 Thyst   0x4B 0x00", "0x03 Tos     0x50 0x00"], 13.5, 21, "m")
    T(1466, 404, "replaces the sensor's registers", 14, True, color="dim")
    B(1858, 246, 374, 176, 0, "B16", "One chosen fault", size=16.5)
    tag(2222, 255, "ours")
    F.lines(1870, 300, ["armed before the read, gone after it.", "In Cleo: NACK, SCL held low, address", "ignored, or SDA held low. Other runs of the", "bench disturb the line or the model instead."], 14, 21)

    B(1454, 490, 778, 560, 293, "B14", "Cleo", solid=False, size=19)
    T(1664, 517, "the chip, run by an instruction-set simulator", 14, color="dim")
    tag(2220, 500, "chip")
    T(1664, 541, "replaces the LM75 (B19 in the LM75 figure)", 14, True, color="dim")
    inn = F.hue(293)[1]
    for y, h, t, ls in ((690, 176, "Program i2c_tgt.s, built with ADDR = 0x48 and FAULTS = 1",
                         ["waits for START, compares the address, gives ACK, receives the", "pointer byte, sends data bytes until the NACK, stops at STOP;",
                          "at every ACK it gives, it first looks at the fault word", "Runs in Cleo's engine 0, from Cleo's own memory."]),
                        (560, 94, "Host link and memory", ["address and pointer bytes go out to the bench; data bytes and the fault word come in"]),
                        (900, 126, "Pins, open-drain: they can only pull low", None)):
        F.rect(1474, y, 738, h, "bg", inn, 1.4, 6)
        F.solid.append((1474, y, 738, h, t))
        T(1488, y + 28, t, 15.5, True)
        if ls:
            F.lines(1488, y + 56, ls, 14.5, 25)
    for xx, s, c in ((1500, "uio[6] = SCL", "scl"), (1860, "uio[5] = SDA", "sda")):
        F.rect(xx, 948, 330, 58, "none", c, 2.4, 6)
        T(xx + 165, 984, s, 18, True, "m", c, "middle")
    A([(1640, 422), (1640, 560)], "dat", 3)
    F.badge(1640, 456, "11", "dat")
    T(1664, 461, "0x19, then 0x80", 14, f="m")
    A([(2040, 422), (2040, 560)], "irq", 3)
    F.badge(2040, 456, "0", "irq")
    T(2064, 461, "fault word", 14, f="m")
    B(1454, 1116, 778, 134, 173, "B13", "Wire model", size=16.5)
    tag(2222, 1125, "ours")
    T(1466, 1170, "line is high only if guest AND chip release it (wired-AND)", 13.5, f="m")
    T(1466, 1196, "Records every edge; the chip's clock runs only when an edge arrives", 14)
    T(1466, 1216, "or while the chip holds a line, so no bus runs at its real speed.", 14)
    T(1466, 1240, "replaces the traces and pull-up resistors", 14, True, color="dim")
    A([(1640, 1116), (1640, 1026)], "sda", 3)
    F.badge(1640, 1084, "9", "sda")
    T(1664, 1078, "bus levels to the pins,", 14)
    T(1664, 1098, "then 32 clocks or more", 14)
    A([(2000, 1026), (2000, 1116)], "sda", 3)
    F.badge(2000, 1084, "10", "sda")
    T(2026, 1078, "ACK, data bits,", 14)
    T(2026, 1098, "or SCL held low", 14)
    A([(1200, 1186), (1454, 1186)], "dat", 3)
    F.badge(1250, 1186, "8", "dat")
    T(1272, 1176, "E <ns> scl 0", 14, f="m")
    A([(1454, 1230), (1200, 1230)], "dat", 3)
    F.badge(1400, 1230, "12", "dat")
    T(1240, 1220, "L <n> 0 1", 14, f="m")

    # ---- the laptop underneath
    ram = B(44, 1420, 1500, 92 + 72, 160, "B17", "The laptop's RAM", solid=True, size=18, sub="holds everything drawn above, as code and data")
    B(1720, 1420, 536, 164, 200, "B18", "The laptop's CPU cores", solid=True, size=18)
    F.lines(56, 1478, ["QEMU's memory = the whole guest: program, kernel, drivers, bridge.py", "Bench process: wire model, LM75 model, the chip simulator, and Cleo's memory with i2c_tgt.s",
                       ("The real i801 controller, the real wires and any real LM75 of this laptop take no part.", dict(bold=True))], 15, 26)
    F.lines(1732, 1478, ["run the guest's code (through KVM)", "and the bench process in turn,", "like any other program", "steps 0 to 14: all software"], 15, 25)
    A([(1544, 1500), (1720, 1500)], "ifetch", 2, "7 4")
    T(1632, 1488, "instruction fetch", 14, True, color="ifetch", anchor="middle")
    T(1632, 1524, "every step, 0 to 14", 13.5, color="ifetch", anchor="middle")
    for xx in (400, 1490):
        A([(xx, 1330), (xx, 1420)], "ifetch", 2, "3 5")
        T(xx + 16, 1380, "is stored in", 14, True, color="ifetch")

    # ---- step list
    ly = 1656
    T(40, ly, "Steps", 24, True)
    size, lead, cw = 15, 20.5, 1090
    tot = [len(wrap(s, size, cw - 62)) * lead + 8 for _, _, s in STEPS]
    col, y, acc, bottom = 0, ly + 32, 0, 0
    for (n, c, s), h in zip(STEPS, tot):
        if col == 0 and acc + h / 2 > sum(tot) / 2:
            col, y = 1, ly + 32
        x = 40 + col * (cw + 40)
        F.badge(x + 20, y - 5, n, c, 12, 13)
        F.para(x + 50, y, s, cw - 62, size, lead=lead)
        y += h
        acc += h
        bottom = max(bottom, y)
    ny = bottom + 2
    F.rect(24, ny, W - 48, 106, "panel", "line", 1.5, 14)
    T(44, ny + 28, "Checked in", 16, True)
    y = F.para(44, ny + 50, "The bench's own files (docs/09_driver_bench.md, tools/driver_bench, i2c_tgt.s) and the Linux sources of lm75, i2c-core-smbus, i2c-algo-bit, i2c-gpio and gpio-sim. "
               "The example is the bench's healthy lm75 row: 25500.", 1080, 14)
    T(1174, ny + 28, "What the bench does not show", 16, True)
    F.para(1174, ny + 50, "The i2c-i801 driver, its interrupt and the controller's hardware are not tested here, and neither are rise times or bus speed: "
           "the lines carry only 0 and 1.", 1060, 14)
    if ny + 106 > H - 16:
        F.err.append("canvas too short by %d" % (ny + 122 - H))
    return F


if __name__ == "__main__":
    main(figure, "lm75_bench")
