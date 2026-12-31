# One board from the Hardware Manager. Runs in Vivado and Vivado Lab Edition; started by fpga/run.sh.
#   board.tcl list
#   board.tcl program <a|b> <folder with the .bit and .ltx files> [cable serial]
#   board.tcl record  <a|b> <folder with the .bit and .ltx files> <folder for the captures> [cable serial]
# record: arms the ILA, waits for a demo, saves it as CSV and VCD under the demo's number, and arms again. Ctrl-C ends it.
proc board_of {x} { return [dict get {a {arty xc7a100t} b {nexys_video xc7a200t}} $x] }

# opens every cable in turn; returns {target serial part} of each
proc cables {} {
  set l {}
  foreach t [get_hw_targets -quiet] {
    set serial [lindex [split $t /] end]
    if {[catch { current_hw_target $t; open_hw_target -quiet }]} {
      lappend l [list $t $serial busy]
      continue
    }
    set p [get_property PART [lindex [get_hw_devices -quiet] 0]]
    lappend l [list $t $serial $p]
    close_hw_target -quiet
  }
  return $l
}

proc pick {x serial} {
  lassign [board_of $x] name part
  set hit {}
  foreach c [cables] {
    if {[string match ${part}* [lindex $c 2]] && ($serial eq "" || $serial eq [lindex $c 1])} { lappend hit $c }
  }
  if {[llength $hit] != 1} {
    error "board [string toupper $x] ($name, $part): [llength $hit] cables fit, expected 1. See: run.sh list"
  }
  current_hw_target [lindex $hit 0 0]
  open_hw_target -quiet
  set d [lindex [get_hw_devices ${part}*] 0]
  current_hw_device $d
  puts "BOARD [string toupper $x] $name, cable [lindex $hit 0 1], [lindex $hit 0 2]"
  return $d
}

proc files {d x dir} {
  lassign [board_of $x] name part
  foreach e {bit ltx} { if {![file exists $dir/$name.$e]} { error "$dir/$name.$e is missing" } }
  set_property PROGRAM.FILE $dir/$name.bit $d
  set_property PROBES.FILE $dir/$name.ltx $d
  set_property FULL_PROBES.FILE $dir/$name.ltx $d
}

# demo number of the capture: bits 47:44 of ila_data in the first sample
proc demo_of {csv} {
  set f [open $csv]
  set head [split [gets $f] ,]
  set row [split [gets $f] ,]
  if {[string match -nocase "*radix*" [lindex $row 0]]} { set row [split [gets $f] ,] }
  close $f
  set k [lsearch -glob $head *ila_data*]
  return [scan [string index [format %020s [string trim [lindex $row $k]]] 8] %x]
}

proc record {d x out} {
  file mkdir $out
  refresh_hw_device -quiet $d
  set ila [lindex [get_hw_ilas -quiet -of_objects $d] 0]
  if {$ila eq ""} { error "no ILA found: program the board first" }
  set_property CONTROL.DATA_DEPTH 16384 $ila
  set_property CONTROL.TRIGGER_POSITION 0 $ila
  set_property CONTROL.TRIGGER_MODE BASIC_ONLY $ila
  set_property CONTROL.CAPTURE_MODE BASIC $ila
  set_property TRIGGER_COMPARE_VALUE eq1'b1 [get_hw_probes *ila_trig -of_objects $ila]
  set_property CAPTURE_COMPARE_VALUE eq1'b1 [get_hw_probes *ila_valid -of_objects $ila]
  while {1} {
    run_hw_ila -quiet $ila
    puts "READY board [string toupper $x]: waiting for a demo"
    flush stdout
    wait_on_hw_ila -quiet $ila
    set data [upload_hw_ila_data -quiet $ila]
    write_hw_ila_data -quiet -force -csv_file $out/last_$x.csv $data
    set base $out/d[format %02d [demo_of $out/last_$x.csv]]_$x
    file rename -force $out/last_$x.csv $base.csv
    write_hw_ila_data -quiet -force -vcd_file $base.vcd $data
    puts "SAVED $base.csv"
  }
}

proc main {argv} {
  lassign $argv cmd x dir a b
  open_hw_manager -quiet
  connect_hw_server -quiet -url localhost:3121
  switch $cmd {
    list {
      set l [cables]
      foreach c $l { puts "CABLE [lindex $c 1]  [lindex $c 2]" }
      if {![llength $l]} { puts "CABLE none found: cable driver, power switch, USB cable?" }
    }
    program {
      set d [pick $x $a]
      files $d $x $dir
      program_hw_devices $d
      refresh_hw_device -quiet $d
      puts "PROGRAMMED DONE=[get_property REGISTER.CONFIG_STATUS.BIT14_DONE_PIN $d]"
    }
    record {
      set d [pick $x $b]
      files $d $x $dir
      record $d $x $a
    }
    default { error "list, program or record" }
  }
}
if {![info exists TEST]} { main $argv }
