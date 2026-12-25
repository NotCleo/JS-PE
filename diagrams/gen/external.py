# External parts and wiring: writes the schematics, the wiring guides and their list (_parts.json) for package.py.
import json
import os
import re
import sys

import parts

SPICE = [
    ("i2c_rise", "SPICE: I2C rise time for two pull-up values",
     ["Question: up to which bus capacitance do 4.7 kΩ and 2.2 kΩ meet the I2C rise-time limits?",
      "400 kHz (300 ns): about 75 pF with 4.7 kΩ, about 160 pF with 2.2 kΩ.", "100 kHz (1000 ns): about 250 pF with 4.7 kΩ; 2.2 kΩ stays below the limit up to 400 pF."], "docs/spec/PINS.md"),
    ("eth_tx", "SPICE: 10BASE-T transmit level on 100 Ω",
     ["Question: does the Pmod's line driver reach the 2.2 to 2.8 V peak of the standard?",
      "Typical values give 2.45 V, inside the range.", "The worst corners do not: 1.88 V low and 2.86 V high. The 15 Ω resistors are therefore to be trimmed on the bench.",
      "Same result as the hand calculation in ETHERNET_PMOD section 3."], "docs/ETHERNET_PMOD.md"),
    ("ws2812_level", "SPICE: WS2812 data level at a 5 V strip",
     ["Question: why the 74AHCT1G125?", "A 5 V strip needs 3.5 V for a 1. A 3.3 V pad stays below that; the buffer reaches 5 V.",
      "Assumed: 25 Ω outputs and 100 pF of wire and input capacitance."], "docs/spec/PINS.md"),
]
USE_TEXT = {
    "use_sensor": ["The controller under test runs the driver. Cleo answers at the sensor's address and holds SCL low on the read you choose.",
                   "Program: i2c_tgt.s; test: test/test_usecases.py (RTL) and sw/tests/test_usecases.py (ISS).",
                   "The controller's I/O must be 3.3 V. Connect GND between the two boards."],
    "use_reload": ["Cleo is the controller for all three devices, one program at a time: uart_tx.s with uart_rx.s, spi_ctrl.s, i2c_ctrl.s.",
                   "load() stops the old program and takes it off the pins before it writes the next one.",
                   "Tests: test/test_usecases.py (RTL) and sw/tests/test_usecases.py (ISS)."],
}


def check(repo):
    # every pin of a drawing must be in the row of the pin table (docs/INTERFACING.md 6) it belongs to
    t = open(os.path.join(repo, "docs", "INTERFACING.md")).read().split("| Protocol | INPUT `ui_in`", 1)[1].split("\n\n", 1)[0]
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
                    bad.append("%s: %s (%s) is not in the INTERFACING row %s" % (r["key"], pin, sig, ref))
    return bad


def build(out):
    import schematics  # needs schemdraw; check() runs without it
    import wiring
    schematics.build(out)
    wiring.build(out)
    reg = []
    for r in parts.USES:
        reg.append(dict(folder="wiring", name=r["key"] + "_wiring", title="Wiring: " + r["proto"], steps=None, bullets=USE_TEXT[r["key"]], sources="test/test_usecases.py"))
    for r in parts.ROWS:
        ttl, src = r["proto"].replace("`", ""), "docs/spec/programs/" + parts.REF[r["key"]][1]
        need = "Parts: " + r["parts"].replace("`", "") + "."
        note = [r["note"] + "."] if r["note"] else []
        if r["key"] == "eth":
            src = "docs/ETHERNET_PMOD.md"
        reg.append(dict(folder="schematics", name=r["key"] + "_schematic", title="Schematic: " + ttl, steps=None, bullets=[need] + note, sources=src))
        reg.append(dict(folder="wiring", name=r["key"] + "_wiring", title="Wiring: " + ttl, steps=None, bullets=[need] + note, sources=src))
    for n, t, b, s in SPICE:
        reg.append(dict(folder="schematics/spice", name=n, title=t, steps=None, bullets=b + ["Extra, not required by the competition. Netlist: diagrams/schematics/spice/%s.cir" % n], sources=s))
    json.dump(reg, open(os.path.join(out, "_parts.json"), "w"), indent=1)
    return reg


if __name__ == "__main__":
    out = sys.argv[1]
    bad = check(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    print("\n".join(bad) or "every drawn pin is in the pin table of docs/INTERFACING.md")
    print(len(build(out)), "schematics, wiring guides and SPICE plots")
    sys.exit(1 if bad else 0)
