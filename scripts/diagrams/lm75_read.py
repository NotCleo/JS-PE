# Figure 1: how a Linux laptop reads an LM75 over SMBus. Sources of the facts: the notes panel (Linux v6.12, TI SNIS153D).
# usage: python3 scripts/diagrams/lm75_read.py [output folder] [--png]
from draw import Fig, main, width, wrap

W, H = 2400, 3462

STEPS = [
    ("1", "ctl", "The program calls read() on /sys/class/hwmon/hwmonN/temp1_input; the SYSCALL instruction switches the core from user mode to kernel mode."),
    ("2a", "ctl", "The core fetches the system-call, VFS and sysfs code from RAM and runs it; sysfs calls the hwmon core's hwmon_attr_show(). (way through the caches: general x86, not verified)"),
    ("2b", "ctl", "hwmon_attr_show() calls the driver: lm75_read(dev, hwmon_temp, hwmon_temp_input, 0, &val)."),
    ("3", "ctl", "The lm75 code, also fetched from RAM, calls regmap_read() for register 0x00; that register is volatile, so no cached value is used."),
    ("4", "ctl", "regmap calls i2c_smbus_read_word_swapped(): read a word from client 0x48, command 0x00, and swap its two bytes afterwards."),
    ("5", "ctl", "The I2C core locks the bus and calls the adapter's smbus_xfer, which is i801_access(): address 0x48, read, command 0x00, word data."),
    ("6", "ctl", "The i801 code runs on the core. It checks that the controller is free, then describes and starts the transfer with three outb port writes: address 0x91, command 0x00, control 0x4D (word data 0x0C + START 0x40 + interrupt enable 0x01); then the task sleeps, for 200 ms at most, and the core is free for other work. (way over DMI: not verified)"),
    ("7", "sda", "START: the controller pulls SDA low while SCL is high."),
    ("8", "scl", "The controller, and nobody else, pulses SCL: 9 pulses per byte (8 bits + acknowledge), 45 for the 5 bytes of this transfer."),
    ("9", "sda", "The controller sends 0x90: address 1001000 and a 0 for write."),
    ("10", "sda", "ACK: the sensor recognises its address and holds SDA low during the 9th pulse."),
    ("11", "sda", "The controller sends the command byte 0x00, which the sensor stores in its pointer register: Temp is selected."),
    ("12", "sda", "ACK from the sensor."),
    ("13", "sda", "Repeated START: SDA falls again while SCL is high, without a STOP before it."),
    ("14", "sda", "The controller sends 0x91: the same address and a 1 for read."),
    ("15", "sda", "ACK from the sensor, which now drives SDA for the data."),
    ("16", "scl", "Optional in I2C: a target may hold SCL low to gain time (clock stretching). An LM75 never does: its SCL pin is only an input."),
    ("17", "sda", "The sensor sends the high byte of Temp, 0x19 = 0001 1001, most significant bit first."),
    ("18", "sda", "ACK from the controller: it wants another byte."),
    ("19", "sda", "The sensor sends the low byte, 0x00; only its top bit (0.5 °C) counts, the other seven are undefined."),
    ("20a", "sda", "NACK: the controller leaves SDA high in the 9th pulse, so the sensor stops sending."),
    ("20b", "sda", "STOP: the controller lets SDA rise while SCL is high; the bus is idle again."),
    ("21", "irq", "The controller sets the INTR bit (0x02) in its status register and raises its interrupt, which reaches the core through the local APIC. (path through DMI and the chipset's I/O APIC: not verified)"),
    ("22a", "irq", "The core fetches the handler i801_isr() from RAM and runs it: it reads the status with inb, writes the bits back to clear them, and wakes the sleeping task with complete()."),
    ("22b", "dat", "The woken task runs the i801 code again and reads the data with inb: SMBHSTDAT0 = 0x19, SMBHSTDAT1 = 0x00. (The handler itself does not read them.)"),
    ("23", "dat", "i801 builds the word 0x19 + (0x00 << 8) = 0x0019 (first byte = low byte, the SMBus rule) and the I2C core hands it on to regmap."),
    ("24", "dat", "The byte swap swab16(0x0019) = 0x1900 restores the LM75's order, high byte first; regmap returns it as regval."),
    ("25", "dat", "lm75_reg_to_mc() at 9 bits: 0x1900 = 6400; 6400 >> 7 = 50 half degrees; 50 × 1000 = 50000; 50000 >> 1 = 25000 milli-degrees = 25.000 °C."),
    ("26", "dat", "hwmon_attr_show() formats the number as text with sprintf(buf, \"%ld\\n\", val): \"25000\\n\", 6 bytes."),
    ("27", "dat", "The kernel copies the text into the program's buffer, read() returns 6, and the core goes back to user mode."),
]


def figure(theme):
    F = Fig(W, H, theme)
    T, B, A = F.text, F.box, F.arrow

    # ---- title and legend
    T(40, 62, "How a Linux laptop reads an LM75 temperature sensor over SMBus / I2C", 38, True)
    T(40, 100, "The software does not sit in the CPU. Program, kernel and drivers are code and data in RAM; a core fetches their instructions over the "
      "memory bus, executes them, and only the SMBus controller moves the wires.", 18.5, color="dim")
    x = 40
    for name, c, dash in (("control / call", "ctl", None), ("data / value", "dat", None), ("wire signal SCL", "scl", None),
                          ("wire signal SDA", "sda", None), ("instruction fetch", "ifetch", "7 5"), ("interrupt", "irq", None)):
        A([(x, 137), (x + 52, 137)], c, 1.8 if dash else 2.8, dash, check=False)
        x += 62 + T(x + 62, 142, name, 15.5, True) + 34
    F.badge(x + 14, 137, "7", "ink")
    T(x + 36, 142, "step number, see the list below", 15.5)
    F.rect(x + 292, 126, 36, 22, "dim", r=5)
    T(x + 310, 142, "B1", 14, True, color="badge", anchor="middle")
    T(x + 338, 142, "part number, in the order the parts first take part", 15.5)

    # ---- the board
    F.rect(24, 168, W - 48, 2316, "board", "boardline", 2, 20)
    T(2356, 1522, "laptop main board", 15, True, color="dim", anchor="end")

    # ---- CPU package
    B(40, 190, 700, 1290, 200, "B1", "CPU package", solid=False, sat=.35, size=20)
    B(60, 234, 660, 42, 293, "B27", "Core 1", sub="same design, runs other programs; not needed here", sat=.5)
    core = B(60, 290, 660, 490, 213, "B2", "Core 0", solid=False, sub="executes instructions; it stores no program", size=19)

    def inner(x, y, w, h):
        F.rect(x, y, w, h, "bg", core, 1.4, 6)
        F.solid.append((x, y, w, h, "core part"))
    inner(75, 332, 330, 128)
    T(87, 353, "Registers", 15, True)
    F.lines(87, 375, ["RIP  address of the next", "     instruction (in RAM)", "at step 1:  RAX = 0 (read)", "RDI = fd  RSI = buf  RDX = count"],
            13.5, 20, "m")
    inner(417, 332, 288, 128)
    T(429, 353, "Privilege level", 15, True)
    F.lines(429, 377, [("user mode (CPL 3)", dict(bold=True)), "before step 1 and after step 27", ("kernel mode (CPL 0)", dict(bold=True)),
                       "steps 1 to 27, and the interrupt"], 14, 21)
    inner(75, 470, 630, 158)
    T(87, 491, "Where RIP points while the steps run: always at code in RAM", 15, True)
    rows = [("1", "B4 user process"), ("2", "B9 kernel image"), ("3", "B10 lm75.ko"), ("4", "B12 regmap"), ("5", "B13 i2c-core"),
            ("6", "B14 i2c-i801.ko"), ("7–20", "other tasks, or idle"), ("21, 22a", "B25 i801_isr()"), ("22b, 23", "B14, B13"),
            ("24–27", "B12, B10, B9, B4")]
    for k, (a, b) in enumerate(rows):
        cx, cy = 87 + 305 * (k // 5), 515 + 24 * (k % 5)
        T(cx, cy, a, 14, True, "m", "ctl" if k < 6 else "irq" if k == 7 else "dim" if k == 6 else "dat")
        T(cx + 72, cy, b, 14)
    B(75, 650, 262, 116, 173, "B5", "MMU + TLB")
    F.lines(87, 697, ["translate each virtual address", "to a RAM address; on a TLB miss", "the MMU reads the page tables B6"], 14, 21)
    B(500, 650, 205, 46, 53, "B7", "L1 code / data", size=15)
    B(500, 720, 205, 46, 53, "B7", "L2 cache", size=15)
    T(355, 668, "instructions arrive", 13.5, color="ifetch")
    T(355, 686, "through the caches", 13.5, color="ifetch")
    B(500, 820, 225, 48, 53, "B7", "L3 cache (shared)", size=15)
    B(500, 910, 225, 62, 27, "B8", "Memory controller", size=15)
    T(512, 960, "to the DIMM", 13.5, color="dim")
    for a, b in ((910, 868), (820, 766), (720, 696), (650, 628)):
        A([(600, a), (600, b)], "ifetch", 1.8, "7 4", size=9)

    B(500, 1030, 225, 72, 347, "B24", "Local APIC", size=15)
    T(512, 1085, "interrupt controller of core 0", 13.5, color="dim")
    A([(500, 1066), (480, 1066), (480, 780)], "irq", 2.8)
    F.lines(612, 1130, [("interrupt", dict(bold=True)), "from B17"], 14, 19, color="irq")

    # port writes / reads between the core and DMI
    dmi = 1396
    B(60, dmi, 660, 66, 120, "B15", "DMI: the link between CPU and chipset", sub="port I/O and interrupts pass here", size=16)
    T(68, dmi + 53, "(this path for port I/O and interrupts: not verified)", 13, color="dim")
    A([(80, 780), (80, dmi)], "ctl", 3, badge="6", at=(80, 830))
    F.lines(92, 868, [("port writes", dict(f="s", bold=True)), "outb 0x91", " → SMBHSTADD", " (0x48, read)", "outb 0x00", " → SMBHSTCMD", " (register)", "outb 0x4D",
                      " → SMBHSTCNT", " (word data", "  + START)", ("then the", dict(f="s")), ("task sleeps", dict(f="s", bold=True))], 13.5, 20, "m", "ctl")
    A([(222, dmi), (222, 780)], "irq", 2.6, badge="22a", at=(222, 830))
    F.lines(234, 868, [("handler reads", dict(f="s", bold=True)), "inb SMBHSTSTS", " = INTR set", "outb the bits", " back: clears", " them"], 13.5, 20, "m", "irq")
    A([(364, dmi), (364, 780)], "dat", 3, badge="22b", at=(364, 830))
    F.lines(376, 868, [("task reads", dict(f="s", bold=True)), "inb", "SMBHSTDAT0", " = 0x19", "inb", "SMBHSTDAT1", " = 0x00"], 13.5, 20, "m", "dat")
    A([(600, dmi), (600, 1102)], "irq", 2.8, badge="21", at=(600, 1250))

    # ---- DIMM
    X, XR = 950, 2356
    B(X, 190, XR - X, 1290, 160, "B3", "DDR DIMM (RAM), drawn as a memory map", solid=False, sat=.35, size=20,
      sub="all software of this figure lives here, as code and data; not to scale")
    rx, rw = 970, 1366
    down, up = 1002, 1664

    def step(y0, y1, pts_down=None, pts_up=None):
        for xx, d, (num, c, rows) in ((down, 1, pts_down), (up, 0, pts_up)):
            if not num:
                continue
            A([(xx, y0), (xx, y1)] if d else [(xx, y1), (xx, y0)], c, 3)
            F.badge(xx + 30, (y0 + y1) / 2, num, c)
            top = (y0 + y1) / 2 + 5 - (len(rows) - 1) * 9.5
            F.lines(xx + 56, top, rows, 14, 19, "m")
    no = (None, None, None)

    B(rx, 236, rw, 104, 333, "B4", "User process (the program)", solid=False)
    for bx, bw, t, s in ((1246, 330, "code", "read(fd, buf, count);"), (1590, 210, "stack", "local variables"),
                         (1814, 510, "read buffer buf[ ]", "empty before step 27, then \"25000\\n\"")):
        F.rect(bx, 270, bw, 60, "bg", F.hue(333)[1], 1.4, 6)
        F.solid.append((bx, 270, bw, 60, "user " + t))
        T(bx + 10, 291, t, 14.5, True)
        T(bx + 10, 317, s, 13.5, f="m")
    A([(1290, 330), (1290, 358), (down, 358), (down, 454)], "ctl", 3, badge="1", at=(1032, 388))
    T(1058, 383, "system call: read(fd, buf, count)", 14, f="m")
    T(1058, 403, "user mode → kernel mode", 14, True, color="ctl")
    A([(1840, 454), (1840, 330)], "dat", 3)
    F.badge(1870, 381, "27", "dat")
    T(1896, 377, "copy \"25000\\n\" to buf, read() = 6", 14, f="m")
    T(1896, 397, "kernel mode → user mode", 14, True, color="dat")

    st = B(rx, 422, rw, 236, 267, solid=False)
    F.rect(1290, 428, 30, 22, st, r=5)
    T(1305, 444, "B9", 14, True, color="badge", anchor="middle")
    T(1329, 445, "Kernel image (vmlinux)", 17, True)
    k = F.hue(267, True)
    for y, items in ((454, ((984, 480, "System call entry", "entry_SYSCALL_64, do_syscall_64"), (1478, 842, "VFS, kernfs and sysfs", "vfs_read → kernfs_fop_read_iter → seq_read_iter → kernfs_seq_show → sysfs_kf_seq_show → dev_attr_show"))),
                     (584, ((984, 1336, "hwmon core", "hwmon_attr_show(): finds the driver's read function, turns the number into text"),))):
        for bx, bw, t, s in items:
            F.rect(bx, y, bw, 60, k[0], k[1], 1.4, 6)
            F.solid.append((bx, y, bw, 60, t))
            T(bx + 10, y + 23, t, 15, True)
            T(bx + 10, y + 47, s, 13 if bw < 1000 else 13.5, f="m" if bw < 1000 else "s")
    A([(1464, 484), (1478, 484)], "ctl", 2.4, size=8)
    A([(1540, 514), (1540, 549), (down, 549), (down, 584)], "ctl", 3)
    F.badge(1032, 549 - 17, "2a", "ctl")
    T(1058, 537, "hwmon_attr_show(dev, attr, buf)", 14, f="m")
    A([(up, 584), (up, 514)], "dat", 3)
    F.badge(up + 34, 549, "26", "dat")
    T(up + 60, 554, "sprintf(buf, \"%ld\\n\", 25000) → \"25000\\n\"", 14, f="m")

    step(644, 716, ("2b", "ctl", ["lm75_read(dev, hwmon_temp,", "          hwmon_temp_input, 0, &val)"]),
         ("25", "dat", ["val = ((0x1900 >> (16-9)) * 1000) >> (9-8)", "    = (50 * 1000) >> 1 = 25000"]))
    B(rx, 716, rw, 66, 13, "B10", "lm75.ko", sub="loaded module: the sensor's driver")
    T(982, 768, "lm75_read()    lm75_reg_to_mc(temp, resolution): ((temp >> (16 - resolution)) * 1000) >> (resolution - 8)    resolution = 9", 13.5, f="m")
    step(782, 850, ("3", "ctl", ["regmap_read(data->regmap, 0x00, &regval)"]), ("24", "dat", ["swab16(0x0019) = 0x1900, regval = 0x1900"]))
    B(rx, 850, rw, 62, 80, "B12", "regmap", sub="register access layer (module or built in, by kernel configuration)")
    T(982, 900, "regmap_read()  →  regmap_smbus_word_read_swapped()    chosen: no plain I2C on this adapter, 16-bit values, high byte first", 13.5, f="m")
    step(912, 980, ("4", "ctl", ["i2c_smbus_read_word_swapped(", "    client 0x48, command 0x00)"]), ("23", "dat", ["word = 0x0019"]))
    B(rx, 980, rw, 62, 187, "B13", "i2c-core", sub="common code of all I2C buses (module or built in, by kernel configuration)")
    T(982, 1030, "i2c_smbus_read_word_data()  →  i2c_smbus_xfer()  →  adapter->algo->smbus_xfer", 13.5, f="m")
    step(1042, 1110, ("5", "ctl", ["smbus_xfer(adapter, 0x48, flags, READ,", "           0x00, WORD_DATA, &data)"]), ("23", "dat", ["data.word = 0x19 + (0x00 << 8) = 0x0019"]))
    B(rx, 1110, rw, 84, 240, "B14", "i2c-i801.ko", sub="loaded module: the driver of the SMBus controller")
    T(982, 1160, "i801_access()  →  i801_simple_transaction()  →  i801_transaction()", 13.5, f="m")
    T(982, 1182, "step 6: status check, three outb for the transfer, then wait_for_completion_timeout(): the task sleeps    step 22b: two inb", 13.5, f="m")
    step(1194, 1250, no, ("22a", "irq", ["complete(&priv->done): wakes the sleeping task"]))
    T(1002, 1227, "The handler is called by the interrupt, not by B14.", 14, color="dim")
    B(rx, 1250, rw, 60, 0, "B25", "Interrupt handler i801_isr()", sub="part of i2c-i801.ko")
    T(982, 1298, "reads SMBHSTSTS, writes the bits back to clear them, calls complete()", 13.5, f="m")
    B(rx, 1330, 380, 134, 133, "B6", "Page tables")
    F.lines(982, 1380, ["map the addresses the program and", "the kernel use to places in RAM;", "one user part per process"], 14, 22)
    B(rx + 396, 1330, rw - 396, 134, 107, "B11", "Driver data (no code)")
    F.lines(1378, 1378, ["i2c_client  { addr = 0x48, adapter → }", "lm75_data   { regmap →, resolution = 9 }", "regmap      { reg_bits 8, val_bits 16,", "              big endian }"], 13.5, 21, "m")
    F.lines(1838, 1378, ["i2c_adapter { algo → smbus_algorithm,", "              timeout = 200 ms }", "i801_priv   { smba = I/O base address,", "              done, status }"], 13.5, 21, "m")

    # instruction fetch: every code region → trunk → memory controller
    trunk = 838
    for y, s in ((300, "1, 27"), (484, "1, 2a, 27"), (614, "2b, 26"), (749, "3, 25"), (881, "4, 24"), (1011, "5, 23"), (1152, "6, 22b, 23"), (1280, "21, 22a")):
        edge = rx if y not in (484, 614) else 984
        A([(edge, y), (trunk, y)], "ifetch", 1.8, "7 4", head=False)
        T(trunk + 8, y - 7, "instruction fetch", 12, True, color="ifetch")
        T(trunk + 8, y + 17, "steps " + s, 12, color="ifetch")
        F.mid.append('<circle cx="%g" cy="%g" r="3.5" fill="%s"/>' % (trunk, y, F.c["ifetch"]))
    A([(trunk, 300), (trunk, 926), (725, 926)], "ifetch", 2.2, "7 4")
    A([(trunk, 1280), (trunk, 926)], "ifetch", 2.2, "7 4", head=False)
    T(754, 868, "memory", 14, True, color="ifetch")
    T(754, 886, "bus", 14, True, color="ifetch")
    A([(rx, 1420), (782, 1420), (782, 958), (725, 958)], "dat", 1.8)
    F.lines(794, 1370, [("data and", dict(bold=True)), ("page-table", dict(bold=True)), "reads, writes"], 12.5, 17, color="dat")

    # ---- chipset
    B(40, 1572, 610, 890, 67, solid=False, sat=.35)
    F.rect(384, 1590, 40, 24, F.hue(67, sat=.35)[1], r=5)
    T(404, 1607, "B16", 14, True, color="badge", anchor="middle")
    T(434, 1609, "Chipset (PCH)", 19, True)
    for xx, c, up_ in ((80, "ctl", 0), (222, "irq", 1), (364, "dat", 1), (600, "irq", 1)):
        a, b = (dmi + 66, 1640)
        A([(xx, b), (xx, a)] if up_ else [(xx, a), (xx, b)], c, 2.8)
    for xx, s, c in ((80, "6", "ctl"), (222, "22a", "irq"), (364, "22b", "dat"), (600, "21", "irq")):
        F.badge(xx, 1526, s, c)
    T(104, 1531, "port writes", 14, True, color="ctl")
    T(252, 1531, "status", 14, True, color="irq")
    T(394, 1531, "0x19, 0x00", 14, True, "m", "dat")
    T(576, 1531, "done", 14, True, color="irq", anchor="end")
    smb = B(60, 1640, 575, 806, 40, "B17", "SMBus host controller", size=18)
    T(74, 1690, "I/O registers at base address smba. Names and offsets: i2c-i801.c;", 14, color="dim")
    T(74, 1709, "names in brackets: Intel's (not verified)", 14, color="dim")
    F.rect(74, 1724, 547, 296, "bg", smb, 1.4, 6)
    regs = [("+0", "SMBHSTSTS", "HST_STS", "INTR bit 0x02 when done", "irq"), ("+2", "SMBHSTCNT", "HST_CNT", "0x4D: starts it", "ctl"),
            ("+3", "SMBHSTCMD", "HST_CMD", "0x00: Temp", "ctl"), ("+4", "SMBHSTADD", "XMIT_SLVA", "0x91: 0x48 read", "ctl"),
            ("+5", "SMBHSTDAT0", "HST_D0", "0x19: first byte", "dat"), ("+6", "SMBHSTDAT1", "HST_D1", "0x00: second byte", "dat")]
    for j, (o, n, i, v, c) in enumerate(regs):
        y = 1724 + 49 * j
        if j:
            F.path([(74, y), (621, y)], "line", 1)
        T(86, y + 31, o, 16, True, "m")
        T(124, y + 22, n, 15.5, True, "m")
        T(124, y + 41, "(" + i + ")", 13, f="m", color="dim")
        T(610, y + 31, v, 15, f="m", color=c, anchor="end")
    F.rect(74, 2044, 547, 240, "bg", smb, 1.4, 6)
    T(88, 2070, "Bus engine (hardware, no software)", 16, True)
    F.para(88, 2096, "After START is written to SMBHSTCNT it runs the whole transfer alone: it makes the clock, sends the address and command bytes, "
           "repeats the START, collects the two data bytes in SMBHSTDAT0 and SMBHSTDAT1, and sends STOP.", 512, 15)
    F.para(88, 2204, "The register holds 0x91, but SMBus \"read word\" begins with a write of the command byte, so 0x90 goes out first and 0x91 "
           "only after the repeated START.", 520, 15)
    F.para(74, 2318, "Both lines are open-drain: controller and sensor can only pull them low. The pull-up resistors make them high.", 540, 15)
    T(74, 2384, "Steps 1 to 6 and 22 to 27: software in RAM, run by a core.", 15, True)
    T(74, 2406, "Steps 7 to 21: hardware and copper, no software involved.", 15, True)

    # ---- copper
    y33, ysda, yscl, yos, ygnd = 1590, 1690, 1745, 1800, 1855
    L, R = 635, 1700
    F.rect(690, 1546, 380, 26, F.hue(93)[0], F.hue(93)[1], 1.6, 6)
    F.rect(696, 1549, 40, 20, F.hue(93)[1], r=5)
    T(716, 1564, "B18", 14, True, color="badge", anchor="middle")
    T(746, 1565, "Board wiring: traces, pull-ups, rails", 15.5, True)
    A([(690, y33), (2366, y33), (2366, ysda), (2300, ysda)], "v33", 4, head=False)
    T(1090, 1580, "3.3 V rail", 15, True, color="v33")
    A([(L, ysda), (R, ysda)], "sda", 5, head=False)
    A([(L, yscl), (R, yscl)], "scl", 5, head=False)
    A([(L, ygnd), (R, ygnd)], "gnd", 5, head=False)
    T(700, ysda - 9, "SDA (SMBDAT)", 15, True, color="sda")
    T(700, yscl - 9, "SCL (SMBCLK)", 15, True, color="scl")
    T(700, ygnd - 9, "GND rail", 15, True, color="gnd")

    def pullup(x, y, c, name):
        A([(x, y33), (x, 1608)], "v33", 3, head=False)
        z = [(x, 1608)] + [(x + (9 if i % 2 else -9), 1611.5 + 7 * i) for i in range(6)] + [(x, 1650)]
        F.path(z, "ink", 2.6)
        if y > ysda:
            F.mid.append('<path d="M%g 1650 L%g %g A9 9 0 0 1 %g %g L%g %g" fill="none" stroke="%s" stroke-width="3"/>'
                         % (x, x, ysda - 9, x, ysda + 9, x, y, F.c[c]))
        else:
            F.path([(x, 1650), (x, y)], c, 3)
        for yy, cc in ((y33, "v33"), (y, c)):
            F.mid.append('<circle cx="%g" cy="%g" r="6" fill="%s"/>' % (x, yy, F.c[cc]))
        T(x + 20, 1630, name, 14.5, True)
        T(x + 20, 1649, "pull-up to 3.3 V", 13.5, color="dim")
    pullup(1010, ysda, "sda", "R1 on SDA")
    pullup(1250, yscl, "scl", "R2 on SCL")
    T(1420, 1630, "value depends on the board", 13.5, color="dim")
    F.path([(1016, ygnd), (1016, ygnd + 10)], "gnd", 3)
    for i, w in enumerate((15, 9, 4)):
        F.path([(1016 - w, ygnd + 10 + 6 * i), (1016 + w, ygnd + 10 + 6 * i)], "gnd", 3)

    # ---- LM75
    B(1720, 1626, 560, 836, 253, "B19", "LM75 (TI LM75B), 8 pins", solid=False, sat=.4, size=19)

    def pin(x, y, n, name, left):
        F.rect(x, y - 13, 20, 26, "dim", r=2, layer=F.mid)
        T(x + 10, y + 5, n, 14, True, color="badge", anchor="middle", check=False)
        T(x + (28 if left else -8), y + 5, name, 14, True, anchor="start" if left else "end")
    for y, n, name in ((ysda, "1", "SDA"), (yscl, "2", "SCL"), (yos, "3", "O.S."), (ygnd, "4", "GND")):
        pin(1700, y, n, name, True)
    for y, n, name in ((ysda, "8", "+VS"), (yscl, "7", "A0"), (yos, "6", "A1"), (ygnd, "5", "A2")):
        pin(2280, y, n, name, False)
    for y in (yscl, yos, ygnd):
        A([(2300, y), (2340, y)], "gnd", 3, head=False)
    A([(2340, yscl), (2340, ygnd + 24)], "gnd", 3, head=False)
    for i, w in enumerate((15, 9, 4)):
        F.path([(2340 - w, ygnd + 24 + 6 * i), (2340 + w, ygnd + 24 + 6 * i)], "gnd", 3)
    T(2340, ygnd + 58, "GND", 13.5, True, color="gnd", anchor="middle")
    T(1690, yos + 5, "not used here", 13.5, color="dim", anchor="end")

    B(1790, 1662, 420, 98, 307, "B20", "I2C interface + address match", size=15.5)
    T(1802, 1710, "1001 A2 A1 A0 = 1001 000 = 0x48", 14.5, f="m")
    T(1802, 1734, "A0 to A2 are tied to GND: three zeros", 14, color="dim")
    B(1830, 1800, 400, 76, 147, "B21", "Pointer register", size=15.5)
    T(1842, 1852, "0x00 → Temp (written at step 11)", 14.5, f="m")
    A([(1960, 1760), (1960, 1800)], "ctl", 2.4, size=9)
    T(1974, 1785, "0x00", 14, f="m", color="ctl")
    rr = B(1784, 1920, 452, 262, 227, "B22", "Registers", size=15.5, sub="Temp is read only")
    A([(1960, 1876), (1960, 1920)], "ctl", 2.4, size=9)
    T(1974, 1903, "selects", 14, color="ctl")
    for j, (o, n, v, c) in enumerate((("0x00", "Temp", "0x1900 = 25.0 °C", "dat"), ("0x01", "Config", "0x00 at power-up", "ink"),
                                      ("0x02", "Thyst", "75 °C at power-up", "ink"), ("0x03", "Tos", "80 °C at power-up", "ink"))):
        y = 1960 + 53 * j
        F.rect(1796, y, 426, 45, "bg", rr, 1.4, 5)
        T(1808, y + 28, o, 15, True, "m")
        T(1862, y + 28, n, 15, True)
        T(2212, y + 28, v, 14, f="m", color=c, anchor="end")
    B(1784, 2226, 222, 132, 320, "B23", "Sensor + ADC", size=15.5)
    F.lines(1796, 2278, ["band-gap element and", "9-bit sigma-delta ADC;", "converts all the time and", "fills 0x00"], 14, 20)
    B(2030, 2226, 206, 132, 280, "B26", "O.S. comparator", size=15)
    F.lines(2042, 2278, ["Temp against Tos and", "Thyst → O.S. pin;", "open-drain output;", "no part in this read"], 14, 20)
    A([(1880, 2226), (1880, 2204), (2256, 2204), (2256, 1982), (2236, 1982)], "dat", 2.4, size=9)
    A([(2130, 2182), (2130, 2226)], "dat", 2.4, size=9)
    A([(2130, 2358), (2130, 2384), (1772, 2384), (1772, yos), (1762, yos)], "dat", 1.8, head=False)
    F.para(1784, 2412, "Temp format: 16 bits, D15 to D7 = temperature in steps of 0.5 °C (two's complement), D6 to D0 undefined.", 480, 14)

    # ---- the transaction, one arrow per event
    T(1167, 1912, "On the wires, in time order, top to bottom. Each arrow starts at the chip that drives the line.", 15.5, True, anchor="middle")
    ev = [("7", 1, "sda", "START", "SDA falls while SCL is high", None), ("8", 1, "scl", "clock", "9 SCL pulses per byte, 5 bytes = 45 pulses, during all steps below", None),
          ("9", 1, "sda", "0x90", "1001000 + 0: address 0x48, write", None), ("10", 0, "sda", "ACK", "sensor holds SDA low in pulse 9", None),
          ("11", 1, "sda", "0x00", "0000 0000: pointer to Temp", None), ("12", 0, "sda", "ACK", "sensor holds SDA low", None),
          ("13", 1, "sda", "repeated START", "SDA falls while SCL is high", None), ("14", 1, "sda", "0x91", "1001000 + 1: address 0x48, read", None),
          ("15", 0, "sda", "ACK", "sensor holds SDA low", None), ("16", 0, "scl", "optional: clock stretching", "target holds SCL low; the LM75 cannot", "9 6"),
          ("17", 0, "sda", "0x19", "0001 1001: high byte, MSB first", None), ("18", 1, "sda", "ACK", "controller holds SDA low", None),
          ("19", 0, "sda", "0x00", "0000 0000: low byte", None), ("20a", 1, "sda", "NACK", "controller leaves SDA high: last byte", None),
          ("20b", 1, "sda", "STOP", "SDA rises while SCL is high", None)]
    F.path([(662, 1930), (662, 2462)], "line", 2)
    F.path([(1690, 1930), (1690, 2462)], "line", 2)
    for j, (n, right, c, a, b, dash) in enumerate(ev):
        y = 1956 + 35 * j
        A([(664, y), (1688, y)] if right else [(1688, y), (664, y)], c, 2.8, dash)
        F.badge(712 if right else 1640, y, n, c)
        x0 = 748 if right else 1080
        T(x0, y - 8, a, 15.5, True, "m" if a[0] == "0" else "s", c)
        wa = width(a, 15.5, "m" if a[0] == "0" else "s", True)
        T(x0 + wa + 12, y - 8, b, 14.5)
        T(1660 if right else 692, y - 8, "controller drives" if right else "sensor drives" if n != "16" else "target drives", 13, color="dim",
          anchor="end" if right else "start")

    # ---- the same transaction as levels
    wy = 2504
    F.rect(24, wy, W - 48, 224, "panel", "line", 1.5, 14)
    T(44, wy + 28, "The same transfer as an oscilloscope shows it", 17, True)
    T(44 + width("The same transfer as an oscilloscope shows it", 17, "s", True) + 14, wy + 28,
      "shaded: the sensor drives SDA. A bit is valid while SCL is high; SDA changes while SCL is low, except in START, Sr (repeated START) and STOP.", 14.5, color="dim")
    x0, u = 110.0, (W - 48 - 120) / 49.4
    hi = {"scl": wy + 98, "sda": wy + 162}
    lo = {"scl": wy + 134, "sda": wy + 198}
    pts, now = {"scl": [], "sda": []}, {"scl": 1, "sda": 1}
    for k in pts:
        pts[k].append((x0 - 14, hi[k]))
        T(44, (hi[k] + lo[k]) / 2 + 5, k.upper(), 16, True, color=k)

    def edge(k, t, v):
        if now[k] != v:
            a = x0 + t * u
            pts[k] += [(a - 1.5, (hi if now[k] else lo)[k]), (a + 1.5, (hi if v else lo)[k])]
            now[k] = v
    t = 0.0

    def mark(t0, t1, n, s, sensor):
        a, b = x0 + t0 * u, x0 + t1 * u
        if sensor:
            f = F.hue(253, True)[0]
            F.rect(a + .1 * u, wy + 152, b - a, 56, f, layer=F.back)
        F.badge((a + b) / 2, wy + 58, n, "sda", 12, 13)
        T((a + b) / 2, wy + 88, s, 13.5, True, "m" if s[0] == "0" else "s", anchor="middle")
    edge("sda", .5, 0)
    edge("scl", 1.0, 0)
    mark(0, 1, "7", "START", False)
    t = 1.0
    read = []
    seq = [(0x90, "9", "10", 0, 1, 0), (0x00, "11", "12", 0, 1, 0), None, (0x91, "14", "15", 0, 1, 0), (0x19, "17", "18", 1, 0, 0), (0x00, "19", "20a", 1, 0, 1)]
    for item in seq:
        if item is None:
            edge("sda", t + .15, 1)
            edge("scl", t + .5, 1)
            edge("sda", t + .85, 0)
            edge("scl", t + 1.2, 0)
            mark(t, t + 1.2, "13", "Sr", False)
            t += 1.2
            continue
        val, nb, na, sb, sa, ack = item
        bits = [val >> (7 - i) & 1 for i in range(8)] + [ack]
        mark(t, t + 8, nb, "0x%02X" % val, sb)
        mark(t + 8, t + 9, na, "NACK" if ack else "ACK", sa)
        for i, b in enumerate(bits):
            edge("sda", t + i + .15, b)
            edge("scl", t + i + .5, 1)
            T(x0 + (t + i + .75) * u, wy + 184, str(b), 13, True, "m", "dim", "middle")
            read.append(b)
            edge("scl", t + i + 1, 0)
        t += 9
    edge("sda", t + .15, 0)
    edge("scl", t + .5, 1)
    edge("sda", t + .95, 1)
    mark(t, t + 1.5, "20b", "STOP", False)
    for k in pts:
        pts[k].append((x0 + (t + 1.7) * u, hi[k] if now[k] else lo[k]))
        F.path(pts[k], k, 2.6)
    assert len(read) == 45 and now == {"scl": 1, "sda": 1}

    # ---- step list
    ly = 2764
    T(40, ly, "Steps", 24, True)
    cw, size, lead = 1140, 15, 20.5
    col, y = 0, ly + 32
    tot = [len(wrap(s, size, cw - 62)) * lead + 8 for _, _, s in STEPS]
    half, acc, bottom = sum(tot) / 2, 0, 0
    for (n, c, s), h in zip(STEPS, tot):
        if col == 0 and acc + h / 2 > half:
            col, y = 1, ly + 32
        x = 40 + col * (cw + 40)
        F.badge(x + 20, y - 5, n, c, 12, 13)
        F.para(x + 50, y, s, cw - 62, size, lead=lead)
        y += h
        acc += h
        bottom = max(bottom, y)

    # ---- notes
    ny = bottom + 6
    nh = 146
    F.rect(24, ny, W - 48, nh, "panel", "line", 1.5, 14)
    col3 = [("Checked in the sources",
             ["Kernel: Linux v6.12, files i2c-i801.c, lm75.c, hwmon.c, regmap-i2c.c, i2c-core-smbus.c, sysfs/file.c, entry_64.S, smbus-protocol.rst. "
              "outb and inb are outb_p and inb_p there. Linux 7.0 uses iowrite8 / ioread8 and sysfs_emit for sprintf, and lm75.c calls the I2C core from its own regmap functions.",
              "Sensor: TI LM75B/LM75C data sheet SNIS153D. NXP's data sheet calls pin 3 OS and pin 8 VCC."]),
            ("Two details that are often drawn wrong",
             ["The interrupt handler does not read the data registers. It only clears the status and wakes the task, which then reads them (22a, 22b).",
              "An LM75 cannot stretch the clock (16). The device is bound as \"lm75\" (9 bits). Linux keeps the name \"lm75b\" for NXP's part with 11 bits: (200 × 1000) >> 3, again 25000."]),
            ("Not verified",
             ["Intel's register names in brackets; the path of port I/O and of the interrupt through DMI and the chipset's I/O APIC.",
              "The inside of the CPU (caches, TLB, APIC) is general x86 architecture, not checked against a data sheet of one processor (not verified)."])]
    for i, (h, ps) in enumerate(col3):
        x = 44 + i * 785
        T(x, ny + 28, h, 16.5, True)
        y = ny + 52
        for p in ps:
            y = F.para(x, y, p, 745, 14) + 6
        if y > ny + nh + 4:
            F.err.append("notes too long: %s by %d" % (h, y - ny - nh))
    if ny + nh > H - 16:
        F.err.append("canvas too short by %d" % (ny + nh - H + 16))
    return F


if __name__ == "__main__":
    main(figure, "lm75_read")
