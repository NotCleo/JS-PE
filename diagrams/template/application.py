# Application: Cleo in a set-up with other devices. Run it: python3 diagrams/template/application.py
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))
from build import example
from dg import D

d = D(760, "Application: Cleo answers as an I2C sensor")

# the demo board is a container; blocks in one column have the same x and width
d.container(20, 24, 450, 250, "Demo board", role="board")
d.box(40, 60, 170, 80, "RP2350", ["Runs your script"], role="host")
d.box(280, 60, 170, 80, "Cleo", ["i2c_tgt.s", "on one engine"], role="cleo")
d.box(280, 180, 170, 74, "Pads", ["SCL uio[6]", "SDA uio[5]"], role="cleo")
d.box(560, 180, 180, 74, "Controller", ["The board you test"], role="test")

d.arrow([(210, 80), (278, 80)], "ctl", badges=[(1, 0, "up")])
d.arrow([(560, 200), (452, 200)], "line", badges=[(2, 0, "up")])
d.arrow([(330, 180), (330, 142)], "line", badges=[(3, 0, "left")])
d.arrow([(400, 140), (400, 178)], "out", badges=[(4, 0, "right")])
d.arrow([(450, 236), (558, 236)], "out", badges=[(5, 0, "up")])
d.arrow([(280, 122), (212, 122)], "ret", badges=[(6, 0, "up")])

d.legend(310, [("ctl", "Control"), ("out", "Reply"), ("ret", "Data back"), ("line", "Pins"), ("role:test", "Under test"), ("badge", "Step")], gap=24)
d.steps(354, [
    ("Set up", [(1, "RP2350 → Cleo", "Loads the program and the reply bytes")]),
    ("Run", [(2, "Controller → pads", "START and the address of the sensor"),
             (3, "Pads → engine", "The program compares the address"),
             (4, "Engine → pads", "Sends ACK, then the reply bytes"),
             (5, "Pads → controller", "The controller reads the bytes"),
             (6, "Cleo → RP2350", "Reports what the controller wrote")]),
])
example(d, "application")
