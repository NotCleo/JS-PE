import sys, build, protocols, concepts, apps, dg
concepts.build_all()
apps.build_all()
protocols.build_jtag()
protocols.build_rest()
protocols.build_eth_rx()
protocols.build_general()
build.finish()
print("\n".join(dg.WARN) or "no warnings")
