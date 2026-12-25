# Protocol: one program on one engine, from the host link to the pin. Run it: python3 diagrams/template/protocol.py
# The full chip frame with several engines and external parts is cleo_frame() in diagrams/gen/frame.py.
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))
from build import example
from dg import D

d = D(900, "Protocol: UART transmit on one engine")

d.container(20, 24, 680, 190, "Cleo", role="chip")
X = [40, 210, 380, 550]                          # same distance between all blocks
for x, title, lines in zip(X, ["Host link", "RX FIFO E0", "Engine 0", "Pads"],
                           [["jspe_link"], ["Bytes to send"], ["uart_tx.s"], ["uo_out[0]", "TXD"]]):
    d.box(x, 110, 130, 80, title, lines, role="cleo")
d.box(750, 110, 130, 80, "Device", ["UART receiver"], role="dev")

d.arrow([(105, 110), (105, 78), (445, 78), (445, 108)], "ctl", badges=[(1, 1, "up")])
d.arrow([(170, 150), (208, 150)], "out", badges=[(2, 0, "up")])
d.arrow([(340, 150), (378, 150)], "out", badges=[(3, 0, "up")])
d.arrow([(510, 150), (548, 150)], "out", badges=[(4, 0, "up")])
d.arrow([(680, 150), (748, 150)], "line", badges=[(5, 0, "up", 0.6)])

d.legend(250, [("ctl", "Control"), ("out", "Data"), ("line", "Pin"), ("role:cleo", "Cleo"), ("role:dev", "Device"), ("badge", "Step")])
d.steps(294, [
    ("Set up", [(1, "Host link → engine", "Sets the registers of the engine and starts it")]),
    ("Run", [(2, "Host link → FIFO", "Bytes to send; the RX FIFO is the input of the engine"),
             (3, "FIFO → engine", "The program takes one byte"),
             (4, "Engine → pads", "Start bit, data bits and stop bit, each on its clock"),
             (5, "Pads → device", "The UART line")]),
])
example(d, "protocol")
