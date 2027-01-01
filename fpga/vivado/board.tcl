# One board from the Hardware Manager. Runs in Vivado and Vivado Lab Edition; started by fpga/run.sh.
#   board.tcl list
#   board.tcl program <a|b> <folder with the .bit and .ltx files> [cable serial]
#   board.tcl record  <a|b> <folder with the .bit and .ltx files> <folder for the captures> [cable serial]
# record: arms the ILA, waits for a demo, saves it as CSV and VCD under the demo's number, and arms again. Ctrl-C ends it.
# Every failure ends with a line that starts with ERROR and exit code 1.
if {![info exists PAUSE]} { set PAUSE 2000 }
proc board_of {x} { return [dict get {a {arty xc7a100t} b {nexys_video xc7a200t}} $x] }

# opens every cable in turn, or only the one with this serial number; returns {target serial part} of each.
# part is "busy" when the cable does not open, "none" when no FPGA answers behind it
proc cables {{only ""}} {
  set l {}
  foreach t [get_hw_targets -quiet] {
    set serial [lindex [split $t /] end]
    if {$only ne "" && $only ne $serial} { continue }
    set p busy
    if {![catch { current_hw_target $t; open_hw_target -quiet; set up [get_property IS_OPENED $t] }] && $up} {
      set d [lindex [get_hw_devices -quiet] 0]
      set p [expr {$d eq "" ? "none" : [get_property PART $d]}]
      close_hw_target -quiet
    }
    lappend l [list $t $serial $p]
  }
  return $l
}

# the one cable with the FPGA of board x. A busy cable or none at all may only need a moment: looks again for 20 seconds
proc pick {x serial} {
  lassign [board_of $x] name part
  for {set try 1} {1} {incr try} {
    set all [cables $serial]
    set hit [lsearch -all -inline -glob -index 2 $all ${part}*]
    if {[llength $hit] == 1} { break }
    set busy [lsearch -all -inline -exact -index 2 $all busy]
    if {[llength $hit] > 1 || $try >= 10 || ([llength $all] && ![llength $busy])} {
      foreach c $busy { catch { current_hw_target [lindex $c 0]; open_hw_target } e; puts "NOTE cable [lindex $c 1] is busy: $e" }
      set found {}
      foreach c $all { lappend found "[lindex $c 1] [lindex $c 2]" }
      error "board [string toupper $x] ($name, $part): [llength $hit] cables fit, expected 1. Found: [expr {[llength $found] ? [join $found {, }] : {no cable}}]"
    }
    puts "NOTE board [string toupper $x]: [expr {[llength $busy] ? {a cable is busy} : {no cable yet}}], looking again ($try of 9)"
    flush stdout
    after $::PAUSE
  }
  current_hw_target [lindex $hit 0 0]
  open_hw_target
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

# first free name: d05_a, then d05_a_2, d05_a_3; a capture is never overwritten
proc free {base} {
  set n $base
  for {set i 2} {[file exists $n.csv] || [file exists $n.vcd]} {incr i} { set n ${base}_$i }
  return $n
}

# the DONE pin as the FPGA reports it; program_hw_devices has already given an error if the start failed
proc done {d} {
  foreach p {REGISTER.CONFIG_STATUS.BIT14_DONE_PIN REGISTER.IR.BIT5_DONE} {
    if {![catch { get_property $p $d } v] && $v ne ""} { return $v }
  }
  return unknown
}

proc record {d x out} {
  file mkdir $out
  refresh_hw_device -quiet $d
  set ila [lindex [get_hw_ilas -quiet -of_objects $d] 0]
  if {$ila eq ""} { error "no ILA found: program the board first" }
  set_property CONTROL.DATA_DEPTH 32768 $ila
  set_property CONTROL.TRIGGER_POSITION 0 $ila
  set_property CONTROL.TRIGGER_MODE BASIC_ONLY $ila
  set_property CONTROL.CAPTURE_MODE BASIC $ila
  set_property TRIGGER_COMPARE_VALUE eq1'b1 [get_hw_probes *ila_trig -of_objects $ila]
  set_property CAPTURE_COMPARE_VALUE eq1'b1 [get_hw_probes *ila_valid -of_objects $ila]
  while {1} {
    run_hw_ila $ila
    puts "READY board [string toupper $x]: waiting for a demo"
    flush stdout
    wait_on_hw_ila $ila
    set data [upload_hw_ila_data $ila]
    write_hw_ila_data -force -csv_file $out/last_$x.csv $data
    set base [free $out/d[format %02d [demo_of $out/last_$x.csv]]_$x]
    file rename $out/last_$x.csv $base.csv
    write_hw_ila_data -force -vcd_file $base.vcd $data
    puts "SAVED $base.csv"
    flush stdout
  }
}

proc main {argv} {
  lassign $argv cmd x dir a b
  open_hw_manager -quiet
  connect_hw_server -url localhost:[expr {[info exists ::env(HW_PORT)] ? $::env(HW_PORT) : 3121}]
  switch $cmd {
    list {
      set l [cables]
      foreach c $l {
        puts "CABLE [lindex $c 1]  [string map {none {no FPGA answers: is the board on?}} [lindex $c 2]]"
        if {[lindex $c 2] eq "busy"} { catch { current_hw_target [lindex $c 0]; open_hw_target } e; puts "NOTE $e" }
      }
      if {![llength $l]} { puts "CABLE none found: cable driver, power switch, USB cable?" }
    }
    program {
      set d [pick $x $a]
      files $d $x $dir
      program_hw_devices $d
      refresh_hw_device -quiet $d
      set v [done $d]
      puts "PROGRAMMED DONE=$v"
      if {$v eq "0"} { error "board [string toupper $x] did not start: DONE=0" }
    }
    record {
      set d [pick $x $b]
      files $d $x $dir
      record $d $x $a
    }
    default { error "list, program or record" }
  }
}
if {![info exists TEST]} {
  if {[catch { main $argv } e]} {
    puts [expr {[string match ERROR* $e] ? $e : "ERROR: $e"}]
    exit 1
  }
}
