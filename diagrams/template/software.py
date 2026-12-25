# Software: files and tools, from left to right. Run it: python3 diagrams/template/software.py
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))
from build import example
from dg import D

d = D(900, "Software: from a program file to the chip")

d.container(20, 24, 550, 160, "On your PC", role="board")
d.box(40, 70, 130, 80, "Program", ["name.s"], role="mem")
d.box(230, 70, 130, 80, "Assembler", ["jspe_asm.py"], role="host")
d.box(420, 70, 130, 80, "Image", ["name.bin"], role="mem")
d.box(610, 70, 120, 80, "Loader", ["jspe.py on", "the RP2350"], role="host")
d.box(780, 70, 100, 80, "Cleo", ["Runs it"], role="cleo")

d.arrow([(170, 110), (228, 110)], "mem", badges=[(1, 0, "up")])
d.arrow([(360, 110), (418, 110)], "mem", badges=[(2, 0, "up")])
d.arrow([(550, 110), (608, 110)], "mem", badges=[(3, 0, "up", 0.7)])
d.arrow([(730, 98), (778, 98)], "ctl", badges=[(4, 0, "up")])
d.arrow([(780, 126), (732, 126)], "ret", badges=[(5, 0, "down")])

d.legend(220, [("mem", "Files"), ("ctl", "Control"), ("ret", "Data back"), ("role:mem", "File"), ("role:host", "Tool"), ("role:cleo", "Chip"), ("badge", "Step")], gap=26)
d.steps(264, [
    ("Build", [(1, "Program → assembler", "Turns text into words and checks each deadline"),
               (2, "Assembler → image", "One file with the words, the registers and the pads")]),
    ("Load", [(3, "Image → loader", "Copy the file to the board"),
              (4, "Loader → Cleo", "Writes the program, then starts the engine"),
              (5, "Cleo → loader", "Sends the words back, to be compared")]),
])
example(d, "software")
