# Makefile
# See https://docs.cocotb.org/en/stable/quickstart.html for more info

# defaults
SIM ?= icarus
FST ?= -fst # Use more efficient FST format
TOPLEVEL_LANG ?= verilog
SRC_DIR = $(PWD)/../src
PROJECT_SOURCES = tt_um_notcleo_jspe.v jspe_pins.v jspe_eth_smp.v jspe_eth_rx.v jspe_eth_dpll.v jspe_eth_crc.v jspe_link.v jspe_mem.v jspe_engine.v jspe_seq.v jspe_alu.v jspe_timer.v jspe_shift.v jspe_epins.v jspe_arb.v jspe_fifo.v jspe_sig.v jspe_lfsr.v jspe_feed.v RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v
# PDK behavioural model of the SRAM macro (Apache-2.0, vendored: the CI test job has no PDK)
SRAM_MODELS = $(PWD)/ihp_sram/RM_IHPSG13_1P_core_behavioral_bm_bist.v $(PWD)/ihp_sram/RM_IHPSG13_1P_512x16_c2_bm_bist.v

# separate build dirs: the memory define does not trigger a rebuild
MEMSUF = $(if $(filter flop,$(JSPE_MEM)),_flop)

ifneq ($(GATES),yes)

# RTL simulation:
SIM_BUILD				= sim_build/rtl$(MEMSUF)
VERILOG_SOURCES += $(addprefix $(SRC_DIR)/,$(PROJECT_SOURCES))

else

# Gate level simulation:
SIM_BUILD				= sim_build/gl$(MEMSUF)
COMPILE_ARGS    += -DGL_TEST
COMPILE_ARGS    += -DSIM
# Cell models for the PDK in $(PDK) (ihp-sg13cmos5l or ihp-sg13g2), e.g. sg13cmos5l_stdcell.v
PDK ?= ihp-sg13cmos5l
PDK_CELL_PREFIX = $(patsubst ihp-%,%,$(PDK))
PDK_LIBS_REF = $(PDK_ROOT)/$(PDK)/libs.ref
VERILOG_SOURCES += $(PDK_LIBS_REF)/$(PDK_CELL_PREFIX)_io/verilog/$(PDK_CELL_PREFIX)_io.v
# Newer PDK versions ship the UDP (user-defined primitive) models in a separate file
VERILOG_SOURCES += $(wildcard $(PDK_LIBS_REF)/$(PDK_CELL_PREFIX)_stdcell/verilog/$(PDK_CELL_PREFIX)_udp.v)
VERILOG_SOURCES += $(PDK_LIBS_REF)/$(PDK_CELL_PREFIX)_stdcell/verilog/$(PDK_CELL_PREFIX)_stdcell.v

# this gets copied in by the GDS action workflow
VERILOG_SOURCES += $(PWD)/gate_level_netlist.v

# Random power-up (D441, default on): every reset flop and the SRAM array / read register start from seeded random
# 0/1 as on silicon, instead of the models' X. Seed printed at time 0; JSPE_SEED=<n> repeats a run, GL_RAND=0 = PDK X.
GL_RAND ?= 1
ifeq ($(GL_RAND),1)
ifeq ($(origin JSPE_SEED),undefined)
JSPE_SEED := $(shell echo $$(($$(od -An -N4 -tu4 /dev/urandom) % 2147483647)))
endif
GL_CELLS_SRC = $(PDK_LIBS_REF)/$(PDK_CELL_PREFIX)_stdcell/verilog/$(PDK_CELL_PREFIX)_stdcell.v
GL_CELLS = $(SIM_BUILD)/stdcell_rand.v
VERILOG_SOURCES := $(filter-out $(GL_CELLS_SRC),$(VERILOG_SOURCES)) $(GL_CELLS) $(PWD)/gl_rand.v
COMPILE_ARGS    += -DJSPE_GL_RAND
COCOTB_PLUSARGS += +JSPE_SEED=$(JSPE_SEED)
endif

endif

VERILOG_SOURCES += $(SRAM_MODELS)
COMPILE_ARGS    += -DSIM $(JSPE_DEFINES)
# JSPE_SDF=<dir written by scripts/sdf_prep.py>: back-annotated gate level (D454), delay column JSPE_SDF_COL
ifeq ($(JSPE_SDF),)
COMPILE_ARGS    += -DFUNCTIONAL
else
COMPILE_ARGS    += -DJSPE_SDF -gspecify -ginterconnect -T$(or $(JSPE_SDF_COL),max)
VERILOG_SOURCES := $(patsubst %/gate_level_netlist.v,$(JSPE_SDF)/net.v,$(patsubst %/RM_IHPSG13_1P_512x16_c2_bm_bist.v,$(JSPE_SDF)/sram.v,$(VERILOG_SOURCES))) $(PWD)/sdf_check.v $(JSPE_SDF)/checks.v
COCOTB_PLUSARGS += +sdf=$(JSPE_SDF)/top.sdf $(SDF_VERBOSE)
endif
# SRAM build by default (D131); flop fallback: make JSPE_MEM=flop (128 words)
ifeq ($(JSPE_MEM),flop)
COMPILE_ARGS    += -DJSPE_MEM_FLOP
export JSPE_MEM_WORDS = 128
endif

# Allow sharing configuration between design and testbench via `include`:
COMPILE_ARGS 		+= -I$(SRC_DIR)

# X_REC_V=<file written by scripts/x_rec.py>: records pads and registers for scripts/x_sat.py (D642)
ifneq ($(X_REC_V),)
COMPILE_ARGS    += -s jspe_x_rec
VERILOG_SOURCES += $(X_REC_V)
COCOTB_PLUSARGS += +xrec=$(X_REC) +xfrom=$(X_FROM)
endif

# Include the testbench sources:
VERILOG_SOURCES += $(PWD)/tb.v
TOPLEVEL = tb

# List test modules to run, separated by commas and without the .py suffix:
# trial modules first: sw/tests has modules of the same names, and some test modules put it in front of sys.path
COCOTB_TEST_MODULES = test_hotswap,test_trial_joybus,test_trial_tdm,test_trial_em4100,test_trial_qi,test_trial_maple,test_trial_lpc,test_slow_host,test_rows,test,test_uart,test_spi,test_i2c,test_ws2812,test_manchester,test_can,test_can_family,test_usb_ls,test_usb_family,test_concurrent,test_usecases,test_bridge,test_fault,test_monitor,test_measure,test_scenario,test_debug,test_ps2,test_eth,test_uart_family,test_i2c_family,test_spi_family,test_extras,test_f11,test_f12,test_eth_rx,test_rnd

# include cocotb's make rules to take care of the simulator setup
include $(shell cocotb-config --makefiles)/Makefile.sim

# D441: the cell library with ihp_dff_r replaced by the random power-up flop (after the include: not the default goal)
ifeq ($(GATES)$(GL_RAND),yes1)
$(GL_CELLS): $(GL_CELLS_SRC)
	@mkdir -p $(@D)
	@sed 's/\bihp_dff_r (/jspe_gl_dff_r u_rnd (/' $< > $@
	@test $$(grep -c 'jspe_gl_dff_r u_rnd' $@) -ge 8 || { echo "D441: no ihp_dff_r flops rewritten in $<"; rm -f $@; exit 1; }
	@! grep -qE '$(PDK_CELL_PREFIX)_(dl[a-z]*|s?lgcp|sdfbbp)_[0-9]' $(PWD)/gate_level_netlist.v || \
	 { echo "D441: netlist has a latch / set flop the random power-up does not cover"; rm -f $@; exit 1; }
endif
