# make -C fpga rom | sim | bit | netsim (fpga/README.md)
R := $(abspath ..)
VIVADO ?= /opt/Vivado/2023.2/bin/vivado
.PHONY: rom sim bit netsim
rom:
	@python3 tools/make_rom.py
sim:
	@$(MAKE) -s -C sim > sim/last.log 2>&1; python3 $(R)/scripts/test_summary.py sim/results.xml sim/last.log
bit:
	@mkdir -p build && cd build && { $(VIVADO) -mode batch -nojournal -log vivado.log -source ../build.tcl > out.txt 2>&1; e=$$?; grep -E "^(ERROR|CRITICAL|RESULT)" out.txt; exit $$e; }
V = $(dir $(VIVADO))
netsim:
	@mkdir -p build/net && cd build/net && { $(VIVADO) -mode batch -nojournal -nolog -source ../../netsim.tcl && \
	 $(V)xvlog net.v ../../sim/net_tb.v $(V)../data/verilog/src/glbl.v && $(V)xelab -L unisims_ver net_tb glbl -s net && $(V)xsim net -R; } > out.txt 2>&1; \
	 grep -E "^(ERROR|RESULT|NETSIM)" out.txt
