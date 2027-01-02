# Writes diagrams/README.md: one table per folder, the program index and the steps of every numbered diagram. Called by run.py.
import os
import re

from check import nb

SITE = "https://notcleo.github.io/cleo/gallery/#"
REPO = "https://github.com/NotCleo/JS-PE"
ANCHOR = {"01_concepts/architecture": "architecture_diagram", "08_isa/formats": "isa_formats",
          "06_schematics/spice/eth_tx": "eth_tx_level", "06_schematics/spice/i2c_rise": "i2c_rise", "06_schematics/spice/ws2812_level": "ws2812_level"}
# other gallery anchors: the file name; a circuit has "spice_" in front, because a protocol drawing may have the same name

FOLDERS = [
    ("01_concepts", "When the chip helps, what is inside it, and how a program gets in and runs."),
    ("02_applications", "What you can do with the chip on a bench or in a system. The two lm75 drawings are made by [scripts/diagrams/](../scripts/diagrams)."),
    ("03_protocols", "One protocol or one feature each: the program, the engines, the pads and the parts outside."),
    ("04_verification", "One verification method each: what goes in, which tool runs, and what decides pass or fail."),
    ("05_software", "The tools on the PC and the library on the demo board."),
    ("06_schematics", "The external parts of each protocol that needs some. [spice/](06_schematics/spice) has an LTspice schematic (`.asc`), an ngspice netlist (`.cir`) and a plot of each circuit; [18_wiring.md](../docs/18_wiring.md#11-circuit-files-and-component-choices) explains the values. Nothing here has been built."),
    ("07_wiring", "The same circuits on the demo board and a breadboard. The board follows its [published layout](https://github.com/TinyTapeout/tt-demo-pcb); the drawings are our own. Nothing here has been built."),
    ("08_isa", "The instruction formats, drawn by [scripts/isa_card.py](../scripts/isa_card.py) from the ISA source."),
    ("09_layout", "The placed chip and the pin headers of the demo board. [scripts/layout_map.py](../scripts/layout_map.py) draws the map."),
]

# one short line per numbered diagram; a new diagram needs a line here
SHOWS = {
    "overview": "The chip in six blocks: start here",
    "instruction_time": "An instruction waits, fires and is replaced, clock by clock",
    "reaction_time": "From an input edge through the chip to an output edge",
    "memory_slots": "Which engine reads the program memory in which clock",
    "layout_flow": "The steps from Verilog to the layout, and the two files that Cleo changed",
    "architecture": "Every block of the chip and the connections between them",
    "four_cases": "Four boards, with and without the protocol block and the line parts",
    "hard_ip_setup": "How a driver sets up a fixed protocol block",
    "hard_ip_tx": "How a fixed protocol block sends bytes",
    "hard_ip_rx": "How a fixed protocol block receives bytes",
    "cleo_case_a": "Cleo replaces a missing protocol block; the line parts are on the board",
    "cleo_case_b": "Cleo and a breakout Pmod replace both the protocol block and the line parts",
    "cleo_load": "How a program is assembled, loaded, checked and started",
    "cleo_tx": "The way of a byte from the host to a pin",
    "cleo_rx": "The way of a byte from a pin to the host",
    "demo_board_echo": "Which RP2350 pin meets which Cleo pin in the UART echo",
    "sensor_emulation": "Cleo answers as an I2C sensor and stretches one chosen read",
    "controller_reload": "Cleo controls a UART, an SPI and an I2C device, one program after the other",
    "driver_test": "Cleo plays the device that a driver or firmware expects",
    "driver_bench": "Stock Linux drivers in a virtual machine meet a simulated Cleo with one fault",
    "bus_monitor": "Cleo listens on a live bus and drives no pin",
    "protocol_bridge": "Two engines turn one bus into another inside the chip",
    "fault_testing": "Cleo sends chosen errors to test how the other side reacts",
    "hil_ci": "One YAML file runs on the simulator and the RTL and gives a board plan",
    "jtag_ctrl": "JTAG controller on one engine",
    "uart": "UART transmit and receive on two engines",
    "spi_ctrl": "SPI controller on one engine",
    "spi_tgt": "SPI target that answers from a register table in memory",
    "i2c_ctrl": "I2C controller on one engine",
    "i2c_tgt": "I2C target on one engine, in the place of a sensor",
    "swd_host": "SWD host on one engine",
    "mdio_ctrl": "MDIO station for clauses 22 and 45",
    "can": "CAN 2.0A/B node with an external transceiver",
    "ws2812": "Data stream for WS2812 and SK6812 LEDs",
    "manchester": "Manchester transmit and receive on two engines",
    "usb_ls": "USB low-speed device on two engines",
    "eth_tx": "10BASE-T transmit: a program sends frames from memory",
    "eth_rx": "10BASE-T receive: a hardware block stores frames in a ring",
    "ethernet_10baset": "10BASE-T transmit and receive in one picture",
    "eth_pmod": "The analog parts between Cleo and the RJ45 jack",
    "how_a_protocol_runs": "What every protocol has in common, and the three things that change",
    "bridge_uart_spi": "UART bytes in, SPI bytes out, through a ring in memory",
    "bridge_i2c_uart": "I2C writes in, UART bytes out, through a mailbox in memory",
    "monitor": "Two engines record both SPI data lines and drive no pin",
    "fault_injection": "A fault word that the host writes and the engine reads",
    "memory_data": "Tables, buffers and rings in program memory, and the feeder",
    "v01_lint": "Verilator and yosys read every RTL file",
    "v02_isa_source": "One file generates the encodings of the tools and the RTL",
    "v03_iss_tests": "Every program runs in the simulator against a bus model",
    "v04_bounds": "The deadline check of the assembler against measured times",
    "v05_block_tests": "One test file per RTL block",
    "v06_engine_lockstep": "One RTL engine against the simulator, clock by clock",
    "v07_system_lockstep": "The whole chip against the simulator at the pads",
    "v08_random": "Random programs and random protocol traffic",
    "v09_coverage": "Which RTL lines, branches and signals the tests reach",
    "v10_formal": "Proofs of properties for every block",
    "v11_mutation": "Planted faults that the proofs must find",
    "v12_gate_level": "The system tests on the netlist after layout",
    "v13_sdf": "The netlist with the delays of the slow corner",
    "v14_neteq": "Proof that the netlist after layout computes the same as the RTL",
    "v15_signoff": "Timing, layout checks and power of the final layout",
    "v16_power": "Power from simulated workloads, and an estimate of the supply drop",
    "v17_margin": "Where a protocol stops working when one timing value moves",
    "v18_sigrok": "The sigrok decoders read the signals of the RTL",
    "v19a_openocd": "OpenOCD debugs through Cleo over JTAG and SWD",
    "v19b_usbip": "Linux finds the simulated USB device over USB/IP",
    "v19c_arp_tap": "Linux resolves the address of the simulated chip with ARP",
    "v20_pio_model": "The host link of the RP2350 on a model of its PIO block",
    "v21_scenario": "One YAML file per test, checked and run on the simulator or the RTL",
    "v22_trial": "Five protocols from a public random draw, on the frozen chip",
    "v24_overview": "All methods on one page, by the layer they check",
    "s01_toolchain": "From a program to a checked image, and who uses the image",
    "s02_host_stack": "From the PC through the RP2350 to a device",
    "s03_new_protocol": "The steps of a new protocol, from the template to the board",
}

OTHER = [("02_applications", "lm75_read", "How a Linux laptop reads a real LM75: program, kernel, drivers, SMBus controller, wires, registers"),
         ("02_applications", "lm75_bench", "The same read on the driver bench, with a simulated Cleo in the place of the LM75"),
         ("02_applications", "hotswap", "Programs loaded, started and stopped while other engines run, on one time axis"),
         ("08_isa", "formats", "The 6 instruction formats, field by field"),
         ("09_layout", "layout_map", "The area of each block on the picture of the placed chip"),
         ("09_layout", "pmod_pins", "Which bit is on which pin of the INPUT, BIDIR and OUTPUT headers")]

INTRO = """# Diagrams

This folder holds the drawings of the project. {n} numbered diagrams show how something runs: blocks, arrows, a step number on each arrow and the list of steps. The other folders hold schematics, wiring guides, the instruction formats and the layout.

- Every drawing is an SVG in a light and a dark version. A page of this repository shows the one that fits your GitHub theme.
- The [website](https://notcleo.github.io/cleo/gallery/) shows them at full size.
- The scripts in [gen/](gen/README.md) make the drawings. This command draws them again and writes this page:

```sh
python3 diagrams/gen/run.py
```

- It needs the packages in [requirements.txt](../requirements.txt) and the Inter font. `dg.py` looks for the font in `INTER_DIR`, in the system fonts and in `~/.local/share/fonts`.
- `python3 diagrams/gen/check.py` compares each drawing with its step list and each pin with [18_wiring.md](../docs/18_wiring.md). `make check` runs it. With `--regen` it draws everything again and compares.
- `python3 diagrams/gen/spice.py` runs every circuit of [spice/](06_schematics/spice) in ngspice and compares the results with the calculations. With `--write` it writes the files, the plots and the tables of 18_wiring.md again. The variable `NGSPICE` names the program if it is not in the path.
- [template/](template/README.md) has a small script for each kind of drawing, to start your own.
- [docs/25_misc.md](../docs/25_misc.md#diagrams-how-the-set-grew) lists how the set grew.
"""


def cell(v):
    return nb(str(v).replace("|", "\\|"))  # a literal | would split the table row


def code(t):
    # a placeholder such as <name> and the word around it in backticks: GitHub drops it as an unknown HTML tag
    return re.sub(r"[\w./=-]*<(?!br\b)[A-Za-z][^<>]*>(?:[\w./=-]*[\w/=-])?", r"`\g<0>`", t)


def ids(t):
    # run and commit ids become links: the text of a README has none (doc_lint check_readme_ids)
    t = re.sub(r"\b([\w-]+ run) (\d{11})\b", rf"[\1]({REPO}/actions/runs/\2)", t)
    t = re.sub(r"\bPDK ([0-9a-f]{7})\b", r"PDK [commit](https://github.com/IHP-GmbH/IHP-Open-PDK/commit/\1)", t)
    return re.sub(r"(?<!/)\b(main |at |on )?(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)([0-9a-f]{7})\b", rf"\1[this commit]({REPO}/commit/\2)", t)


def slug(title):
    return re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")  # as GitHub makes them


def pins(r):
    p = ["`%s`" % l[0] for l in r["lines"] if l[0]]
    return p[0] if len(p) == 1 else ", ".join(p[:-1]) + " and " + p[-1]


def line(folder, name, shows, link=None):
    base = f"{folder}/{name}"
    files = "[light]({0}.light.svg), [dark]({0}.dark.svg)".format(base) if name != "layout_map" else f"[one picture]({base}.png)"
    a = ANCHOR.get(base, name.replace("/", "_"))
    if name.startswith("spice/"):
        link = f"[{name}](../docs/18_wiring.md#spice-{name[6:]})"
    return f"| {link or name} | {cell(shows)} | {files} | [{a}]({SITE}{a}) |"


def write(out, reg, parts):
    import parts as P
    rows = {r["key"]: r for r in P.ROWS + P.USES}
    table = {f: [] for f, _ in FOLDERS}
    for r in reg:
        table[r["folder"]].append(line(r["folder"], r["name"], SHOWS[r["name"]], f"[{r['name']}](#{slug(r['title'])})"))
    for r in parts:
        folder, _, sub = r["folder"].partition("/")
        if sub:
            shows, name = r["title"].split(": ", 1)[1], f"{sub}/{r['name']}"
        else:
            name = r["name"]
            row = rows[name.rsplit("_", 1)[0]]
            what = row["proto"]
            shows = f"{what}: {row['parts']}" if folder == "06_schematics" else f"{what} on {pins(row)}"
        table[folder].append(line(folder, name, shows))
    for folder, name, shows in OTHER:
        table[folder].append(line(folder, name, shows))
        if name.startswith("lm75_"):                            # drawn by scripts/diagrams/, shown in a document and not in the gallery
            table[folder][-1] = table[folder][-1].rsplit(" | ", 1)[0] + " | in the [driver bench](../docs/11_driver_bench.md#1-how-it-works) |"
        if name == "hotswap":                                   # drawn by scripts/diagrams/hotswap.py, not in the gallery
            table[folder][-1] = table[folder][-1].rsplit(" | ", 1)[0] + " | in the [hot-swap demo](../docs/08_demo_hotswap.md) |"
    md = [INTRO.format(n=len(reg))]
    for f, text in FOLDERS:
        md += [f"## {f}", "", text, "", "| Diagram | What it shows | Files | Website |", "|---|---|---|---|"] + table[f] + [""]
    md += ["## Program index", "", "Which diagram shows which protocol, for every row of [07_protocols.md](../docs/07_protocols.md). \"od\" means open drain.", ""]
    for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "program_index.txt"), encoding="utf-8").read().splitlines():
        c = l.rstrip().rstrip("|").rsplit("|", 1)
        n = c[1].strip()
        md.append(nb(f"{c[0]}| [{n}](03_protocols/{n}.light.svg) |") if any(r["name"] == n for r in reg) else nb(l))
    md += ["", "## Steps of the numbered diagrams", "", "Each part has the drawing and its steps as a table. The table opens with a click.", ""]
    for r in reg:
        b = f"{r['folder']}/{r['name']}"
        md += [f"### {r['title']}", "", "<picture>", f'  <source media="(prefers-color-scheme: dark)" srcset="{b}.dark.svg">',
               f'  <img alt="{r["title"]}" src="{b}.light.svg">', "</picture>", ""]
        md += [code(ids(f"- {x}")) for x in r["bullets"] or []] + ([""] if r["bullets"] else [])
        md += ["<details><summary>Steps as a table</summary>", ""]
        for head, items in r["steps"] or []:
            md += [f"**{head}**", ""] if head else []
            md += ["| Step | Where | What happens |", "|---|---|---|"] + [f"| {n} | {cell(code(ids(w)))} | {cell(code(ids(t)))} |" for n, w, t in items] + [""]
        md += ["</details>", ""] + ([ids(f"Sources: {r['sources']}"), ""] if r["sources"] else [])
    with open(os.path.join(out, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
