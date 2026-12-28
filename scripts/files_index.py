#!/usr/bin/env python3
# Index of every tracked file under files/, written into files/README.md between its markers: one table per step folder (File | Contents | Size),
# and the Size column of every README below files/: rows whose place is "here" or "repository", from the file that the row links.
# usage: files_index.py [--write | --check]; exit 1 if a file has no description below, or with --check if a README differs
import fnmatch, os, re, subprocess, sys
from mdblock import nb

DOC = "files/README.md"
BEGIN, END = "<!-- files_index:begin -->", "<!-- files_index:end -->"
CORNER = {"nom_slow_1p08V_125C": "slow corner", "nom_typ_1p20V_25C": "typical corner",
          "nom_fast_1p32V_m40C": "fast corner"}
STEP = {"01-verilator-lint": "Verilator lint", "06-yosys-synthesis": "synthesis", "11-openroad-checkmacroinstances": "the macro instance check",
        "13-openroad-floorplan": "floorplanning", "17-odb-manualmacroplacement": "SRAM placement", "18-openroad-cutrows": "cutting the cell rows around the SRAM",
        "19-openroad-tapendcapinsertion": "tap and endcap insertion", "21-openroad-generatepdn": "power grid generation",
        "27-odb-applydeftemplate": "applying the Tiny Tapeout pin template", "28-openroad-globalplacement": "global placement",
        "31-openroad-stamidpnr": "before the clock tree", "32-openroad-repairdesignpostgpl": "design repair after global placement",
        "34-openroad-detailedplacement": "detailed placement", "35-openroad-cts": "clock tree synthesis", "36-openroad-stamidpnr-1": "right after clock tree synthesis",
        "37-openroad-resizertimingpostcts": "timing repair after the clock tree", "38-openroad-stamidpnr-2": "after post-CTS timing repair",
        "39-openroad-globalrouting": "global routing", "40-openroad-checkantennas": "after global routing", "41-openroad-repairdesignpostgrt": "design repair after global routing",
        "43-openroad-repairantennaspostgrt": "antenna repair", "43-openroad-repairantennaspostgrt.1-openroad-grtantennarepair": "antenna diodes",
        "43-openroad-repairantennaspostgrt.2-openroad-checkantennas": "antenna check after the diodes", "45-openroad-detailedrouting": "detailed routing",
        "48-openroad-checkantennas-1": "after detailed routing", "54-openroad-fillinsertion": "filler and decap insertion", "56-openroad-rcx": "parasitic extraction",
        "57-openroad-stapostpnr": "sign-off timing and power", "58-openroad-irdropreport": "IR drop analysis", "59-magic-streamout": "GDS output with Magic",
        "60-klayout-streamout": "GDS output with KLayout", "62-magic-writelef": "writing the LEF view", "64-klayout-drc": "KLayout DRC",
        "66-magic-spiceextraction": "SPICE extraction from the layout", "68-netgen-lvs": "LVS"}
README = {"00_PDK": "the PDK, pinned to one version", "00_PDK/01_TECH_LEF": "the technology and abstract LEF views", "00_PDK/02_LIBERTY": "the timing libraries (linked, not copied)",
          "00_PDK/03_SPICE_GDS": "the cell and SRAM layout and netlists", "00_PDK/04_RCX_PARASITICS": "the extraction rules",
          "00_PDK/05_SIGNOFF_DECKS": "the DRC, extraction and LVS setup", "01_SOURCE_FILES": "the RTL, its source list and the specifications",
          "01_SOURCE_FILES/CORE": "the Verilog modules", "01_SOURCE_FILES/INCLUDES": "the generated instruction encodings", "02_RTL_LINT": "the lint and structure checks",
          "03_FUNCTIONAL_VERIFICATION": "the RTL and simulator tests", "03_FUNCTIONAL_VERIFICATION/COCOTB": "the cocotb system and block tests",
          "03_FUNCTIONAL_VERIFICATION/COVERAGE": "the coverage reports", "03_FUNCTIONAL_VERIFICATION/SV_TB": "the testbench top",
          "03_FUNCTIONAL_VERIFICATION/WAVEFORMS": "the waveform files a run writes", "04_FORMAL_VERIFICATION": "the formal proofs",
          "04_FORMAL_VERIFICATION/BMC_PROOFS": "the proof scripts and results", "04_FORMAL_VERIFICATION/PROPERTIES": "the assertions and the planted errors",
          "05_CONSTRAINTS": "the clock, die, macro and repair limits", "06_FLOW_SCRIPTS": "the commands, settings and logs of the whole run", "07_SYNTHESIS": "logic synthesis",
          "08_FLOORPLANNING": "the floorplan step", "09_TAP_ENDCAP_INSERTION": "tap and endcap cells", "10_IO_PLACEMENT": "pin placement", "11_MACRO_PLACEMENT": "SRAM placement",
          "12_PDN_GENERATION": "the power grid", "13_GLOBAL_PLACEMENT": "global placement", "14_PRE_CTS_OPTIMIZATION": "buffering before the clock tree",
          "15_DETAILED_PLACEMENT": "detailed placement", "16_CLOCK_TREE_SYNTHESIS": "the clock tree", "17_POST_CTS_OPTIMIZATION": "timing repair after the clock tree",
          "18_GLOBAL_ROUTING": "global routing", "19_DETAILED_ROUTING": "detailed routing", "20_POST_ROUTE_ANTENNA_REPAIR": "antenna checks and repair",
          "21_FILLER_DECAP_INSERTION": "filler and decap cells", "22_PARASITIC_EXTRACTION": "parasitic extraction", "23_STA_POST_PNR": "sign-off timing",
          "24_POST_LAYOUT_GLS": "gate-level simulation", "25_POWER_AND_IR_DROP": "power and IR drop", "26_GDS_STREAMOUT_AND_FILL": "GDS and LEF output",
          "27_PHYSICAL_VERIFICATION_DRC": "design rule checks", "28_LVS_AND_FINAL_LEC": "LVS and netlist-to-RTL equivalence", "29_TT_PRECHECK": "the Tiny Tapeout precheck"}
# first match wins: (pattern on the path below files/, sentence); {step} and {corner} come from the file name
TEXT = [
    ("*/README.md", "Guide to this folder: {readme}."),
    ("00_PDK/*/RM_IHPSG13_*.lef", "Outline, pins and blockages of the 512x16 SRAM macro."),
    ("*13-openroad-floorplan.config.tracks", "Routing track pitch and offset per layer in this run."),
    ("*/sg13cmos5l_tech.lef", "Technology LEF of IHP SG13 CMOS5L: routing layers, vias and their rules."),
    ("*/tracks.info", "Default routing track pitch and offset per layer from the PDK."),
    ("*/RM_IHPSG13_*.cdl", "Transistor netlist of the SRAM macro, the reference for LVS."),
    ("*/sg13cmos5l_stdcell.spice", "Transistor netlists of the standard cells, the reference for LVS."),
    ("*/IHP_rcx_patterns.rules", "OpenRCX rules: wire resistance and capacitance per layer, nominal corner."),
    ("*/ihp-sg13cmos5l.drc", "Top KLayout DRC deck; it loads the rule files of the PDK."),
    ("*/ihp-sg13cmos5l.magicrc", "Magic startup file for this PDK."),
    ("*/ihp-sg13cmos5l.tech", "Magic technology file: layers, extraction and streamout rules."),
    ("*/ihp-sg13cmos5l_setup.tcl", "Netgen setup for LVS: which devices and pins count as equal."),
    ("*/pdk.json", "PDK name, PDK commit and flow version recorded by the run."),
    ("*/commit_id.json", "Commit, repository and CI run the build came from."),
    ("*verilator-lint.verilator-lint.log", "Verilator lint log of the RTL."),
    ("*.latch.rpt", "Yosys latch report: no signal became a latch."),
    ("*.pre_synth_chk.rpt", "Yosys check before synthesis: loops, nets with no or several drivers."),
    ("*synthesis.chk.rpt", "Yosys check after synthesis: loops, nets with no or several drivers."),
    ("*synthesis.stat.rpt", "Cell counts and area per cell type after synthesis."),
    ("*/synthesis-stats.txt", "Cell statistics after synthesis, as the Tiny Tapeout action extracts them."),
    ("*yosys-synthesis.log", "Full Yosys log of synthesis and technology mapping."),
    ("*.placement.cfg", "Position and orientation of the SRAM macro as the run applied it."),
    ("*/resolved.json", "Every flow setting after resolution: defaults, PDK and src/config.json merged."),
    ("*/tt_um_notcleo_jspe.sdc", "Timing constraints the flow used: clock, input and output delays, derate."),
    ("*.commands.txt", "Tool command: {step}."),
    ("*/flow.log", "Log of the whole LibreLane run, step by step."),
    ("*/warning.log", "All warnings of the LibreLane run."),
    ("*/metrics.csv", "Final flow metrics as one table, as submitted to Tiny Tapeout."),
    ("*/metrics.json", "Final flow metrics: area, timing, power, DRC and LVS counts."),
    ("*full_disconnected_pins_table.txt", "Pins of the chip and the SRAM that are not connected."),
    ("*VGND-grid-errors.rpt", "Ground grid shapes that are not connected (empty: none)."),
    ("*VPWR-grid-errors.rpt", "Supply grid shapes that are not connected (empty: none)."),
    ("23_*.checks.rpt", "Constraint checks, {corner}: slew, fanout, load."),
    ("23_*.clock.rpt", "Clock definition and clock tree properties, {corner}."),
    ("23_*.skew.max.rpt", "Clock skew for setup checks, {corner}."),
    ("23_*.skew.min.rpt", "Clock skew for hold checks, {corner}."),
    ("23_*.tns.max.rpt", "Total negative setup slack, {corner} (0: none)."),
    ("23_*.tns.min.rpt", "Total negative hold slack, {corner} (0: none)."),
    ("23_*.violator_list.rpt", "Paths that fail timing, {corner} (empty: none)."),
    ("23_*.ws.max.rpt", "Worst setup slack, {corner}."),
    ("23_*.ws.min.rpt", "Worst hold slack, {corner}."),
    ("23_*.summary.rpt", "Sign-off timing summary of all corners: slack, violations, slew and capacitance."),
    ("*.skew.max.rpt", "Clock skew for setup checks {step}, estimated wires."),
    ("*.tns.max.rpt", "Total negative setup slack {step}, estimated wires."),
    ("*.ws.max.rpt", "Worst setup slack {step}, estimated wires."),
    ("*.ws.min.rpt", "Worst hold slack {step}, estimated wires."),
    ("*.cts.rpt", "Clock tree result: roots, buffers, subnets and sinks."),
    ("*detailedrouting.tt_um_notcleo_jspe.drc", "Routing rule violations left after detailed routing (empty: none)."),
    ("*.wire_lengths.csv", "Routed length of every net."),
    ("*40-openroad-checkantennas.antenna_summary.rpt", "Antenna violations after global routing, before repair."),
    ("*43-openroad-repairantennaspostgrt.antenna_summary.rpt", "Antenna violations after the diodes were inserted."),
    ("*48-openroad-checkantennas-1.antenna_summary.rpt", "Antenna violations after detailed routing (empty table: none)."),
    ("*.antenna.rpt", "Antenna check after detailed routing: violating nets and pins."),
    ("*.cell_function.rpt", "Cell count and area by function: logic, buffers, flops, filler, decap."),
    ("*.cell.rpt", "Cell count and area of every library cell in the final layout."),
    ("*/gls_func_pass_fail.rpt", "Result of every gate-level test of the GDS run, one line per test."),
    ("25_*.power.rpt", "Power by group of cells, {corner}, default activity."),
    ("*.irdrop.rpt", "Worst and average IR drop on the supply and ground nets."),
    ("*.magic-writelef.*.lef", "Abstract view of the finished chip: outline, pins and blockages."),
    ("*62-magic-writelef.tt_um_notcleo_jspe.lef", "Abstract view of the finished chip: outline, pins and blockages."),
    ("*.drc.klayout.json", "Number of KLayout DRC violations per rule."),
    ("*.drc.klayout.lyrdb", "KLayout DRC report database, opened with the marker browser."),
    ("*.lvs.netgen.json", "LVS result in machine-readable form: devices, nets and pins of both netlists."),
    ("*.lvs.netgen.rpt", "LVS comparison report: layout netlist against the final Verilog netlist."),
    ("*.lvs_script.lvs", "Netgen script of the LVS run."),
    ("*/drc_pin_label.xml", "Precheck report: pin labels must lie on their metal."),
    ("*/drc_sg13cmos5l.xml", "Precheck report: full KLayout DRC."),
    ("*/drc_zero_area.xml", "Precheck report: shapes with zero area."),
    ("29_*/results.md", "Result of every Tiny Tapeout precheck, as a table."),
    ("29_*/results.xml", "The same precheck results as JUnit XML."),
    ("*.log", "Tool log of {step}."),
]


def size(n):
    return nb(f"{n} B" if n < 1000 else f"{n / 1e3:.1f} kB" if n < 1e6 else f"{n / 1e6:.1f} MB")


def sizes(doc, new):  # the text of a folder README with the size of every linked file of this repository; new: texts not yet written
    out = []
    for line in open(doc, encoding="utf-8").read().split("\n"):
        c = line.split("|")
        link = re.match(r" \[[^\]]*\]\((?!\w+:)([^)#]+)(?:#[^)]*)?\) $", c[1]) if len(c) == 6 else None
        if link and re.match(r" (here|repository)\b", c[3]):
            f = os.path.normpath(os.path.join(os.path.dirname(doc), link[1]))
            if os.path.isfile(f) and not f.endswith("/README.md"):  # a guide has no size, its folder is the link
                n = len(new[f].encode()) if f in new else os.path.getsize(f)
                c[4] = " " + "; ".join([size(n)] + c[4].strip().split("; ")[1:]) + " "  # "here, PDK": the second size is the PDK's file
        out.append("|".join(c))
    return "\n".join(out)


def text(path):  # sentence for the path below files/, or None
    base = os.path.basename(path)
    for pat, t in TEXT:
        if fnmatch.fnmatchcase(path, pat):
            step = next((STEP[s] for s in sorted(STEP, key=len, reverse=True) if base.startswith(s + ".")), None)
            val = {"step": step, "corner": next((c for k, c in CORNER.items() if k in base), None), "readme": README.get(os.path.dirname(path))}
            need = re.findall(r"\{(\w+)\}", t)
            return None if any(val[k] is None for k in need) else t.format(**val)
    return None


def index(new):
    ls = subprocess.run(["git", "ls-files", "files"], capture_output=True, text=True, check=True).stdout.split("\n")[:-1]
    folders, miss = {}, []
    for f in sorted(ls):
        p = f[len("files/"):]
        if "/" not in p:
            continue
        t = text(p)
        if not t:
            miss.append(p)
        folders.setdefault(p.split("/")[0], []).append((p.split("/", 1)[1], t, size(len(new[f].encode()) if f in new else os.path.getsize(f))))
    if miss:
        sys.exit("files_index: no description for " + ", ".join(miss))
    out = []
    for d, rows in sorted(folders.items()):
        out += [f"### {d}", "", "| File | Contents | Size |", "|---|---|---|"]
        out += [f"| [{n.removeprefix('reports/')}]({d}/{n}) | {nb(t)} | {s} |" for n, t, s in rows] + [""]
    return "\n".join(out).rstrip("\n"), sum(map(len, folders.values()))


def main():
    ls = subprocess.run(["git", "ls-files", "files/*/README.md"], capture_output=True, text=True, check=True).stdout.split()
    old = {p: open(p, encoding="utf-8").read() for p in ls + [DOC]}
    new = {}
    for p in ls:
        new[p] = sizes(p, new)
    body, n = index(new)
    if BEGIN not in old[DOC] or END not in old[DOC]:
        sys.exit(f"files_index: {DOC} has no markers")
    new[DOC] = old[DOC][:old[DOC].index(BEGIN) + len(BEGIN)] + "\n" + body + "\n" + old[DOC][old[DOC].index(END):]
    diff = [p for p in new if new[p] != old[p]]
    if "--write" in sys.argv:
        for p in diff:
            open(p, "w", encoding="utf-8").write(new[p])
    elif "--check" in sys.argv and diff:
        sys.exit(f"{', '.join(diff)}: file index or sizes out of date, run python3 scripts/files_index.py --write")
    print(f"files_index: {n} files described, sizes in {len(new)} guides")


if __name__ == "__main__":
    main()
