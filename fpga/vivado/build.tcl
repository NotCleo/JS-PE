# SPDX-License-Identifier: Apache-2.0
# Synthesis, implementation, bitstream and reports of the open project. Called by create_project.tcl, or from the Tcl
# console of the opened project: source <repository>/fpga/vivado/build.tcl
set out [get_property DIRECTORY [current_project]]
set jobs 6
set_property STEPS.PHYS_OPT_DESIGN.IS_ENABLED true [get_runs impl_1]
set_property STEPS.PLACE_DESIGN.ARGS.DIRECTIVE Explore [get_runs impl_1]
reset_run synth_1
launch_runs synth_1 -jobs $jobs
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} { error "synthesis failed: [get_property STATUS [get_runs synth_1]]" }
launch_runs impl_1 -to_step write_bitstream -jobs $jobs
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} { error "implementation failed: [get_property STATUS [get_runs impl_1]]" }
open_run impl_1
file mkdir $out/reports
report_utilization -file $out/reports/utilization.rpt
report_utilization -hierarchical -hierarchical_depth 3 -file $out/reports/utilization_hier.rpt
report_timing_summary -max_paths 5 -file $out/reports/timing.rpt
report_clock_interaction -file $out/reports/clock_interaction.rpt
report_clocks -file $out/reports/clocks.rpt
report_cdc -details -file $out/reports/cdc.rpt
report_methodology -file $out/reports/methodology.rpt
report_drc -file $out/reports/drc.rpt
set wns [get_property SLACK [get_timing_paths -delay_type max]]
set whs [get_property SLACK [get_timing_paths -delay_type min]]
puts "RESULT WNS $wns ns, WHS $whs ns"
if {$wns < 0 || $whs < 0} { error "timing not met" }
