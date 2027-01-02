# Terse wrappers for Claude Code. Full logs go to files; only summaries hit the terminal.
# pipefail: a failing test stays a failing recipe through `| tail`
SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -c
TOP ?= $(shell sed -n 's/^ *top_module: *"\([^"]*\)".*/\1/p' info.yaml)
B ?=
NOW := $(shell date +%s)
# the suite of ./cleo.sh setup, else the one of the manual steps
OSS ?= $(firstword $(wildcard $(CURDIR)/.tools/oss-cad-suite/bin) $(HOME)/tools/oss-cad-suite/bin)
T ?=
# MEM=flop: 128x16 flop fallback instead of the SRAM macro (D131)
MEM ?=
MEMDEF = $(if $(filter flop,$(MEM)),-DJSPE_MEM_FLOP)

.PHONY: check freeze-check fpga-check fpga-sim fpga-tools fpga-build sdf sdf-cases power-vcd power-replay interop interop-usbip interop-usbip-rtl interop-arp-rtl cycles-rtl venv-check margin sigrok test test-par unit unit-all lint struct area swtest swtest-all real-rate long-echo edge-delay micropython gl gl-fetch gl-local gl-all formal formal-all x-sat mutate equiv clean scenario rnd rnd-rtl cov cover-iss ir-drop help
test: venv-check ## system tests, RTL against the ISS (MEM=flop: flop memory)
	@$(MAKE) -s -C test JSPE_MEM=$(MEM) > test/last.log 2>&1; python3 scripts/test_summary.py test/results.xml test/last.log $(NOW)

RPD = test/sim_build/rtl_par
PAR_TMO ?= 1800
test-par: venv-check ## the same, every test its own simulation, J at a time, no waveform (M=module, GL_SHARD=k/n)
	@cd test && $(MAKE) -s JSPE_MEM=$(MEM) SIM_BUILD=sim_build/rtl_par FST=-none sim_build/rtl_par/sim.vvp > last_par.log 2>&1 || { tail -20 last_par.log; exit 1; }
	@rm -rf $(RPD)/res $(RPD)/log; mkdir -p $(RPD)/res $(RPD)/log
	@python3 scripts/gl_all.py JSPE_MEM=$(MEM) SIM_BUILD=sim_build/rtl_par FST=-none -- $(RPD)/res $(RPD)/log $(J) $(PAR_TMO) $(M)
	@python3 scripts/test_summary.py $(RPD)/res $(RPD)/log $(NOW)

real-rate: ## em4100 and qi once each at their real bit rate on the RTL (test/real_rate_rtl.py, about 15 min)
	@$(MAKE) -s test-par M=real_rate_rtl J=2 PAR_TMO=7200

SEED ?= 1
edge-delay: venv-check ## system tests with every input edge 0 or 1 clock late at random (SEED=<n>, M=<module>; docs/10_verification.md 22)
	@JSPE_EDGE_DELAY=$(SEED) $(MAKE) -s test-par M=$(M) J=$(J)

# Verilator: 16 M clocks are hours in Icarus. ECHO_BYTES=<n> for a shorter run
VL_ARGS = SIM=verilator SIM_BUILD=sim_build/vl FST=
long-echo: venv-check ## 100 KB through an echo program at each link rate, RTL in Verilator (plan case H6)
	@rm -rf build/echo; mkdir -p build/echo/res build/echo/log
	@export PATH=$(CURDIR)/.venv/bin:$(OSS):$$PATH COMPILE_ARGS="--timing -O3 -Wno-fatal -Wno-lint -Wno-style -Wno-TIMESCALEMOD"; \
	 PWD=$(CURDIR)/test $(MAKE) -s -C test $(VL_ARGS) sim_build/vl/Vtop > build/echo/build.log 2>&1 || { tail -20 build/echo/build.log; exit 1; }; \
	 python3 scripts/gl_all.py $(VL_ARGS) -- build/echo/res build/echo/log 3 7200 long_echo_rtl
	@grep -h "H6:" build/echo/log/*.log | sed 's/.*H6:/H6:/'; python3 scripts/test_summary.py build/echo/res build/echo/log $(NOW)

OPENOCD ?= $(or $(wildcard $(OSS)/openocd),openocd)
interop: venv-check ## OpenOCD JTAG and SWD against the RTL simulation (docs/10_verification.md 15; OPENOCD=<path>)
	@OPENOCD=$(OPENOCD) $(MAKE) -s -C test COCOTB_TEST_MODULES=interop_openocd FST=-none > test/last_interop.log 2>&1; python3 scripts/test_summary.py test/results.xml test/last_interop.log $(NOW)

interop-usbip: venv-check ## USB/IP export of the USB device on the ISS: usbip list, enumeration (docs/10_verification.md 15)
	@PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q test/interop_usbip.py

interop-usbip-rtl: venv-check ## the same against the RTL simulation
	@$(MAKE) -s -C test COCOTB_TEST_MODULES=interop_usbip_rtl FST=-none > test/last_interop.log 2>&1; python3 scripts/test_summary.py test/results.xml test/last_interop.log $(NOW)

interop-arp-rtl: venv-check ## Linux ARP and ping over a TAP device (CLEO_TAP=<dev>; unset: a test client) against the RTL simulation
	@$(MAKE) -s -C test COCOTB_TEST_MODULES=interop_arp_rtl FST=-none > test/last_interop.log 2>&1; python3 scripts/test_summary.py test/results.xml test/last_interop.log $(NOW)

cycles-rtl: venv-check ## cycle counts of five scenarios and of the reset on the RTL, against docs/scenarios/cycles.csv
	@$(MAKE) -s -C test COCOTB_TEST_MODULES=cycles_rtl FST=-none > test/last_cycles.log 2>&1; python3 scripts/test_summary.py test/results.xml test/last_cycles.log $(NOW)

gl: ## system tests on test/gate_level_netlist.v (needs the PDK)
	@$(MAKE) -s -C test GATES=yes JSPE_MEM=$(MEM) > test/last_gl.log 2>&1; python3 scripts/test_summary.py test/results.xml test/last_gl.log $(NOW)

# GL sim on this machine: PDK via ciel at the flow version, netlist of a GDS run (tt_submission only).
# OSS iverilog (>= 13): the PDK flop models clock only through $$setuphold delayed_* nets, iverilog 12 leaves them X
PDK_ROOT ?= $(HOME)/.ciel
CIEL ?= $(if $(wildcard .venv/bin/ciel),.venv/bin/ciel,ciel)
RUN ?=
GL_MOD = $(basename $(notdir $(firstword $(shell grep -lw "def $(T)" test/test*.py))))
gl-fetch: ## netlist of GDS run RUN=<id> by range requests (never the whole artifact) and its PDK enabled
	@test -n "$(RUN)" || { echo "usage: make gl-fetch RUN=<gds run id>"; exit 1; }
	@mkdir -p build && python3 scripts/gl_netlist.py $(RUN) test/gate_level_netlist.v > build/gl_$(RUN).txt && cat build/gl_$(RUN).txt && \
	 $(CIEL) enable --pdk-root $(PDK_ROOT) --pdk-family ihp-sg13 $$(sed -n 's/^pdk //p' build/gl_$(RUN).txt) 2>&1 | tail -1
# shim: OSS iverilog, OSS vvp binary with the suite's loader and C library, which an older system lacks (the OSS vvp wrapper
# swaps in its own Python and breaks cocotb)
IVL = $(abspath build/ivl)
OSS_TOP = $(abspath $(OSS)/..)
$(IVL)/vvp:
	@mkdir -p $(IVL) && \
	 printf '#!/bin/sh\nexec $(OSS)/iverilog "$$@"\n' > $(IVL)/iverilog && \
	 printf '#!/bin/sh\nexec $(firstword $(wildcard $(OSS_TOP)/lib/ld-linux*)) --inhibit-cache --inhibit-rpath "" --library-path $(OSS_TOP)/lib:/lib64:/usr/lib64 $(OSS_TOP)/libexec/vvp "$$@"\n' > $@ && chmod +x $(IVL)/iverilog $@
GL_ARGS = GATES=yes JSPE_MEM=$(MEM) PDK_ROOT=$(PDK_ROOT) ICARUS_BIN_DIR=$(IVL) SIM_BUILD=sim_build/gl_local FST=-none
GLD = test/sim_build/gl_local
J ?= $(shell nproc 2>/dev/null || sysctl -n hw.ncpu)
GL_TMO ?= 3000
# every test (or module M) as its own sim, J in parallel; results $(GLD)/res, logs $(GLD)/log
gl-all: $(IVL)/vvp ## gate level, every test as its own sim, J in parallel (M=module)
	@test -f test/gate_level_netlist.v || { echo "no netlist: make gl-fetch RUN=<id>"; exit 1; }
	@cd test && $(MAKE) -s $(GL_ARGS) sim_build/gl_local/sim.vvp > $(CURDIR)/test/last_gl.log 2>&1 || { echo "GL compile failed: test/last_gl.log"; exit 1; }
	@rm -rf $(GLD)/res $(GLD)/log; mkdir -p $(GLD)/res $(GLD)/log
	@python3 scripts/gl_all.py $(GL_ARGS) -- $(GLD)/res $(GLD)/log $(J) $(GL_TMO) $(M)
	@python3 scripts/test_summary.py $(GLD)/res $(GLD)/log $(NOW)
PWR = power_idle power_uart_spi power_eth_rx
power-vcd: $(IVL)/vvp ## activity windows of the power scenarios at gate level (D453): build/power/<test>.vcd
	@mkdir -p build/power; rm -f build/power/raw.vcd; fail=0; for t in $(PWR); do \
	 PWD=$(CURDIR)/test COCOTB_PLUSARGS="+vcd=$(CURDIR)/build/power/raw.vcd" $(MAKE) -s -C test $(GL_ARGS) SIM_BUILD=sim_build/gl_power FST= JSPE_DEFINES=-DJSPE_POWER GL_RAND=1 JSPE_SEED=1 COCOTB_TEST_MODULES=power_gl \
	  COCOTB_TEST_FILTER="\.$$t$$" COCOTB_RESULTS_FILE=$(CURDIR)/build/power/$$t.xml > build/power/$$t.log 2>&1; \
	 python3 scripts/test_summary.py build/power/$$t.xml build/power/$$t.log $(NOW) || fail=1; \
	 python3 scripts/vcd_window.py build/power/raw.vcd build/power/$$t.vcd || fail=1; rm -f build/power/raw.vcd; done; exit $$fail

# workloads of docs/scenarios/workloads.yaml replayed at gate level (docs/spec/power_matrix_design.md): build/pwr/vcd/<name>.vcd
RPL_ARGS = $(GL_ARGS) SIM_BUILD=sim_build/gl_power FST= JSPE_DEFINES=-DJSPE_POWER GL_RAND=1 JSPE_SEED=1 COCOTB_TEST_MODULES=power_replay
SHARD ?= 1/1
power-replay: $(IVL)/vvp ## power workloads, inputs from the ISS, netlist outputs compared on every clock (SHARD=k/n, J)
	@mkdir -p build/pwr; cd test && PWD=$(CURDIR)/test $(MAKE) -s $(RPL_ARGS) sim_build/gl_power/sim.vvp > $(CURDIR)/build/pwr/compile.log 2>&1 || { tail -20 $(CURDIR)/build/pwr/compile.log; exit 1; }
	@GL_MAKE="$(RPL_ARGS)" python3 scripts/power_scn.py replay -j $(J) --shard $(SHARD)

# back-annotated gate level (D454): build/sdf/flow.sdf = SDF of the netlist's GDS run at one corner; SDF_COL=min for the
# fast corner (shortest delays, D640), max for the slow one
SDF_COL ?= max
SDF = $(CURDIR)/build/sdf
CELLS_V = $(addprefix $(PDK_ROOT)/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/verilog/sg13cmos5l_,udp.v stdcell.v)
sdf-cases: $(IVL)/vvp ## directed cases: what Icarus applies from an SDF file, and the timing checkers
	@mkdir -p $(SDF); cd test && $(IVL)/iverilog -g2012 -gspecify -ginterconnect -Tmax -s tb -o $(SDF)/cases.vvp $(CELLS_V) sdf_check.v sdf_cases.v > $(SDF)/cases.log 2>&1 && \
	 $(IVL)/vvp -n $(SDF)/cases.vvp | tee -a $(SDF)/cases.log | grep -v finish; grep -q "SDF cases: ok" $(SDF)/cases.log
sdf: $(IVL)/vvp ## one test with the layout delays: T=<module>.<test> (SDF_COL=min: fast corner)
	@python3 scripts/sdf_prep.py $(SDF)/flow.sdf test/gate_level_netlist.v test/ihp_sram/RM_IHPSG13_1P_512x16_c2_bm_bist.v $(SDF) $(SDF_COL)
	@PWD=$(CURDIR)/test $(MAKE) -s -C test $(GL_ARGS) SIM_BUILD=sim_build/gl_sdf JSPE_SDF=$(SDF) JSPE_SDF_COL=$(SDF_COL) SDF_VERBOSE="-sdf-verbose $(SDF_ARGS)" COCOTB_TEST_MODULES=$(basename $(T)) \
	 COCOTB_TEST_FILTER="\.$(patsubst .%,%,$(suffix $(T)))$$" COCOTB_RESULTS_FILE=$(SDF)/$(T).xml 2>&1 | python3 scripts/sdf_log.py $(SDF)/$(T).log
	@python3 scripts/test_summary.py $(SDF)/$(T).xml $(SDF)/$(T).log $(NOW)

gl-local: $(IVL)/vvp ## gate level on this machine (T=<test> for one)
	@test -f test/gate_level_netlist.v || { echo "no netlist: make gl-fetch RUN=<id>"; exit 1; }
	@$(MAKE) -s -C test $(GL_ARGS) $(if $(T),COCOTB_TEST_MODULES=$(GL_MOD) COCOTB_TEST_FILTER='\.$(T)$$$$') > test/last_gl.log 2>&1; python3 scripts/test_summary.py test/results.xml test/last_gl.log $(NOW)

unit: ## block test of B=<module>
	@$(MAKE) -s -C test/unit B=$(B) > test/unit/last_$(B).log 2>&1; python3 scripts/test_summary.py test/unit/results_$(B).xml test/unit/last_$(B).log $(NOW)

unit-all: ## block tests of every test/unit/jspe_*, UJ at a time
	@printf '%s\n' $(sort $(notdir $(wildcard test/unit/jspe_*))) | xargs -P $(UJ) -I{} sh -c 'o=$$($(MAKE) -s unit B={} 2>&1); rc=$$?; echo "{} $$o"; exit $$rc'
UJ ?= 4

lint: ## verilator -Wall (B=<module>)
	@mkdir -p build; verilator --lint-only -Wall -Wno-DECLFILENAME -Isrc $(MEMDEF) --top-module $(or $(B),$(TOP)) src/*.v > build/lint.log 2>&1; rc=$$?; \
	 grep -E '^%(Error|Warning)' build/lint.log | head -20; [ $$rc = 0 ] && echo "lint done" || { echo "lint FAILED"; exit 1; }

# yosys: check -assert (combinational loops, multiple or missing drivers) and no latch cell after proc; SRAM macro stays a blackbox
struct: ## yosys structure check: no combinational loops, no latches (MEM=flop: flop memory)
	@mkdir -p build; PATH=$(OSS):$$PATH yosys -q -l build/struct.log -p "read_verilog -Isrc $(MEMDEF) src/*.v; hierarchy -check -top $(TOP); proc; flatten; check -assert; select -assert-none t:\$$dlatch t:\$$adlatch t:\$$dlatchsr t:\$$sr" > /dev/null 2>&1 \
	 && echo "struct done$(if $(MEMDEF), (flop memory))" || { grep -E -i 'warning|error' build/struct.log | head -20; echo "struct FAILED"; exit 1; }

area: ## yosys cell count and area (B=<module>, LIB=<liberty>)
	@MEMDEF=$(MEMDEF) python3 scripts/area.py $(or $(B),$(TOP)) $(LIB)

formal: venv-check ## SymbiYosys tasks of formal/B=<block>.sby (T=<task>)
	@mkdir -p build/formal; cd formal && PATH=$(OSS):$$PATH sby -f --prefix ../build/formal/$(B) $(B).sby $(T) > ../build/formal/$(B).log 2>&1; cd .. && PATH=$(OSS):$$PATH python3 scripts/formal_summary.py $(B) $(T)

# the blocks' solvers share one make job server; the summaries run after it, one at a time: each rewrites formal/RESULTS.md
FORMAL_ALL = $(filter-out equiv,$(basename $(notdir $(wildcard formal/*.sby))))
formal-all: venv-check ## SymbiYosys tasks of every block, J solvers at a time
	@mkdir -p build/formal; rm -f $(addprefix build/formal/,$(addsuffix .log,$(FORMAL_ALL)))
	@$(MAKE) -s -j$(J) $(addprefix formal-run-,$(FORMAL_ALL))
	@fail=0; for b in $(FORMAL_ALL); do PATH=$(OSS):$$PATH python3 scripts/formal_summary.py $$b || fail=1; done; exit $$fail
formal-run-%:
	+@cd formal && { PATH=$(OSS):$$PATH sby -f --prefix ../build/formal/$* $*.sby > ../build/formal/$*.log 2>&1 || true; }

x-sat: venv-check ## the three gate-level tests that fail from X: does a pad depend on an unknown bit?
	@PATH=$(OSS):$$PATH scripts/x_sat.sh $(T)

mutate: ## mutation check of the properties of B=<block>
	@mkdir -p build/formal; PATH=$(OSS):$$PATH python3 scripts/mutate.py $(B)

# sequential equivalence: src/ at REF vs working src/ with formal/equiv_ties.txt applied
REF ?= dc6012e
equiv: ## sequential equivalence of src/ against REF=<tag>
	@PATH=$(OSS):$$PATH python3 scripts/equiv.py $(REF)

# FPGA prototype (fpga/README.md)
FPGA_SRC = $(filter-out src/RM_IHPSG13%,$(addprefix src/,$(shell sed -n 's/^ *- "\([A-Za-z0-9_]*\.v\)".*/\1/p' info.yaml)))
FPGA_VER = VERILATOR=$(firstword $(wildcard $(OSS)/verilator) verilator)
fpga-check: ## FPGA prototype: pins, player ROMs, lint, proof of the memory stand-in
	@mkdir -p build/fpga; python3 fpga/tools/check_pins.py && python3 fpga/tools/gen_rom.py build/fpga/rom
	@python3 fpga/sim/test_same.py
	@python3 fpga/sim/bd_netlist.py --check
	@verilator --lint-only -Wall -Wno-DECLFILENAME -Wno-PINCONNECTEMPTY -Wno-TIMESCALEMOD -DLINT_ONLY --timing -Isrc --top-module cleo_nexys \
	  fpga/lint.vlt fpga/rtl/*.v fpga/sim/xilinx_prims.v fpga/sim/ip_models.v fpga/sim/bd_netlist.v $(FPGA_SRC) && echo "lint done"
	@PATH=$(OSS):$$PATH python3 fpga/formal/run.py build/fpga/formal

fpga-sim: ## FPGA prototype: every demo on the block design, J at a time (CASES=<names>, FPGA_SHARD=k/n)
	@$(FPGA_VER) python3 fpga/sim/run.py build/fpga/sim -j $(or $(J),4) $(if $(FPGA_SHARD),--shard $(FPGA_SHARD)) $(CASES)

fpga-tools: ## FPGA prototype: tests of the scripts, on a capture of case d1
	@$(FPGA_VER) python3 fpga/sim/run.py build/fpga/tools d1 && python3 fpga/sim/test_tools.py build/fpga/tools/res/d1/b.hex

VIVADO ?= vivado
fpga-build: ## FPGA prototype: Vivado 2023.2 project, bitstream and release files (ID=<7 hex digits>), in build/fpga/cleo_nexys
	@$(VIVADO) -mode batch -nojournal -log build/fpga/vivado.log -source fpga/vivado/create_project.tcl \
	  -tclargs $(CURDIR)/build/fpga/cleo_nexys $(or $(ID),0000000) build > /dev/null || { grep '^ERROR' build/fpga/vivado.log; exit 1; }
	@grep '^RESULT' build/fpga/vivado.log; python3 fpga/tools/release.py build/fpga/cleo_nexys build/fpga/release

PADS = SIM_BUILD=sim_build/sigrok/build JSPE_DEFINES=-DJSPE_SIGROK FST= COCOTB_PLUSARGS=+vcd=$(abspath $(VCD))
scenario: ## run scenario S=<yaml> (BACKEND=iss|rtl|board; rtl: VCD=<file> records the pads)
ifeq ($(BACKEND),rtl)
	@$(MAKE) -s -C test JSPE_MEM=$(MEM) $(if $(VCD),$(PADS)) COCOTB_TEST_MODULES=test_scenario SCENARIO=$(abspath $(S)) > test/last.log 2>&1; python3 scripts/test_summary.py test/results.xml test/last.log $(NOW)
else
	@python3 host/scenario.py $(S) --backend $(or $(BACKEND),iss) --out build
endif

# RND2 (D283): N seeds per program in the ISS; rnd-rtl: N seeds of test/test_rnd.py (UART, SPI, I2C), one process per
# seed, J at a time; results in build/rnd_rtl
N ?= 200
S0 ?= 0
rnd: ## random regression in the ISS, N seeds per program
	@JSPE_RND_SEEDS=$(N) JSPE_LINT=error PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q -p xdist.plugin -n auto --dist worksteal sw/tests/test_rnd.py 2>&1 | tail -15
# a parallel run that left no results file (crash, build error) counts as one failure, so the summary shows it
NO_RES = [ -s $(1) ] || echo "<testsuites><testcase name=\"$(basename $(notdir $(1)))\"><failure message=\"no results, see its log\"/></testcase></testsuites>" > $(1)
RD = $(CURDIR)/build/rnd_rtl
rnd-rtl: ## random regression on the RTL, N seeds from S0, J in parallel
	@PWD=$(CURDIR)/test $(MAKE) -s -C test sim_build/rtl/sim.vvp > test/last.log 2>&1 || { echo "build failed: test/last.log"; exit 1; }
	@rm -rf build/rnd_rtl; mkdir -p build/rnd_rtl/res build/rnd_rtl/log
	@seq $(S0) $$(($(S0) + $(N) - 1)) | xargs -P $(J) -I{} sh -c 'PWD=$(CURDIR)/test JSPE_RND_SEED0={} JSPE_RND_SEEDS=1 $(MAKE) -s -C test FST=-none COCOTB_TEST_MODULES=test_rnd COCOTB_RESULTS_FILE=$(RD)/res/seed{}.xml > $(RD)/log/seed{}.log 2>&1 || { $(call NO_RES,$(RD)/res/seed{}.xml); false; }'; s=$$?; \
	 python3 scripts/test_summary.py $(RD)/res $(RD)/log $(NOW) && exit $$s

# Verilator line / branch / expression / toggle coverage (D284) of every system test (J at a time) and every block test;
# points per module in build/cov/summary.txt (OSS Verilator, the venv's cocotb)
COV_ARGS = SIM=verilator SIM_BUILD=sim_build/cov FST=
COVD = $(CURDIR)/build/cov
cov: ## Verilator coverage of system and block tests, build/cov/summary.txt
	@rm -rf build/cov test/sim_build/cov test/unit/sim_build/cov_jspe_*; mkdir -p build/cov/res build/cov/log
	@export PATH=$(CURDIR)/.venv/bin:$(OSS):$$PATH COMPILE_ARGS="--coverage --timing -Wno-fatal -Wno-lint -Wno-style -Wno-TIMESCALEMOD" JSPE_COV_DIR=$(COVD); \
	 PWD=$(CURDIR)/test $(MAKE) -s -C test $(COV_ARGS) sim_build/cov/Vtop > $(COVD)/build.log 2>&1 || { echo "cov build failed: build/cov/build.log"; exit 1; }; \
	 python3 scripts/gl_all.py $(COV_ARGS) -- $(COVD)/res $(COVD)/log $(J) $(GL_TMO) $(M); \
	 ls -d test/unit/jspe_* | xargs -n1 basename | xargs -P $(J) -I{} sh -c 'COCOTB_PLUSARGS=+verilator+coverage+file+$(COVD)/unit_{}.dat $(MAKE) -s -C test/unit B={} SIM=verilator SIM_BUILD=sim_build/cov_{} COCOTB_RESULTS_FILE=$(COVD)/res/unit_{}.xml > $(COVD)/log/unit_{}.log 2>&1 || { $(call NO_RES,$(COVD)/res/unit_{}.xml); false; }'; s=$$?; \
	 python3 scripts/test_summary.py $(COVD)/res $(COVD)/log $(NOW) || s=1; \
	 python3 scripts/cov_summary.py $(COVD)/*.dat > $(COVD)/summary.txt || s=1; cat $(COVD)/summary.txt; exit $$s

ir-drop: ## IR drop of GDS run RUN=<id> with OpenROAD in Docker (docs/17_power.md; the PDK: make gl-fetch RUN=<id>)
	@test -n "$(RUN)" || { echo "usage: make ir-drop RUN=<gds run id>"; exit 1; }
	@PDK_ROOT=$(PDK_ROOT) scripts/ir_drop.sh $(RUN)

swtest: venv-check ## pytest sw/tests without the slow ones
	@JSPE_LINT=error PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q -p xdist.plugin -n auto --dist worksteal -m "not slow" sw/tests 2>&1 | tail -15

swtest-all: venv-check ## pytest sw/tests including slow ones (> 20 s each)
	@JSPE_LINT=error PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q -p xdist.plugin -n auto --dist worksteal sw/tests 2>&1 | tail -15

micropython: venv-check ## host/ files under the MicroPython Unix build, the board served by the simulator (MICROPYTHON=<path>)
	@python3 sw/tests/run_micropython.py $(if $(J),-j $(J)) $(M)

cover-iss: venv-check ## swtest with functional coverage of the ISS (sw/tests/iss_cover.py): bins reached and empty
	@rm -rf build/iss_cover; JSPE_COVER=build/iss_cover $(MAKE) -s swtest; python3 sw/tests/iss_cover.py build/iss_cover --check

sigrok: venv-check ## sigrok-cli decode of RTL waveforms -> docs/10_verification.md 14 (M="<test modules>" for a part)
	@python3 scripts/sigrok_run.py $(M)

margin: venv-check ## ISS timing margin sweeps -> docs/10_verification.md 16 + docs/images/margin_*.svg
	@python3 scripts/margin.py

clean: ## remove simulation output, logs and build/
	rm -rf test/sim_build test/unit/sim_build test/*.xml test/unit/*.xml test/*.log test/unit/*.log build

# the comparison needs the tag, and a clone with --depth 1 or of a CI checkout has none; a source ZIP has no .git at all
freeze-check: ## src/ and info.yaml equal the tag rtl-freeze
	@if [ ! -e .git ]; then echo "SKIPPED: src/ against the tag rtl-freeze, because this folder is no git clone"; \
	 else git rev-parse --git-dir > /dev/null || exit 1; \
	  git rev-parse -q --verify refs/tags/rtl-freeze > /dev/null || { echo "no tag rtl-freeze: run git fetch --tags" >&2; exit 1; }; \
	  git diff --exit-code --stat refs/tags/rtl-freeze -- src info.yaml && echo "src/ and info.yaml equal rtl-freeze"; fi

check: venv-check freeze-check ## quick check: RTL freeze, lint, structure, generated ISA files, ISA card, ISA tutorial, files/ index, test index, program sizes, budgets, scenario images, CI tables, diagrams, doc_lint
	@$(MAKE) -s lint && $(MAKE) -s lint MEM=flop
	@$(MAKE) -s struct && $(MAKE) -s struct MEM=flop
	@python3 sw/gen_isa.py --check
	@python3 scripts/formal_prog.py --check
	@python3 scripts/isa_card.py --check
	@python3 scripts/tutorial_check.py
	@[ ! -e .git ] || { python3 scripts/files_index.py --check && python3 scripts/test_index.py --check; }
	@python3 scripts/program_sizes.py --check
	@python3 scripts/budgets.py --check
	@python3 scripts/scn_load.py check
	@python3 scripts/ci_stats.py --check
	@python3 diagrams/gen/check.py
	@if [ -e .git ]; then python3 scripts/doc_lint.py; \
	 else echo "SKIPPED without .git: RTL freeze, files/ index, test index, doc_lint. They need a git clone"; fi

venv-check: ## fail unless this repo's .venv is active (in the container: its own environment, CLEO_VENV)
	@[ -n "$$VIRTUAL_ENV" ] && { [ "$$VIRTUAL_ENV" -ef "$(CURDIR)/.venv" ] || [ "$$VIRTUAL_ENV" = "$$CLEO_VENV" ]; } || { echo "error: .venv is not active (VIRTUAL_ENV='$$VIRTUAL_ENV'). Run: . .venv/bin/activate   (setup: template/README.md)" >&2; exit 1; }

help: ## list the targets
	@sed -n 's/^\([a-z][a-z0-9-]*\):.*## /\1\t/p' $(firstword $(MAKEFILE_LIST)) | awk -F'\t' '{printf "  %-18s %s\n", $$1, $$2}'
