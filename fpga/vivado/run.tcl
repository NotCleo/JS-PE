# SPDX-License-Identifier: Apache-2.0
# Programs one Nexys Video with the two-Cleo design and runs, in 3 to 5 minutes (expected, not timed yet):
#   first      the self-test that starts by itself after programming
#   single     every demo on its own, and the middle of the tone of D8 once more
#   D15 1-3    three times all demos in a row, started once each
#   soak       60 seconds of D3, one after the other
# Both Cleos are recorded in the first two, and in the first round of the soak that fails.
# Over SSH:   vivado -mode batch -nojournal -source run.tcl [-tclargs <serial number of the cable>]
# In Vivado:  Tools > Run Tcl Script. Afterwards these commands work in the Tcl console:
#   cleo_demo 3          start demo 3 and print what it says
#   cleo_say "hello"     type into demo 1;   cleo_esc   ends it
#   cleo_watch 60        print the console for 60 seconds
# "set cleo_no_run 1" before sourcing this file: only connect, without programming, and load the commands.
# Needs cleo.bit, cleo.ltx and SHA256SUMS beside it. Writes only into its own folder: results/ and results.zip.
# Exit code in batch mode: 0 all demos ran, none failed; 1 a demo failed; 2 stopped, the message says why.

# Vivado prints every line of a script it runs, but not of one that is read this way
if {![info exists cleo_quiet]} {
  set cleo_quiet 1
  source -notrace [info script]
  return
}
unset cleo_quiet

namespace eval cleo {
  variable here [file dirname [file normalize [info script]]]
  variable batch [expr {[info exists ::rdi::mode] && $::rdi::mode eq "batch"}]
  variable axi "" ilas {} order "" bit "" quiet 0 soak_s 60 rows {} rp 0 con "" line "" said {} notes {} private {} limit 100
  # rows: run, demo, PASS | FAIL | SKIP | "not run", files, why
  variable names {"self-test" "UART" "SWD debugger" "hot swap" "display, SPI" "all engines" "I2C registers"
    "I2C faults" "audio, I2S" "PS/2 keyboard" "Ethernet, MDIO" "microSD" "hot swap, long"}
  # what a PASS stands for: only what the two Cleos checked by themselves
  variable proof {
    "ten wires both ways, both clocks, both chip IDs; the codec and the Ethernet chip answer"
    "text from Cleo A to Cleo B and back, every character right"
    "Cleo A read the ID and a memory word of the port played by Cleo B"
    "programs were replaced while others ran, every exchange right"
    "the chip sent the set-up and four lines of text over SPI to the end; a display cannot answer"
    "I2C, SPI and UART at the same time in both Cleos, every byte right"
    "the real codec and the emulated sensor gave the right registers"
    "five faults on the bus, and the reader got out of each"
    "the codec took and gave back all 20 settings and kept sending during 0.4 s of tone"
    "a keyboard is plugged in and gave its ID"
    "the real Ethernet chip gave its ID 001C C915"
    "a card is in the slot; block 0 read, CRC-16 good"
    "as D3, then 1000 words of text while I2C and Joybus go on, every exchange right"
  }
}

proc cleo::say {s} { puts "CLEO: $s"; flush stdout }
proc cleo::stop {s} { return -code error -errorinfo "" -errorcode CLEO $s }
proc cleo::note {s} { variable notes; lappend notes $s; say $s }

# ---------------- files
proc cleo::files {} {
  variable here
  foreach n {run.tcl cleo.bit cleo.ltx SHA256SUMS} {
    if {![file exists $here/$n]} { stop "$n is missing in the folder of run.tcl. Unzip cleo-nexys-remote.zip again." }
  }
  set f [open $here/SHA256SUMS]; set t [read $f]; close $f
  set seen {}
  foreach {- want n} [regexp -all -inline -line {^([0-9a-f]{64}) [ *](\S+)\s*$} $t] {
    if {[catch {exec env -u LD_LIBRARY_PATH sha256sum $here/$n} got]} { stop "the checksum of $n cannot be made: is $n there, and is the program sha256sum installed?" }
    if {$n eq "cleo.bit"} { variable bit [string range $got 0 63] }
    if {[string range $got 0 63] ne $want} { stop "$n is damaged: its checksum is not the one in SHA256SUMS. Download and unzip cleo-nexys-remote.zip again." }
    lappend seen $n
  }
  foreach n {run.tcl cleo.bit cleo.ltx} { if {[lsearch -exact $seen $n] < 0} { stop "SHA256SUMS has no line for $n. Unzip cleo-nexys-remote.zip again." } }
  say "checksums are right: [join $seen {, }]"
}

# ---------------- cable, board, part
# Something that holds port 3121 but is no hw_server would let Vivado wait forever. A hw_server greets at once
proc cleo::server {} {
  catch {open_hw_manager}
  if {![catch {current_hw_server -quiet} s] && $s ne ""} { return }
  if {![catch {socket localhost 3121} c]} {
    fconfigure $c -blocking 0 -translation binary
    set t ""
    for {set i 0} {$i < 50 && [string first Locator $t] < 0} {incr i} {
      after 100
      if {[catch {append t [read $c]}] || [eof $c]} { break }
    }
    catch {close $c}
    if {[string first Locator $t] < 0} { stop "port 3121 of this machine is taken by a program that does not answer like Vivado's hw_server. End that program (see who it is: ss -ltnp | grep 3121), then run this script again." }
    say "a hw_server is already running, using it"
  }
  if {[catch {connect_hw_server} m]} { stop "Vivado's hw_server does not start or does not answer; the lines above say why. Try it by hand: hw_server -s TCP:localhost:3121" }
}
# opens the one cable with an xc7a200t behind it. serial: only this one
proc cleo::connect {serial} {
  variable batch
  variable private
  server
  set ts [get_hw_targets -quiet]
  foreach t $ts { lappend private [lindex [split $t /] end] }
  set hint [expr {$batch ? "Is the board on, is its USB cable in the socket PROG, and are Vivado's cable drivers installed on this machine?"
    : "Is the USB cable in J12 (PROG), the switch SW8 on, and the cable driver installed (steps page)?"}]
  if {![llength $ts]} { stop "no xc7a200t found: there is no JTAG cable at all. $hint" }
  say "JTAG cables on this machine:"
  set good {}
  set shut 0
  set there 0
  foreach t $ts {
    set id [lindex [split $t /] end]
    if {$serial ne "" && ![string equal -nocase $serial $id]} { puts "    $id  not the one you asked for, left alone"; continue }
    incr there
    catch {close_hw_target -quiet}
    if {[catch {current_hw_target $t; open_hw_target $t} m]} {
      puts "    $id  cannot be opened: another program has it, or its board is off"
      incr shut
      continue
    }
    set parts {}
    foreach d [get_hw_devices -quiet] {
      lappend parts [get_property PART $d]
      if {[string match -nocase xc7a200t* [get_property PART $d]]} { lappend good [list $t $d $id] }
    }
    puts "    $id  [expr {[llength $parts] ? [join $parts {, }] : "no FPGA answers"}]"
  }
  flush stdout
  set how "vivado -mode batch -nojournal -source run.tcl -tclargs"
  if {!$there} { stop "no xc7a200t found: no cable has the serial number $serial. The list above has the right ones." }
  if {![llength $good]} {
    if {$shut} { stop "no xc7a200t found, but $shut of the cables cannot be opened. If another Vivado or another user has it, close that Hardware Manager, then run this script again. Otherwise: $hint" }
    stop "no xc7a200t found. This design is only for a Nexys Video, which has one. $hint"
  }
  if {[llength $good] > 1} { stop "[llength $good] boards with an xc7a200t found, and only one may be used. Name its cable: $how [lindex $good 0 2]" }
  if {$shut} { stop "one xc7a200t found, but $shut of the cables cannot be opened, so it is not sure that this is the right board. If it is: $how [lindex $good 0 2]" }
  lassign [lindex $good 0] t d id
  if {[current_hw_target -quiet] ne $t || ![llength [get_hw_devices -quiet]]} {
    catch {close_hw_target -quiet}
    if {[catch {current_hw_target $t; open_hw_target $t} m]} { stop "the cable $id cannot be opened a second time. Run this script again." }
  }
  current_hw_device $d
  say "using $id, $d"
  return $d
}
proc cleo::program {d} {
  variable here
  set_property PROGRAM.FILE $here/cleo.bit $d
  set_property PROBES.FILE $here/cleo.ltx $d
  set_property FULL_PROBES.FILE $here/cleo.ltx $d
  say "programming the FPGA, about 10 seconds"
  if {[catch {program_hw_devices $d} m]} { stop "programming failed; the lines above say why. Most often the board has no 12 V, or another program uses the cable." }
}
proc cleo::cores {d} {
  variable here
  variable axi
  variable ilas {}
  variable order ""
  set_property PROBES.FILE $here/cleo.ltx $d
  set_property FULL_PROBES.FILE $here/cleo.ltx $d
  refresh_hw_device -quiet $d
  set axi [lindex [get_hw_axis -quiet] 0]
  foreach x {a b} { lappend ilas [lindex [get_hw_ilas -quiet -of_objects $d -filter "CELL_NAME =~ *ila_$x"] 0] }
  if {[lsearch -exact $ilas ""] >= 0} { stop "no ILA found: the FPGA runs, but its logic analyzers do not answer. Run this script again; if it stays so, send results.zip." }
  if {$axi eq ""} { stop "the FPGA runs, but its console over JTAG does not answer. Run this script again; if it stays so, send results.zip." }
  # the order of the words in a burst is taken from four known registers
  set w [raw 0x10000 4]
  if {[lindex $w 0] eq "434C4531"} { set order up } elseif {[lindex $w 3] eq "434C4531"} { set order down } else {
    stop "the console in the FPGA gives wrong values ([join $w]). Run this script again; if it stays so, send results.zip."
  }
}

# ---------------- registers
proc cleo::raw {a n} {
  variable axi
  create_hw_axi_txn -force -quiet cleo_rd $axi -type read -address [format %08X $a] -len $n
  run_hw_axi -quiet [get_hw_axi_txns cleo_rd]
  set s [string toupper [string map {_ "" " " ""} [join [get_property DATA [get_hw_axi_txns cleo_rd]] ""]]]
  if {[string length $s] != 8 * $n} { stop "the connection to the FPGA is gone: reading failed. Is the board still on and the cable in? Then run this script again." }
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
# magic, build, characters written, status, results; a broken connection reads as zeros, so the magic is looked at every time
proc cleo::regs {} {
  set w [rd 0x10000 5]
  if {[lindex $w 0] ne "434C4531"} { stop "the connection to the FPGA is gone. Is the board still on and the cable in? Then run this script again." }
  return $w
}
# run count, state of A, state of B (0 safe, 1 ready, 2 running, 3 pass, 4 fail, 5 skip), demo, clash
proc cleo::status {} {
  set s [expr {"0x[lindex [regs] 3]"}]
  return [list [expr {$s >> 12 & 15}] [expr {$s >> 16 & 7}] [expr {$s >> 20 & 7}] [expr {$s >> 8 & 15}] [expr {$s >> 28 & 1}]]
}

# ---------------- console
proc cleo::text {} {
  variable rp
  variable con
  variable line
  variable said
  variable quiet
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
    if {!$quiet} { puts "  $l" }
    if {$con ne ""} { puts $con $l; flush $con }
    if {[string trim $l] ne ""} { lappend said [string trim $l] }
    set line [string range $line [expr {$k + 1}] end]
  }
  flush stdout
}
# prints the console until a new run (of demo k) has ended on both sides; 0 if that takes too long
proc cleo::finish {run k seconds} {
  set end [expr {[clock milliseconds] + 1000 * $seconds}]
  set seen 0
  while {[clock milliseconds] < $end} {
    text
    lassign [status] r a b d
    if {$r != $run && $a >= 3 && $b >= 3 && ($k eq "" || $d == $k)} { incr seen } else { set seen 0 }
    if {$seen == 2} { text; return 1 }
    after 50
  }
  return 0
}

# ---------------- captures
# Cleo B has more to record: the parts of the board are on its side
proc cleo::arm {} {
  variable ilas
  foreach i $ilas x {a b} n {32768 65536} {
    set_property CONTROL.DATA_DEPTH $n $i
    set_property CONTROL.TRIGGER_POSITION 0 $i
    set_property CONTROL.CAPTURE_MODE BASIC $i
    set_property TRIGGER_COMPARE_VALUE eq1'b1 [get_hw_probes cleo_nexys_i/${x}_trig -of_objects $i]
    set_property CAPTURE_COMPARE_VALUE eq1'b1 [get_hw_probes cleo_nexys_i/${x}_valid -of_objects $i]
    run_hw_ila -quiet $i
  }
}
# the number of files written, 4 if all is well. Vivado's own .ila files are not kept: they repeat the CSV, with paths of
# this machine inside
proc cleo::save {name {sides {a b}}} {
  variable ilas
  variable here
  set n 0
  foreach i $ilas x {a b} {
    if {$x ni $sides} { continue }
    set p $here/results/${name}_$x
    wait_on_hw_ila -quiet -timeout 0.1 $i
    if {[catch {
      set d [upload_hw_ila_data $i]
      write_hw_ila_data -force -csv_file $p.csv $d; incr n
      write_hw_ila_data -force -vcd_file $p.vcd $d; incr n
    } m]} { note "$name: the recording of Cleo [string toupper $x] is not complete ($m)" }
  }
  return $n
}

# ---------------- names are taken out, then everything goes into results.zip
# Python: the folder as argument, the words on standard input
proc cleo::python {} {
  foreach p [concat /usr/bin/python3 /usr/local/bin/python3 [glob -nocomplain /opt/*/Vivado/*/tps/lnx64/python-3*/bin/python3] \
      [expr {[info exists ::env(XILINX_VIVADO)] ? [glob -nocomplain $::env(XILINX_VIVADO)/tps/lnx64/python-3*/bin/python3] : {}}]] {
    set c [list env LD_LIBRARY_PATH=[file dirname [file dirname $p]]/lib $p -I]
    if {[string match /usr/* $p]} { set c [list env -u LD_LIBRARY_PATH $p -I] }
    if {[file executable $p] && ![catch {exec {*}$c -c "import zipfile, zlib, re; f'{1}'"}]} { return $c }
  }
  return ""
}
proc cleo::words {} {
  variable private
  set w $private
  foreach v {USER LOGNAME SUDO_USER HOSTNAME} { if {[info exists ::env($v)]} { lappend w $::env($v) } }
  foreach v {SSH_CONNECTION SSH_CLIENT} { if {[info exists ::env($v)]} { foreach x $::env($v) { if {[regexp {[.:]} $x]} { lappend w $x } } } }
  lappend w $::tcl_platform(user) [info hostname]
  catch { lappend w [exec hostname -f] }
  foreach x $w { if {[string first . $x] > 0 && ![regexp {^[0-9.]+$} $x]} { lappend w [lindex [split $x .] 0] [join [lrange [split $x .] 1 end] .] } }
  return [lsort -unique $w]
}
set cleo::packer {
import os, re, sys, zipfile
here = sys.argv[1]
top = os.path.join(here, "results")
plain = {"root", "user", "host", "local", "localhost", "localdomain", "vivado", "xilinx", "cleo", "nexys", "demo", "results"}
words = sorted({w.strip() for w in sys.stdin.read().split("\n") if len(w.strip()) > 2} - plain, key=len, reverse=True)
def edge(w):
    return rb"(?<![A-Za-z0-9])" + re.escape(w.encode()) + rb"(?![A-Za-z0-9])"
rules = [(re.compile(rb"(?im)^#? ?(host|user|process id|current directory|log file|journal file|running on|command line|platform)\s*:.*$"), rb"# \1: (removed)"),
         (re.compile(re.escape(here.encode())), b"."), (re.compile(re.escape(os.path.expanduser("~").encode()) + rb"(?![A-Za-z0-9])"), b"~")]
names = [re.compile(edge(w), re.I) for w in words]
names += [re.compile(rb"(?<=/home/)[^/\s\"']+"), re.compile(rb"(?<![A-Za-z0-9])210\d{3}[0-9A-Fa-f]{6,8}(?![A-Za-z0-9])")]
ip = re.compile(rb"(?<![\d.])(?!127\.)(\d{1,3}\.){3}\d{1,3}(?![\d.])")
def mask(b):
    for r in names:
        b = r.sub(lambda m: b"x" * len(m[0]), b)
    return b
for n in sorted(os.listdir(top)):
    p = os.path.join(top, n)
    b = old = open(p, "rb").read()
    if n.endswith((".vcd", ".csv")):
        b = mask(b)
    else:
        for r, x in rules:
            b = r.sub(x, b)
        b = ip.sub(b"(address)", b)
        for r in names:
            b = r.sub(b"(name)", b)
    if b != old:
        open(p, "wb").write(b)
with zipfile.ZipFile(os.path.join(here, "results.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for n in sorted(os.listdir(top)):
        z.write(os.path.join(top, n), "results/" + n)
}
proc cleo::pack {} {
  variable here
  variable packer
  variable limit
  set z $here/results.zip
  set py [python]
  if {$py eq ""} { stop "no Python 3 found, neither in /usr/bin nor inside Vivado, so results.zip was not made and no name was taken out of the files. The folder results/ is complete." }
  if {[catch {exec {*}$py -c $packer $here << [join [words] "\n"]} m]} {
    file delete -force $z
    stop "results.zip could not be made ([lindex [split $m \n] end]). Is the disk full? The folder results/ has all files, but names may still be in them."
  }
  set mb [expr {[file size $z] / 1e6}]
  if {$mb > $limit} {
    file delete -force $z
    stop [format "results.zip would have %.0f MB, more than the %d MB that may be sent, so it was deleted. The folder results/ is complete." $mb $limit]
  }
  return [format "%s (%.1f MB)" $z $mb]
}

# ---------------- everything
proc cleo::row {run k v files why} {
  variable rows
  lappend rows [list $run $k $v $files $why]
  report
}
proc cleo::table {} {
  variable names
  variable rows
  variable notes
  set t [list [format "%-7s %-4s %-15s %-8s %-6s %s" Run Demo Name Result Files "Why"]]
  foreach x $rows {
    lassign $x run k v n why
    lappend t [format "%-7s %-4s %-15s %-8s %-6s %s" $run [expr {$k eq "" ? "" : "D$k"}] [expr {$k eq "" ? "" : [lindex $names $k]}] $v $n $why]
  }
  foreach n $notes { lappend t "note: $n" }
  return $t
}
# all rows that count: FAIL of any run
proc cleo::failed {} {
  variable rows
  foreach x $rows { if {[lindex $x 2] eq "FAIL"} { return 1 } }
  return 0
}
proc cleo::report {{end ""}} {
  variable here
  set f [open $here/results/results.txt w]
  puts $f "Cleo twice in one Nexys Video: a functional prototype, not the chip"
  foreach l [table] { puts $f $l }
  foreach l [identity] { puts $f $l }
  if {$end ne ""} { puts $f "STOPPED: $end" }
  close $f
}
proc cleo::identity {} {
  variable bit
  variable axi
  set b "not read"
  catch { if {$axi ne ""} { set b [lindex [regs] 1] } }
  return [list "build ID read from the FPGA: $b" "SHA-256 of cleo.bit: [expr {$bit eq "" ? "not made" : $bit}]"]
}
# what the chip said, as a reason
proc cleo::why {k v lines} {
  variable proof
  variable batch
  if {$v eq "PASS"} {
    set w [lindex $proof $k]
    if {$k == 4} { append w [expr {$batch ? "; not seen: remote run" : "; please look yourself"}] }
    if {$k == 8} { append w [expr {$batch ? "; not heard: remote run" : "; please listen yourself"}] }
    return $w
  }
  set w {}
  foreach l $lines {
    regsub {^B +} $l "Cleo B: " l
    if {$v eq "SKIP" ? [regexp {: skipped$} $l] : [regexp {CHECK FAILED|not the answer|reports|does not (answer|follow)|^stopped$} $l]} { lappend w $l }
  }
  if {[llength $w]} { return [join [lrange $w 0 3] "; "] }
  return [expr {$v eq "SKIP" ? "a part is missing" : "console.txt has the details"}]
}
# demo -> {verdict, lines} of every demo in these lines
proc cleo::verdicts {lines} {
  set d {}
  set now {}
  foreach l $lines {
    if {[regexp {^\[D(\d\d)\] (PASS|FAIL|SKIP)$} $l -> k v]} {
      dict set d [scan $k %d] [list $v $now]
      set now {}
    } elseif {[regexp {^\[D\d\d\] } $l]} { set now {} } else { lappend now $l }
  }
  return $d
}
proc cleo::result {k} { return [lindex {PASS FAIL SKIP "not run"} [expr {"0x[lindex [regs] 4]" >> 2 * $k & 3}]] }
# one demo that has ended: the verdict twice, what the text says and what the register says
proc cleo::verdict {run k} {
  variable said
  for {set i 0} {$i < 40} {incr i} {
    set d [verdicts $said]
    if {[dict exists $d $k]} { break }
    after 50
    text
  }
  lassign [expr {[dict exists $d $k] ? [dict get $d $k] : {nothing {}}}] v2 lines
  set v [result $k]
  if {$v ne $v2} { note "$run, demo $k: the result register says $v, the text says $v2"; set v FAIL }
  return [list $v [why $k $v $lines]]
}
# starts demo k and waits for its end. win: where the recorders begin, in steps of 5.2 ms
proc cleo::one {run k name {win 0} {sides {a b}}} {
  variable said
  variable batch
  lassign [status] n
  arm
  set said {}
  wr 0x10014 [expr {$win << 8 | 0x30 | $k}]
  if {![finish $n $k 45]} { hung $run $k $name }
  lassign [verdict $run $k] v why
  if {$k == 4 && !$batch} {
    say "look at the small display now: it must say HELLO FROM CLEO. The next demo starts in about 10 seconds"
    after 8000
  }
  if {$win} { append why "; recorded from [expr {$win * 262144 / 50000}] ms on" }
  row $run $k $v [save $name $sides] $why
}
proc cleo::hung {run k name} {
  variable said
  variable rows
  set last [expr {[llength $said] ? [lindex $said end] : "nothing"}]
  row $run $k FAIL 0 "did not end within 45 seconds; the last it said: $last"
  # the recorders are not full: the self-test, started again, fills them, and the recording of this demo is kept
  catch { lassign [status] n; wr 0x10014 0x30; finish $n 0 10; lset rows end 3 [save $name] }
  stop "demo $k did not end within 45 seconds. What was recorded up to there is saved. Please send results.zip, then run this script once more."
}
proc cleo::demos {} {
  variable said
  variable quiet
  variable soak_s
  variable names
  set last [expr {[llength $names] - 1}]
  # the self-test waits up to 15 seconds after programming for this: recorders first, then the remote bit (from here on
  # switches, BTNC and the USB-UART's input are ignored, and no demo waits for a person) and the start
  lassign [regs] - id
  set said {}
  arm
  set early [lindex [status] 0]
  wr 0x10014 0xA0
  say "build $id; first run: the self-test that starts by itself after programming"
  if {![finish 0 0 45]} { hung first 0 first_demo00 }
  lassign [verdict first 0] v why
  set n [save first_demo00]
  if {$early != 0} { note "the self-test had started before the recorders were ready, so its recording is not from the start"; append why "; not recorded from the start" }
  row first 0 $v $n $why

  for {set k 0} {$k <= $last} {incr k} {
    say "demo $k of $last"
    one single $k [format demo%02d $k]
  }
  say "demo 8 again, recorded in the middle of its tone"
  one single 8 demo08_mid 39 b

  for {set p 1} {$p <= 3} {incr p} {
    say "all demos in a row (D15), $p of 3"
    set said {}
    wr 0x10014 0x3F
    set end [expr {[clock milliseconds] + 120000}]
    while {[lsearch -exact $said "\[D15\] end"] < 0 && [clock milliseconds] < $end} { text; after 100 }
    set d [verdicts $said]
    for {set k 0} {$k <= $last} {incr k} {
      if {![dict exists $d $k]} { row "D15 $p" $k "not run" 0 "D15 did not come to this demo"; continue }
      lassign [dict get $d $k] v lines
      if {[result $k] ne $v && [dict size $d] == $last + 1} { note "D15 $p, demo $k: the result register says [result $k], the text says $v"; set v FAIL }
      row "D15 $p" $k $v 0 [why $k $v $lines]
    }
    if {[dict size $d] <= $last} { stop "D15 did not end within 2 minutes. Please send results.zip, then run this script once more." }
  }

  say "soak: D3 for $soak_s seconds; what it says goes only into console.txt"
  set quiet 1
  set code [catch {
    set rounds 0
    set bad 0
    set reasons {}
    set files 0
    set t0 [clock milliseconds]
    while {[clock milliseconds] - $t0 < 1000 * $soak_s} {
      lassign [status] n
      if {!$bad} { arm }
      set said {}
      wr 0x10014 0x33
      if {![finish $n 3 45]} { hung soak 3 soak_demo03 }
      lassign [verdict soak 3] v why
      incr rounds
      if {$v ne "PASS"} {
        incr bad
        if {$bad == 1} { set files [save soak_demo03] }
        if {$bad <= 3} { lappend reasons "round $rounds: $why" }
      }
    }
  } m opt]
  set quiet 0
  if {$code} { return -options $opt $m }
  set w "$rounds rounds in [expr {([clock milliseconds] - $t0) / 1000}] s, $bad failed"
  row soak 3 [expr {$bad ? "FAIL" : "PASS"}] $files [join [concat [list $w] $reasons] "; "]
  text
  if {[lindex [status] 4]} { note "both Cleos drove a wire between them at the same time" }
}
proc cleo::run {} {
  variable here
  variable batch
  variable con ""
  variable rp 0
  variable line ""
  variable said {}
  variable notes {}
  variable private {}
  variable rows {}
  variable bit ""
  variable quiet 0
  variable axi ""
  variable ilas {}
  set log [pwd]/vivado.log
  set serial [expr {$batch ? [string trim [lindex $::argv 0]] : [info exists ::cleo_serial] ? $::cleo_serial : ""}]
  lappend private $serial
  # earlier results are kept under another name
  if {[catch {
    if {[file exists $here/results] || [file exists $here/results.zip]} {
      for {set i 1} {[file exists $here/results_old_$i] || [file exists $here/results_old_$i.zip]} {incr i} {}
      foreach e {"" .zip} { if {[file exists $here/results$e]} { file rename $here/results$e $here/results_old_$i$e } }
      say "the results of the run before are now results_old_$i"
    }
    file mkdir $here/results
    set con [open $here/results/console.txt w]
  } m]} { say "STOPPED: this folder cannot be written ($m). Unzip the files where you may write."; return 2 }
  set d ""
  set code [catch {
    files
    set d [connect $serial]
    program $d
    cores $d
    demos
  } msg]
  if {$code && $::errorCode ne "CLEO"} { set msg "something unexpected: $msg" }
  if {[lindex $ilas 0] ne "" && $axi ne ""} {
    if {$code} { catch {text} }
    catch { wr 0x10014 0x40 }                                    ;# switches, button and USB-UART count again
  }
  catch {close $con}
  set con ""
  # the table and what ran, then the log, so that both are in it; then the zip file
  set what [identity]
  if {[catch {report [expr {$code ? $msg : ""}]} m]} { set code 1; append msg "\nCLEO: and $m" }
  if {$batch} {
    catch {close_hw_target -quiet}
    catch {disconnect_hw_server -quiet}
  }
  puts ""
  foreach l [table] { puts "  $l" }
  puts ""
  foreach l $what { say $l }
  if {$code} { say "STOPPED: $msg" }
  flush stdout
  after 300
  if {[catch {
    if {[file exists $log]} { file copy -force $log $here/results/vivado.log } elseif {$batch} { say "no vivado.log in this folder, so it is not among the results" }
    set zip [pack]
  } m]} { set zip ""; set code 1; say "STOPPED: $m" }
  if {$zip ne ""} { say "the file to send back: $zip" }
  flush stdout
  if {$code} { return 2 }
  return [failed]
}

# ---------------- commands for the Tcl console
proc cleo_watch {{seconds 10}} {
  set end [expr {[clock milliseconds] + 1000 * $seconds}]
  while {[clock milliseconds] < $end} { cleo::text; after 50 }
}
proc cleo_demo {n} {
  if {![string is integer -strict $n] || $n < 0 || $n > 15} { error "demos have the numbers 0 to 12, and 15 for all of them" }
  lassign [cleo::status] run
  cleo::wr 0x10014 [expr {0x10 | $n}]
  if {$n == 15} { cleo_watch 60 } elseif {![cleo::finish $run $n 12]} { puts "CLEO: still running; cleo_watch 60 shows more, cleo_esc ends it" }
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
  cleo::cores [cleo::connect [expr {[info exists cleo_serial] ? $cleo_serial : ""}]]
  cleo::say "connected: cleo_demo, cleo_say, cleo_esc, cleo_watch are ready"
} else {
  set cleo_code [cleo::run]
  if {$cleo::batch} { exit $cleo_code }
}
