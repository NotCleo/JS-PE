# make -C fpga rom | sim | bit (fpga/README.md)
R := $(abspath ..)
VIVADO ?= /opt/Vivado/2023.2/bin/vivado
.PHONY: rom sim bit
rom:
	@python3 tools/make_rom.py
sim:
	@$(MAKE) -s -C sim > sim/last.log 2>&1; python3 $(R)/scripts/test_summary.py sim/results.xml sim/last.log
bit:
	@mkdir -p build && cd build && $(VIVADO) -mode batch -nojournal -log vivado.log -source ../build.tcl | grep -E "^(ERROR|CRITICAL|RESULT)"
