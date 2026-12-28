# Board cold start (scenario_design.md, D226), MicroPython on the RP2350. Not run on hardware.
# Calls follow tt-micropython-firmware @15ba5ce: src/ttboard/mode.py (RPMode), pins/pins.py
# (begin_asic_manual_inputs, project_clk_driven_by_RP2), demoboard.py (reset_project, clock_project_PWM).
# config.ini must have [DEFAULT] mode = ASIC_MANUAL_INPUTS so boot (main.py) never drives ui_in.
import machine
from machine import Pin
from ttboard.demoboard import DemoBoard
from ttboard.mode import RPMode

NAMES = ["ui_in%d" % n for n in range(8)] + ["uio%d" % n for n in range(8)] + ["uo_out%d" % n for n in range(8)]


def pin(tt, name):
    # board pin "ui_in3", "uio4" or "uo_out0": the bank is part of the name
    if name not in NAMES:
        raise ValueError("no pin " + str(name))
    return getattr(tt.pins, name)


def cold_start(clk_hz, rp_ui=(3,), rp_uio=(), levels=None):
    # rp_ui / rp_uio: bits the RP2350 drives (board_plan() in host/scenario.py); all others stay inputs, no pull
    levels = levels or {}
    tt = DemoBoard.get()
    if tt.mode != RPMode.ASIC_MANUAL_INPUTS:
        tt.mode = RPMode.ASIC_MANUAL_INPUTS        # ui_in, clk, rst_n inputs
    tt.shuttle.tt_um_notcleo_jspe.enable()
    tt.reset_project(True)
    tt.pins.project_clk_driven_by_RP2(True)
    tt.clock_project_PWM(clk_hz)
    f = machine.freq()
    machine.freq(f, f)                              # clk_peri on the system PLL: link UART exactly clk / 16 (D465)
    for nm in NAMES:
        p = getattr(tt.pins, nm, None)
        if p is not None:
            p.pull = None                           # firmware default is PULL_DOWN (gpio_map_dbv3 default_pull)
            p.mode = Pin.IN
    tt.uio_oe_pico.value = 0
    # chip still in reset (uio high-Z): drive H_RX and the scenario's pins first, so the chip never sees H_RX low
    # (a break -> ESC 0x8C) after reset. A released pin without pull that reads high is driven by something else
    # (DIP switch, Pmod): abort. RP2350 A2 erratum E9: a floating input can read high and the internal pull-down does not
    # help, so the check can abort with nothing connected; needs an external pull-down <= 8.2 kOhm on the pin, or an A4 chip.
    for nm in ["ui_in%d" % n for n in rp_ui] + ["uio%d" % n for n in rp_uio]:
        p = pin(tt, nm)
        if p():
            raise OSError("%s reads high before the RP2350 drives it: DIP switch or Pmod contention" % nm)
        p.raw_pin.value(levels.get(nm, 1 if nm == "ui_in3" else 0))
        p.mode = Pin.OUT
    tt.reset_project(False)
    return tt


def release(tt, rp_ui=(3,), rp_uio=()):
    # call after STOP + RST: hold the chip in reset first, so a floating H_RX cannot be parsed as commands
    tt.reset_project(True)
    for nm in ["ui_in%d" % n for n in rp_ui] + ["uio%d" % n for n in rp_uio]:
        pin(tt, nm).mode = Pin.IN
