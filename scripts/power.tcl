# OpenSTA power of one corner (D453, power.yaml). Environment: STD_LIB SRAM_LIB NETLIST SPEF SDC, VCD (empty = no
# activity file: the flow's default activity), PERIOD (ns; replaces the SDC's 20 ns clock), SDC_OUT (the SDC with that clock)
read_liberty $::env(STD_LIB)
read_liberty $::env(SRAM_LIB)
read_verilog $::env(NETLIST)
link_design tt_um_notcleo_jspe
set f [open $::env(SDC)]
set sdc [read $f]
close $f
if {![regsub {create_clock -name clk -period 20\.0000} $sdc "create_clock -name clk -period $::env(PERIOD)" sdc]} {
  puts "ERROR: clock not found in the SDC"
  exit 1
}
set f [open $::env(SDC_OUT) w]
puts $f $sdc
close $f
read_sdc $::env(SDC_OUT)
read_spef $::env(SPEF)
report_parasitic_annotation
if {$::env(VCD) ne ""} {
  read_vcd -scope tb/user_project $::env(VCD)
  report_activity_annotation -report_unannotated
}
puts "=== total"
report_power -format text -digits 6
puts "=== sram"
report_power -instances [get_cells {u_mem.u_sram}] -digits 6
puts "=== end"
exit 0
