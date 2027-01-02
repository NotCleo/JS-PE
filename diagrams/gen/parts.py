# External parts per protocol: one source for the table in docs/18_wiring.md 5, the schematics and the wiring guides.
# line = (Cleo pin or None, signal, [items], partner pin or None); items from Cleo towards the partner:
#   PU(value) pull-up to 3.3 V, PU5(value) pull-up to 5 V behind the middle block, PD(value) pull-down, CG(value) capacitor to GND, R(value) series, X(value) between this line and the next one,
#   M(left pin, right pin) through the middle block (None: no pin on that side)
# mid / far = [(title, [subtitle], supply, first line, last line)]; nognd: partners without a ground wire; oe: enable pin of the middle block, tied to GND; values only where pins.md, 18_wiring.md or a program
# header states them, or the maintainer gave them (CAN termination).


def PU(v="pull-up"): return ("pu", v)
def PU5(v): return ("pu5", v)
def CG(v): return ("cg", v)
def PD(v="pull-down"): return ("pd", v)
def R(v): return ("r", v)
def X(v): return ("x", v)
def M(a, b): return ("m", a, b)


V3, V5 = "3.3 V", "5 V"


def row(key, proto, parts, lines, mid=(), far=(), note="", cap=None, nognd=(), oe=None):
    return dict(key=key, proto=proto, parts=parts, lines=lines, mid=list(mid), far=list(far), note=note, cap=cap, nognd=nognd, oe=oe)


ROWS = [
    row("i2c", "I2C, SMBus", "2 pull-ups to 3.3 V: 4.7 kΩ (400 kHz up to 75 pF), 2.2 kΩ (400 kHz up to 161 pF) or 1 kΩ (1 MHz up to 142 pF)",
        [("uio[6]", "SCL", [PU("4.7 kΩ")], "SCL"), ("uio[5]", "SDA", [PU("4.7 kΩ")], "SDA")],
        far=[("I2C device", ["or controller"], V3, 0, 1)], note="2.2 kΩ for long wires, 1 kΩ for 1 MHz"),
    row("spi_cs", "SPI with four chip selects (`NCS=4`)", "4.7 kΩ pull-up on each CS line",
        [("uio[3]", "SCK", [], "SCK"), ("uio[1]", "MOSI", [], "MOSI"), ("uio[2]", "MISO", [], "MISO"),
         ("uio[0]", "CS0", [PU("4.7 kΩ")], "CS0"), ("uio[4]", "CS1", [PU("4.7 kΩ")], "CS1"),
         ("uio[5]", "CS2", [PU("4.7 kΩ")], "CS2"), ("uio[6]", "CS3", [PU("4.7 kΩ")], "CS3")],
        far=[("Four SPI devices", ["one per CS"], V3, 0, 6)], note="One CS: a pull-up on uio[0] when programs are changed at run time"),
    row("qspi", "Quad SPI flash", "Pull-ups on IO2 and IO3",
        [("uio[3]", "SCK", [], "CLK"), ("uio[0]", "CS", [], "/CS"), ("uio[1]", "IO0", [], "IO0"), ("uio[2]", "IO1", [], "IO1"),
         ("uio[4]", "IO2", [PU()], "IO2"), ("uio[5]", "IO3", [PU()], "IO3")],
        far=[("Quad SPI flash", ["3.3 V part"], V3, 0, 5)]),
    row("sd", "SD card (SPI mode)", "3.3 V card socket, pull-up on MISO",
        [("uio[3]", "SCK", [], "CLK"), ("uio[0]", "CS", [], "CS"), ("uio[1]", "MOSI", [], "DI"), ("uio[2]", "MISO", [PU()], "DO")],
        far=[("SD card socket", ["3.3 V card"], V3, 0, 3)]),
    row("rs485", "RS-485, Modbus RTU, DMX512, PROFIBUS", "3.3 V RS-485 transceiver, DE and /RE both on `uo_out[1]`",
        [("uo_out[0]", "TXD", [M("DI", "A")], "A"), ("uo_out[1]", "DE", [M("DE, /RE", "B")], "B"), ("ui_in[7]", "RXD", [M("RO", None)], None)],
        mid=[("RS-485 transceiver", ["3.3 V part"], V3, 0, 2)], far=[("RS-485 bus", ["Modbus, DMX512"], None, 0, 1)]),
    row("rs232", "RS-232", "RS-232 level transceiver",
        [("uo_out[0]", "TXD", [M("T in", "T out")], "RXD"), ("ui_in[7]", "RXD", [M("R out", "R in")], "TXD")],
        mid=[("RS-232 transceiver", ["3.3 V logic side"], V3, 0, 1)], far=[("RS-232 device", ["DB-9"], None, 0, 1)]),
    row("lin", "LIN", "LIN transceiver with 3.3 V logic, 12 V bus supply",
        [("uo_out[0]", "TXD", [M("TXD", "LIN")], "LIN"), ("ui_in[7]", "RXD", [M("RXD", None)], None)],
        mid=[("LIN transceiver", ["3.3 V logic"], "12 V", 0, 1)], far=[("LIN bus", ["12 V"], None, 0, 0)]),
    row("midi", "MIDI", "Current-loop driver (OUT), opto-isolator (IN)",
        [("uo_out[0]", "TXD", [M("IN", "OUT")], "MIDI OUT"), ("ui_in[7]", "RXD", [M("OUT", "IN")], "MIDI IN")],
        mid=[("Loop driver", ["current loop"], V3, 0, 0), ("Opto-isolator", [], V3, 1, 1)], far=[("MIDI sockets", [], None, 0, 1)]),
    row("irda", "IrDA SIR", "SIR transceiver (LED driver and receiver)",
        [("uo_out[0]", "TXD", [M("TXD", None)], None), ("ui_in[7]", "RXD", [M("RXD", None)], None)],
        mid=[("SIR transceiver", ["infrared LED", "and receiver"], V3, 0, 1)]),
    row("hd", "Single-wire UART, UPDI, SDI-12", "Pull-up on the wire; SDI-12: 5 V translator that follows the pad direction",
        [("uio[4]", "DATA", [PU()], "DATA")], far=[("Single-wire device", ["3.3 V, UPDI"], V3, 0, 0)], note="SDI-12: put a direction-following 5 V translator in the wire"),
    row("iso7816", "ISO 7816 smart card", "Card socket, pull-up on I/O, 3 V card supply",
        [("uio[4]", "I/O", [PU()], "I/O")], far=[("Card socket", ["CLK, RST: RP2350"], "3 V", 0, 0)], note="CLK and RST come from RP2350 GPIOs"),
    row("can", "CAN with a transceiver (`XCVR=1`)", "3.3 V CAN transceiver (not a 5 V-only part), 10 kΩ pull-up on TXD, 120 Ω termination at each end of the bus",
        [("uio[4]", "TXD", [PU("10 kΩ"), M("TXD", "CANH"), X("120 Ω")], "CANH"), ("ui_in[6]", "RXD", [M("RXD", "CANL")], "CANL")],
        mid=[("CAN transceiver", ["3.3 V part"], V3, 0, 1)], far=[("CAN bus", ["other end: 120 Ω"], None, 0, 1)],
        note="The transceiver must be a 3.3 V part, not a 5 V-only one"),
    row("can_bench", "CAN bench bus, no transceiver", "1 pull-up, 2.2 kΩ to 3.3 V",
        [("uio[4]", "bus", [PU("2.2 kΩ")], "bus")], far=[("CAN node", ["open drain,", "e.g. the RP2350"], V3, 0, 0)]),
    row("j1850", "SAE J1850 (VPW, PWM)", "J1850 bus transceiver",
        [("uo_out[6]", "TXD", [M("TXD", "BUS +")], "BUS +"), ("ui_in[6]", "RXD", [M("RXD", "BUS −")], "BUS −")],
        mid=[("J1850 transceiver", ["VPW: BUS + only"], None, 0, 1)], far=[("Vehicle bus", [], None, 0, 1)]),
    row("ws2812", "WS2812, SK6812 strip at 5 V", "74AHCT1G125 buffer (OE to GND), 330 Ω series resistor, 5 V supply with ≥ 470 µF",
        [("uo_out[2]", "DOUT", [M("A", "Y"), R("330 Ω")], "DIN")],
        mid=[("74AHCT1G125", ["3.3 V in, 5 V out"], V5, 0, 0)], far=[("LED strip", ["WS2812B"], V5, 0, 0)], cap="≥ 470 µF", oe="OE"),
    row("buf5", "APA102, servo, PPM, DShot, SENT output at 5 V", "74AHCT buffer, 5 V supply",
        [("uo_out[6]", "CKI", [M("1A", "1Y")], "CI"), ("uo_out[7]", "DI", [M("2A", "2Y")], "DI")],
        mid=[("74AHCT buffer", ["3.3 V in, 5 V out"], V5, 0, 1)], far=[("APA102 strip", [], V5, 0, 1)], note="Servo, PPM, DShot, SENT: uo_out[6] only"),
    row("onewire", "1-Wire, DHT22", "4.7 kΩ pull-up to 3.3 V",
        [("uio[4]", "DQ", [PU("4.7 kΩ")], "DQ")], far=[("1-Wire sensor", ["or DHT22"], V3, 0, 0)]),
    row("cec", "HDMI-CEC", "27 kΩ pull-up to 3.3 V, series protection, HDMI connector",
        [("uio[4]", "CEC", [PU("27 kΩ"), R("protection")], "CEC")], far=[("HDMI connector", ["breakout"], None, 0, 0)]),
    row("ps2", "PS/2", "One BSS138 level shifter per line (CLK, DATA): gate to 3.3 V, 10 kΩ to 3.3 V on the pad side, 10 kΩ to 5 V on the device side if the device has none",
        [("uio[6]", "CLK", [PU("10 kΩ"), M("S1", "D1"), PU5("10 kΩ")], "CLK"), ("uio[5]", "DATA", [PU("10 kΩ"), M("S2", "D2"), PU5("10 kΩ")], "DATA")],
        mid=[("2 x BSS138", ["gates to 3.3 V"], V3, 0, 1)], far=[("Keyboard or mouse", ["PS/2 socket"], V5, 0, 1)],
        note="Leave out the 10 kΩ to 5 V if the device has its own pull-ups"),
    row("od_one", "TM1637 display, SWIM", "Pull-up to 3.3 V on the data wire (DIO, SWIM)",
        [("uo_out[6]", "CLK", [], "CLK"), ("uio[4]", "DIO", [PU()], "DIO")], far=[("TM1637 module", [], V3, 0, 1)], note="SWIM: the one wire on uio[4], no CLK"),
    row("swd", "SWD", "Pull-up on SWDIO",
        [("uio[3]", "SWCLK", [], "SWCLK"), ("uio[1]", "SWDIO", [PU()], "SWDIO")], far=[("Debug target", ["3.3 V"], V3, 0, 1)]),
    row("mdio", "MDIO", "1.5 kΩ pull-up on MDIO",
        [("uio[4]", "MDC", [], "MDC"), ("uio[5]", "MDIO", [PU("1.5 kΩ")], "MDIO")], far=[("Ethernet PHY", ["or MDIO station"], V3, 0, 1)]),
    row("mii", "MII transmit, 10 Mbit/s", "MII PHY chip, pull-down on TX_EN",
        [("uio[0]", "TXD0", [], "TXD0"), ("uio[1]", "TXD1", [], "TXD1"), ("uio[2]", "TXD2", [], "TXD2"), ("uio[3]", "TXD3", [], "TXD3"),
         ("uio[6]", "TX_EN", [PD()], "TX_EN"), ("uio[7]", "TX_CLK", [], "TX_CLK")], far=[("MII PHY chip", [], V3, 0, 5)]),
    row("lpc", "LPC bus, SEGA Maple", "15 kΩ pull-ups on LAD[3:0]; Maple: on both lines",
        [("uio[0]", "LAD0", [PU("15 kΩ")], "LAD0"), ("uio[1]", "LAD1", [PU("15 kΩ")], "LAD1"), ("uio[2]", "LAD2", [PU("15 kΩ")], "LAD2"), ("uio[3]", "LAD3", [PU("15 kΩ")], "LAD3"),
         ("uio[4]", "LCLK", [], "LCLK"), ("uio[5]", "LFRAME#", [], "LFRAME#")], far=[("LPC device", ["3.3 V"], V3, 0, 5)], note="Maple: uio[6] and uio[7], a pull-up on each"),
    row("ir", "Infrared remote control", "Transmit: IR LED with a transistor driver; receive: 3.3 V demodulating receiver module (36 to 40 kHz)",
        [("uo_out[6]", "TX", [M("IN", "LED")], "LED"), ("ui_in[6]", "RX", [], "OUT")],
        mid=[("Transistor driver", ["base and LED resistors"], V3, 0, 0)], far=[("IR LED", [], V3, 0, 0), ("IR receiver", ["36 to 40 kHz"], V3, 1, 1)], nognd=(0,)),
    row("div5", "HC-SR04, HX711, SENT, Wiegand input from 5 V parts", "Divider or level shifter on every 5 V input",
        [("uo_out[6]", "TRIG", [], "TRIG"), ("ui_in[6]", "ECHO", [PD("R2"), R("R1")], "ECHO")], far=[("HC-SR04", ["5 V module"], V5, 0, 1)],
        note="Choose R1 and R2 for at most 3.3 V at ui_in[6]"),
    row("wiegand", "Wiegand output to a 5 V panel", "Open-collector buffer on D0 and D1",
        [("uo_out[6]", "D0", [M("1A", "1Y")], "D0"), ("uo_out[7]", "D1", [M("2A", "2Y")], "D1")],
        mid=[("Open-collector buffer", [], V3, 0, 1)], far=[("Wiegand panel", ["pulls up to 5 V"], None, 0, 1)]),
    row("dali", "DALI", "Opto-isolated DALI interface, bus power supply (16 V: never on a pad)",
        [("uo_out[6]", "TX", [M("TX", "DA +")], "DA +"), ("ui_in[6]", "RX", [M("RX", "DA −")], "DA −")],
        mid=[("DALI interface", ["opto-isolated"], V3, 0, 1)], far=[("DALI bus", ["with its supply"], None, 0, 1)], nognd=(0,)),
    row("psi5", "PSI5", "Sensor side: current-loop transmitter and sync-pulse comparator; ECU side: current comparator",
        [("uo_out[6]", "DATA", [M("IN", "loop +")], "loop +"), ("ui_in[6]", "SYNC", [M("sync", "loop −")], "loop −")],
        mid=[("Current-loop sender", ["and pulse comparator"], V3, 0, 1)], far=[("PSI5 ECU", ["feeds the loop"], None, 0, 1)], nognd=(0,)),
    row("i2s", "I2S", "3.3 V I2S DAC or ADC module",
        [("uo_out[6]", "BCLK", [], "BCLK"), ("uo_out[7]", "WS", [], "WS"), ("uo_out[3]", "SD", [], "DIN"), ("ui_in[6]", "SDIN", [], "DOUT")],
        far=[("I2S DAC / ADC", ["3.3 V module"], V3, 0, 3)]),
    row("spdif", "S/PDIF, SMPTE LTC, Differential Manchester", "Line driver and line receiver (coax, optical or transformer; LTC: level shifter and comparator)",
        [("uo_out[6]", "OUT", [M("IN", "OUT")], "IN"), ("ui_in[6]", "IN", [M("OUT", "IN")], "OUT")],
        mid=[("Line driver", ["coax or optical"], V3, 0, 0), ("Line receiver", ["coax or optical"], V3, 1, 1)], far=[("Audio equipment", [], None, 0, 1)]),
    row("rs422", "SSI and BiSS-C encoders, IRIG-B", "RS-422 driver and receiver",
        [("uo_out[6]", "MA", [M("D", "Y")], "MA +"), (None, "", [M(None, "Z")], "MA −"), ("ui_in[6]", "SLO", [M("R", "A")], "SLO +"), (None, "", [M(None, "B")], "SLO −")],
        mid=[("RS-422 driver", [], V3, 0, 1), ("RS-422 receiver", [], V3, 2, 3)], far=[("Encoder", ["own supply"], None, 0, 3)]),
    row("spw", "SpaceWire", "LVDS drivers and receivers",
        [("uo_out[6]", "D out", [M("1A", "D ±")], "Dout ±"), ("uo_out[7]", "S out", [M("2A", "S ±")], "Sout ±"),
         ("ui_in[6]", "D in", [M("1R", "D ±")], "Din ±"), ("ui_in[5]", "S in", [M("2R", "S ±")], "Sin ±")],
        mid=[("LVDS drivers", [], V3, 0, 1), ("LVDS receivers", [], V3, 2, 3)], far=[("SpaceWire node", ["± = one pair"], None, 0, 3)]),
    row("rfid", "EM4100 RFID, Qi backchannel", "Sender: load-modulation switch and coil; receiver: coil, envelope detector and comparator",
        [("uo_out[6]", "TX", [M("gate", "coil")], "coil"), ("ui_in[5]", "RX", [M("OUT", "coil")], "coil")],
        mid=[("Load modulator", ["switch"], None, 0, 0), ("Envelope detector", ["and comparator"], V3, 1, 1)], far=[("Tag side coil", [], None, 0, 0), ("Reader side coil", [], None, 1, 1)], nognd=(0, 1)),
    row("usb_dev", "USB low speed, device", "Per line 47 Ω in series and 270 pF to GND, 1.5 kΩ from `uio[6]` to D−, micro-USB connector; for a compliant device a low-speed transceiver (TUSB1106, USB1T11A) and a changed program",
        [("uio[4]", "D+", [R("47 Ω"), CG("270 pF")], "D+"), ("uio[5]", "D−", [X("1.5 kΩ"), R("47 Ω"), CG("270 pF")], "D−"), ("uio[6]", "attach", [], None)],
        far=[("micro-USB", ["VBUS not connected"], None, 0, 1)], note="uio[6] = 1: attached; released: detached"),
    row("usb_host", "USB low speed, host", "2 pull-downs 15 kΩ, 5 V on VBUS, USB connector",
        [("uio[4]", "D+", [PD("15 kΩ")], "D+"), ("uio[5]", "D−", [PD("15 kΩ")], "D−")], far=[("USB socket", ["low-speed device"], V5, 0, 1)]),
    row("eth", "10BASE-T Ethernet", "Pmod with 1 kΩ pull-downs, a Schmitt buffer per leg, line driver, comparator with hysteresis, RJ45 with magnetics; designed, not built",
        [("uio[0]", "TXP", [], "TXP"), ("uio[1]", "TXN", [], "TXN"), ("uio[2]", "RXD", [], "RXD")],
        far=[("10BASE-T Pmod", ["driver, comparator,", "RJ45 with magnetics"], V3, 0, 2)]),
]

# row of docs/18_wiring.md 6 (pins by header) that every pin of the drawing must be in, and the program the pins come from
REF = {
    "i2c": ("I2C, SMBus", "i2c_ctrl.s"), "spi_cs": ("SPI", "spi_ctrl.s"), "qspi": ("Quad SPI flash", "qspi_smp.s"), "sd": ("SPI", "sd_spi.s"),
    "rs485": ("RS-485, Modbus RTU, DMX512", "uart_tx.s"), "rs232": ("UART (+ RTS/CTS)", "uart_tx.s"), "lin": ("LIN, MIDI, IrDA SIR", "lin_resp.s"),
    "midi": ("LIN, MIDI, IrDA SIR", "uart_tx.s"), "irda": ("LIN, MIDI, IrDA SIR", "irda_tx.s"), "hd": ("Single-wire UART, ISO 7816", "uart_hd.s"),
    "iso7816": ("Single-wire UART, ISO 7816", "uart_hd.s"), "can": ("CAN with a transceiver (`XCVR=1`)", "can.s"), "can_bench": ("CAN, no transceiver", "can.s"),
    "j1850": ("SAE J1850", "j1850_vpw.s"), "ws2812": ("WS2812", "ws2812.s"), "buf5": ("APA102", "apa102.s"), "onewire": ("1-Wire, DHT22, HDMI-CEC", "onewire.s"),
    "cec": ("1-Wire, DHT22, HDMI-CEC", "cec_init.s"), "ps2": ("PS/2", "ps2_host.s"), "od_one": ("TM1637, SWIM", "tm1637.s"), "swd": ("SWD", "swd_host.s"),
    "mdio": ("MDIO", "mdio_ctrl.s"), "mii": ("MII transmit", "mii_tx.s"), "lpc": ("LPC", "lpc.s"), "ir": ("Infrared, SENT", "nec.s"),
    "div5": ("HC-SR04", "hcsr04.s"), "wiegand": ("Wiegand", "wiegand_tx.s"), "dali": ("DALI", "dali.s"), "psi5": ("PSI5", "psi5_tx.s"), "i2s": ("I2S", "i2s.s"),
    "spdif": ("S/PDIF, SMPTE LTC, Differential Manchester", "spdif_tx.s"), "rs422": ("SSI, BiSS-C", "ssi.s"), "spw": ("SpaceWire", "spw_tx.s"),
    "rfid": ("EM4100, Qi", "em4100.s"), "usb_dev": ("USB low speed", "usb_ls.s"), "usb_host": ("USB low speed", "usb_hc.s"), "eth": ("10BASE-T (Pmod, not built)", "eth_tx.s"),
}
USE_REF = {"uo_out[0]": "UART (+ RTS/CTS)", "ui_in[7]": "UART (+ RTS/CTS)", "uio[0]": "SPI", "uio[1]": "SPI", "uio[2]": "SPI", "uio[3]": "SPI",
           "uio[5]": "I2C, SMBus", "uio[6]": "I2C, SMBus"}

# the two uses the competition describes: wiring guides only
USES = [
    row("use_sensor", "Sensor-driver bench: Cleo as the I2C sensor", "", [("uio[6]", "SCL", [PU("4.7 kΩ")], "SCL"), ("uio[5]", "SDA", [PU("4.7 kΩ")], "SDA")],
        far=[("Controller under test", ["MCU board with", "the sensor driver"], None, 0, 1)], note="The controller has its own supply; only GND is shared"),
    row("use_reload", "Controller in a system: UART, SPI and I2C devices", "",
        [("uo_out[0]", "TXD", [], "RXD"), ("ui_in[7]", "RXD", [], "TXD"),
         ("uio[3]", "SCK", [], "SCK"), ("uio[0]", "CS", [PU()], "CS"), ("uio[1]", "MOSI", [], "MOSI"), ("uio[2]", "MISO", [], "MISO"),
         ("uio[6]", "SCL", [PU("4.7 kΩ")], "SCL"), ("uio[5]", "SDA", [PU("4.7 kΩ")], "SDA")],
        far=[("UART device", [], V3, 0, 1), ("SPI device", [], V3, 2, 5), ("I2C device", [], V3, 6, 7)],
        note="All three stay wired; the RP2350 loads the program for the one in use"),
]


def pmod(pin):
    # "uio[6]" -> (header, Pmod pin): bits 0-3 on pins 1-4, 4-7 on pins 7-10 (tt-demo-pcb J14, J15, J16)
    bus, k = pin[:-1].split("[")
    k = int(k)
    return {"ui_in": "INPUT", "uio": "BIDIR", "uo_out": "OUTPUT"}[bus], k + 1 if k < 4 else k + 3


def table():
    return ["| Protocol | External parts needed |", "|---|---|"] + ["| %s | %s |" % (r["proto"], r["parts"]) for r in ROWS]


if __name__ == "__main__":
    print("\n".join(table()))
