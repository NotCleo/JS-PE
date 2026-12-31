# The external circuits of docs/07_wiring.md as data for spice.py: parts, stimulus, measurements, expected values and reasons.
# The expected values are computed here by hand formulas, not by a simulator. Model of a Cleo pad: 3.3 V behind {Rpad}, the
# resistance of the 30 mA pad cell of the IHP library: 53 ohm typical, 82 ohm slow, 37 ohm fast (docs/07_wiring.md 1.1).
from math import exp, log, sqrt

RTYP, RSLOW, RFAST = 53, 82, 37
PADS = [str(RTYP), str(RSLOW)]        # every circuit with a pad runs at these corners
ILEAK, VDD = 10e-6, 3.3
VIH, VIL = 0.7 * VDD, 0.3 * VDD
OD = ".model OD SW(Ron={Rpad} Roff=100Meg Vt=1.65 Vh=0.1)"            # pad with open drain
LEDM = ".model IRLED D(Is=1e-12 N=2 Rs=1)"
NPN = ".model NPN1 NPN(Is=1e-14 Bf=150 Vaf=80 Cje=8p Cjc=4p Tf=0.4n)"
GEAR = ".options method=gear"                                       # no numerical ringing after steep edges
SCH = ".model SCH D(Is=1e-7 N=1.05 Rs=1)"


def P(kind, name, value, *extra): return kind, name, value, extra
def N(name): return "n", name
def H(*p): return "h", P(*p)
def DN(*chain, net="0"): return "dn", list(chain), net
def UP(*chain, net="vdd"): return "up", list(chain), net


GAP = ("gap",)
SUPPLY = [N("vdd"), DN(P("V", "V1", "3.3"))]


def par(*r): return 1 / sum(1 / x for x in r)


def K(meas, expect, tol, unit, label, lo=None, hi=None, src="", step=None):
    return dict(meas=meas, expect=expect, tol=tol, unit=unit, label=label, min=lo, max=hi, src=src, step=step)


def diode(v, r, Is=1e-12, n=2.0, vt=0.025865, drop=0.0):
    # current of v = i r + n vt ln(i / Is) + drop, by bisection
    lo, hi = 1e-15, v / r
    for _ in range(200):
        i = (lo + hi) / 2
        lo, hi = (lo, i) if i * r + n * vt * log(i / Is) + drop > v else (i, hi)
    return i


CIRCUITS = []


def add(name, keys, title, question, rows, tran, meas, checks, plot, key, short, why, basis, cards=(), step=None, params=(), vec=None, pads=PADS):
    # keys: rows of parts.py; plot = (axis title, time unit, (from, to), y range, [(vector, label, step)], [(level, label)]) or a sweep
    vec = vec or sorted({v for v, _, _ in plot[4]})
    pads = list(pads) if "{Rpad}" in str((rows, cards)) else None
    CIRCUITS.append(dict(name=name, keys=keys, title=title, question=question, rows=rows, tran=tran, meas=meas, checks=checks, plot=plot, key=key,
                         short=short, why=why, basis=basis, cards=list(cards), step=step, params=list(params), vec=vec, pads=pads))


def gate(t): return [N("g"), DN(P("V", "Vg", "PULSE(3.3 0 %s 1n 1n 1 2)" % t))]


def line_up(r, c, vth, vdd=VDD, ron=RTYP):
    # low level, level when released, time from the release to vth
    lo, hi = vdd * ron / (r + ron) - ILEAK * par(r, ron), vdd - ILEAK * r
    return lo, hi, r * c * log((hi - lo) / (hi - vth))


def pullup(name, keys, title, question, r, rs, c, cs, t0, t1, why, basis, vth=VIH, vths="0.7 x 3.3 V", tmax=None, tsrc="", vol=0.4, volsrc="", key=None, short="", vdd=VDD, vdds="3.3"):
    f = lambda k: lambda ron: line_up(r, c, vth, vdd, ron)[k]
    u, k = ("us", 1e6) if t1 > 1.5e-6 else ("ns", 1e9)
    s = lambda t: "%gn" % float("%.4g" % (t * 1e9))
    add(name, keys, title, question,
        [[N("vdd"), DN(P("V", "V1", vdds)), GAP] + gate(s(t0)),
         [N("line"), UP(P("R", "Rpu", rs)), DN(P("S", "Spad", "OD", "g", "0")), DN(P("C", "Cb", cs)), DN(P("I", "Ileak", "10u"))]],
        (s(t1), s(t1 / 4000)),
        [("vlow", "FIND v(line) AT=%s" % s(t0 * 0.9)), ("trise", "TRIG v(g) VAL=1.65 FALL=1 TARG v(line) VAL=%.3g RISE=1" % vth), ("vhigh", "FIND v(line) AT=%s" % s(t1 * 0.99))],
        [K("vlow", f(0), 3, "V", "Low level, pad on", hi=vol, src=volsrc or "VOL of the line"),
         K("trise", f(2), 3, "s", "Rise to %s" % vths, hi=tmax, src=tsrc),
         K("vhigh", f(1), 2, "V", "High level with 10 µA leakage", lo=vth, src=vths)],
        ("Voltage on the line (V)", u, (0, t1), (0, 3.6), [("line", "line", None)], [(vth, "read as 1 from here")]),
        key or "%s to %s V, %sF" % (rs.replace("k", " kΩ"), vdds, cs.replace("p", " p").replace("n", " n")), short, why, basis, cards=[OD])


# ---- I2C: three pull-ups, bus capacitance swept; a fourth line for the lowest pull-up of a Fast-mode Plus partner
_c = [25, 50, 75, 100, 150, 200, 300, 400]
add("i2c_rise", ["i2c"], "I2C pull-ups: rise time against bus capacitance", "Which pull-up meets the rise time at 100 kHz, 400 kHz and 1 MHz, and still lets the pad pull the bus low?",
    [SUPPLY + [GAP] + gate("1u")] +
    [[N(n), UP(P("R", "R" + n, v)), DN(P("S", "S" + n, "OD", "g", "0")), DN(P("C", "C" + n, "{Cb}"))] for n, v in (("a", "4.7k"), ("b", "2.2k"), ("c", "1k"), ("d", "680"))],
    ("12u", "2n"), [("tr" + n, "TRIG v(%s) VAL=0.99 RISE=1 TARG v(%s) VAL=2.31 RISE=1" % (n, n)) for n in "abcd"] + [("vol" + n, "FIND v(%s) AT=0.9u" % n) for n in "acd"],
    [K("tra", 0.8473 * 4700 * 200e-12, 2, "s", "4.7 kΩ, 200 pF", hi=1000e-9, src="100 kHz", step="200p"),
     K("tra", 0.8473 * 4700 * 50e-12, 2, "s", "4.7 kΩ, 50 pF", hi=300e-9, src="400 kHz", step="50p"),
     K("trb", 0.8473 * 2200 * 150e-12, 2, "s", "2.2 kΩ, 150 pF", hi=300e-9, src="400 kHz", step="150p"),
     K("trc", 0.8473 * 1000 * 300e-12, 2, "s", "1 kΩ, 300 pF", hi=300e-9, src="400 kHz", step="300p"),
     K("trc", 0.8473 * 1000 * 100e-12, 2, "s", "1 kΩ, 100 pF", hi=120e-9, src="1 MHz", step="100p"),
     K("trd", 0.8473 * 680 * 200e-12, 2, "s", "680 Ω, 200 pF", hi=120e-9, src="1 MHz", step="200p"),
     K("volc", lambda r: VDD * r / (1000 + r), 2, "V", "Low level with 1 kΩ", hi=0.4, src="VOL", step="100p"),
     K("vold", lambda r: VDD * r / (680 + r), 2, "V", "Low level with 680 Ω", hi=0.4, src="VOL", step="100p")],
    ("Rise time, 30 % to 70 % (ns)", "sweep", (0, 450), (0, 1700), [("tra", "4.7 kΩ", None), ("trb", "2.2 kΩ", None), ("trc", "1 kΩ", None)],
     [(1000, "limit at 100 kHz"), (300, "limit at 400 kHz"), (120, "limit at 1 MHz")]),
    "4.7 kΩ, 2.2 kΩ, 1 kΩ", "Rise time against sink current",
    ["The bus is pulled up by a resistor only, so the rise from 30 % to 70 % takes 0.8473 x R x C.",
     "400 kHz allows 300 ns: 4.7 kΩ up to 75 pF, 2.2 kΩ up to 161 pF, 1 kΩ up to 354 pF. 100 kHz allows 1000 ns: 4.7 kΩ up to 251 pF.",
     "1 MHz allows 120 ns: 1 kΩ up to 142 pF, 680 Ω up to 208 pF. 2.2 kΩ is enough only up to 64 pF.",
     "Smallest pull-up for the pad: 82 Ω x (3.3 V - 0.4 V) / 0.4 V = 595 Ω with the slow pad. It then sinks 4.9 mA.",
     "Smallest pull-up for a usual partner that sinks 3 mA: (3.3 V - 0.4 V) / 3 mA = 967 Ω. Take 680 Ω only when every device on the bus is made for Fast-mode Plus.",
     "Fast-mode Plus asks for 20 mA at 0.4 V, and the pad gives 7.5 mA (slow: 4.9 mA). So 1 MHz works on a short bus, not on the 550 pF of the standard.",
     "The I2C controller program reaches 0.83 MHz, so the program and not the pad sets the highest speed."],
    "NXP UM10204, table of the bus lines: 1000, 300 and 120 ns, 0.4 V at 3 mA (20 mA for Fast-mode Plus) [verify, the NXP page did not open; the values are from an NXP training deck]",
    cards=[OD], step=("Cb", ["%dp" % c for c in _c]), vec=["a", "b", "c", "d"])

# ---- one line with a pull-up
_no = "no time limit"
pullup("spi_cs", ["spi_cs"], "SPI chip select pull-up", "Does CS return to high when the pads are released?", 4700, "4.7k", 50e-12, "50p", 300e-9, 2e-6,
       ["While a program is loaded the pads are released. The pull-up keeps every device deselected.",
        "4.7 kΩ and 50 pF: 1.2 x R x C = 0.28 µs until the line counts as high.",
        "The pad has to sink 3.3 V / 4.7 kΩ = 0.7 mA. Even the slow pad gives 4.9 mA at 0.4 V. A leakage of 10 µA costs 47 mV."],
       "No standard for SPI. Levels: 0.3 and 0.7 x 3.3 V, usual for 3.3 V CMOS parts", tsrc=_no, short="Devices stay deselected during a load")
pullup("qspi", ["qspi"], "Quad SPI flash: pull-ups on IO2 and IO3", "Are /WP and /HOLD high while the flash works with one data line?", 10000, "10k", 30e-12, "30p", 300e-9, 2.5e-6,
       ["In one-bit commands IO2 and IO3 are the inputs /WP and /HOLD of many flash parts. They must be high.",
        "10 kΩ and 30 pF: high 0.38 µs after the pads let go, long before the first command.",
        "When the flash drives a 0 it sinks 0.33 mA. A leakage of 10 µA costs 0.1 V."],
       "Usual data sheets of quad SPI flash parts [verify for your part]", tsrc=_no, short="/WP and /HOLD stay high")
pullup("sd", ["sd"], "SD card: pull-up on MISO", "Does the free data line read as 1?", 10000, "10k", 40e-12, "40p", 300e-9, 3e-6,
       ["The card leaves MISO open until it is selected, and the driver waits for 0xFF. The pull-up makes the ones.",
        "10 kΩ is the strongest value of the allowed range, 10 to 100 kΩ. With 40 pF the line is high after 0.51 µs.",
        "With 100 kΩ a leakage of 10 µA would cost 1 V: 2.3 V, no margin."],
       "SD Physical Layer specification, 10 to 100 kΩ on the data lines [verify, read in secondary sources]", tsrc=_no, short="A free line reads as 1")
pullup("hd", ["hd"], "Single-wire UART and UPDI: pull-up", "Does the line rise within half a bit?", 4700, "4.7k", 200e-12, "200p", 1e-6, 8e-6,
       ["Both sides only pull low, so the pull-up makes every rising edge.",
        "4.7 kΩ and 200 pF (about 2 m of wire): 1.2 x R x C = 1.1 µs to 0.7 x 3.3 V.",
        "UPDI at 225 kbaud has bits of 4.44 µs. The receiver samples in the middle, 2.22 µs after the edge.",
        "SDI-12 works at 5 V and needs a translator with a direction input. It is a finished part and is not modelled."],
       "Bit time of UPDI at 225 kbaud; no standard for the resistor", tmax=2.22e-6, tsrc="half a bit at 225 kbaud", short="Rise time against half a bit")
_iso = 2.1
pullup("iso7816", ["iso7816"], "Smart card I/O: pull-up to 3 V", "Is the edge of the I/O contact fast enough?", 10000, "10k", 30e-12, "30p", 300e-9, 2.5e-6,
       ["The card supply is 3 V, so the pull-up goes to 3 V and not to 3.3 V.",
        "The standard recommends 20 kΩ and allows 1 µs for an edge at 30 pF. 10 % to 90 % takes 2.2 x R x C: 1.32 µs with 20 kΩ, 0.66 µs with 10 kΩ.",
        "The card has to sink 0.3 mA."],
       "ISO/IEC 7816-3, class B (3 V): 1 µs at 30 pF, 0.7 x VCC, 20 kΩ", vth=_iso, vths="0.7 x 3 V", tmax=1e-6, tsrc="edge time", vdd=3.0, vdds="3", short="Edge time of 1 µs")
pullup("can_bench", ["can_bench"], "CAN bench bus: one pull-up", "Is the recessive edge fast enough at 500 kbit/s?", 2200, "2.2k", 100e-12, "100p", 500e-9, 3e-6,
       ["The pads replace the transceivers: a pad pulls low for dominant, the resistor makes recessive.",
        "2.2 kΩ and 100 pF (two pads, 30 cm of wire): 0.26 µs to 0.7 x 3.3 V, 13 % of a bit of 2 µs.",
        "At 1 Mbit/s the same edge takes a quarter of the bit. Then use 1 kΩ and short wires.",
        "The pad sinks 1.5 mA. This is a bench bus, not ISO 11898."],
       "Bit time at 500 kbit/s; half a bit as our own limit", tmax=1e-6, tsrc="half a bit at 500 kbit/s", short="Recessive edge against the bit time")
pullup("onewire", ["onewire"], "1-Wire and DHT22: pull-up", "Is the line high before the bit is read?", 4700, "4.7k", 500e-12, "500p", 2e-6, 20e-6,
       ["For a 1 the sensor lets go and the resistor lifts the line. The controller reads it within 15 µs of the start of the slot.",
        "4.7 kΩ and 500 pF (about 10 m of cable): 1.1 x R x C = 2.6 µs to the 2.2 V of the sensor.",
        "A sensor without a supply wire draws up to 1.5 mA while it measures. 4.7 kΩ cannot give that, so connect its supply pin."],
       "Data sheet of the DS18B20: read slot of 15 µs, 2.2 V, pull-up of about 5 kΩ", vth=2.2, vths="2.2 V", tmax=14e-6, tsrc="read slot, 1 µs start pulse", short="High before the read point")
pullup("od_one", ["od_one"], "SWIM and TM1637: pull-up", "Does SWIM rise within one sampling period?", 1000, "1k", 50e-12, "50p", 200e-9, 1e-6,
       ["SWIM samples every 100 ns, and its manual asks for a rise time below that.",
        "1 kΩ and 50 pF: 56 ns to 0.7 x 3.3 V. 4.7 kΩ would take 0.28 µs.",
        "The pad sinks 3.1 mA. 680 Ω, often used, works too: the low level is 0.36 V with the slow pad.",
        "The TM1637 display is slow; 1 kΩ works there too, and most modules have their own 10 kΩ."],
       "ST UM0470: rise time of SWIM below one sampling period of 100 ns", tmax=100e-9, tsrc="sampling period", short="Rise time below 100 ns")
pullup("swd", ["swd"], "SWD: pull-up on SWDIO", "Does the line stay high while nobody drives it?", 10000, "10k", 30e-12, "30p", 300e-9, 2.5e-6,
       ["At each change of direction nobody drives SWDIO for one clock. The pull-up keeps it from floating.",
        "Many targets have a weak pull-up of 30 to 100 kΩ. 10 kΩ keeps the line at 3.2 V with 10 µA of leakage; 100 kΩ would leave 2.3 V.",
        "The driver has to sink 0.33 mA."],
       "Arm debug interface: a pull-up on SWDIO, 100 kΩ recommended [verify]", tsrc=_no, short="No floating at a change of direction")
_mc = 100e-12
pullup("mdio", ["mdio"], "MDIO: pull-up", "Does the line rise within one clock of MDC?", 1500, "1.5k", _mc, "100p", 300e-9, 1.5e-6,
       ["1.5 kΩ to 3.3 V is the value of the standard.",
        "With 100 pF the line reaches 2.0 V after 0.9 x R x C = 0.13 µs, inside one MDC period of 400 ns.",
        "With the 470 pF that the standard allows it takes 0.66 µs. Then use a slower MDC.",
        "The pad sinks 2.1 mA and holds 0.11 V, the slow pad 0.17 V."],
       "IEEE 802.3 clause 22: 1.5 kΩ, 2.5 MHz, 2.0 V, 0.4 V", vth=2.0, vths="2.0 V", tmax=400e-9, tsrc="one MDC period", short="Value of the standard")
pullup("lpc", ["lpc"], "LPC and Maple: pull-ups", "What does a released line do?", 15000, "15k", 50e-12, "50p", 300e-9, 6e-6,
       ["On LPC the driver sets LAD high for one clock before it lets go. The pull-up only has to hold that level.",
        "The bus allows 15 to 100 kΩ. 15 kΩ is the strongest value: it holds 3.15 V with 10 µA of leakage, 100 kΩ would leave 2.3 V.",
        "It costs a driver 0.22 mA.",
        "A line that was left low would need 1 µs. That is why the bus rule asks for the high clock first.",
        "On Maple both sides drive the lines during a frame, and the pull-ups hold the idle level."],
       "Intel LPC specification 1.1: pull-ups of 15 to 100 kΩ on LAD, turn-around with a high clock [verify, the Intel page did not open]", tsrc=_no, short="Holds the level after the driver lets go")

# ---- HDMI-CEC with its series resistor
_r, _cc = 27000, 1.5e-9
add("cec", ["cec"], "HDMI-CEC: pull-up and series resistor", "Are the edge and the low level inside the limits of the bus?",
    [SUPPLY + [GAP] + gate("50u"), [N("pad"), DN(P("S", "Spad", "OD", "g", "0")), H("R", "Rs", "100"), N("cec"), UP(P("R", "Rpu", "27k")), DN(P("C", "Cb", "1.5n")), DN(P("I", "Ileak", "1.8u"))]],
    ("400u", "50n"), [("vlow", "FIND v(cec) AT=45u"), ("trise", "TRIG v(cec) VAL=0.33 RISE=1 TARG v(cec) VAL=2.97 RISE=1"), ("vhigh", "FIND v(cec) AT=395u")],
    [K("vlow", lambda r: VDD * (100 + r) / (27100 + r), 5, "V", "Low level, pad on", hi=0.6, src="VOL"), K("trise", _r * _cc * log((3.2514 - 0.33) / (3.2514 - 2.97)), 3, "s", "Rise, 10 % to 90 %", hi=250e-6, src="rise time"),
     K("vhigh", VDD - 1.8e-6 * _r, 2, "V", "High level", lo=2.5, src="VOH")],
    ("Voltage on CEC (V)", "us", (0, 300e-6), (0, 3.6), [("cec", "CEC", None)], [(2.0, "read as 1 from here")]), "27 kΩ, 100 Ω, 1.5 nF", "Value of the bus",
    ["Every device on the bus has its own 27 kΩ to 3.3 V, so the value is given.",
     "1.5 nF (cables and three devices): 2.2 x R x C = 89 µs, with the leakage 94 µs. The limit of 250 µs allows about 4 nF.",
     "The series resistor protects the pad against a cable that is plugged in live. 100 Ω limits a 5 V fault to about 10 mA.",
     "It costs little: the low level is 19 mV, and 0.21 V with ten devices on the bus and the slow pad."],
    "HDMI specification, CEC supplement: 27 kΩ, 250 µs, 0.6 V [verify, limits from memory]", cards=[OD])

# ---- PS/2: a MOSFET level shifter in each line; without it a device with its own pull-up lifts the pad above 3.6 V
_mix = (3.3 / 4700 + 5 / 10000) / (1 / 4700 + 1 / 10000)
add("ps2", ["ps2"], "PS/2: MOSFET level shifter per line", "Does the shifter keep 5 V away from the pad and pass a low in both directions?",
    [SUPPLY + [GAP, N("v5"), DN(P("V", "V2", "5")), GAP] + gate("5u") + [GAP, N("k"), DN(P("V", "Vk", "PULSE(0 3.3 15u 1n 1n 20u 1)"))],
     [N("p"), UP(P("R", "R1", "10k")), DN(P("S", "S1", "OD", "g", "0")), DN(P("C", "C1", "20p")), GAP,
      N("d"), UP(P("R", "R2", "10k"), net="v5"), DN(P("M", "M1", "BSS138", "vdd"), net="p"), DN(P("S", "S2", "DEV", "k", "0")), DN(P("C", "C2", "200p"))],
     [N("b"), UP(P("R", "R3", "4.7k")), UP(P("R", "R4", "10k"), net="v5"), DN(P("S", "S3", "OD", "g", "0")), DN(P("C", "C3", "200p"))]],
    ("50u", "5n"), [("vpad", "MAX v(p) FROM=0 TO=50u"), ("vdlow", "FIND v(d) AT=4.9u"), ("vplow", "FIND v(p) AT=34u"), ("trise", "TRIG v(g) VAL=1.65 FALL=1 TARG v(p) VAL=2.31 RISE=1"),
                     ("vdhigh", "FIND v(d) AT=14.9u"), ("vmix", "FIND v(b) AT=14.9u")],
    [K("vpad", 3.3, 2, "V", "Highest level at the pad", hi=3.6, src="3.3 V + 0.3 V"),
     K("vdlow", None, None, "V", "Device side, Cleo pulls low", hi=0.8, src="VIL"), K("vplow", None, None, "V", "Pad side, device pulls low", hi=0.8, src="VIL"),
     K("trise", None, None, "s", "Rise at the pad after a release", hi=5e-6, src="data set-up time"), K("vdhigh", None, None, "V", "Device side, released", lo=3.5, src="0.7 x 5 V"),
     K("vmix", _mix, 2, "V", "Without the shifter: pad with 4.7 kΩ to 3.3 V, device with 10 kΩ to 5 V", src="not allowed: above 3.6 V")],
    ("Voltage (V)", "us", (0, 50e-6), (0, 5.4), [("p", "pad", None), ("d", "device side", None), ("b", "pad without the shifter", None)], [(3.6, "most the pad may see")]),
    "BSS138, 10 kΩ twice per line", "Keeps 5 V away from the pad",
    ["A keyboard works at 5 V, and many have their own pull-ups to 5 V. With 10 kΩ inside and 4.7 kΩ to 3.3 V outside, the pad would see (3.3 V / 4.7 kΩ + 5 V / 10 kΩ) x 3.2 kΩ = 3.84 V, too much.",
     "One BSS138 per line: gate to 3.3 V, source to the pad with 10 kΩ to 3.3 V, drain to the keyboard with 10 kΩ to 5 V. Leave the 5 V resistor out when the keyboard has its own.",
     "When Cleo pulls the source low the MOSFET opens and the keyboard sees the low. When the keyboard pulls low, the diode in the MOSFET starts and then the channel opens.",
     "With both sides released the gate and the source are at 3.3 V, so the MOSFET is off and 5 V stays on its side.",
     "The clock runs at 10 to 16.7 kHz, and the data is stable 5 µs before its edge. The pad reads a 1 again 0.75 µs after a release, with 200 pF of cable."],
    "IBM PS/2 interface: 10 to 16.7 kHz, open collector, 5 V [verify]; onsemi BSS138 data sheet: threshold 0.8 to 1.5 V, 27 pF",
    cards=[OD, ".model DEV SW(Ron=50 Roff=100Meg Vt=1.65 Vh=0.1)", ".model BSS138 NMOS(Level=1 Vto=1.3 Kp=0.05)"])

# ---- MII: pull-down
add("mii", ["mii"], "MII: pull-down on TX_EN", "Does the PHY see no frame while the pads are released?",
    [[N("g"), DN(P("V", "Vg", "PULSE(3.3 0 300n 1n 1n 1 2)")), GAP] + SUPPLY,
     [N("line"), UP(P("S", "Spad", "OD", "g", "0")), DN(P("R", "Rpd", "10k")), DN(P("C", "Cb", "30p")), UP(P("I", "Ileak", "10u"))]],
    ("3u", "1n"), [("tfall", "TRIG v(g) VAL=1.65 FALL=1 TARG v(line) VAL=0.8 FALL=1"), ("vlow", "FIND v(line) AT=2.95u")],
    [K("tfall", lambda r: 10000 * 30e-12 * log((3.3 * 10000 / (10000 + r) - 0.1) / (0.8 - 0.1)), 3, "s", "Fall to 0.8 V after the release", hi=400e-9, src="one TX_CLK period"),
     K("vlow", 0.1, 3, "V", "Level with 10 µA leakage", hi=0.8, src="VIL")],
    ("Voltage on TX_EN (V)", "us", (0, 2.5e-6), (0, 3.6), [("line", "TX_EN", None)], [(0.8, "read as 0 below")]), "10 kΩ to GND", "No frame during a load",
    ["TX_EN = 1 starts a frame. The pull-down keeps it at 0 while the pads are released.",
     "10 kΩ and 30 pF: a line that was high reaches 0.8 V 0.45 µs after the release, about one clock of 400 ns. The program ends each frame with TX_EN = 0, so this case does not occur in normal use.",
     "10 µA of leakage lift the line to 0.1 V only."], "IEEE 802.3 clause 22: 0.8 V, 2.5 MHz at 10 Mbit/s", cards=[OD])
CIRCUITS[-1]["checks"][0].update(max=None, src=_no)

# ---- RS-485 with termination and bias; RS-422; CAN; LVDS
_z = par(120, 120)
_g = 1 / 50 + 1 / 780 + 1 / _z
add("rs485", ["rs485"], "RS-485: termination and bias, 100 m of cable", "Is the bus level safe while driven and while idle?",
    [SUPPLY + [GAP, N("en"), DN(P("V", "Ve", "PULSE(3.3 0 14u 5n 5n 1 2)")), GAP, N("dp"), DN(P("V", "Vp", "PULSE(0 3.3 2u 10n 10n 4u 8u)")), GAP, N("dn"), DN(P("V", "Vn", "PULSE(3.3 0 2u 10n 10n 4u 8u)"))],
     [N("dp"), H("S", "Sp", "DRV", "en", "0"), N("a"), UP(P("R", "Rbp", "390")), DN(P("R", "Rt1", "120"), net="b"), H("T", "T1", "Td=500n Z0=120", "b", "fb"), N("fa"), DN(P("R", "Rt2", "{Rt}"), net="fb")],
     [N("dn"), H("S", "Sn", "DRV", "en", "0"), N("b"), DN(P("R", "Rbn", "390")), GAP, N("fb"), DN(P("R", "Rcm", "1Meg"))],
     [N("diff"), DN(P("BV", "B1", "V=V(fa)-V(fb)"))]],
    ("20u", "5n"), [("vpos", "FIND v(diff) AT=5.8u"), ("vneg", "FIND v(diff) AT=9.8u"), ("vidle", "FIND v(diff) AT=19.5u"), ("vpk", "MAX v(diff) FROM=2u TO=6u")],
    [K("vpos", (3.3 / 50 + 3.3 / 780) / _g, 3, "V", "Far end, driven high", lo=1.5, src="driver level", step="120"),
     K("vneg", (-3.3 / 50 + 3.3 / 780) / _g, 3, "V", "Far end, driven low", hi=-1.5, src="driver level", step="120"),
     K("vidle", 3.3 * _z / (780 + _z), 3, "V", "Idle bus, all drivers off", lo=0.2, src="receiver threshold", step="120"),
     K("vpk", (3.3 / 50 + 3.3 / 780) / _g, 5, "V", "Highest level, both ends terminated", step="120")],
    ("Far end, A minus B (V)", "us", (0, 20e-6), (-6, 6), [("diff", "120 Ω at both ends", "120"), ("diff", "far end open", "100k")], [(0.2, "0.2 V"), (-0.2, "-0.2 V")]),
    "120 Ω twice, 390 Ω twice", "Reflections and idle level",
    ["120 Ω at each end equals the impedance of the cable, so an edge is not reflected. With an open end the plot shows steps after each edge.",
     "The two resistors in parallel are 60 Ω. A driver must give 1.5 V into 54 Ω.",
     "When no driver is on, 60 Ω would leave 0 V, which a receiver may read as anything. Two bias resistors lift it above 0.2 V.",
     "At 3.3 V: 3.3 V x 60 / (60 + 2 R) must exceed 0.2 V, so R is below 465 Ω. 390 Ω gives 0.236 V, a margin of 36 mV.",
     "The 450 to 650 Ω of the Modbus guide are meant for 5 V. Fit the bias at one place on the bus only.",
     "PROFIBUS is different: its cable has 150 Ω, and its plugs contain 220 Ω with 390 Ω to 5 V and to ground **[verify]**."],
    "TIA/EIA-485-A: 1.5 V into 54 Ω, ±0.2 V; Modbus over Serial Line guide: bias; ANSI E1.11 (DMX512): 120 Ω", cards=[GEAR, ".model DRV SW(Ron=25 Roff=10Meg Vt=1.65 Vh=0.1)"], step=("Rt", ["120", "100k"]))
_v = 3.3 * 100 / 134
add("rs422", ["rs422"], "RS-422: termination at the receiver, 50 m of cable", "Does the encoder pair arrive with enough level?",
    [[N("dp"), DN(P("V", "Vp", "PULSE(0 3.3 1u 5n 5n 1u 2u)")), H("R", "Rop", "17"), N("a"), H("T", "T1", "Td=250n Z0=100", "b", "fb"), N("fa"), DN(P("R", "Rt", "{Rt}"), net="fb")],
     [N("dn"), DN(P("V", "Vn", "PULSE(3.3 0 1u 5n 5n 1u 2u)")), H("R", "Ron", "17"), N("b"), DN(P("R", "Rref", "1Meg"))],
     [N("fb"), DN(P("R", "Rcm", "1Meg")), GAP, N("diff"), DN(P("BV", "B1", "V=V(fa)-V(fb)"))]],
    ("6u", "1n"), [("vfar", "FIND v(diff) AT=1.9u"), ("vlow", "FIND v(diff) AT=2.9u"), ("vpk", "MAX v(diff) FROM=1u TO=2u"), ("tpd", "TRIG v(dp) VAL=1.65 RISE=1 TARG v(diff) VAL=0.2 RISE=1")],
    [K("vfar", _v, 3, "V", "Far end, high", lo=2.0, src="driver level", step="100"), K("vlow", -_v, 3, "V", "Far end, low", hi=-2.0, src="driver level", step="100"),
     K("vpk", _v, 5, "V", "Highest level, terminated", step="100"), K("tpd", 250e-9, 3, "s", "Delay of 50 m, one way", src="5 ns per metre", step="100")],
    ("Far end, plus minus minus (V)", "us", (0, 5e-6), (-8, 8), [("diff", "100 Ω at the receiver", "100"), ("diff", "receiver open", "100k")], [(0.2, "0.2 V"), (-0.2, "-0.2 V")]),
    "100 Ω at each receiver", "Reflections, delay of the cable",
    ["RS-422 has one driver per pair, so one resistor at the receiver is enough. 100 Ω equals the impedance of the cable.",
     "A driver must give 2 V into 100 Ω. With 17 Ω per output it is 3.3 V x 100 / 134 = 2.46 V, twelve times the 0.2 V of the receiver.",
     "Clock and answer both travel through the cable: 50 m cost 0.5 µs. An SSI clock with a half period below that needs a later sample point.",
     "IRIG-B uses one pair in the same way."], "TIA/EIA-422-B: 2 V into 100 Ω, ±0.2 V", cards=[GEAR], step=("Rt", ["100", "100k"]))
_v = 3.3 * 60 / 100
add("can", ["can"], "CAN with a transceiver: termination and TXD pull-up, 20 m of cable", "Are dominant and recessive inside the levels of the bus?",
    [SUPPLY + [GAP, N("d"), DN(P("V", "Vd", "PULSE(0 3.3 1u 10n 10n 2u 4u)")), GAP, N("txd"), UP(P("R", "Rtx", "10k")), DN(P("I", "Ileak", "10u")), DN(P("C", "Ctx", "20p"))],
     [N("canh"), UP(P("S", "Sh", "DRV", "d", "0")), DN(P("R", "Rt1", "120"), net="canl"), UP(P("R", "Rch", "15k"), net="vcm"), H("T", "T1", "Td=100n Z0=120", "canl", "fl"), N("fh"), DN(P("R", "Rt2", "{Rt}"), net="fl"), DN(P("C", "Ch", "100p"), net="fl")],
     [N("canl"), DN(P("S", "Sl", "DRV", "d", "0")), UP(P("R", "Rcl", "15k"), net="vcm"), GAP, N("vcm"), DN(P("V", "Vc", "2.3")), GAP, N("fl"), DN(P("R", "Rcm", "1Meg"))],
     [N("diff"), DN(P("BV", "B1", "V=V(fh)-V(fl)"))]],
    ("8u", "2n"), [("vdom", "FIND v(diff) AT=2.8u"), ("vrec", "FIND v(diff) AT=4.8u"), ("trec", "TRIG v(d) VAL=1.65 FALL=1 TARG v(diff) VAL=0.5 FALL=1"), ("vtxd", "FIND v(txd) AT=7.9u")],
    [K("vdom", _v, 3, "V", "Dominant level", lo=1.5, hi=3.0, src="1.5 to 3 V", step="120"), K("vrec", 0.0, 1, "V", "Recessive level", hi=0.05, src="0.05 V", step="120"),
     K("trec", None, None, "s", "Back to 0.5 V, cable included", hi=200e-9, src="our limit: 10 % of a bit at 500 kbit/s", step="120"),
     K("vtxd", 3.2, 2, "V", "TXD with the pad released", lo=2.31, src="0.7 x 3.3 V", step="120")],
    ("Far end, CANH minus CANL (V)", "us", (0.5e-6, 7e-6), (-0.5, 5), [("diff", "120 Ω at both ends", "120"), ("diff", "far end open", "100k")], [(0.9, "dominant above 0.9 V"), (0.5, "recessive below 0.5 V")]),
    "120 Ω twice, 10 kΩ", "Matches the cable, makes the recessive level",
    ["Nobody drives the recessive level: the two 120 Ω resistors pull CANH and CANL together. They also match the cable.",
     "With 60 Ω in total a 3.3 V transceiver gives about 2 V. The model has 20 Ω per output: 3.3 V x 60 / 100 = 1.98 V.",
     "Without the far resistor each dominant edge comes back from the open end, and the level swings between 1.2 and 4.5 V, as the plot shows.",
     "10 kΩ on TXD keeps the transceiver recessive while the pads are released, for example during a load. A leakage of 10 µA costs 0.1 V."],
    "ISO 11898-2: 120 Ω, 1.5 to 3 V dominant, thresholds 0.5 and 0.9 V", cards=[".model DRV SW(Ron=20 Roff=10Meg Vt=1.65 Vh=0.1)"], step=("Rt", ["120", "100k"]))
CIRCUITS[-1]["checks"][1].update(expect=None, tol=None)
add("spw", ["spw"], "LVDS pair of a SpaceWire link, 10 m of cable", "Is the pair inside the LVDS levels at the receiver?",
    [[N("a"), DN(P("BI", "Bdrv", "I=-0.0035*tanh((V(d)-1.65)*10)"), net="b"), H("T", "T1", "Td=50n Z0=100", "b", "fb"), N("fa"), DN(P("R", "Rt", "{Rt}"), net="fb"), DN(P("C", "C1", "5p"), net="fb")],
     [N("b"), DN(P("R", "Rb", "10k"), net="vcm"), GAP, N("a"), DN(P("R", "Ra", "10k"), net="vcm"), GAP, N("fb"), DN(P("R", "Rfb", "10k"), net="vcm"), GAP, N("vcm"), DN(P("V", "Vcm", "1.2"))],
     [N("d"), DN(P("V", "Vd", "PULSE(0 3.3 100n 1n 1n 100n 200n)")), GAP, N("diff"), DN(P("BV", "B1", "V=V(fa)-V(fb)"))]],
    ("800n", "200p"), [("vhi", "FIND v(diff) AT=390n"), ("vlo", "FIND v(diff) AT=290n")],
    [K("vhi", 0.35, 5, "V", "Far end, high", lo=0.247, hi=0.454, src="0.247 to 0.454 V", step="100"), K("vlo", -0.35, 5, "V", "Far end, low", lo=-0.454, hi=-0.247, src="0.247 to 0.454 V", step="100")],
    ("Far end, plus minus minus (V)", "ns", (0, 780e-9), (-1.2, 1.2), [("diff", "100 Ω at the receiver", "100"), ("diff", "300 Ω at the receiver", "300")], [(0.1, "0.1 V"), (-0.1, "-0.1 V")]),
    "100 Ω per pair", "Level and reflections",
    ["An LVDS driver sends 3.5 mA around the loop. The resistor at the receiver turns it into 3.5 mA x 100 Ω = 0.35 V.",
     "100 Ω is also the impedance of the cable. With 300 Ω the level is higher, but every edge comes back and disturbs the next bits.",
     "The receiver needs 0.1 V, so there is a factor of 3.5. Many receivers have the resistor inside; do not fit it twice.",
     "Cleo's pads cannot make LVDS levels. The drivers and receivers are external parts."], "TIA/EIA-644-A: 247 to 454 mV into 100 Ω, ±100 mV; ECSS-E-ST-50-12C for the link", cards=[GEAR], step=("Rt", ["100", "300"]))

# ---- RS-232, LIN, J1850
_v = 6 * 3000 / 3300
add("rs232", ["rs232"], "RS-232: driver level and slope at the worst load", "Does the line reach 5 V, and is it slow enough?",
    [[N("t"), DN(P("V", "Vt", "PULSE(-6 6 2u 600n 600n 8.08u 17.36u)")), H("R", "Ro", "300"), N("line"), DN(P("R", "Rl", "3k")), DN(P("C", "Cl", "1n"))]],
    ("40u", "10n"), [("vhi", "FIND v(line) AT=10u"), ("vlo", "FIND v(line) AT=18u"), ("tslope", "TRIG v(line) VAL=-3 RISE=1 TARG v(line) VAL=3 RISE=1")],
    [K("vhi", _v, 2, "V", "Line high", lo=5, src="driver level"), K("vlo", -_v, 2, "V", "Line low", hi=-5, src="driver level"),
     K("tslope", None, None, "s", "From -3 V to +3 V", lo=0.2e-6, hi=0.347e-6 * 1.5, src="30 V/µs; 6 % of a bit")],
    ("Voltage on the line (V)", "us", (0, 38e-6), (-7, 7), [("line", "line, 3 kΩ and 1 nF", None)], [(3, "3 V"), (-3, "-3 V")]), "100 nF pump capacitors", "Finished transceiver",
    ["A transceiver makes about +6 V and -6 V from 3.3 V with a charge pump. No other part is needed.",
     "Into the smallest receiver load, 3 kΩ, the model gives 6 V x 3000 / 3300 = 5.45 V. The receiver needs 3 V, so 2.4 V are left for noise.",
     "Pump capacitors of 100 nF: 1.8 mA for 4 µs changes them by 1.8 mA x 4 µs / 100 nF = 73 mV.",
     "The line must not change faster than 30 V/µs. The transceiver limits that, not Cleo."], "TIA/EIA-232-F: 5 V, 3 V, 3 to 7 kΩ, 30 V/µs; usual 3.3 V transceivers for the capacitors")
CIRCUITS[-1]["checks"][2].update(max=0.5e-6)
_tau = lambda c: par(1000, 30000) * c
_vt, _v0 = 11.35, 12 * 40 / 1040
add("lin", ["lin"], "LIN: controller pull-up of 1 kΩ", "Is the rising edge right for 19.2 kbit/s?",
    [[N("vbat"), DN(P("V", "V1", "12")), GAP] + gate("50u"),
     [N("lin"), UP(P("R", "Rm", "1k"), P("D", "D1", "SCH"), net="vbat"), UP(P("R", "Rsl", "30k"), P("D", "D2", "SCH"), net="vbat"), DN(P("S", "Str", "TRX", "g", "0")), DN(P("C", "Cbus", "{Cbus}"))]],
    ("150u", "20n"), [("vlow", "FIND v(lin) AT=45u"), ("trec", "TRIG v(g) VAL=1.65 FALL=1 TARG v(lin) VAL=7.2 RISE=1")],
    [K("vlow", None, None, "V", "Dominant level", hi=2.4, src="20 % of 12 V", step="5n"),
     K("trec", _tau(5e-9) * log((11.85 - 0.45) / (11.85 - 7.2)), 6, "s", "Rise to 60 % of 12 V, 5 nF", hi=13e-6, src="a quarter of a bit", step="5n"),
     K("trec", _tau(10e-9) * log((11.85 - 0.45) / (11.85 - 7.2)), 6, "s", "The same with 10 nF", hi=13e-6, src="a quarter of a bit", step="10n")],
    ("Voltage on LIN (V)", "us", (40e-6, 120e-6), (0, 13), [("lin", "1 nF", "1n"), ("lin", "5 nF", "5n"), ("lin", "10 nF", "10n")], [(7.2, "recessive above 60 %"), (4.8, "dominant below 40 %")]),
    "1 kΩ with a diode", "Edge of the 12 V bus",
    ["The controller of a LIN bus has 1 kΩ to the battery, every other node 30 kΩ. Both have a diode, so a node without supply does not pull the bus down.",
     "The time constant must stay between 1 and 5 µs: 968 Ω x 5 nF = 4.8 µs. That is a bus of about five nodes and 20 m.",
     "One bit is 52 µs. The bus is read as recessive after 0.9 time constants, 4.3 µs.",
     "The 30 kΩ and the diode are inside the transceiver. Fit the 1 kΩ and its diode only when Cleo is the controller."],
    "ISO 17987-4: 1 kΩ, 30 kΩ, 40 % and 60 %, time constant 1 to 5 µs [verify the time constant]", cards=[SCH, ".model TRX SW(Ron=40 Roff=100Meg Vt=1.65 Vh=0.1)"], step=("Cbus", ["1n", "5n", "10n"]))
add("j1850", ["j1850"], "SAE J1850 VPW: bus driver and receive divider", "Are the bus level and the level at the pad right?",
    [[N("ramp"), DN(P("V", "Vr", "PULSE(0 7.8 20u 12u 12u 52u 200u)")), H("R", "Ro", "10"), N("dr"), H("D", "D1", "SCH"), N("bus"), DN(P("R", "Rl", "500")), DN(P("C", "Cl", "6n")), H("R", "R1", "15k"), N("rx"), DN(P("R", "R2", "10k")), DN(P("C", "Crx", "10p"))]],
    ("150u", "50n"), [("vbus", "FIND v(bus) AT=80u"), ("vrx", "MAX v(rx) FROM=0 TO=150u"), ("twidth", "TRIG v(rx) VAL=1.65 RISE=1 TARG v(rx) VAL=1.65 FALL=1")],
    [K("vbus", None, None, "V", "Bus, active", lo=6.7, hi=8.0, src="6.7 to 8 V"), K("vrx", None, None, "V", "Highest level at the pad", lo=2.31, hi=3.3, src="0.7 x 3.3 V, 3.3 V"),
     K("twidth", 64e-6, 6, "s", "Pulse of 64 µs at the pad", lo=49e-6, hi=79e-6, src="±15 µs")],
    ("Voltage (V)", "us", (0, 140e-6), (0, 8.5), [("bus", "bus", None), ("rx", "pad", None)], [(1.65, "pad threshold")]), "15 kΩ and 10 kΩ, 500 Ω bus load", "Divider sets the threshold",
    ["The bus idles at 0 V and is driven to about 7 V through a diode. The load resistors of all nodes pull it back.",
     "500 Ω and 6 nF stand for a small bus: a time constant of 3 µs, inside 1.7 to 5.2 µs.",
     "The divider has two jobs. 8 V x 10 / 25 = 3.2 V keeps the pad safe, and the pad's threshold of about 1.65 V becomes 1.65 V x 2.5 = 4.1 V on the bus, inside 3.4 to 4.2 V.",
     "The slopes of 12 µs keep the bus quiet. The program allows 15 µs of error on a 64 µs pulse.",
     "PWM mode uses two wires at 5 V and a transceiver of its own."], "SAE J1850 through the data sheet of the Philips AU5783: levels, load, time constant [verify the standard]", cards=[SCH])

# ---- MIDI, IrDA, infrared, DALI, PSI5
_i = diode(3.3, 33 + 220 + 10 + 12 + 1)
add("midi", ["midi"], "MIDI: current loop at 3.3 V", "Do 5 mA flow, and is the opto-isolator output fast enough?",
    [SUPPLY + [GAP, N("tx"), DN(P("V", "Vtx", "PULSE(3.3 0 10u 20n 20n 32u 64u)"))],
     [N("vdd"), H("R", "Ra", "33"), N("p4"), H("R", "Rrx", "220"), N("la"), H("LED", "D1", "IRLED"), N("p5"), H("R", "Rc", "10"), N("drv"), H("R", "Rdrv", "12"), N("tx")],
     [N("rx"), UP(P("R", "Rpu", "1k")), DN(P("S", "Sopto", "OPTO", "p4", "la")), DN(P("C", "Crx", "50p"))],
     [N("ma"), DN(P("BV", "B1", "V=(V(p4)-V(la))/0.22"))]],
    ("90u", "20n"), [("iloop", "FIND v(ma) AT=30u"), ("trise", "TRIG v(rx) VAL=0.33 RISE=1 TARG v(rx) VAL=2.97 RISE=1"), ("vlow", "FIND v(rx) AT=30u")],
    [K("iloop", _i * 1e3, 3, "mA", "Loop current", lo=5, src="5 mA"), K("trise", 2.197 * 1000 * 50e-12, 5, "s", "Rise at the pad, 10 % to 90 %", hi=2e-6, src="edge time"),
     K("vlow", 3.3 * 50 / 1050, 3, "V", "Low level at the pad", hi=0.99, src="0.3 x 3.3 V")],
    ("Current (mA), voltage (V)", "us", (0, 88e-6), (0, 9), [("ma", "loop current", None), ("rx", "pad", None)], [(5, "5 mA")]), "33 Ω, 10 Ω, 220 Ω, 1 kΩ", "Loop current at 3.3 V",
    ["A MIDI input is an LED behind 220 Ω, and 5 mA must light it.",
     "The two 220 Ω resistors of a 5 V output would leave (3.3 V - 1.2 V) / 660 Ω = 3.2 mA. The update for 3.3 V uses 33 Ω and 10 Ω.",
     "Loop: (3.3 V - 1.18 V) / (33 + 220 + 10 + 12 + 1) Ω = 7.7 mA, 50 % more than needed.",
     "The driver is a buffer or a transistor (12 Ω here). A pad alone would give 6.7 mA, and 6.1 mA at the slow corner. The driver keeps the cable off the chip.",
     "1 kΩ on the output of the opto-isolator: 50 pF rise in 0.11 µs, a bit lasts 32 µs. The part must pull 3.3 mA low."],
    "MIDI 1.0 Electrical Specification Update CA-033: 33 Ω and 10 Ω at 3.3 V, 220 Ω, 5 mA [verify the 2 µs]", cards=[LEDM, ".model OPTO SW(Ron=50 Roff=100Meg Vt=0.55 Vh=0.05)"])
_t, _T = 1.63e-6, 8.68e-6
_av, _rip = 3.3 - 4.7 * 0.3 * _t / _T, 0.3 * _t * (1 - _t / _T) / 4.7e-6
add("irda", ["irda"], "IrDA transceiver: supply filter for the LED pulses", "Does the supply of the transceiver stay high enough?",
    [SUPPLY + [H("R", "Rs", "4.7"), N("vled"), DN(P("C", "Cs", "4.7u")), DN(P("I", "Iled", "PULSE(0 0.3 10u 50n 50n 1.58u 8.68u)"))]],
    ("250u", "50n"), [("vmin", "MIN v(vled) FROM=200u TO=250u"), ("vmax", "MAX v(vled) FROM=200u TO=250u")],
    [K("vmin", _av - _rip / 2, 1, "V", "Lowest supply", lo=2.4, src="supply of the part"), K("vmax", _av + _rip / 2, 1, "V", "Highest supply", hi=3.6, src="supply of the part")],
    ("Supply of the transceiver (V)", "us", (0, 250e-6), (2.3, 3.4), [("vled", "supply at the LED", None)], [(2.4, "least the part needs")]), "4.7 Ω, 4.7 µF", "Pulses of 300 mA",
    ["The LED takes pulses of about 0.3 A. The capacitor gives the pulse, and the resistor keeps it off the 3.3 V of the board.",
     "One pulse at 115.2 kbaud is 3/16 of a bit, 1.63 µs: 0.3 A x 1.63 µs / 4.7 µF = 0.10 V less.",
     "On average 56 mA flow: 4.7 Ω x 56 mA = 0.26 V. The lowest supply is 2.99 V, and the part works down to 2.4 V.",
     "The pad drives the TXD input of the transceiver only."], "IrDA SIR physical layer: pulse of 3/16 bit; data sheet class of 3.3 V SIR transceivers: 0.3 A, 2.4 V [verify for your part]")
_i = diode(3.3 - 0.12, 18 + 1)
add("ir", ["ir"], "Infrared: LED driver and receiver module", "Does the LED get its 100 mA, and how much does the pad give?",
    [SUPPLY + [GAP, N("pad"), DN(P("V", "Vpad", "PULSE(0 3.3 5u 10n 10n 8.77u 26.3u)")), H("R", "Rpad", "{Rpad}"), N("tx"), H("R", "Rb", "680"), N("base"), DN(P("R", "Rbe", "10k"))],
     [N("k"), UP(P("R", "Rled", "18"), P("LED", "D1", "IRLED")), DN(P("Q", "Q1", "NPN1", "base"))],
     [N("rx"), UP(P("R", "Rrx", "30k")), DN(P("S", "Smod", "MODU", "pad", "0")), DN(P("C", "Crx", "30p"))],
     [N("ma"), DN(P("BV", "B1", "V=(V(pad)-V(tx))/{Rpad}*1000"))], [N("led"), DN(P("BV", "B2", "V=I(V1)*(-1000)"))]],
    ("70u", "10n"), [("iled", "FIND v(led) AT=12u"), ("ipad", "FIND v(ma) AT=12u"), ("vce", "FIND v(k) AT=12u")],
    [K("iled", _i * 1e3, 6, "mA", "Current of the 3.3 V supply, LED on", lo=80, hi=120, src="LED rated 100 mA"), K("ipad", lambda r: (3.3 - 0.8) / (680 + r) * 1e3, 4, "mA", "Current of the pad", hi=4.9, src="slow pad at 0.4 V"),
     K("vce", None, None, "V", "Transistor fully on", hi=0.3, src="saturation")],
    ("Current (mA)", "us", (0, 68e-6), (0, 125), [("led", "LED", None)], [(100, "100 mA")]), "680 Ω, 18 Ω", "LED current and pad current",
    ["LED: (3.3 V - 1.35 V - 0.1 V) / 100 mA = 18 Ω. The LED is on for a third of the carrier period, so its average is 33 mA during a mark.",
     "Base: (3.3 V - 0.8 V) / (680 + 53) Ω = 3.4 mA. That is 1/30 of the LED current, enough to switch the transistor fully on, and below the 4.9 mA that the slow pad gives at 0.4 V.",
     "10 kΩ from base to ground keep the LED off while the pads are released.",
     "The receiver module has its own pull-up of about 30 kΩ and connects directly. Filter its supply with 100 Ω and 4.7 µF."],
    "Usual 940 nm LEDs (1.35 V at 100 mA) and 38 kHz receiver modules [verify for your part]", cards=[LEDM, NPN, ".model MODU SW(Ron=100 Roff=100Meg Vt=1.65 Vh=0.1)"])
CIRCUITS[-1]["checks"][0]["expect"] += 0.11  # the receiver's 30 kohm
add("dali", ["dali"], "DALI: isolated transmitter and receiver", "Are the bus levels right, and is the receiver threshold between 6.5 and 9.5 V?",
    [SUPPLY + [GAP, N("tx"), DN(P("V", "Vtx", "PULSE(0 3.3 100u 1u 1u 415u 1)")), GAP, N("ps"), DN(P("V", "Vps", "PWL(0 16 600u 16 950u 4)")), H("R", "Rps", "64"), N("bus"), DN(P("C", "Cbus", "10n"))],
     [N("bus"), H("D", "Db1", "BR"), N("r"), DN(P("S", "Sopto", "OPTO", "tx", "0"), P("D", "Db2", "BR")), H("R", "Rled", "3.9k"), N("za"), DN(P("LED", "D1", "IRLED"), P("D", "Db3", "BR"), P("V", "Vz", "5.6"))],
     [N("rx"), UP(P("R", "Rpu", "22k")), DN(P("BI", "Bopto", "I=(V(r)-V(za))/3900*tanh(V(rx)*10)")), DN(P("C", "Crx", "30p"))]],
    ("1m", "200n"), [("vlow", "FIND v(bus) AT=400u"), ("vidle", "FIND v(bus) AT=95u"), ("vrx1", "FIND v(rx) AT=400u"), ("vrx0", "FIND v(rx) AT=95u"), ("vthr", "FIND v(bus) WHEN v(rx)=1.65 RISE=2")],
    [K("vidle", 16 - 0.0019 * 64, 1, "V", "Bus, idle", lo=9.5, hi=22.5, src="9.5 to 22.5 V"), K("vlow", None, None, "V", "Bus, pulled low", hi=4.5, src="sender"),
     K("vrx0", None, None, "V", "Pad, bus idle", hi=0.99, src="0.3 x 3.3 V"), K("vrx1", 3.3, 3, "V", "Pad, bus low", lo=2.31, src="0.7 x 3.3 V"),
     K("vthr", 5.6 + 2 * 1.8 * 0.025865 * log(75e-6 / 1e-9) + 2 * 0.025865 * log(75e-6 / 1e-12) + 75e-6 * 3900, 3, "V", "Bus level where the pad switches", lo=6.5, hi=9.5, src="")],
    ("Voltage (V)", "ms", (0, 1e-3), (0, 17), [("bus", "DALI bus", None), ("rx", "pad", None)], [(9.5, "high above 9.5 V"), (6.5, "low below 6.5 V")]), "3.9 kΩ, 5.6 V, 22 kΩ", "Threshold of the receiver",
    ["The bus is supplied with 16 V and at most 250 mA. A sender shorts it. The opto-isolators keep it away from the board.",
     "Receiver: bridge 1.0 V + Zener 5.6 V + LED 0.9 V + 0.3 V at the resistor = 7.9 V. There the pad switches, in the middle of 6.5 to 9.5 V.",
     "3.9 kΩ: (15.9 V - 8.1 V) / 3.9 kΩ = 2.0 mA, the most that one device should take from the bus.",
     "22 kΩ at the output: the opto-isolator has to pull 0.15 mA only, so a weak one works. One half bit is 417 µs, so the slow edge does not matter.",
     "The bus has 16 V and never touches a pad. The Zener diode is a 5.6 V source in the model."],
    "IEC 62386-101: 9.5 to 22.5 V, 6.5 V, 250 mA; 2 mA per device and 4.5 V from memory [verify]",
    cards=[LEDM, ".model BR D(Is=1e-9 N=1.8 Rs=0.5)", ".model OPTO SW(Ron=5 Roff=100Meg Vt=1.65 Vh=0.1)"])
_ip = lambda r: 8 + (3.3 - 0.735) / (100 + r / 151) * 1e3
add("psi5", ["psi5"], "PSI5: current sender and comparator", "Does the sender add 26 mA, whatever the bus voltage is?",
    [[N("ecu"), DN(P("V", "Vecu", "{Vecu}")), H("R", "Rsense", "10"), N("bus"), DN(P("C", "Cbus", "10n")), DN(P("I", "Iq", "8m")), DN(P("Q", "Q1", "NPN1", "tx"), P("R", "Re", "100"))],
     [N("pad"), DN(P("V", "Vpad", "PULSE(0 3.3 20u 300n 300n 3.7u 8u)")), H("R", "Rpad", "{Rpad}"), N("tx")],
     [N("ma"), DN(P("BV", "B1", "V=(V(ecu)-V(bus))*100")), GAP, N("rx"), DN(P("BV", "B2", "V=1.65*(1+tanh((V(ecu)-V(bus)-0.21)*200))"))]],
    ("60u", "20n"), [("iq", "FIND v(ma) AT=19u"), ("ihigh", "FIND v(ma) AT=23.5u"), ("rx1", "FIND v(rx) AT=23.5u"), ("rx0", "FIND v(rx) AT=27.5u")],
    [K("iq", 8, 2, "mA", "Quiescent current", lo=4, hi=19, src="4 to 19 mA", step="8"), K("ihigh", _ip, 4, "mA", "Current of a 1, 8 V", lo=30, hi=38, src="22 to 30 mA more", step="8"),
     K("ihigh", _ip, 4, "mA", "Current of a 1, 11 V", lo=30, hi=38, src="22 to 30 mA more", step="11"), K("rx1", 3.3, 2, "V", "Comparator, 1", lo=2.31, src="0.7 x 3.3 V", step="8"),
     K("rx0", None, None, "V", "Comparator, 0", hi=0.99, src="0.3 x 3.3 V", step="8")],
    ("Current in the loop (mA)", "us", (15e-6, 58e-6), (0, 42), [("ma", "8 V", "8"), ("ma", "11 V", "11")], [(21, "threshold")]), "100 Ω, 10 Ω", "Current step of 26 mA",
    ["The sender adds 26 mA to its quiescent current. A transistor with a resistor in the emitter is a constant current: (3.3 V - 0.74 V) / 100 Ω = 25.5 mA.",
     "The current does not depend on the bus voltage, as the two curves show. The pad gives only the base current, 0.2 mA.",
     "Control unit side: 10 Ω in the supply turn 26 mA into 0.26 V. The comparator threshold is in the middle: 8 mA + 13 mA = 21 mA, 0.21 V.",
     "The sync pulse lifts the bus by about 3 V. A divider and a comparator detect it; its level depends on the control unit."],
    "PSI5 base standard, class of 22 to 30 mA; data sheet of the AS5172 for the sink current [verify the quiescent range]", cards=[NPN], step=("Vecu", ["8", "11"]))
add("rfid", ["rfid"], "EM4100: envelope detector and comparator", "Does the detector follow the bits and not the carrier?",
    [[N("coil"), DN(P("BV", "B1", "V=(6+0.6*tanh(V(m)*10))*sin(785398.16*time)")), H("D", "D1", "SCH"), N("env"), DN(P("R", "R1", "10k")), DN(P("C", "C1", "4.7n")), H("R", "R2", "10k"), N("sig"), DN(P("C", "C2", "1n")), H("R", "R3", "100k"), N("ref"), DN(P("C", "C3", "22n"))],
     [N("m"), DN(P("V", "Vm", "PULSE(-1 1 0 1u 1u 255u 512u)")), GAP, N("rx"), DN(P("BV", "B2", "V=1.65*(1+tanh((V(sig)-V(ref))*100))"))]],
    ("12m", "500n"), [("tlate", "TRIG v(m) VAL=0 TD=10m RISE=1 TARG v(rx) VAL=1.65 TD=10m RISE=1"), ("vhigh", "FIND v(rx) AT=11.48m"), ("vlow", "FIND v(rx) AT=11.74m")],
    [K("tlate", None, None, "s", "Edge at the pad, late by", hi=64e-6, src="a quarter of a half bit"), K("vhigh", 3.3, 3, "V", "Pad, coil voltage high", lo=2.31, src="0.7 x 3.3 V"), K("vlow", None, None, "V", "Pad, coil voltage low", hi=0.99, src="0.3 x 3.3 V")],
    ("Voltage (V)", "ms", (9.7e-3, 11.8e-3), (0, 7), [("env", "envelope", None), ("rx", "pad", None)], []), "10 kΩ and 4.7 nF", "Time constant between carrier and bit",
    ["The tag switches a load at its coil, and the voltage at the reader coil changes by some percent. The model has 6 V with 10 % steps.",
     "The detector must bridge the carrier period of 8 µs and follow a half bit of 256 µs. 10 kΩ x 4.7 nF = 47 µs lies between them.",
     "10 kΩ and 1 nF take away the rest of the carrier. 100 kΩ and 22 nF make the average that the comparator uses as threshold.",
     "Manchester data has no average of its own, so a slow threshold of 2.2 ms works.",
     "Coils and the transmit switch depend on your antenna and are not modelled. Qi uses the same detector at 2 kbit/s."],
    "Data sheet of the EM4100: 125 kHz, 64 periods per bit", cards=[SCH])

# ---- 5 V levels
_AHCT = "V=2.5*(1+tanh((V(%s)-1.4)*8))"
add("ws2812_level", ["ws2812"], "WS2812: data level and supply of a 5 V strip", "Does the strip see a 1, and does its supply hold?",
    [[N("pad"), DN(P("V", "Vpad", "PULSE(0 3.3 100n 2n 2n 420n 1260n)")), H("R", "Rpad", "{Rpad}"), N("q"), DN(P("C", "C1", "15p")), GAP,
      N("y"), DN(P("BV", "B1", _AHCT % "q")), H("R", "Ro", "25"), N("yo"), H("R", "Rs", "330"), N("din"), DN(P("C", "C2", "65p"))],
     [N("pad"), H("R", "Rp2", "{Rpad}"), N("direct"), DN(P("C", "C3", "65p"))],
     [N("v5"), DN(P("V", "V5", "5")), H("R", "Rw", "0.1"), N("w"), H("L", "Lw", "1u"), N("strip"), DN(P("C", "Cs", "470u"), P("R", "Resr", "50m")), DN(P("I", "Iled", "PULSE(0 1.8 200n 100n 100n 1 2)"))]],
    ("1.2u", "500p"), [("vdin", "MAX v(din) FROM=0 TO=1u"), ("vdirect", "MAX v(direct) FROM=0 TO=1u"), ("trise", "TRIG v(din) VAL=0.5 RISE=1 TARG v(din) VAL=3.5 RISE=1"), ("thigh", "TRIG v(din) VAL=2.5 RISE=1 TARG v(din) VAL=2.5 FALL=1"), ("vstrip", "MIN v(strip) FROM=0 TO=1.2u")],
    [K("vdin", 5.0, 2, "V", "Level with the buffer", lo=3.5, src="0.7 x 5 V"), K("vdirect", 3.3, 2, "V", "Level straight from the pad", src="too low: 3.5 V needed"),
     K("trise", 355 * 65e-12 * log(4.5 / 1.5), 6, "s", "Rise, 0.5 V to 3.5 V", hi=100e-9, src="our limit: a quarter of a 1"), K("thigh", 420e-9, 4, "s", "Pulse of 420 ns at the strip", lo=220e-9, src="0 or 1 told apart"),
     K("vstrip", 5 - 1.8 * 0.05, 1, "V", "Supply when 30 LEDs switch on", lo=4.5, src="our limit: 5 V - 10 %")],
    ("Voltage at DIN (V)", "ns", (0, 1e-6), (0, 5.6), [("din", "buffer and 330 Ω", None), ("direct", "pad straight to DIN", None)], [(3.5, "needed for a 1: 3.5 V")]), "330 Ω, 470 µF", "Level at 5 V",
    ["The strip needs 0.7 x 5 V = 3.5 V for a 1. A pad gives 3.3 V. The 74AHCT buffer reads 2 V as a 1 and sends 5 V.",
     "330 Ω is above the 100 to 150 Ω of a loose wire pair, so the reflected edge dies out. With 65 pF (LED input and 50 cm of wire) the edge takes 25 ns, a small part of the 420 ns of a 1.",
     "It also limits the current into the first LED when the strip has no supply: 5 V / 330 Ω = 15 mA.",
     "470 µF: 30 LEDs switch on 1.8 A at once, and the wires need microseconds to deliver it. The supply drops by 1.8 A x 50 mΩ = 0.09 V, from the capacitor's own resistance."],
    "Data sheets of the WS2812B (0.7 x supply, 60 mA per LED) and of the 74AHCT1G125 (2 V)", vec=["din", "direct", "strip"])
add("buf5", ["buf5"], "5 V output with a 74AHCT buffer", "Does the buffer give a clean 5 V edge?",
    [[N("pad"), DN(P("V", "Vpad", "PULSE(0 3.3 50n 2n 2n 248n 500n)")), H("R", "Rpad", "{Rpad}"), N("a"), DN(P("C", "C1", "15p")), GAP, N("y"), DN(P("BV", "B1", _AHCT % "a")), H("R", "Ro", "25"), N("out"), DN(P("C", "Cl", "100p")), DN(P("R", "Rl", "10k"))]],
    ("1u", "200p"), [("vout", "FIND v(out) AT=280n"), ("trise", "TRIG v(out) VAL=0.5 RISE=1 TARG v(out) VAL=4.5 RISE=1"), ("va", "FIND v(a) AT=280n")],
    [K("vout", 5 * 10000 / 10025, 1, "V", "Output high", lo=3.5, src="0.7 x 5 V"), K("trise", 2.197 * 25 * 100e-12, 12, "s", "Rise, 10 % to 90 %", hi=50e-9, src="our limit: 20 % of a 2 MHz half clock"),
     K("va", 3.3, 1, "V", "Input of the buffer", lo=2.0, src="VIH of the buffer")],
    ("Voltage (V)", "ns", (0, 700e-9), (0, 5.6), [("out", "5 V output", None), ("a", "input from the pad", None)], [(3.5, "needed: 3.5 V")]), "74AHCT, 100 pF load", "Level at 5 V",
    ["APA102 LEDs, servos and motor controllers with 5 V inputs want up to 0.7 x 5 V = 3.5 V. A pad gives 3.3 V.",
     "The 74AHCT buffer reads 2 V as a 1, which leaves 1.3 V, and sends 5 V.",
     "25 Ω and 100 pF (1 m of wire): 5.5 ns, fast enough for a 2 MHz clock of an APA102.",
     "On wires over 0.5 m add 100 Ω at the output against ringing. The edge then takes 27 ns."], "Data sheet of the 74AHCT125: 2 V, about 25 Ω [verify]")
_k = 3900 / 6100
add("div5", ["div5"], "Divider from 5 V to a pad", "Is the pad safe at 5.5 V and still a 1 at 4.5 V?",
    [[N("dev"), DN(P("V", "Vdev", "PULSE(0 {Vin} 1u 10n 10n 5u 10u)")), H("R", "R1", "2.2k"), N("pad"), DN(P("R", "R2", "3.9k")), DN(P("C", "Cp", "20p"))]],
    ("10u", "2n"), [("vpad", "FIND v(pad) AT=5u"), ("trise", "TRIG v(dev) VAL=1 RISE=1 TARG v(pad) VAL=2.31 RISE=1")],
    [K("vpad", 4.5 * _k, 1, "V", "Pad, device at 4.5 V", lo=2.31, src="0.7 x 3.3 V", step="4.5"), K("vpad", 5 * _k, 1, "V", "Pad, device at 5 V", hi=3.3, src="3.3 V", step="5"),
     K("vpad", 5.5 * _k, 1, "V", "Pad, device at 5.5 V", hi=3.6, src="3.3 V + 0.3 V", step="5.5"),
     K("trise", par(2200, 3900) * 20e-12 * log(5 * _k / (5 * _k - 2.31)), 15, "s", "Delay at 5 V", hi=1e-6, src="our limit", step="5")],
    ("Voltage at the pad (V)", "us", (0, 9e-6), (0, 4), [("pad", "5.5 V", "5.5"), ("pad", "5 V", "5"), ("pad", "4.5 V", "4.5")], [(3.6, "most the pad may see"), (2.31, "read as 1 from here")]), "2.2 kΩ and 3.9 kΩ", "Safe level for a pad",
    ["The pad gets 3.9 / (2.2 + 3.9) = 64 % of the input: 3.20 V at 5 V.",
     "The margins are shared: 0.08 V to 3.6 V when the device supply is 10 % high, 0.57 V above the threshold when it is 10 % low.",
     "The divider takes 0.8 mA from the device. Seen from the pad it is 1.4 kΩ, and with 20 pF the delay is 36 ns.",
     "1 kΩ and 2 kΩ, often used, give 3.33 V at 5 V and 3.67 V at 5.5 V: too much."], "Limit of the pad: 3.3 V + 0.3 V as for usual CMOS inputs [verify for the pads]", step=("Vin", ["4.5", "5", "5.5"]))
add("wiegand", ["wiegand"], "Wiegand output: open collector with NPN", "Are the pulses at the panel clean after 100 m of cable?",
    [[N("v5"), DN(P("V", "V5", "5")), GAP, N("pad"), DN(P("V", "Vpad", "PULSE(0 3.3 50u 10n 10n 50u 1m)")), H("R", "Rpad", "{Rpad}"), N("tx"), H("R", "Rb", "4.7k"), N("base"), DN(P("R", "Rbe", "47k"))],
     [N("d0"), UP(P("R", "Rpu", "1k"), net="v5"), DN(P("Q", "Q1", "NPN1", "base")), DN(P("C", "Cc", "10n"))]],
    ("300u", "50n"), [("vlow", "FIND v(d0) AT=95u"), ("vidle", "FIND v(d0) AT=45u"), ("trise", "TRIG v(pad) VAL=1.65 FALL=1 TARG v(d0) VAL=4 RISE=1")],
    [K("vlow", None, None, "V", "Pulse level", hi=1.0, src="1.0 V"), K("vidle", 5.0, 1, "V", "Idle level", lo=4.0, src="4.0 V"), K("trise", 1000 * 10e-9 * log(4.9 / 1.0), 8, "s", "Back to 4 V", hi=200e-6, src="shortest gap")],
    ("Voltage at the panel (V)", "us", (0, 250e-6), (0, 5.5), [("d0", "D0 at the panel", None)], [(4.0, "idle above 4 V"), (1.0, "pulse below 1 V")]), "4.7 kΩ, 47 kΩ", "Pulse on a long cable",
    ["The panel pulls the lines up to 5 V, here with 1 kΩ. The reader only pulls them low, so an open collector is right and the pad never sees 5 V.",
     "Base: (3.3 V - 0.7 V) / 4.75 kΩ = 0.55 mA. The panel needs 5 mA: a gain of 9 is enough, and the transistor has over 100.",
     "47 kΩ from base to ground keep the lines idle while the pads are released.",
     "100 m of cable have about 10 nF. The line is back at 4 V after 16 µs; the gap between pulses is at least 200 µs."], "SIA AC-01 Wiegand interface: 1.0 V, 4.0 V, pulse of 20 to 100 µs [verify]", cards=[NPN])

# ---- audio
add("i2s", ["i2s"], "I2S: direct connection at 3.3 V", "Is the bit clock clean at the module?",
    [[N("pad"), DN(P("V", "Vpad", "PULSE(0 3.3 100n 2n 2n 161n 326n)")), H("R", "Rpad", "{Rpad}"), N("bclk"), DN(P("C", "Cw", "50p"))]],
    ("1.2u", "500p"), [("vhigh", "FIND v(bclk) AT=250n"), ("trise", "TRIG v(bclk) VAL=0.33 RISE=1 TARG v(bclk) VAL=2.97 RISE=1")],
    [K("vhigh", 3.3, 1, "V", "Clock high", lo=2.31, src="0.7 x 3.3 V"), K("trise", lambda r: 2.197 * r * 50e-12, 6, "s", "Rise, 10 % to 90 %", hi=48e-9, src="15 % of the period")],
    ("Voltage at the module (V)", "ns", (0, 1.1e-6), (0, 3.6), [("bclk", "BCLK", None)], [(2.31, "read as 1 from here")]), "none", "No part needed",
    ["A 3.3 V module connects directly. The simulation shows that no resistor or buffer is needed.",
     "Pad and 50 pF (module and 30 cm of wire): 2.2 x 53 Ω x 50 pF = 5.8 ns, 9 ns with the slow pad. That is 3 % of the 326 ns period of a 3.07 MHz bit clock.",
     "With wires over 30 cm put 47 Ω at the pad against ringing: 53 + 47 Ω is about the impedance of a loose wire pair."], "Philips I2S bus specification: rise time up to 15 % of the period [verify]")
_rs = 12 + 240
_voc, _rth = 3.3 * 110 / (_rs + 110), par(_rs, 110)
add("spdif", ["spdif"], "S/PDIF on coax: level, impedance and receiver", "Is the level 0.5 V into 75 Ω, and does the receiver give a clean edge?",
    [[N("buf"), DN(P("V", "Vbuf", "PULSE(0 3.3 100n 3n 3n 159.8n 325.5n)")), H("R", "Ro", "12"), N("y"), H("R", "R1", "240"), N("m"), DN(P("R", "R2", "110")), H("C", "C1", "100n"), N("a"), H("T", "T1", "Td=50n Z0=75", "0", "0"), N("coax"), DN(P("R", "Rt", "75")), H("C", "C2", "100n"), N("in"), DN(P("R", "Rin", "10k"))],
     [N("rx"), DN(P("BV", "B1", "V=1.65*(1+tanh(V(in)*100))"))]],
    ("40u", "2n"), [("vmax", "MAX v(coax) FROM=38u TO=40u"), ("vmin", "MIN v(coax) FROM=38u TO=40u"), ("vpp", "PP v(coax) FROM=38u TO=40u"), ("rxh", "MAX v(rx) FROM=38u TO=40u")],
    [K("vpp", _voc * 75 / (75 + _rth), 4, "V", "Level on the coax, peak to peak", lo=0.4, hi=0.6, src="0.5 V ±20 %"), K("rxh", 3.3, 2, "V", "Receiver output", lo=2.31, src="0.7 x 3.3 V")],
    ("Voltage (V)", "us", (38e-6, 40e-6), (-0.6, 3.6), [("rx", "pad", None), ("coax", "coax", None)], []), "240 Ω, 110 Ω, 100 nF, 75 Ω", "0.5 V into 75 Ω",
    ["The coax wants 0.5 V peak to peak and a source of 75 Ω. A divider does both from 3.3 V.",
     "With 12 Ω in the buffer: 3.3 V x 110 / 362 = 1.00 V open, and 252 Ω parallel to 110 Ω = 77 Ω. Into 75 Ω this is 0.50 V.",
     "100 nF block a DC difference between the two devices. With 150 Ω their corner is 11 kHz, far below the 1 MHz of the slowest pulses.",
     "Receiver: 75 Ω at the end of the coax, then a comparator. It must react to 0.2 V.",
     "The same comparator reads SMPTE LTC, a slow signal of 0.5 to 4 V, and Differential Manchester."], "IEC 60958-3: 0.5 V ±20 %, 75 Ω, 0.2 V [verify, read in ST AN5073]", vec=["coax", "rx"])

# ---- USB low speed
_ued = lambda c: lambda r: 2.197 * par(r + 47, 15000) * (270e-12 + c)
add("usb_dev", ["usb_dev"], "USB low-speed device: pull-up, series resistors and edge capacitors", "Is the device detected, and are the edges inside 75 to 300 ns?",
    [SUPPLY + [GAP, N("att"), DN(P("V", "Vatt", "PULSE(0 3.3 1u 10n 10n 1 2)")), H("R", "Rp6", "{Rpad}"), N("p6"), H("R", "Rpu", "1.5k"), N("dm"), DN(P("R", "Rpd", "15k")), DN(P("C", "Ca", "420p"))],
     [N("tx"), DN(P("V", "Vtx", "PULSE(0 3.3 1u 1n 1n 666n 1.333u)")), H("R", "Rp5", "{Rpad}"), N("p5"), H("R", "Rs", "47"), N("line"), DN(P("C", "Cs", "270p")), DN(P("C", "Cl", "{Cl}")), DN(P("R", "Rl", "15k"))],
     [N("tx"), H("R", "Rp4", "{Rpad}"), N("p4"), H("R", "Rs2", "27"), N("bare"), DN(P("C", "Cl2", "{Cl}")), DN(P("R", "Rl2", "15k")), GAP,
      N("v36"), DN(P("V", "V36", "3.6")), H("R", "Rol", "1.425k"), N("low"), DN(P("R", "Rs3", "47"), P("R", "Rp3", "{Rpad}"))]],
    ("6u", "1n"), [("vatt", "FIND v(dm) AT=5.9u"), ("voh", "FIND v(line) AT=1.65u"), ("vol", "FIND v(low) AT=5u"), ("tedge", "TRIG v(line) VAL=0.33 RISE=1 TARG v(line) VAL=2.97 RISE=1"),
                   ("tbare", "TRIG v(bare) VAL=0.33 RISE=1 TARG v(bare) VAL=2.97 RISE=1")],
    [K("vatt", lambda r: 3.3 * 15000 / (16500 + r), 2, "V", "D−, device attached", lo=2.7, hi=3.6, src="2.7 to 3.6 V", step="200p"),
     K("voh", lambda r: 3.3 * 15000 / (15047 + r), 2, "V", "Data high into 15 kΩ", lo=2.8, hi=3.6, src="2.8 to 3.6 V", step="200p"),
     K("vol", lambda r: 3.6 * (47 + r) / (1472 + r), 2, "V", "Data low, 1.425 kΩ to 3.6 V", hi=0.3, src="VOL", step="200p"),
     K("tedge", _ued(200e-12), 5, "s", "Edge, 200 pF on the line", lo=75e-9, hi=300e-9, src="75 to 300 ns", step="200p"),
     K("tedge", _ued(600e-12), 5, "s", "Edge, 600 pF on the line", lo=75e-9, hi=300e-9, src="75 to 300 ns", step="600p"),
     K("tbare", lambda r: 2.197 * (27 + r) * 200e-12, 5, "s", "Edge with 27 Ω and no capacitor, 200 pF", src="not met: 75 to 300 ns", step="200p")],
    ("Voltage on the line (V)", "us", (0.9e-6, 2.4e-6), (0, 3.6), [("line", "47 Ω, 270 pF", "200p"), ("bare", "27 Ω only", "200p")], [(2.0, "read as 1 from 2 V")]), "47 Ω and 270 pF per line, 1.5 kΩ", "Edges and detection",
    ["1.5 kΩ on D− says: low-speed device. Against the 15 kΩ of the host it gives 3.3 V x 15 / 16.55 = 2.99 V; the host needs 2.7 V.",
     "It is fed from a pad, so the program can attach and detach. The pad adds 53 Ω, 3.5 % of the value, inside the 5 % of the standard. The slow pad adds 5.5 %: 1.47 kΩ 1 % stays inside at every corner.",
     "The standard asks for edges of 75 to 300 ns into 200 to 600 pF. The pad and 47 Ω with 270 pF on the line give 103 ns to 190 ns, and stay inside with the slow and the fast pad. The falling edge is up to 10 % faster than the model: 84 ns at the fast corner.",
     "27 Ω without a capacitor is too fast: 35 ns.",
     "The low level at the slow pad has 1 mV of margin. The model is on the safe side there, because a transistor has less resistance near 0 V than over the whole swing.",
     "270 pF count as part of the 450 pF that a device with a fixed cable may have, so use a cable of at most 1.5 m.",
     "This is a calculation for our pad, not a compliance test. The safe way is a transceiver such as TUSB1106 or USB1T11A with SPEED = 0, which makes the edges itself. It needs a program change: the engine then drives VPO, VMO and /OE and reads VP and VM.",
     "With a 16 mA pad (156 Ω slow) the same parts miss the low level: 0.45 V instead of 0.3 V. With a 4 mA pad only a transceiver works."],
    "USB 2.0 chapter 7: 1.5 kΩ ±5 %, 2.7 V, 2.8 V, 0.3 V, 75 to 300 ns into 200 to 600 pF [verify the 450 pF]; TI TUSB1106 data sheet for the transceiver",
    step=("Cl", ["200p", "600p"]), vec=["line", "bare"], pads=[str(RTYP), str(RSLOW), str(RFAST)])
add("usb_host", ["usb_host"], "USB low-speed host: pull-downs", "Can the host tell an empty socket from a low-speed device?",
    [SUPPLY + [GAP] + [N("g"), DN(P("V", "Vg", "PULSE(0 3.3 20u 100n 100n 1 2)"))],
     [N("dm"), DN(P("R", "Rdm", "15k")), DN(P("C", "Cm", "100p")), DN(P("I", "Ileak1", "-10u")), H("S", "Splug", "PLUG", "g", "0"), N("dev"), UP(P("R", "Rdev", "1.5k"))],
     [N("dp"), DN(P("R", "Rdp", "15k")), DN(P("C", "Cp", "100p")), DN(P("I", "Ileak2", "-10u"))]],
    ("60u", "20n"), [("vempty", "FIND v(dm) AT=19u"), ("vdm", "FIND v(dm) AT=59u"), ("vdp", "FIND v(dp) AT=59u"), ("trise", "TRIG v(g) VAL=1.65 RISE=1 TARG v(dm) VAL=2 RISE=1")],
    [K("vempty", 0.15, 3, "V", "Empty socket, 10 µA leakage", hi=0.8, src="VIL"), K("vdm", (3.3 / 1501 + 10e-6) / (1 / 1501 + 1 / 15000), 2, "V", "D− with a device", lo=2.0, src="VIH"),
     K("vdp", 0.15, 3, "V", "D+ with a device", hi=0.8, src="VIL"), K("trise", par(1500, 15000) * 100e-12 * log((3.013 - 0.15) / (3.013 - 2)), 5, "s", "Time to 2 V", hi=2.5e-6, src="connect detection")],
    ("Voltage (V)", "us", (15e-6, 40e-6), (0, 3.6), [("dm", "D−", None), ("dp", "D+", None)], [(2.0, "read as 1 from 2 V")]), "15 kΩ twice", "Detection of a device",
    ["The host has 15 kΩ to ground on both lines. With an empty socket both read 0, which also means bus reset.",
     "10 µA of pad leakage lift a line to 0.15 V, below the 0.8 V of a 0.",
     "A low-speed device pulls D− up with 1.5 kΩ: 3.3 V x 15 / 16.5 = 3.0 V, plus 14 mV of leakage. D+ stays low, so the host knows the speed.",
     "The device takes its supply from the 5 V of the socket. No pad touches 5 V.",
     "The edges need the same 47 Ω and 270 pF per line as the device. That is above the 150 pF that a host port may have **[verify]**, so a compliant host needs a transceiver."], "USB 2.0 chapter 7: 15 kΩ ±5 %, 0.8 V, 2.0 V, 2.5 µs", cards=[".model PLUG SW(Ron=1 Roff=1000Meg Vt=1.65 Vh=0.1)"])

# ---- 10BASE-T
_eth = lambda v, ro, il: v * 100 / (100 + ro + 15) * 10 ** (-il / 20)
add("eth_tx", ["eth"], "10BASE-T transmit: level at the RJ45", "Does the line driver reach 2.2 to 2.8 V on 100 Ω?",
    [[N("p"), DN(P("V", "Vp", "PULSE(0 {vcc} 100n 3n 3n 47n 100n)")), H("R", "Rp1", "{ro/2}"), N("pa"), H("R", "Rp2", "7.5"), N("a"), H("C", "C1", "1u"), N("c"), DN(P("L", "Lp", "350u"), net="d")],
     [N("n"), DN(P("V", "Vn", "PULSE(0 {vcc} 150n 3n 3n 47n 100n)")), H("R", "Rn1", "{ro/2}"), N("nb"), H("R", "Rn2", "7.5"), N("b"), H("C", "C2", "1u"), N("d"), DN(P("R", "Rc", "100Meg"))],
     [N("e"), DN(P("L", "Ls", "350u")), DN(P("R", "RL", "100")), GAP, N("line"), DN(P("BV", "B1", "V=V(e)*exp(-0.1151293*il)"))]],
    ("4u", "200p"), [("vline", "FIND v(line) AT=3.83u")],
    [K("vline", _eth(3.3, 12, 0.5), 2, "V", "Typical parts", lo=2.2, hi=2.8, src="2.2 to 2.8 V", step="0"), K("vline", _eth(3.135, 33, 1), 2, "V", "Low corner", src="not met: 2.2 V", step="-1"),
     K("vline", _eth(3.465, 6, 0), 2, "V", "High corner", src="not met: 2.8 V", step="1")],
    ("Differential voltage at the RJ45 (V)", "ns", (3.7e-6, 4e-6), (-3.4, 3.4), [("line", "high corner", "1"), ("line", "typical", "0"), ("line", "low corner", "-1")], [(2.2, "2.2 V"), (2.8, "2.8 V")]),
    "15 Ω four times, 1 µF twice", "2.5 V into 100 Ω",
    ["The two outputs of the driver and the 100 Ω of the cable form a divider: 3.3 V x 100 / (100 + 27) = 2.60 V, and 2.45 V after the loss of the transformer.",
     "15 Ω per gate put the typical level in the middle of 2.2 to 2.8 V. The corners of the driver are wider, so trim the resistors on the bench between 10 and 22 Ω. That holds for the typical part only.",
     "The next circuit has the values that stay inside at every corner.",
     "The transformer has 1:1 turns and 350 µH. At 5 MHz that is 11 kΩ, which does not load the 100 Ω.",
     "1 µF in each leg keep DC out of the transformer: with a stuck output it would draw 120 mA. The corner is 2.5 kHz.",
     "Calculation of every part: [section 8.3](#83-tx-driving-10base-t-from-33-v-cmos)."], "IEEE 802.3 clause 14: 2.2 to 2.8 V into 100 Ω",
    cards=["K1 Lp Ls 0.9999", ".param vcc=3.3+0.165*k", ".param ro=12-13.5*k+7.5*k*k", ".param il=0.5-0.5*k"], step=("k", ["-1", "0", "1"]))
_eth6 = lambda v, ro, rg, il: v * 100 / (100 + (ro + rg) / 3) * 10 ** (-il / 20)
add("eth_tx_corners", ["eth"], "10BASE-T transmit: six gates per leg and a 1 % supply", "Does the level stay inside 2.2 to 2.8 V at every corner?",
    [[N("p"), DN(P("V", "Vp", "PULSE(0 {vcc} 100n 3n 3n 47n 100n)")), H("R", "Rp1", "{ro/6}"), N("pa"), H("R", "Rp2", "{rg/6}"), N("a"), H("C", "C1", "1u"), N("c"), DN(P("L", "Lp", "350u"), net="d")],
     [N("n"), DN(P("V", "Vn", "PULSE(0 {vcc} 150n 3n 3n 47n 100n)")), H("R", "Rn1", "{ro/6}"), N("nb"), H("R", "Rn2", "{rg/6}"), N("b"), H("C", "C2", "1u"), N("d"), DN(P("R", "Rc", "100Meg"))],
     [N("e"), DN(P("L", "Ls", "350u")), DN(P("R", "RL", "100")), GAP, N("line"), DN(P("BV", "B1", "V=V(e)*exp(-0.1151293*il)"))]],
    ("4u", "200p"), [("vline", "FIND v(line) AT=3.83u")],
    [K("vline", _eth6(3.3, 12, 56, 0.5), 2, "V", "Typical parts", lo=2.2, hi=2.8, src="2.2 to 2.8 V", step="0"),
     K("vline", _eth6(3.267, 33, 56.56, 1), 2, "V", "Low corner", lo=2.2, hi=2.8, src="2.2 to 2.8 V", step="-1"),
     K("vline", _eth6(3.333, 6, 55.44, 0), 2, "V", "High corner", lo=2.2, hi=2.8, src="2.2 to 2.8 V", step="1")],
    ("Differential voltage at the RJ45 (V)", "ns", (3.7e-6, 4e-6), (-3.4, 3.4), [("line", "high corner", "1"), ("line", "typical", "0"), ("line", "low corner", "-1")], [(2.2, "2.2 V"), (2.8, "2.8 V")]),
    "56 Ω 1 % twelve times, 3.3 V ±1 %", "Inside the limits at every corner",
    ["The spread comes from the driver (6 to 33 Ω per gate) and from the supply. Six gates per leg divide the driver by six, and a regulator of ±1 % takes the supply out.",
     "Source: 2 x (12 + 56) Ω / 6 = 23 Ω. The level is 3.3 V x 100 / 123 = 2.69 V, and 2.54 V after the loss of the transformer.",
     "At the corners it is 2.24 V and 2.77 V. The margins are 40 mV and 30 mV, so use 1 % resistors.",
     "Twelve gates are three SN74LVC125A. Each gate carries about 4.5 mA.",
     "The regulator needs more than 3.3 V at its input, and the Pmod header has only 3.3 V. Feed it from 5 V."],
    "IEEE 802.3 clause 14: 2.2 to 2.8 V into 100 Ω; TI SN74LVC125A data sheet: at 24 mA and 3.0 V a low of 0.55 V and a high of 2.2 V",
    cards=["K1 Lp Ls 0.9999", ".param vcc=3.3+0.033*k", ".param ro=12-13.5*k+7.5*k*k", ".param rg=56-0.56*k", ".param il=0.5-0.5*k"], step=("k", ["-1", "0", "1"]))
add("eth_pulldown", ["eth"], "10BASE-T transmit: pull-down and Schmitt buffer at the driver inputs", "How fast does a pulse end when Cleo releases the pins, and is the edge at U1 fast enough?",
    [[N("g"), DN(P("V", "Vg", "PULSE(3.3 0 200n 1n 1n 1 2)")), GAP] + SUPPLY + [GAP, N("ref"), DN(P("V", "Vref", "2.8"))],
     [N("x"), UP(P("S", "Sx", "OD", "g", "0")), DN(P("R", "R10", "1k")), DN(P("C", "Cx", "30p")), GAP,
      N("y"), UP(P("S", "Su", "SCHMITT", "x", "0")), DN(P("S", "Sd", "SCHMITT", "ref", "x")), DN(P("C", "Cy", "15p"))]],
    ("1u", "100p"), [("tend", "TRIG v(g) VAL=1.65 FALL=1 TARG v(y) VAL=1.4 FALL=1"), ("tin", "TRIG v(x) VAL=2 FALL=1 TARG v(x) VAL=0.8 FALL=1"), ("tout", "TRIG v(y) VAL=2 FALL=1 TARG v(y) VAL=0.8 FALL=1"), ("vhigh", "FIND v(x) AT=190n")],
    [K("tend", lambda r: 1000 * 30e-12 * log(3300 / (1000 + r) / 0.89), 5, "s", "End of the pulse late by", hi=50e-9, src="our limit: half a link pulse"),
     K("tout", 25 * 15e-12 * log(2.5), 15, "s", "Edge at U1 behind the Schmitt buffer, 2 V to 0.8 V", hi=9.6e-9, src="8 ns/V"),
     K("tin", 1000 * 30e-12 * log(2.5), 5, "s", "The same edge without the buffer", src="not met: 9.6 ns"),
     K("vhigh", lambda r: 3300 / (1000 + r), 2, "V", "High level at the buffer", lo=1.92, src="highest rising threshold")],
    ("Voltage (V)", "ns", (100e-9, 400e-9), (0, 3.6), [("x", "pin with 1 kΩ", None), ("y", "input of U1", None)], [(0.89, "the buffer switches at 0.89 V at the latest")]), "1 kΩ twice, SN74LVC1G17 twice", "End of a link pulse",
    ["The program releases both pins at the end of a pulse, and the pull-down has to finish it.",
     "1 kΩ and 30 pF fall slowly: 23 ns per volt. The inputs of U1 allow 8 ns per volt, a slower edge can make extra pulses.",
     "One SN74LVC1G17 per leg (U4, U5) sits between the pull-down and U1. Its input has hysteresis, and its output makes a clean edge.",
     "A link pulse lasts 100 ns. The buffer switches between 1.2 and 0.89 V, so the pulse ends at most 38 ns late.",
     "The pad gives 3.1 mA into 1 kΩ, and the level stays above 3.0 V. 470 Ω works too with this pad: 6.3 mA, and the pulse ends 17 ns late.", "More: [section 8.3.5](#835-pull-downs-on-txp-and-txn)."],
    "IEEE 802.3 clause 14: link pulse of about 100 ns; TI data sheets: SN74LVC125A 8 ns/V, SN74LVC1G17 thresholds 0.89 to 1.92 V at 3 V",
    cards=[OD, ".model SCHMITT SW(Ron=25 Roff=10Meg Vt=1.4 Vh=0.51)"])
_a = 1 / 1000 + 1 / 13000
_b = 1 / 1000 + 1 / 5110 + 1 / 41200


def _th(vout, vb=1.65):
    # differential input where both comparator inputs are equal
    f = lambda vd: ((vb + vd / 2) / 1000 + vout / 13000) / _a - ((vb - vd / 2) / 1000 + 3.3 / 5110) / _b
    return -f(0) / (f(1) - f(0))


add("eth_rx", ["eth"], "10BASE-T receive: comparator window", "At which levels does the output switch?",
    [SUPPLY + [GAP, N("vb"), DN(P("V", "Vb", "1.65")), GAP, N("half"), DN(P("V", "Vs", "PWL(0 -0.5 100u 0.5 200u -0.5)"))],
     [N("rdp"), DN(P("E", "Ep", "1", "half", "0"), net="vb"), H("R", "Rinp", "1k"), N("inp"), H("R", "Rf", "13k"), N("out"), DN(P("C", "Co", "10p")), H("R", "Ro", "50"), N("co"), DN(P("BV", "B1", "V=1.65*(1+tanh((V(inp)-V(inn))*500))")), GAP, N("out"), H("R", "Rd", "33"), N("rxd"), DN(P("C", "Cd", "15p"))],
     [N("rdn"), DN(P("E", "En", "-1", "half", "0"), net="vb"), H("R", "Rinn", "1k"), N("inn"), UP(P("R", "Ra", "5.11k")), DN(P("R", "Rb", "41.2k"))],
     [N("diff"), DN(P("BV", "B2", "V=V(rdp)-V(rdn)"))]],
    ("200u", "20n"), [("vrise", "FIND v(diff) WHEN v(rxd)=1.65 RISE=1"), ("vfall", "FIND v(diff) WHEN v(rxd)=1.65 FALL=1")],
    [K("vrise", _th(0), 3, "V", "RXD goes high at", lo=0.3, hi=0.585, src="0.3 V is noise, 0.585 V is a signal"), K("vfall", _th(3.3), 6, "V", "RXD goes low at", lo=0.05, src="our limit: idle is 0 V ± 50 mV")],
    ("Voltage (V)", "us", (0, 200e-6), (-1.2, 3.6), [("rxd", "RXD", None), ("diff", "input from the cable", None)], [(0.4, "rises at 0.40 V"), (0.13, "falls at 0.13 V")]), "1 kΩ, 13 kΩ, 5.11 kΩ, 41.2 kΩ", "Noise out, weak signals in",
    ["The receiver must ignore 0.3 V and accept 0.585 V. The threshold for a rising signal lies between them, at 0.40 V.",
     "13 kΩ from the output back to the input give a window of 0.27 V, so noise at the threshold makes no extra edges.",
     "5.11 kΩ to 3.3 V and 41.2 kΩ to ground shift the window up. Both thresholds are above 0 V, so a quiet cable always reads as 0.",
     "2 x 49.9 Ω end the cable with 100 Ω.", "Equations and table: [section 8.4.4](#844-threshold-calculation)."], "IEEE 802.3 clause 14: 585 mV; 300 mV from the Intel 82555 data sheet", cards=[GEAR])
