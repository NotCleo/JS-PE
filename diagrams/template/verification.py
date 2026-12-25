# Verification: inputs on the left, tools in the middle, the verdict on the right. Run it: python3 diagrams/template/verification.py
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))
from build import example
from dg import D
from verif import h, pipeline

d = D(900, "Verification: the RTL against the simulator")

# name: (x, y, width, height, title, lines, role); h() draws an arrow between two blocks, dy below the top of the first
B = pipeline(d, {
    "prog": (50, 70, 160, 210, "Program", ["The same .s file", "for both sides"], "mem"),
    "rtl": (290, 70, 170, 90, "RTL", ["cocotb and Icarus"], "cleo"),
    "iss": (290, 190, 170, 90, "Simulator", ["jspe_iss.py"], "hip"),
    "cmp": (540, 70, 140, 210, "Compare", ["Every pad,", "every clock"], "host"),
    "ok": (750, 70, 110, 210, "Pass", ["No", "difference"], "test")},
    "On your PC", (30, 24, 850, 280))
h(d, B["prog"], B["rtl"], 45, "mem", 1)
h(d, B["prog"], B["iss"], 165, "mem", 2)
h(d, B["rtl"], B["cmp"], 45, "line", 3)
h(d, B["iss"], B["cmp"], 45, "line", 4)
h(d, B["cmp"], B["ok"], 105, "ret", 5)

d.legend(340, [("mem", "Files"), ("line", "Pins"), ("ret", "Result"), ("role:cleo", "Under test"), ("role:hip", "Reference"), ("badge", "Step")], gap=26)
d.steps(384, [
    ("Run", [(1, "Program → RTL", "Loaded over the host link of the simulated chip"),
             (2, "Program → simulator", "The same words, the same start"),
             (3, "RTL → compare", "The pads in every clock"),
             (4, "Simulator → compare", "The expected pads in every clock")]),
    ("Verdict", [(5, "Compare → pass", "The first difference stops the test and is printed")]),
])
example(d, "verification")
