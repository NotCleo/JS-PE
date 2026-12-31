# vivado -mode batch -source fpga/vivado/build.tcl -tclargs <arty|nexys_video> <output dir> <build id, 7 hex digits>
# Non-project flow with Vivado 2023.2. The ILA core is AMD's, generated here and only present in the bitstream.
lassign $argv board out id
set part [dict get {arty xc7a100ticsg324-1L nexys_video xc7a200tsbg484-1} $board]
set top ${board}_top
set root [file normalize [file dirname [info script]]/../..]
set out [file normalize $out]
file mkdir $out
create_project -in_memory -part $part
set_param general.maxThreads 6

# Cleo's sources as info.yaml lists them, without the macro's black box
set f [open $root/info.yaml]
foreach line [split [read $f] "\n"] {
  if {[regexp {^\s+- "([a-z0-9_A-Z]+\.v)"} $line -> v] && ![string match RM_IHPSG13* $v]} {
    read_verilog $root/src/$v
  }
}
close $f
read_verilog [glob $root/fpga/rtl/cleo_*.v]
read_verilog $root/fpga/rtl/$top.v
read_xdc $root/fpga/constr/$board.xdc
read_xdc $root/fpga/constr/timing.xdc
set_property used_in_synthesis false [get_files timing.xdc]
set rom [expr {$board eq "arty" ? "rom_a.hex" : "rom_b.hex"}]
set gen [list -generic ROM_FILE=$out/$rom -generic BUILD_ID=32'h0$id]
if {$board ne "arty"} { lappend gen -generic FONT_FILE=$out/font.hex }
synth_design -top $top -part $part -include_dirs $root/src {*}$gen -flatten_hierarchy rebuilt

# ILA: 80 data bits stored only when a pad of Cleo changes, 16384 samples; hub on the free-running clock
create_debug_core u_ila ila
set_property -dict {C_DATA_DEPTH 16384 C_TRIGIN_EN false C_TRIGOUT_EN false C_ADV_TRIGGER false C_INPUT_PIPE_STAGES 1
                    C_EN_STRG_QUAL true ALL_PROBE_SAME_MU true ALL_PROBE_SAME_MU_CNT 2} [get_debug_cores u_ila]
connect_debug_port u_ila/clk [get_nets -of_objects [get_pins u_core/u_clk/u_mux/O]]
proc bits {name n} {
  if {$n == 1} { return [get_nets u_core/$name] }
  set l {}
  for {set k 0} {$k < $n} {incr k} { lappend l [get_nets u_core/${name}\[$k\]] }
  return $l
}
set first 1
foreach {name n} {ila_data 80 ila_valid 1 ila_trig 1} {
  if {!$first} { create_debug_port u_ila probe }
  set p [lindex [lsort -dictionary [get_debug_ports u_ila/probe*]] end]
  set_property port_width $n $p
  set_property PROBE_TYPE [expr {$name eq "ila_data" ? "DATA" : "DATA_AND_TRIGGER"}] $p
  connect_debug_port $p [bits $name $n]
  set first 0
}
set_property C_CLK_INPUT_FREQ_HZ 100000000 [get_debug_cores dbg_hub]
set_property C_ENABLE_CLK_DIVIDER false [get_debug_cores dbg_hub]
set_property C_USER_SCAN_CHAIN 1 [get_debug_cores dbg_hub]
connect_debug_port dbg_hub/clk [get_nets -of_objects [get_pins u_core/u_clk/u_b100/O]]

opt_design
place_design
phys_opt_design
route_design
set wns [get_property SLACK [get_timing_paths -delay_type max]]
if {$wns < 0.2} {
  phys_opt_design -directive AggressiveExplore
  route_design -directive Explore
}

report_utilization -file $out/$board.util.rpt
report_utilization -hierarchical -hierarchical_depth 3 -file $out/$board.util_hier.rpt
report_timing_summary -max_paths 5 -file $out/$board.timing.rpt
report_clock_interaction -file $out/$board.cdc.rpt
report_methodology -file $out/$board.methodology.rpt
report_drc -file $out/$board.drc.rpt
set wns [get_property SLACK [get_timing_paths -delay_type max]]
set whs [get_property SLACK [get_timing_paths -delay_type min]]
puts "RESULT $board WNS $wns ns, WHS $whs ns"
if {$wns < 0 || $whs < 0} { error "timing not met" }
write_debug_probes -force $out/$board.ltx
write_bitstream -force $out/$board.bit
write_checkpoint -force $out/$board.dcp
