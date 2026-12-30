# Rules of a whole image that the assembler does not check, shared by host/scenario.py and scripts/scn_load.py check.
import os

RATED = 50_000_000
# programs without CLK_HZ -> the constants, in clocks, that set their rate or a time on the wire at 50 MHz. An empty list: the
# other side gives the clock, or the program only counts clocks. Delays that may be longer than the default are left out.
IN_CLOCKS = {
    "apa102.s": ["HALF"], "autobaud.s": [], "bridge_i2c_uart.s": ["UBIT"], "bridge_uart_spi.s": ["UBIT", "BIT"],
    "can.s": ["BIT"], "can2b.s": ["BIT"], "crc32.s": [], "em4100.s": ["BIT"], "freq.s": ["GATE"],
    "i2c_ctrl.s": ["TLOW", "THIGH"], "i2c_mc.s": ["TLOW", "THIGH"], "i2c_pec.s": ["TLOW", "THIGH"], "i2c_regs.s": [],
    "i2c_tgt.s": [], "i2s.s": ["HALF", "FRAC"], "jtag_tap.s": [], "lpc.s": ["PER"], "manchester.s": ["BIT"],
    "maple.s": ["HALF"], "mdio_phy.s": [], "meter.s": [], "mii_tx.s": [], "onewire.s": ["V1", "TC", "V2", "TRSTL"],
    "pwm.s": ["PERIOD"], "qi.s": ["BIT"], "quad.s": [], "quad_gen.s": ["STEP"], "qspi_smp.s": [], "spi_3wt.s": [],
    "spi_chain.s": [], "spi_dsmp.s": [], "spi_mon.s": [], "spi_ssit.s": [], "spi_tgt.s": [], "spi_wtgt.s": [], "spw_rx.s": [],
    "swd_dp.s": [], "swo_man.s": ["BIT"], "tdm.s": ["HALF", "FRAC"], "ws2812.s": ["THIRD"]}


def uo_open_drain(img):
    # od needs an output enable; the uo_out pads have none, so the pin would drive 1 as well as 0
    return ["pads: uo_out[%d] (E%d) is marked od, but a uo_out pin always drives 0 and 1; open drain needs a uio pin" % (i, e)
            for e, d in sorted(img.engines.items()) for i, cfg in sorted(d["pads"].items()) if i < 8 and cfg & 0x20]


def mixed_clock(clocks, defs, clk):
    # clocks: program file -> its CLK_HZ or None; defs: -D options, "NAME" or "file.s:NAME"; clk: clock of the chip
    out = []
    for path, own in clocks.items():
        f = os.path.basename(path)
        if own is not None or clk in (None, RATED):
            continue
        need = IN_CLOCKS.get(f)
        if need is None:
            out.append("clock: %s has no CLK_HZ and the chip runs at %d Hz: give the program .equ CLK_HZ" % (f, clk))
            continue
        miss = [k for k in need if k not in defs and "%s:%s" % (f, k) not in defs]
        if miss:
            out.append("clock: %s has no CLK_HZ, its times are for 50 MHz and the chip runs at %d Hz: set %s in clocks of the chip"
                       % (f, clk, ", ".join("-D %s:%s=" % (f, k) for k in miss)))
    return out
