# make -C fpga rom | sim | bit | netsim | project, BOARD=arty_a7_100 (default) or arty_s7_25 for bit, netsim and project (fpga/README.md)
R := $(abspath ..)
BOARD ?= arty_a7_100
VIVADO ?= /opt/Vivado/2023.2/bin/vivado
B := build/$(BOARD)
.PHONY: rom sim bit netsim project
rom:
	@python3 tools/make_rom.py
sim:
	@$(MAKE) -s -C sim > sim/last.log 2>&1; python3 $(R)/scripts/test_summary.py sim/results.xml sim/last.log
bit:
	@mkdir -p $(B) && cd $(B) && { $(VIVADO) -mode batch -nojournal -log vivado.log -source $(R)/fpga/build.tcl -tclargs $(BOARD) > out.txt 2>&1; e=$$?; grep -E "^(ERROR|CRITICAL|RESULT)" out.txt; exit $$e; }
	@cd handover/$(BOARD) && sha256sum cleo_$(BOARD).bit cleo_$(BOARD).bin > SHA256SUMS
V = $(dir $(VIVADO))
netsim:
	@mkdir -p $(B)/net && cd $(B)/net && { $(VIVADO) -mode batch -nojournal -nolog -source $(R)/fpga/netsim.tcl -tclargs $(BOARD) && \
	 $(V)xvlog net.v $(R)/fpga/sim/net_tb.v $(V)../data/verilog/src/glbl.v && $(V)xelab -L unisims_ver net_tb glbl -s net && $(V)xsim net -R; } > out.txt 2>&1; \
	 grep -E "^(ERROR|RESULT|NETSIM)" out.txt
project:
	@mkdir -p build && cd build && { $(VIVADO) -mode batch -nojournal -log project.log -source $(R)/fpga/make_project.tcl -tclargs $(BOARD) > project.txt 2>&1; e=$$?; grep -E "^(ERROR|CRITICAL|RESULT)" project.txt; exit $$e; }
