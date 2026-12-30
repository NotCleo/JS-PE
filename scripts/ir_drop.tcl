# IR drop of the final layout with OpenROAD's power-grid analysis (PSM), static, typical corner, default activity.
# Run by ir_drop.sh, one net per run (NET). Three ways to feed the tile; what differs is only where the ideal 1.2 V and 0 V are:
#   flow     every node of the Metal4 stripes (the layout flow's own report, must come back)
#   edge     the lower end of each stripe that is a power pin
#   harness  the TopMetal1 straps that Tiny Tapeout draws over a gated 8x4 tile, fed where they enter it
# Strap geometry: TinyTapeout/tt-multiplexer 7c96bba, ol2/tt_top/odb_route.py (ModulePowerStrapper) and build.py
set D $::env(IR_DIR)
read_db $D/final.odb
read_liberty $::env(STD_LIB)
read_liberty $::env(SRAM_LIB)
read_sdc $D/typ.sdc
read_spef $D/nom.spef
set block [ord::get_db_block]
set tech [ord::get_db_tech]
set die [$block getDieArea]
set W [expr {[$die xMax] / 1000.0}]
set H [expr {[$die yMax] / 1000.0}]
puts "=== power"
report_power -digits 6

proc solve {name net volt {src ""}} {
  puts "=== case $name $net"
  set_pdnsim_net_voltage -net $net -voltage $volt
  set opt [expr {$src eq "" ? {} : [list -vsrc $src]}]
  analyze_power_grid -net $net -voltage_file $::D/${name}_$net.csv {*}$opt
}

# full-height power pins {x1 x2 y1 y2} in um, as in the LEF that the harness sees
proc pins {net} {
  set out {}
  foreach bt [[$::block findNet $net] getBTerms] {
    foreach p [$bt getBPins] {
      foreach b [$p getBoxes] { lappend out [list [$b xMin] [$b xMax] [$b yMin] [$b yMax]] }
    }
  }
  return [lsort -integer -index 0 $out]
}

proc sources {file volt points} {
  set f [open $file w]
  foreach p $points { puts $f "[lindex $p 0],[lindex $p 1],[lindex $p 2],$volt" }
  close $f
}

set volts [list $::env(NET) [dict get {VPWR 1.2 VGND 0} $::env(NET)]]
foreach {net v} $volts { solve flow $net $v }
foreach {net v} $volts {
  set pts {}
  foreach p [pins $net] {
    lappend pts [list [expr {([lindex $p 0] + [lindex $p 1]) / 2000.0}] [expr {[lindex $p 2] / 1000.0 + 1}] 2]
  }
  puts "$net: [llength $pts] pins"
  sources $D/edge_$net.txt $v $pts
  solve edge $net $v $D/edge_$net.txt
}

# harness: VPWR 8 straps of 27 um from the power gate at the left edge; VGND 9 global straps of 12 um, half a pitch away
set pitch 79.38
set top [$tech findLayer TopMetal1]
set via [$tech findVia TopVia1EWNS]
foreach {net v width ys ends} [list \
    VPWR 1.2 27.0 [lmap k {-7 -5 -3 -1 1 3 5 7} {expr {$H / 2 + $k * $pitch / 2}}] left \
    VGND 0 12.0 [lmap k {-8 -6 -4 -2 0 2 4 6 8} {expr {$H / 2 + $k * $pitch / 2}}] both] {
  if {$net ne $::env(NET)} continue
  set sw [odb::dbSWire_create [$block findNet $net] "ROUTED"]
  set pts {}
  set cuts 0
  foreach y $ys {
    set y1 [expr {round(($y - $width / 2) * 1000)}]
    set y2 [expr {round(($y + $width / 2) * 1000)}]
    odb::dbSBox_create $sw $top 0 $y1 [$die xMax] $y2 "STRIPE"
    foreach p [pins $net] {
      # two columns of cuts at the 0.84 um pitch of the via rule
      set x [expr {([lindex $p 0] + [lindex $p 1]) / 2}]
      for {set c [expr {$y1 + 750}]} {$c <= $y2 - 750} {incr c 840} {
        foreach dx {-420 420} { odb::dbSBox_create $sw $via [expr {$x + $dx}] $c "STRIPE"; incr cuts }
      }
    }
    lappend pts [list 1.5 $y 3]
    if {$ends eq "both"} { lappend pts [list [expr {$W - 1.5}] $y 3] }
  }
  puts "$net: [llength $ys] straps at y = [lmap y $ys {format %.2f $y}], $cuts cuts, [llength $pts] sources"
  sources $D/harness_$net.txt $v $pts
  solve harness $net $v $D/harness_$net.txt
}
puts "=== end"
