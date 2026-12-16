# board, part, source list and generics for build.tcl and make_project.tcl; first tclarg = board
set parts {arty_a7_100 xc7a100tcsg324-1 arty_s7_25 xc7s25csga324-1}
set board [expr {[llength $argv] ? [lindex $argv 0] : "arty_a7_100"}]
if {![dict exists $parts $board]} { puts "ERROR: unknown board $board, known: [dict keys $parts]"; exit 1 }
set part [dict get $parts $board]
if {![llength [get_parts -quiet $part]]} { puts "ERROR: this Vivado has no device support for $part (fpga/README.md)"; exit 1 }
set f [file dirname [file normalize [info script]]]
set r [file dirname $f]
# the chip's own source list, without the SRAM macro's port stub
set fp [open $r/info.yaml]; set y [read $fp]; close $fp
set src {}
foreach {_ n} [regexp -all -inline -- {- "([a-zA-Z0-9_]+\.v)"} $y] { if {![string match *_bb.v $n]} { lappend src $r/src/$n } }
set gen [list ROM=$f/rom/images.mem]
