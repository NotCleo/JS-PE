# External parts and wiring: writes the schematics, the wiring guides and their list (_parts.json) for readme.py.
import json
import os
import re
import sys

import parts
import spice_circuits

USE_TEXT = {
    "use_sensor": ["The controller under test runs the driver. Cleo answers at the sensor's address and holds SCL low on the read you choose.",
                   "Program: i2c_tgt.s; test: test/test_usecases.py (RTL) and sw/tests/test_usecases.py (ISS).",
                   "The controller's I/O must be 3.3 V. Connect GND between the two boards."],
    "use_reload": ["Cleo is the controller for all three devices, one program at a time: uart_tx.s with uart_rx.s, spi_ctrl.s, i2c_ctrl.s.",
                   "load() stops the old program and takes it off the pins before it writes the next one.",
                   "Tests: test/test_usecases.py (RTL) and sw/tests/test_usecases.py (ISS)."],
}


def check(repo):
    # every pin of a drawing must be in the row of the pin table (docs/07_wiring.md 6) it belongs to
    t = open(os.path.join(repo, "docs", "07_wiring.md")).read().split("| Protocol | INPUT `ui_in`", 1)[1].split("\n\n", 1)[0]
    table = {}
    for l in t.splitlines()[2:]:
        c = [v.strip() for v in l.strip("|").split("|")]
        table[c[0]] = {b: set(re.findall(r"(?:\(|, |emulator |gear |also )(\d):", v)) for b, v in zip(("ui_in", "uio", "uo_out"), c[1:])}
    bad = []
    for r in parts.ROWS + parts.USES:
        for pin, sig, _, _ in r["lines"]:
            if pin:
                ref = parts.REF[r["key"]][0] if r["key"] in parts.REF else parts.USE_REF[pin]
                b, k = pin[:-1].split("[")
                if k not in table.get(ref, {}).get(b, ()):
                    bad.append("%s: %s (%s) is not in the WIRING row %s" % (r["key"], pin, sig, ref))
    return bad


def build(out):
    import schematics  # needs schemdraw; check() runs without it
    import wiring
    schematics.build(out)
    wiring.build(out)
    reg = []
    for r in parts.USES:
        reg.append(dict(folder="07_wiring", name=r["key"] + "_wiring", title="Wiring: " + r["proto"], steps=None, bullets=USE_TEXT[r["key"]], sources="test/test_usecases.py"))
    for r in parts.ROWS:
        ttl, src = r["proto"].replace("`", ""), "docs/spec/programs/" + parts.REF[r["key"]][1]
        need = "Parts: " + r["parts"].replace("`", "") + "."
        note = [r["note"] + "."] if r["note"] else []
        if r["key"] == "eth":
            src = "docs/07_wiring.md"
        reg.append(dict(folder="06_schematics", name=r["key"] + "_schematic", title="Schematic: " + ttl, steps=None, bullets=[need] + note, sources=src))
        reg.append(dict(folder="07_wiring", name=r["key"] + "_wiring", title="Wiring: " + ttl, steps=None, bullets=[need] + note, sources=src))
    for c in spice_circuits.CIRCUITS:
        reg.append(dict(folder="06_schematics/spice", name=c["name"], title="SPICE: " + c["title"], steps=None, sources="docs/07_wiring.md",
                        bullets=[c["question"], "Schematic and netlist: diagrams/06_schematics/spice/%s.asc and .cir" % c["name"]]))
    json.dump(reg, open(os.path.join(out, "_parts.json"), "w"), indent=1)
    return reg


if __name__ == "__main__":
    out = sys.argv[1]
    bad = check(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    print("\n".join(bad) or "every drawn pin is in the pin table of docs/07_wiring.md")
    print(len(build(out)), "schematics, wiring guides and SPICE plots")
    sys.exit(1 if bad else 0)
