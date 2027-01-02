# The drawings that explain one idea each: the chip in six blocks, one instruction in time, the reaction time, the memory slots, the layout flow.
from build import save
from dg import D, escape


def overview():
    d = D(980, "Cleo in six blocks", "Host, host link, program memory, four engines, pin plane and the device; the Ethernet receiver beside the pin plane")
    d.container(196, 20, 600, 372, "Cleo")
    d.box(24, 128, 128, 84, "Host", ["RP2350 on the", "demo board"], role="host")
    d.box(216, 128, 150, 84, "Host link", ["loader, and a queue", "for each engine"], role="cleo")
    d.box(216, 292, 150, 76, "Program memory", ["SRAM, 512 words", "of 16 bits"], role="mem")
    d.container(442, 62, 142, 306, "4 engines", role="board")
    for e in range(4):
        d.box(454, 92 + 67 * e, 118, 58, "Engine %d" % e, ["one program"], role="cleo", tsize=13, ssize=11.5)
    d.box(658, 128, 120, 84, "Pin plane", ["one owner", "for each pin"], role="cleo")
    d.box(658, 292, 120, 76, "10BASE-T", ["receiver, the only", "protocol block"], role="hip", ssize=11.5)
    d.box(840, 128, 116, 84, "Your device", ["a sensor, a bus,", "a controller"], role="dev", ssize=11.5)
    d.arrow([(152, 152), (214, 152)], "out", badges=[(1, 0, "up")])
    d.arrow([(216, 192), (154, 192)], "out", badges=[(7, 0, "down")])
    d.text(174, 172, "3 pins", 11.5, "middle")
    d.arrow([(291, 212), (291, 290)], "mem", badges=[(2, 0, "left")])
    d.text(300, 252, "writes", 11.5)
    d.arrow([(366, 144), (440, 144)], "ctl", badges=[(3, 0, "up")])
    d.text(403, 158, "start, stop", 11.5, "middle")
    d.arrow([(440, 192), (368, 192)], "out", both=True, badges=[(7, 0, "down")])
    d.text(403, 180, "bytes", 11.5, "middle")
    d.arrow([(366, 330), (440, 330)], "mem", badges=[(4, 0, "up")])
    d.text(403, 345, "instructions", 11.5, "middle")
    d.arrow([(656, 152), (586, 152)], "ret", badges=[(5, 0, "up")])
    d.text(621, 168, "level, edge", 11.5, "middle")
    d.arrow([(586, 192), (656, 192)], "ret", badges=[(6, 0, "down")])
    d.text(621, 180, "0, 1, release", 11.5, "middle")
    d.arrow([(780, 170), (838, 170)], "ret", both=True)
    d.text(820, 158, "21 pins", 11.5, "middle")
    d.arrow([(718, 212), (718, 290)], "ret", badges=[(8, 0, "right")])
    d.arrow([(718, 368), (718, 380), (291, 380), (291, 370)], "mem", badges=[(8, 1, "on", 0.3)])
    d.legend(418, [("ret", "Pins"), ("out", "Data bytes"), ("ctl", "Control"), ("mem", "Memory"), ("badge", "Step"), ("role:cleo", "Logic"), ("role:mem", "SRAM"), ("role:hip", "Ethernet only")], gap=24)
    d.steps(460, [(None, [
        (1, "Host → Host link", "the host sends the program, 3 pins in all, one of them for \"ready\""),
        (2, "Host link → Memory", "the loader writes the words while other engines may run"),
        (3, "Host link → Engine", "start; the engine now works without the host"),
        (4, "Memory → Engine", "the engine holds one instruction, guard : operation, and has the next one ready"),
        (5, "Pin plane → Engine", "the event arrives, for example an edge: the guard is true"),
        (6, "Engine → Pin plane", "the operation runs in that clock; an input edge moves an output 3 to 4 clocks later"),
        (7, "Host ↔ Engine", "data bytes, in a queue for each engine and direction"),
        (8, "Pin plane → 10BASE-T", "only for Ethernet: received frames go straight into the memory")])], col1=180)
    save(d, "01_concepts", "overview", sources="src/tt_um_notcleo_jspe.v; docs/02_architecture.md")


class Lanes:
    # a timing drawing: one column per clock, one row per signal
    def __init__(self, d, x, y, cw, ch, labels, clocks):
        self.d, self.x, self.y, self.cw, self.ch, self.n = d, x, y, cw, ch, len(clocks)
        d._y(y + ch * len(labels))
        for i, c in enumerate(clocks):
            d.text(x + cw * (i + 0.5), y - 12, c, 12, "middle", bold=True, color="text")
        for r, (a, b) in enumerate(labels):
            d.text(x - 14, y + ch * r + ch / 2 - (8 if b else 0), a, 13, "end", bold=True, color="text")
            if b:
                d.text(x - 14, y + ch * r + ch / 2 + 9, b, 11.5, "end")

        def grid(th):
            return "".join('<path d="M%g %gV%g" stroke="%s" stroke-width="0.8" stroke-dasharray="2 4"/>' % (x + cw * i, y - 2, y + ch * len(labels), th["frame"]) for i in range(len(clocks) + 1))
        d.add(grid, 0)

    def wave(self, r, levels, kind="ret", both=()):  # levels: 0 or 1 per clock, None for "not drawn"; both: clock boundaries with either level
        hi, lo = self.y + self.ch * r + 12, self.y + self.ch * (r + 1) - 12
        p, last = "", None
        for i, v in enumerate(levels):
            if v is None:
                last = None
                continue
            yy = hi if v else lo
            p += ("M%g %g" % (self.x + self.cw * i, yy) if last is None else "V%g" % yy) + "H%g" % (self.x + self.cw * (i + 1))
            last = v
        self.d.add(lambda th: '<path d="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-linejoin="round"/>' % (p, th["paths"][kind]), 2)

    def bar(self, r, a, b, text, role="cleo", dashed=False, size=12.5):
        self.d.box(self.x + self.cw * a + 2, self.y + self.ch * r + 8, self.cw * (b - a) - 4, self.ch - 16, text, role=role, tsize=size, rx=5, dashed=dashed)

    def at(self, r, c, n, dy=0):
        self.d.badge(self.x + self.cw * c, self.y + self.ch * (r + 0.5) + dy, n)

    def gap(self, c, text):  # a break in the time axis
        x, y, h = self.x + self.cw * c, self.y - 20, self.ch

        def f(th):
            return '<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/>' % (x + 3, y, self.cw - 6, self.d.maxy - y + 4, th["bg"])
        self.d.add(f, 1)
        self.d.text(x + self.cw / 2, self.y - 12, text, 12, "middle")


def instruction_time():
    d = D(980, "One instruction in time: the start bit of a UART", "The bit timer, the instruction that waits, the next one and the pin, clock by clock")
    d.text(24, 26, "@tick : p0 <- 0, then the next bit. The timer ticks every 50 clocks.", 14, bold=True, color="text")
    L = Lanes(d, 190, 74, 76, 50, [("Bit timer", "its tick"), ("Waits for its guard", "in the engine"), ("Next, ready", "from the memory"), ("Pin uo_out[0]", "the wire")],
              ["-1", "0", "1", "2", "3", "", "49", "50", "51", "52"])
    L.wave(0, [0, 1, 0, 0, 0, None, 0, 1, 0, 0], "mem")
    L.bar(1, 0, 2, "@tick : p0 <- 0")
    L.bar(1, 2, 5, "@tick : p0 <- out")
    L.bar(1, 6, 10, "@tick : p0 <- out, still the same: a loop")
    L.bar(2, 0, 2, "@tick : p0 <- out", "mem")
    L.bar(2, 2, 5, "fetches the next one", "mem", dashed=True)
    L.bar(2, 6, 10, "@tick : p0 <- 1, the stop bit", "mem")
    L.wave(3, [1, 1, 1, 0, 0, None, 0, 0, 0, 1], "ret")
    L.gap(5, "...")
    L.at(1, 1.02, 1, -19)
    L.at(0, 1.5, 2, 0)
    L.at(3, 3.0, 3, 0)
    L.at(1, 2.1, 4, 19)
    L.at(2, 2.1, 5, 19)
    L.at(3, 9.0, 6, 0)
    d.legend(300, [("mem", "Event"), ("ret", "Pin"), ("role:cleo", "Instruction that waits"), ("role:mem", "Instruction in advance"), ("badge", "Step")])
    d.steps(342, [(None, [
        (1, "The engine waits", "it holds the whole instruction; nothing is fetched, nothing is polled"),
        (2, "Clock 0: the tick", "the guard is true, and the operation p0 <- 0 runs in this clock"),
        (3, "Clock 2: the pin falls", "always 2 clocks after the tick, so the bit has no jitter"),
        (4, "Clock 1: the next one waits", "it was ready, so one clock is enough"),
        (5, "The one after it is fetched", "a few clocks, when the engine's memory slot comes; a bit lasts 50"),
        (6, "Clock 50, clock 52", "the next tick, and the pin follows after the same 2 clocks; this data bit is a 1")])], col1=210)
    save(d, "01_concepts", "instruction_time", sources="docs/03_isa.md section 10; template/first/hello.s")


def reaction_time():
    d = D(980, "From an edge on one pin to a change on another", "The worked example of the instruction set: an input edge passes two flip-flops, fires the guard and changes the output")
    d.text(24, 26, "@rise p0 : p1 <- 1, with the instruction already waiting", 14, bold=True, color="text")
    L = Lanes(d, 230, 74, 122, 44, [("Input pin", "ui_in[0]"), ("First flip-flop", "synchronizer"), ("Second flip-flop", "level and edge"), ("Engine", "guard : operation"), ("Output pin", "uo_out[0]")],
              ["clock %d" % k for k in range(-1, 5)])
    L.wave(0, [0, 1, 1, 1, 1, 1])
    L.wave(1, [0, 0, 1, 1, 1, 1], "out")
    L.wave(2, [0, 0, 0, 1, 1, 1], "out")
    L.bar(3, 0, 3, "@rise p0 waits")
    L.bar(3, 3, 4, "fires: p1 <- 1")
    L.bar(3, 4, 6, "@fall p0 waits, the next one")
    L.wave(4, [0, 0, 0, 0, 0, 1])
    for r, c, n in ((0, 1, 1), (1, 2, 2), (2, 3, 3), (3, 3.06, 4), (4, 5, 5)):
        L.at(r, c, n, -12 if r == 3 else 0)
    y = 74 + 5 * 44 + 22
    d.arrow([(230 + 122, y), (230 + 122 * 5, y)], "line", both=True)
    d.text(230 + 122 * 3, y + 16, "3 to 4 clocks: 60 to 80 ns at 50 MHz, with the pads 70 to 90 ns", 12.5, "middle", bold=True, color="text")
    d.legend(y + 46, [("ret", "Pin"), ("out", "Inside the chip"), ("role:cleo", "Instruction"), ("badge", "Step")])
    d.steps(y + 88, [(None, [
        (1, "The pin rises", "somewhere in clock 0: at its start it counts 4 clocks, at its end 3"),
        (2, "First flip-flop", "takes the level at the next clock edge"),
        (3, "Second flip-flop", "the level is now safe to use; the engine sees the edge"),
        (4, "The guard fires", "the operation runs in the same clock, without a fetch"),
        (5, "The output pin rises", "one register in the engine, one at the pin. The input filter would add 2 clocks")])], col1=170)
    save(d, "01_concepts", "reaction_time", sources="docs/03_isa.md section 10; docs/15_timing.md section 3")


def memory_slots():
    d = D(980, "Who reads the program memory in which clock", "Three slot maps: four engines, two engines, one engine")
    d.text(24, 26, "The memory has one access per clock. The slot map gives each of 4 clocks to an engine.", 14, bold=True, color="text")
    x0, cw, roles = 250, 56, ("cleo", "test", "mem", "hip")
    rows = [("default", "four programs", (0, 1, 2, 3), "every 4 clocks"), (".slots 0, 1, 0, 1", "two programs", (0, 1, 0, 1), "every 2 clocks"), (".slots 0, 0, 0, 0", "one fast program", (0, 0, 0, 0), "every clock")]
    for k in range(8):
        d.text(x0 + cw * (k + 0.5), 62, str(k), 12, "middle", bold=True, color="text")
    d.text(x0 - 14, 62, "clock", 12, "end")
    d.text(x0 + cw * 8 + 20, 62, "Engine 0 may read", 12)
    for r, (a, b, m, t) in enumerate(rows):
        y = 78 + 62 * r
        d.text(24, y + 16, a, 13, bold=True, color="text")
        d.text(24, y + 33, b, 12)
        d.badge(x0 - 24, y + 24, r + 1)
        for k in range(8):
            d.box(x0 + cw * k + 2, y, cw - 4, 48, "E%d" % m[k % 4], role=roles[m[k % 4]], rx=6)
        d.text(x0 + cw * 8 + 20, y + 24, t, 13, bold=True, color="text")
    d.badge(x0 + cw * 2 - 1, 78, 4)
    d.legend(290, [("role:" + roles[e], "Engine %d" % e) for e in range(4)] + [("badge", "Step")])
    d.steps(332, [(None, [
        (1, "Four engines", "each has one clock in four. The next instruction is ready after 2 to 5 clocks"),
        (2, "Two engines", "each reads twice as often, so shorter bits are possible"),
        (3, "One engine", "the next instruction is always ready after 2 clocks"),
        (4, "A clock that is not used", "goes to the host link, the Ethernet receiver or the memory feeder: programs are loaded while others run"),
        ("i", "Fixed", "an engine never takes the clock of another one, so its worst case does not depend on what the others do")])], col1=180)
    save(d, "01_concepts", "memory_slots", sources="src/jspe_arb.v; docs/03_isa.md section 8; docs/15_timing.md section 3")


def layout_flow():
    d = D(980, "From Verilog to the layout", "The steps of the LibreLane flow with their folders in files/, and the two files that Cleo changed")
    w, h, gx, x0 = 148, 62, 36, 42
    X = lambda k: x0 + (w + gx) * k  # noqa: E731
    d.box(X(1), 16, w * 3 + 2 * gx, 50, "src/config.json", ["changed for Cleo"], role="ext", dashed=True)
    d.box(X(4), 16, w, 50, "src/pdn_cfg.tcl", ["changed for Cleo"], role="ext", dashed=True)
    A = [("Verilog", "frozen, 01", "host"), ("Synthesis", "gates, 07", "cleo"), ("Floorplan", "8x4 tiles, pins, 08", "cleo"), ("SRAM", "fixed place, 11", "mem"), ("Power grid", "straps to the SRAM, 12", "cleo")]
    B = [("Placement", "13 to 15", "cleo"), ("Clock tree", "16", "cleo"), ("Hold repair", "17", "cleo"), ("Routing", "18, 19", "cleo"), ("Antennas, fill", "20, 21", "cleo")]
    C = [("Timing", "3 corners, 22, 23", "test"), ("Netlist tests", "system tests, 24", "test"), ("Design rules", "27", "test"), ("Layout = netlist", "LVS, 28", "test"), ("GDS", "precheck, 26, 29", "hostbox")]
    for y, row, n in ((104, A, 1), (210, B, 6), (316, C, 11)):
        for k, (t, s, r) in enumerate(row):
            d.box(X(k), y, w, h, t, [s], role=r, ssize=11.5)
            if k:
                d.arrow([(X(k) - gx, y + h / 2), (X(k) - 2, y + h / 2)], "out", badges=[(n + k - 1, 0, "up", 0.4)])
    for y, n in ((104, 5), (210, 10)):
        d.arrow([(X(4) + w / 2, y + h), (X(4) + w / 2, y + h + 22), (X(0) + w / 2, y + h + 22), (X(0) + w / 2, y + 104)], "out", badges=[(n, 1, "on", 0.5)])
    d.arrow([(X(1) + w / 2, 66), (X(1) + w / 2, 102)], "ctl", badges=[("a", 0, "right", 0.45)])
    d.arrow([(X(2) + w / 2, 66), (X(2) + w / 2, 102)], "ctl", badges=[("a", 0, "right", 0.45)])
    d.arrow([(X(3) + w / 2, 66), (X(3) + w / 2, 102)], "ctl", badges=[("a", 0, "right", 0.45)])
    d.arrow([(X(4) + w / 2, 66), (X(4) + w / 2, 102)], "ctl", badges=[("b", 0, "right", 0.45)])
    d.legend(408, [("out", "Design"), ("ctl", "Our settings"), ("role:cleo", "Flow step"), ("role:test", "Check"), ("role:mem", "Macro"), ("role:ext", "Changed file"), ("badge", "Step")], gap=26)
    d.steps(450, [(None, [
        (1, "Verilog → Synthesis", "Yosys turns the RTL into standard cells"),
        (2, "Synthesis → Floorplan", "the area of 8x4 tiles and the pin places come from Tiny Tapeout"),
        (3, "Floorplan → SRAM", "the one macro has a fixed place at the edge"),
        (4, "SRAM → Power grid", "our script connects the supply pins of the SRAM"),
        (5, "Power grid → Placement", "rough places, repair buffers, then exact places"),
        (6, "Placement → Clock tree", "one clock to every flip-flop"),
        (7, "Clock tree → Hold repair", "buffers on paths that are too short"),
        (8, "Hold repair → Routing", "global, then detailed"),
        (9, "Routing → Antennas, fill", "diodes, then filler cells in the gaps"),
        (10, "Fill → Timing", "wire resistance and capacitance, then the slow, typical and fast corner"),
        (11, "Timing → Netlist tests", "every system test on the final netlist"),
        (12, "Netlist tests → Design rules", "KLayout with the deck of the process"),
        (13, "Design rules → Layout = netlist", "the drawn wires are the wires of the netlist"),
        (14, "Layout = netlist → GDS", "the file for the manufacturer, after Tiny Tapeout's own checks"),
        ("a", "src/config.json", "clock period, density, repair margins, place of the SRAM"),
        ("b", "src/pdn_cfg.tcl", "the supply straps over the SRAM"),
        ("i", "Numbers in the boxes", "the folder of that step in files/, with its report")])], col1=230)
    save(d, "09_layout", "layout_flow", sources="docs/14_implementation.md section 2; src/config.json; src/pdn_cfg.tcl; files/README.md")


def build_all():
    overview()
    instruction_time()
    reaction_time()
    memory_slots()
    layout_flow()
