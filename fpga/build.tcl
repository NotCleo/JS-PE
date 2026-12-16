# Vivado batch build, non-project mode: run in fpga/build/ (make -C fpga bit). Reports here, bitstreams in fpga/handover/
set_param general.maxThreads 8
set f [file normalize [file join [file dirname [info script]]]]
set r [file dirname $f]
set part xc7a100tcsg324-1
# the chip's own source list, without the SRAM macro's port stub
set fp [open $r/info.yaml]; set y [read $fp]; close $fp
set src {}
foreach {_ n} [regexp -all -inline -- {- "([a-zA-Z0-9_]+\.v)"} $y] { if {![string match *_bb.v $n]} { lappend src $r/src/$n } }
read_verilog $src
read_verilog [glob $f/rtl/*.v]
read_mem $f/rom/images.mem
read_xdc $f/constraints/arty_a7_100.xdc
set gen [list ROM=$f/rom/images.mem]
if {[info exists netsim]} { lappend gen MS50=5000 MS40=4000 DEBMS=1 DEB100=20 }
synth_design -top fpga_top -part $part -include_dirs $r/src -generic $gen
if {[info exists netsim]} { write_verilog -force -mode funcsim net.v; return }
opt_design
place_design
phys_opt_design
route_design
report_timing_summary -file timing.rpt
report_utilization -file util.rpt
report_utilization -hierarchical -file util_hier.rpt
report_cdc -file cdc.rpt
report_clock_interaction -file clocks.rpt
report_methodology -file methodology.rpt
report_drc -file drc.rpt
report_io -file io.rpt
write_checkpoint -force top.dcp
set wns [get_property SLACK [get_timing_paths -setup -max_paths 1 -nworst 1]]
set whs [get_property SLACK [get_timing_paths -hold -max_paths 1 -nworst 1]]
puts "RESULT WNS $wns WHS $whs"
foreach c {CLKOUT0 CLKOUT1} {
  set k [get_clocks -of_objects [get_pins u_clk/u_mmcm/$c]]
  puts "RESULT $k period [get_property PERIOD $k] setup [get_property SLACK [get_timing_paths -setup -from $k -to $k]] hold [get_property SLACK [get_timing_paths -hold -from $k -to $k]]"
}
if {$wns < 0 || $whs < 0} { puts "ERROR: timing not met, no bitstream"; exit 1 }
write_bitstream -force $f/handover/cleo_arty_a7_100.bit
write_cfgmem -force -format bin -interface SPIx4 -size 16 -loadbit "up 0x0 $f/handover/cleo_arty_a7_100.bit" $f/handover/cleo_arty_a7_100.bin
file delete $f/handover/cleo_arty_a7_100.prm
