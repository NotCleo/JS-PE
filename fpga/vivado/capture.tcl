# SPDX-License-Identifier: Apache-2.0
# Programs one Nexys Video with the two-Cleo design, runs all demos and records both Cleos in every one of them.
# Vivado: Tools > Run Tcl Script. Needs cleo_nexys.bit and cleo_nexys.ltx beside this file or in the opened project.
# Writes one folder and one zip file: console text, results, two captures per demo (CSV and VCD), Vivado's log.
# Afterwards these commands work in the Tcl console:
#   cleo_demo 3          start demo 3 and print what it says
#   cleo_say "hello"     type into demo 1;   cleo_esc   ends it
#   cleo_watch 60        print the console for 60 seconds
# "set cleo_no_run 1" before sourcing this file: only connect, without programming, and load the commands.

namespace eval cleo {
  variable here [file dirname [file normalize [info script]]]
  variable axi "" ilas {} rp 0 first 1 con "" line "" notes {} out "" log {}
  variable names {"self-test" "UART terminal" "SWD debugger" "hot swap" "OLED on SPI" "all engines at once" "I2C registers"
    "I2C with faults" "I2S audio" "PS/2 keyboard" "MDIO" "microSD"}
  variable word {passed FAILED skipped "not run"}
}

proc cleo::say {s} { puts "CLEO: $s"; flush stdout }
proc cleo::stop {s} { return -code error -errorinfo "" "\n\nCLEO STOPPED: [string trim [string map {{CLEO STOPPED: } {}} $s]]\n" }

# ---------------- files
proc cleo::find {name} {
  variable here
  set dirs [list $here [file dirname $here]]
  if {![catch {get_property DIRECTORY [current_project]} d] && $d ne ""} { lappend dirs $d $d/check }
  foreach d $dirs { if {[file exists $d/$name]} { return [file normalize $d/$name] } }
  return ""
}
proc cleo::files {} {
  set bit [find cleo_nexys.bit]
  set ltx [find cleo_nexys.ltx]
  if {$bit eq "" || $ltx eq ""} {
    stop "cleo_nexys.bit or cleo_nexys.ltx is missing. Put both beside capture.tcl, or open the project cleo_nexys.xpr first."
  }
  set sums [find SHA256SUMS]
  if {$sums ne "" && ![catch {open $sums} f]} {
    set t [read $f]; close $f
    foreach p [list $bit $ltx] {
      if {[regexp -line "^(\[0-9a-f\]{64}) \[ *\]?[string map {. \\.} [file tail $p]]\$" $t -> want] && ![catch {exec sha256sum $p} got]
          && [lindex $got 0] ne $want} { stop "[file tail $p] is damaged (its checksum differs from SHA256SUMS). Download it again." }
    }
  }
  return [list $bit $ltx]
}

# ---------------- cable, board, part
proc cleo::connect {} {
  catch {open_hw_manager}
  if {[catch {current_hw_server} s] || $s eq ""} {
    if {[catch {connect_hw_server} m]} { stop "Vivado's hardware server does not start. Close other Vivado windows and try again. ($m)" }
  }
  if {[catch {get_hw_targets} ts] || ![llength $ts]} {
    stop "no board found. Check: the cable is in J12 (PROG), the switch SW8 is on and LD16 is lit, and the cable driver is installed (steps page, part 3). Then run this script again."
  }
  set seen {}
  foreach t $ts {
    catch {close_hw_target}
    if {[catch {current_hw_target $t; open_hw_target} m]} { lappend seen "a cable that cannot be opened"; continue }
    foreach d [get_hw_devices] {
      if {[string match -nocase xc7a200t* [get_property PART $d]] || [string match -nocase xc7a200t* $d]} {
        current_hw_device $d
        return $d
      }
      lappend seen [get_property PART $d]
    }
  }
  if {![llength $seen]} { stop "the cable works, but no FPGA answers. Is the 12 V supply in J21 and SW8 on?" }
  if {[string match "*cannot be opened*" $seen]} {
    stop "the cable is busy. Close other Vivado windows and the Hardware Manager of other programs, unplug the cable from J12, plug it in again, and run this script again."
  }
  stop "the board has [join $seen {, }], but this design is for a Nexys Video (xc7a200t)."
}
proc cleo::program {d bit ltx} {
  set_property PROGRAM.FILE $bit $d
  set_property PROBES.FILE $ltx $d
  set_property FULL_PROBES.FILE $ltx $d
  say "programming the FPGA, about 10 seconds"
  if {[catch {program_hw_devices $d} m]} { stop "programming failed. Check that JP4 is on the two middle pins (JTAG) and the 12 V supply is on. ($m)" }
}
proc cleo::cores {d ltx} {
  variable axi
  variable ilas
  variable order ""
  set_property PROBES.FILE $ltx $d
  set_property FULL_PROBES.FILE $ltx $d
  refresh_hw_device -quiet $d
  set axi [lindex [get_hw_axis -quiet] 0]
  set ilas {}
  foreach x {a b} { lappend ilas [lindex [get_hw_ilas -quiet -of_objects $d -filter "CELL_NAME =~ *ila_$x"] 0] }
  if {$axi eq "" || [lsearch -exact $ilas ""] >= 0} {
    stop "the FPGA runs, but its debug cores do not answer. Is another design loaded? Run this script again, it loads the right one."
  }
  # the order of the words in a burst is taken from four known registers
  set w [raw 0x10000 4]
  if {[lindex $w 0] eq "434C4531"} { set order up } elseif {[lindex $w 3] eq "434C4531"} { set order down } else {
    stop "the console in the FPGA does not answer (read [join $w]). Switch the board off and on and run this script again."
  }
}

# ---------------- registers
proc cleo::raw {a n} {
  variable axi
  create_hw_axi_txn -force -quiet cleo_rd $axi -type read -address [format %08X $a] -len $n
  run_hw_axi -quiet [get_hw_axi_txns cleo_rd]
  set s [string toupper [string map {_ "" " " ""} [join [get_property DATA [get_hw_axi_txns cleo_rd]] ""]]]
  if {[string length $s] != 8 * $n} { stop "reading from the FPGA failed. Is the cable still in J12 and the board on?" }
  set w {}
  for {set i 0} {$i < $n} {incr i} { lappend w [string range $s [expr {8 * $i}] [expr {8 * $i + 7}]] }
  return $w
}
proc cleo::rd {a {n 1}} {
  variable order
  set w [raw $a $n]
  if {$order eq "down"} { return [lreverse $w] }                  ;# not with expr: it reads words like 746E6531 as numbers
  return $w
}
proc cleo::wr {a v} {
  variable axi
  create_hw_axi_txn -force -quiet cleo_wr $axi -type write -address [format %08X $a] -len 1 -data [format %08X $v]
  run_hw_axi -quiet [get_hw_axi_txns cleo_wr]
}
proc cleo::num {a} { return [expr {"0x[lindex [rd $a] 0]"}] }
# magic, build, characters written, status, results; a broken connection reads as zeros, so the magic is looked at every time
proc cleo::regs {} {
  set w [rd 0x10000 5]
  if {[lindex $w 0] ne "434C4531"} { stop "the connection to the FPGA is gone. Is the cable still in J12 and the board on? Then run this script again." }
  return $w
}
# run count, state of A, state of B (0 safe, 1 ready, 2 running, 3 pass, 4 fail, 5 skip), links and clash
proc cleo::status {} {
  set s [expr {"0x[lindex [regs] 3]"}]
  return [list [expr {$s >> 12 & 15}] [expr {$s >> 16 & 7}] [expr {$s >> 20 & 7}] [expr {$s >> 24 & 3}] [expr {$s >> 28 & 1}]]
}

# ---------------- console
proc cleo::text {} {
  variable rp
  variable con
  variable line
  set wp [expr {"0x[lindex [regs] 2]"}]
  if {$wp < $rp} {
    set rp 0
    append line "(the console in the FPGA started again)\n"
  }
  set lost [expr {$wp - $rp - 65536}]
  if {$lost > 0} {
    set rp [expr {$wp - 65536}]
    append line "($lost characters lost)\n"
  }
  while {$rp < $wp} {
    set a [expr {$rp & 0xFFFC}]
    set n [expr {(($wp - 1) >> 2) - ($rp >> 2) + 1}]
    set m [expr {(0x400 - ($a & 0x3FF)) / 4}]
    if {$n > $m} { set n $m }
    foreach w [rd $a $n] {
      for {set j [expr {$rp & 3}]} {$j < 4 && $rp < $wp} {incr j; incr rp} {
        scan [string range $w [expr {6 - 2 * $j}] [expr {7 - 2 * $j}]] %x c
        if {$c != 13 && ($c == 10 || ($c >= 32 && $c < 127))} { append line [format %c $c] }
      }
    }
  }
  while {[set k [string first "\n" $line]] >= 0} {
    set l [string range $line 0 [expr {$k - 1}]]
    puts "  $l"
    if {$con ne ""} { puts $con $l; flush $con }
    set line [string range $line [expr {$k + 1}] end]
  }
  flush stdout
}
# prints the console until a new run has ended on both sides; 0 if that takes too long
proc cleo::finish {run seconds} {
  set end [expr {[clock milliseconds] + 1000 * $seconds}]
  set seen 0
  while {[clock milliseconds] < $end} {
    text
    lassign [status] r a b
    if {$r != $run && $a >= 3 && $b >= 3} { incr seen } else { set seen 0 }
    if {$seen == 2} { text; return 1 }
    after 50
  }
  return 0
}

# ---------------- captures
proc cleo::arm {} {
  variable ilas
  foreach i $ilas x {a b} {
    set_property CONTROL.DATA_DEPTH 32768 $i
    set_property CONTROL.TRIGGER_POSITION 0 $i
    set_property CONTROL.CAPTURE_MODE BASIC $i
    set_property TRIGGER_COMPARE_VALUE eq1'b1 [get_hw_probes cleo_nexys_i/${x}_trig -of_objects $i]
    set_property CAPTURE_COMPARE_VALUE eq1'b1 [get_hw_probes cleo_nexys_i/${x}_valid -of_objects $i]
    run_hw_ila -quiet $i
  }
}
proc cleo::save {k} {
  variable ilas
  variable out
  foreach i $ilas x {a b} {
    wait_on_hw_ila -quiet -timeout 0.1 $i
    if {[catch {
      set d [upload_hw_ila_data $i]
      foreach t {csv vcd} { write_hw_ila_data -force -${t}_file [format %s/demo%02d_%s.%s $out $k $x $t] $d }
    } m]} { note "demo $k: no capture of Cleo [string toupper $x] ($m)" }
  }
}
proc cleo::note {s} { variable notes; lappend notes $s; say $s }

# ---------------- what is passed on: no user, computer, folder or cable names
proc cleo::clean {s} {
  foreach {a b} [list [file normalize ~] ~ [info hostname] host $::tcl_platform(user) user] {
    if {[string length $a] > 2 && $a ne "root"} { set s [string map [list $a $b] $s] }
  }
  regsub -all {/home/[^/\s"']+} $s /home/user s
  regsub -all {(Digilent/)?\m210[0-9A-F]{9,11}\M} $s SERIAL s
  regsub -all -line -nocase {^#? ?(host|user|process id|current directory|log file|journal file|running on|command line|platform)\s*:.*$} $s {# \1: (removed)} s
  return $s
}
proc cleo::logs {} {
  variable out
  foreach {n ext} {vivado log vivado jou} {
    set best ""
    foreach p [glob -nocomplain -types f [pwd]/$n.$ext [file normalize ~]/$n.$ext] {
      if {$best eq "" || [file mtime $p] > [file mtime $best]} { set best $p }
    }
    if {$best eq "" || [catch {open $best} f]} { continue }
    set s [clean [read $f]]; close $f
    set f [open $out/$n.$ext.txt w]; puts $f $s; close $f
  }
}
proc cleo::python {} {
  foreach p {/usr/bin/python3 /usr/local/bin/python3} { if {[file executable $p]} { return [list env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH $p] } }
  return ""
}
proc cleo::pack {} {
  variable out
  set z $out.zip
  file delete -force $z $out.tar.gz
  set d [file dirname $out]
  set t [file tail $out]
  set py [python]
  if {$py ne "" && ![catch {exec {*}$py -c "import sys,os,zipfile as z\nd,t=sys.argv[1:]\nw=z.ZipFile(os.path.join(d,t+'.zip'),'w',z.ZIP_DEFLATED)\nfor f in sorted(os.listdir(os.path.join(d,t))): w.write(os.path.join(d,t,f),t+'/'+f)\nw.close()" $d $t} m]} {
  } elseif {![catch {exec sh -c {cd "$1" && zip -q -r "$2.zip" "$2"} sh $d $t} m]} {
  } else {
    set z $out.tar.gz
    exec tar czf $z -C $d $t
  }
  set mb [expr {[file size $z] / 1048576.0}]
  if {$mb >= 100} { stop [format "%s has %.0f MB, more than the 100 MB that may be sent. The folder beside it is complete; tell the team." $z $mb] }
  return [format "%s (%.1f MB)" $z $mb]
}

# ---------------- everything
proc cleo::run {} {
  variable here
  variable out
  variable con
  variable rp 0
  variable line ""
  variable notes {}
  variable names
  variable word
  lassign [files] bit ltx
  set d [connect]
  set top $here
  if {![file writable $top]} { set top [file normalize ~] }
  set out $top/cleo_captures_[clock format [clock seconds] -format %Y%m%d_%H%M%S]
  file mkdir $out
  say "results go to $out"
  program $d $bit $ltx
  cores $d $ltx
  set con [open $out/console.txt w]
  set code [catch {demos} msg]
  catch {text}
  catch {close $con}
  set con ""
  set r 0xFFFFFFFF                                               ;# not run, unless the FPGA says otherwise
  set v unknown
  if {![catch {regs} w]} {
    set r [expr {"0x[lindex $w 4]"}]
    set v [lindex $w 1]
  }
  set f [open $out/results.txt w]
  puts $f "Cleo on one Nexys Video, build $v"
  puts ""
  for {set k 0} {$k < 12} {incr k} {
    set l [format "  D%-3d %-22s %s" $k [lindex $names $k] [lindex $word [expr {$r >> 2 * $k & 3}]]]
    puts $l
    puts $f $l
  }
  puts ""
  foreach n $notes { puts $f "note: [clean $n]" }
  if {$code} { puts $f "stopped: [clean $msg]" }
  close $f
  logs
  say "the files to send back are in [pack]"
  if {$code} { stop $msg }
  check
}
proc cleo::demos {} {
  say "the self-test runs by itself after programming"
  finish 15 10
  lassign [status] run
  wr 0x10014 0x11F
  for {set k 0} {$k < 12} {incr k} {
    arm
    say "demo $k of 11"
    wr 0x10014 0x400
    if {![finish $run 45]} {
      wr 0x10014 0x200
      stop "demo $k did not end within 45 seconds. The files up to here are saved. Press CPU RESET and run this script again."
    }
    lassign [status] run
    if {$k == 4} {
      say "look at the small display now: it must say HELLO FROM CLEO. The next demo starts in about 10 seconds"
      if {![info exists ::env(CLEO_QUICK)]} { after 8000 }
    }
    save $k
  }
  wr 0x10014 0x200
  for {set k 0} {$k < 20} {incr k} { text; after 100 }
  if {[lindex [status] 4]} { note "both sides drove a wire between the Cleos at the same time" }
}
proc cleo::check {} {
  variable out
  set py [python]
  set c [find check_ila.py]
  if {$py eq "" || $c eq ""} {
    say "the captures are not checked here ([expr {$py eq "" ? "no Python 3" : "check_ila.py is in the project archive, open the project first"}]). Nothing is missing for sending them back."
    return
  }
  set n 2
  catch { set n [expr {max(1, min(8, [exec nproc] / 2))}] }
  say "checking the captures against the reference simulator, 5 to 10 minutes. You may press Cancel: the zip file is complete without it."
  set f [open "|[concat $py [list $c -j $n] [lsort [glob $out/demo*.csv]]] 2>@1"]
  set r [open $out/check.txt w]
  while {[gets $f l] >= 0} {
    set l [string map [list $out/ ""] $l]
    puts "  $l"; flush stdout
    puts $r [clean $l]
  }
  set bad [catch {close $f}]
  close $r
  say [expr {$bad ? "AT LEAST ONE CAPTURE DIFFERS from the simulator: send the zip file, this is what we want to see" : "all captures are equal to the simulator"}]
  say "the files to send back are in [pack]"
}

# ---------------- commands for the Tcl console
proc cleo_watch {{seconds 10}} {
  set end [expr {[clock milliseconds] + 1000 * $seconds}]
  while {[clock milliseconds] < $end} { cleo::text; after 50 }
}
proc cleo_demo {n} {
  if {![string is integer -strict $n] || $n < 0 || $n > 15} { cleo::stop "demos have the numbers 0 to 11, and 15 for all of them" }
  lassign [cleo::status] run
  cleo::wr 0x10014 [expr {0x210 | $n}]
  if {$n == 15} { cleo_watch 40 } elseif {![cleo::finish $run 12]} { puts "CLEO: still running; cleo_watch 60 shows more, cleo_esc ends it" }
}
proc cleo_say {s} {
  foreach c [split $s ""] { cleo::wr 0x10400 [scan $c %c] }
  cleo::wr 0x10400 13
  cleo_watch 1
}
proc cleo_esc {} {
  cleo::wr 0x10400 27
  cleo_watch 1
}

if {[info exists cleo_no_run] && $cleo_no_run} {
  cleo::cores [cleo::connect] [lindex [cleo::files] 1]
  cleo::say "connected: cleo_demo, cleo_say, cleo_esc, cleo_watch are ready"
} else {
  cleo::run
}
