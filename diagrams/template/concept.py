# Concept: who does what, without pins or programs. Run it: python3 diagrams/template/concept.py
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))
from build import example
from dg import D

d = D(760, "Concept: Cleo takes the place of a missing protocol block")

# blocks: x, y, width, height, title, lines, role (colour)
d.box(40, 50, 180, 90, "Host", ["Has no block for", "this protocol"], role="host")
d.box(290, 50, 180, 90, "Cleo", ["Runs the protocol", "as a program"], role="cleo")
d.box(540, 50, 180, 90, "Device", ["Sensor, display,", "memory or bus"], role="dev")

# paths: points, kind (ctl control, out data, ret data back, line pin); a badge is (step, segment, side)
d.arrow([(130, 140), (130, 180), (380, 180), (380, 142)], "ctl", badges=[(1, 1, "up")])
d.arrow([(220, 75), (288, 75)], "out", badges=[(2, 0, "up")])
d.arrow([(470, 95), (538, 95)], "line", both=True, badges=[(3, 0, "up")])
d.arrow([(290, 118), (222, 118)], "ret", badges=[(4, 0, "up")])

d.legend(216, [("ctl", "Control"), ("out", "Data"), ("ret", "Data back"), ("line", "Pins"), ("role:cleo", "Cleo"), ("badge", "Step")], gap=24)
d.steps(260, [
    ("Set up", [(1, "Host → Cleo", "Loads the program and starts it")]),
    ("Run", [(2, "Host → Cleo", "Sends plain bytes"),
             (3, "Cleo ↔ device", "Speaks the protocol on the pins"),
             (4, "Cleo → host", "Returns the bytes it received")]),
])
example(d, "concept")
