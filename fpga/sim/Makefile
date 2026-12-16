SIM = icarus
TOPLEVEL_LANG = verilog
R := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
SRCS := $(shell sed -n 's/^ *- "\(.*\.v\)"/\1/p' $(R)/info.yaml | grep -v _bb.v)
VERILOG_SOURCES = $(R)/fpga/sim/tb.v $(wildcard $(R)/fpga/rtl/*.v) $(addprefix $(R)/src/,$(SRCS))
COMPILE_ARGS += -DSIM -I$(R)/src -P tb.ROM=\"$(R)/fpga/rom/images.mem\"
TOPLEVEL = tb
COCOTB_TEST_MODULES = test_fpga
export PYTHONPATH := $(R)/fpga/sim:$(R)/fpga/tools:$(PYTHONPATH)
include $(shell cocotb-config --makefiles)/Makefile.sim
