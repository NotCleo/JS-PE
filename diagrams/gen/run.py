# Draws every diagram and writes README.md. usage: python3 diagrams/gen/run.py [output folder, default diagrams/]
import os
import sys

if len(sys.argv) < 2:
    sys.argv.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build, overview, protocols, concepts, apps, verif, software, arch, ethernet, pinout, external, boards, readme, dg
overview.build_all()
arch.architecture()
concepts.build_all()
boards.demo_board()
apps.build_all()
protocols.build_jtag()
protocols.build_rest()
protocols.build_eth_rx()
ethernet.ethernet()
boards.eth_pmod()
protocols.build_general()
protocols.build_bridges()
protocols.build_monitor()
protocols.build_d2()
verif.build_all()
software.build_all()
build.finish()
pinout.pmod_pins(sys.argv[1])
parts = external.build(sys.argv[1])
readme.write(sys.argv[1], build.REG, parts)
print("\n".join(dg.WARN) or "no warnings")
