from dg import D
from build import save


def ethernet():
    # RTL: src/jspe_eth_*.v, jspe_feed.v, jspe_link.v; program: eth_tx.s; host: host/eth.py (etx_send, erx_cfg, erx_recv)
    d = D(1096, "10BASE-T on Cleo: transmit is a program, receive has dedicated RTL",
          "Host, host link, memory, feeder and one engine for transmit; four receive modules; analog Pmod, not built")
    d.container(136, 34, 632, 546, "", dashed=False)
    d.text(152, 55, "Cleo", 13, bold=True, color="text")
    d.text(190, 55, "clk = 40 MHz for 10BASE-T; simulation only")
    d.container(784, 34, 170, 546, "Pmod", role="board", sub="analog, not built")
    d.container(164, 366, 326, 198, "", role="board")
    d.text(480, 385, "Dedicated 10BASE-T receiver", 12.5, anchor="end", bold=True, color="text")

    d.box(12, 232, 98, 80, "RP2350", ["host/eth.py"], role="host")
    d.box(172, 84, 130, 60, "Flags", ["jspe_sig"], role="cleo")
    d.box(172, 232, 130, 80, "Host link", ["jspe_link", "registers"], role="cleo")
    d.box(344, 84, 130, 66, "Feeder", ["jspe_feed", "generic"], role="cleo")
    d.box(344, 232, 130, 80, "SRAM 512 x 16", ["TX frame buffer", "RX slot ring"], role="mem")
    d.box(526, 74, 120, 86, "Engine E0", ["runs eth_tx.s", "Manchester,", "link pulses"], role="test")
    d.box(690, 72, 66, 44, "TXP", ["uio[0]"], role="host", tsize=12, ssize=11, rx=6)
    d.box(690, 120, 66, 44, "TXN", ["uio[1]"], role="host", tsize=12, ssize=11, rx=6)
    d.box(690, 444, 66, 44, "RXD", ["uio[2]"], role="host", tsize=12, ssize=11, rx=6)
    d.box(172, 402, 130, 66, "Frame writer", ["jspe_eth_rx", "bytes, status"], role="hip")
    d.box(172, 504, 130, 50, "CRC-32 check", ["jspe_eth_crc"], role="hip")
    d.box(344, 402, 130, 66, "Clock recovery", ["jspe_eth_dpll x2", "squelch, SFD"], role="hip")
    d.box(526, 394, 120, 50, "Edge sampler", ["jspe_eth_smp"], role="hip")
    d.box(526, 490, 120, 50, "Input sync", ["jspe_pins"], role="cleo")
    d.box(802, 76, 132, 84, "TX network", ["line driver,", "resistors"], role="ext", dashed=True)
    d.box(802, 232, 132, 80, "RJ45", ["with magnetics"], role="ext", dashed=True)
    d.box(802, 436, 132, 60, "RX line receiver", ["comparator"], role="ext", dashed=True)
    d.box(990, 232, 94, 80, "Link partner", ["10BASE-T"], role="host", tsize=13)

    # transmit
    d.arrow([(110, 252), (170, 252)], "out", badges=[(1, 0, "up", 0.2)])
    d.arrow([(302, 252), (342, 252)], "mem", badges=[(2, 0, "up", 0.45)])
    d.arrow([(272, 232), (272, 194), (374, 194), (374, 152)], "ctl", badges=[(3, 1, "on", 0.4)])
    d.arrow([(440, 232), (440, 152)], "mem", badges=[(4, 0, "right", 0.5)])
    d.arrow([(474, 117), (524, 117)], "out", badges=[(5, 0, "up", 0.45)])
    d.arrow([(646, 94), (688, 94)], "ret", badges=[(6, 0, "up", 0.42)])
    d.arrow([(646, 142), (688, 142)], "ret", badges=[(6, 0, "down", 0.42)])
    d.arrow([(756, 94), (800, 94)], "ret", badges=[(7, 0, "up", 0.42)])
    d.arrow([(756, 142), (800, 142)], "ret", badges=[(7, 0, "down", 0.42)])
    d.arrow([(868, 160), (868, 230)], "ret", badges=[(8, 0, "right", 0.5)])
    d.arrow([(934, 252), (988, 252)], "ret", badges=[(9, 0, "up", 0.55)])
    d.arrow([(344, 114), (304, 114)], "ctl", badges=[(10, 0, "up", 0.45)])
    # receive
    d.arrow([(212, 312), (212, 400)], "ctl", badges=[(11, 0, "on", 0.3)])
    d.arrow([(990, 292), (936, 292)], "ret", badges=[(12, 0, "down", 0.45)])
    d.arrow([(868, 312), (868, 434)], "ret", badges=[(13, 0, "right", 0.5)])
    d.arrow([(802, 466), (758, 466)], "ret", badges=[(14, 0, "up", 0.36)])
    d.arrow([(723, 444), (723, 419), (648, 419)], "ret", badges=[(15, 1, "up", 0.5)])
    d.arrow([(723, 488), (723, 515), (648, 515)], "ret", badges=[(16, 1, "down", 0.5)])
    d.arrow([(526, 419), (476, 419)], "ret", badges=[(17, 0, "up", 0.3)])
    d.arrow([(526, 515), (508, 515), (508, 450), (476, 450)], "ret", badges=[(18, 1, "on", 0.45)])
    d.arrow([(344, 435), (304, 435)], "out", badges=[(19, 0, "up", 0.42)])
    d.arrow([(409, 468), (409, 529), (304, 529)], "out", badges=[(20, 0, "on", 0.6)])
    d.arrow([(237, 504), (237, 470)], "ctl", badges=[(21, 0, "right", 0.5)])
    d.arrow([(276, 402), (276, 342), (409, 342), (409, 314)], "mem", badges=[(22, 1, "on", 0.45)])
    d.arrow([(172, 435), (152, 435), (152, 114), (170, 114)], "ctl", badges=[(23, 1, "on", 0.22)])
    d.arrow([(212, 144), (212, 230)], "ctl", badges=[(24, 0, "on", 0.45)])
    d.arrow([(344, 292), (304, 292)], "mem", badges=[(25, 0, "down", 0.42)])
    d.arrow([(172, 292), (112, 292)], "out", badges=[(26, 0, "down", 0.78)])

    d.legend(608, [("ret", "Line signal"), ("out", "Data"), ("ctl", "Control, flags"), ("mem", "Memory"), ("badge", "Step"),
                   ("role:hip", "RTL only for 10BASE-T"), ("role:cleo", "Generic RTL"), ("role:test", "Program"),
                   ("role:ext", "Pmod, not built")], gap=20)
    d.steps(654, [
        ("TX: a program", [
            (1, "RP2350 → Host link", "etx_send builds the frame: preamble, SFD, addresses, payload and FCS (the CRC-32; crc32.s can also compute it on an engine)"),
            (2, "Host link → SRAM", "The frame goes into the TX frame buffer"),
            (3, "Host link → Feeder", "Start address, length and target engine: registers FADDR, FLEN, FEED"),
            (4, "SRAM → Feeder", "One read per 16-bit word, in memory slots nobody else uses"),
            (5, "Feeder → Engine E0", "Bytes into the engine's input FIFO, two for each word"),
            (6, "Engine E0 → TXP, TXN", "eth_tx.s sends Manchester, 2 clocks per half-bit; TXN is the same logical pin, inverted by the pad settings. Between "
             "frames it sends link pulses and releases both pins"),
            (7, "TXP, TXN → TX network", "3.3 V logic levels to the line driver and its resistors"),
            (8, "TX network → RJ45", "Through the transformer in the jack"),
            (9, "RJ45 → Link partner", "Transmit pair of the cable, 10 Mbit/s"),
            (10, "Feeder → Flags", "Sets a flag when the last byte is in the engine's FIFO")]),
        ("RX: dedicated blocks", [
            (11, "Host link → Frame writer", "Once, before the first frame: ring address, slot size, number of slots, flag, enable (ERX registers)"),
            (12, "Link partner → RJ45", "Receive pair of the cable"),
            (13, "RJ45 → RX line receiver", "Transformer, termination and bias, then a comparator with hysteresis"),
            (14, "RX line receiver → RXD", "3.3 V logic level, low when the line is idle"),
            (15, "RXD → Edge sampler", "Samples the pin at the falling clock edge"),
            (16, "RXD → Input sync", "Samples the same pin at the rising clock edge, in the synchronizer all inputs use"),
            (17, "Edge sampler → Clock recovery", "First of the two samples per clock"),
            (18, "Input sync → Clock recovery", "Second sample: together 8 samples per bit"),
            (19, "Clock recovery → Frame writer", "Squelch waits for a clean preamble, the DPLL follows the bit clock, the SFD starts the frame; then one data bit at a time"),
            (20, "Clock recovery → CRC-32 check", "The same bits, FCS included"),
            (21, "CRC-32 check → Frame writer", "A good frame leaves a fixed remainder"),
            (22, "Frame writer → SRAM", "Bits packed into bytes and 16-bit words, written to the next slot of the ring; last the status word: length, CRC ok, errors. A slot still in use drops the frame"),
            (23, "Frame writer → Flags", "Sets a flag when a frame is stored"),
            (24, "Flags → Host link", "The host can poll this flag, or read the status word in memory as erx_recv does"),
            (25, "SRAM → Host link", "The host reads status and frame, then clears the status word to free the slot"),
            (26, "Host link → RP2350", "erx_recv returns the frame; ARP and UDP are host software")]),
        ("Note", [
            ("i", "Not drawn", "The arbiter between the memory and its users (host link first, then receiver, then feeder), the output flip-flops of the pads, "
             "and the loopback from TXP to the receiver for tests")])], col1=226)
    save(d, "03_protocols", "ethernet_10baset", sources="src/jspe_eth_smp.v; src/jspe_eth_rx.v; src/jspe_eth_dpll.v; src/jspe_eth_crc.v; "
         "src/jspe_feed.v; src/jspe_link.v; docs/spec/programs/eth_tx.s; host/eth.py; docs/ETHERNET_PMOD.md")
