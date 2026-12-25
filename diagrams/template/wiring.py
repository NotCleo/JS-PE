# Wiring: which header pin goes to which hole or terminal. Run it: python3 diagrams/template/wiring.py
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))
from build import example
from dg import D

d = D(860, "Wiring: an I2C sensor on the BIDIR header")

# y of the four wires; the text at both ends has the same y as its wire
V33, SCL, SDA, GND = 100, 160, 200, 244
d.container(20, 24, 210, 264, "Demo board", role="board")
d.box(40, 56, 170, 216, "BIDIR header", role="cleo", title_dy=20)
d.box(340, 78, 180, 44, "Red rail, 3.3 V", role="mem")
d.box(640, 56, 180, 216, "Sensor", role="dev", title_dy=20)
for y, pin, name in ((V33, "Pin 6: 3.3 V", "VCC"), (SCL, "Pin 9: uio[6]", "SCL"), (SDA, "Pin 8: uio[5]", "SDA"), (GND, "Pin 5: GND", "GND")):
    d.text(196, y, pin, 12, anchor="end")
    d.text(654, y, name, 12)

d.arrow([(210, V33), (338, V33)], "ctl", badges=[(1, 0, "up")])
d.arrow([(520, V33), (638, V33)], "ctl")
d.arrow([(210, GND), (638, GND)], "out", badges=[(2, 0, "up", 0.15)])
d.arrow([(212, SCL), (638, SCL)], "line", both=True, badges=[(3, 0, "up", 0.15)])
d.arrow([(212, SDA), (638, SDA)], "line", both=True, badges=[(4, 0, "up", 0.15)])
d.arrow([(390, 122), (390, SCL - 2)], "ctl", badges=[(5, 0, "left")])
d.arrow([(470, 122), (470, SDA - 2)], "ctl")
d.text(398, 138, "4.7 kΩ", 12)
d.text(478, 138, "4.7 kΩ", 12)

d.legend(324, [("ctl", "3.3 V"), ("out", "GND"), ("line", "Pins"), ("role:cleo", "Demo board"), ("role:mem", "Breadboard"), ("badge", "Step")])
d.steps(368, [
    ("Power", [(1, "Pin 6 → red rail", "3.3 V for the sensor and the pull-ups"),
               (2, "Pin 5 → sensor", "GND")]),
    ("Signals", [(3, "Pin 9 ↔ sensor", "SCL"),
                 (4, "Pin 8 ↔ sensor", "SDA"),
                 (5, "Red rail → SCL, SDA", "A 4.7 kΩ pull-up on each line")]),
])
example(d, "wiring")
