import sys, build, protocols, concepts, dg
concepts.build_all()
protocols.build_jtag()
protocols.build_rest()
protocols.build_eth_rx()
build.finish()
print("\n".join(dg.WARN) or "no warnings")
