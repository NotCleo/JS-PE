# Schematic: the external parts between a pin and a device. Run it: python3 diagrams/template/schematic.py
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))
import schemdraw.elements as elm

from build import example
from dg import D
from schematics import symbol

d = D(860, "Schematic: 5 V level for an LED strip")

d.box(40, 50, 150, 90, "Cleo", ["uo_out[2]", "3.3 V"], role="cleo")
d.box(290, 50, 160, 90, "Buffer", ["74AHCT1G125", "OE to GND"], role="ext", dashed=True)
d.box(640, 50, 180, 90, "LED strip", ["WS2812, DIN"], role="dev")
d.box(290, 200, 160, 60, "5 V supply", ["GND to Cleo"], role="mem")

# wires, then a part on a wire: symbol(d, x, y, schemdraw element, value)
d.arrow([(190, 95), (288, 95)], "out", badges=[(2, 0, "up")])
d.arrow([(450, 95), (638, 95)], "line", badges=[(3, 0, "up", 0.8)])
symbol(d, 530, 95, elm.Resistor, "330 Ω")
d.arrow([(370, 200), (370, 142)], "ctl", badges=[(1, 0, "right")])
d.arrow([(450, 230), (730, 230), (730, 142)], "ctl")

d.legend(300, [("ctl", "Supply"), ("out", "3.3 V data"), ("line", "5 V data"), ("role:ext", "Part you add"), ("badge", "Step")])
d.steps(344, [
    ("Connect", [(1, "Supply → buffer, strip", "5 V and GND; Cleo and the supply share GND")]),
    ("Run", [(2, "Cleo → buffer", "Data at 3.3 V"),
             (3, "Buffer → strip", "The same data at 5 V, through 330 Ω")]),
])
example(d, "schematic")
