# Vivado project for the GUI: fpga/vivado/<board>/cleo_<board>.xpr (make -C fpga project BOARD=<board>). It points to the
# repository's files, nothing is copied; rebuild it at any time
source [file join [file dirname [file normalize [info script]]] files.tcl]
set p $f/vivado/$board
create_project -force cleo_$board $p -part $part
add_files -norecurse [concat $src [glob $f/rtl/*.v] [glob $r/src/*.vh] $f/rom/images.mem]
set_property file_type "Verilog Header" [get_files *.vh]
add_files -fileset constrs_1 -norecurse [list $f/constraints/$board.xdc $f/constraints/common.xdc]
set_property include_dirs $r/src [current_fileset]
set_property generic $gen [current_fileset]
set_property top fpga_top [current_fileset]
set_property source_mgmt_mode None [current_project]
puts "RESULT project $p/cleo_$board.xpr"
