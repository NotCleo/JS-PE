# LibreLane 3.1.0.dev4 scripts/openroad/common/pdn_cfg.tcl (Apache-2.0) with Cleo's SRAM supply straps (D058, D060, D128, D129, D130, D370):
# no default macro grid; Metal4 straps over every macro supply column are added after pdngen.
# Copyright 2025 LibreLane Contributors
#
# Adapted from OpenLane
#
# Copyright 2020-2022 Efabless Corporation
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
source $::env(SCRIPTS_DIR)/openroad/common/set_global_connections.tcl
set_global_connections

set secondary []
foreach vdd $::env(VDD_NETS) gnd $::env(GND_NETS) {
    if { $vdd != $::env(VDD_NET)} {
        lappend secondary $vdd

        set db_net [[ord::get_db_block] findNet $vdd]
        if {$db_net == "NULL"} {
            set net [odb::dbNet_create [ord::get_db_block] $vdd]
            $net setSpecial
            $net setSigType "POWER"
        }
    }

    if { $gnd != $::env(GND_NET)} {
        lappend secondary $gnd

        set db_net [[ord::get_db_block] findNet $gnd]
        if {$db_net == "NULL"} {
            set net [odb::dbNet_create [ord::get_db_block] $gnd]
            $net setSpecial
            $net setSigType "GROUND"
        }
    }
}

set_voltage_domain -name CORE -power $::env(VDD_NET) -ground $::env(GND_NET) \
    -secondary_power $secondary



if { $::env(PDN_MULTILAYER) == 1 } {

    set arg_list [list]
    if { $::env(PDN_ENABLE_PINS) } {
        lappend arg_list -pins "$::env(PDN_VERTICAL_LAYER) $::env(PDN_HORIZONTAL_LAYER)"
    }

    define_pdn_grid \
        -name stdcell_grid \
        -starts_with POWER \
        -voltage_domain CORE \
        {*}$arg_list

    set arg_list [list]
    append_if_equals arg_list PDN_EXTEND_TO "core_ring" -extend_to_core_ring
    append_if_equals arg_list PDN_EXTEND_TO "boundary" -extend_to_boundary

    add_pdn_stripe \
        -grid stdcell_grid \
        -layer $::env(PDN_VERTICAL_LAYER) \
        -width $::env(PDN_VWIDTH) \
        -pitch $::env(PDN_VPITCH) \
        -offset $::env(PDN_VOFFSET) \
        -spacing $::env(PDN_VSPACING) \
        -starts_with POWER \
        {*}$arg_list

    add_pdn_stripe \
        -grid stdcell_grid \
        -layer $::env(PDN_HORIZONTAL_LAYER) \
        -width $::env(PDN_HWIDTH) \
        -pitch $::env(PDN_HPITCH) \
        -offset $::env(PDN_HOFFSET) \
        -spacing $::env(PDN_HSPACING) \
        -starts_with POWER \
        {*}$arg_list

    add_pdn_connect \
        -grid stdcell_grid \
        -layers "$::env(PDN_VERTICAL_LAYER) $::env(PDN_HORIZONTAL_LAYER)"
} else {

    set arg_list [list]
    if { $::env(PDN_ENABLE_PINS) } {
        lappend arg_list -pins "$::env(PDN_VERTICAL_LAYER)"
    }

    define_pdn_grid \
        -name stdcell_grid \
        -starts_with POWER \
        -voltage_domain CORE \
        {*}$arg_list

    set arg_list [list]
    append_if_equals arg_list PDN_EXTEND_TO "core_ring" -extend_to_core_ring
    append_if_equals arg_list PDN_EXTEND_TO "boundary" -extend_to_boundary

    add_pdn_stripe \
        -grid stdcell_grid \
        -layer $::env(PDN_VERTICAL_LAYER) \
        -width $::env(PDN_VWIDTH) \
        -pitch $::env(PDN_VPITCH) \
        -offset $::env(PDN_VOFFSET) \
        -spacing $::env(PDN_VSPACING) \
        -starts_with POWER \
        {*}$arg_list
}

# Supply columns of a hard macro on the stripe layer, as {net x_um}.
proc jspe_macro_columns {inst} {
    set dbu [[ord::get_db_block] getDbUnitsPerMicron]
    set bb [$inst getBBox]
    set orient [$inst getOrient]
    set cols [list]
    foreach mt [[$inst getMaster] getMTerms] {
        set sig [$mt getSigType]
        if { $sig == "POWER" } {
            set net $::env(VDD_NET)
        } elseif { $sig == "GROUND" } {
            set net $::env(GND_NET)
        } else {
            continue
        }
        foreach mp [$mt getMPins] {
            foreach box [$mp getGeometry] {
                set l [$box getTechLayer]
                if { $l == "NULL" || [$l getName] != $::env(PDN_VERTICAL_LAYER) } { continue }
                set lx [expr {([$box xMin] + [$box xMax]) / 2.0 / $dbu}]
                if { $orient == "R0" || $orient == "MX" } {
                    set x [expr {[$bb xMin] / double($dbu) + $lx}]
                } elseif { $orient == "MY" || $orient == "R180" } {
                    set x [expr {[$bb xMax] / double($dbu) - $lx}]
                } else {
                    puts "\[WARNING\] Cleo: macro [$inst getName] orientation $orient not handled"
                    continue
                }
                set col [list $net [expr {round($x * 200.0) / 200.0}]]
                if { [lsearch -exact $cols $col] < 0 } { lappend cols $col }
            }
        }
    }
    return $cols
}

# D060: full-height strap above each macro supply column that the base pitch misses (stdcell grid, cut at the macro).
set jspe_block [ord::get_db_block]
set jspe_dbu [$jspe_block getDbUnitsPerMicron]
set jspe_core_x [expr {[[$jspe_block getCoreArea] xMin] / double($jspe_dbu)}]
set jspe_w $::env(PDN_VWIDTH)
set jspe_macros [list]
foreach jspe_inst [$jspe_block getInsts] {
    if { [[$jspe_inst getMaster] getType] == "BLOCK" } { lappend jspe_macros $jspe_inst }
}
foreach jspe_inst $jspe_macros {
    foreach jspe_col [jspe_macro_columns $jspe_inst] {
        lassign $jspe_col jspe_net jspe_x
        set jspe_base $::env(PDN_VOFFSET)
        if { $jspe_net == $::env(GND_NET) } {
            set jspe_base [expr {$jspe_base + $jspe_w + $::env(PDN_VSPACING)}]
        }
        set jspe_off [expr {$jspe_x - $jspe_core_x}]
        set jspe_k [expr {round(($jspe_off - $jspe_base) / $::env(PDN_VPITCH))}]
        if { abs($jspe_off - $jspe_base - $jspe_k * $::env(PDN_VPITCH)) < $jspe_w } { continue }
        puts "\[INFO\] Cleo: $jspe_net strap above [$jspe_inst getName] column at x = $jspe_x"
        add_pdn_stripe \
            -grid stdcell_grid \
            -layer $::env(PDN_VERTICAL_LAYER) \
            -width $jspe_w \
            -pitch 2000 \
            -offset $jspe_off \
            -number_of_straps 1 \
            -nets $jspe_net \
            {*}$arg_list
    }
}

# Adds the standard cell rails if enabled.
if { $::env(PDN_ENABLE_RAILS) == 1 } {
    add_pdn_stripe \
        -grid stdcell_grid \
        -layer $::env(PDN_RAIL_LAYER) \
        -width $::env(PDN_RAIL_WIDTH) \
        -followpins

    add_pdn_connect \
        -grid stdcell_grid \
        -layers "$::env(PDN_RAIL_LAYER) $::env(PDN_VERTICAL_LAYER)"
}


# Adds the core ring if enabled.
if { $::env(PDN_CORE_RING) == 1 } {
    if { $::env(PDN_MULTILAYER) == 1 } {
        set arg_list [list]
        append_if_flag arg_list PDN_CORE_RING_ALLOW_OUT_OF_DIE -allow_out_of_die
        append_if_flag arg_list PDN_CORE_RING_CONNECT_TO_PADS -connect_to_pads
        append_if_equals arg_list PDN_EXTEND_TO "boundary" -extend_to_boundary
        append_if_exists_argument arg_list PDN_CORE_RING_CONNECT_TO_PAD_LAYERS -connect_to_pad_layers

        set pdn_core_vertical_layer $::env(PDN_VERTICAL_LAYER)
        set pdn_core_horizontal_layer $::env(PDN_HORIZONTAL_LAYER)

        if { [info exists ::env(PDN_CORE_VERTICAL_LAYER)] } {
            set pdn_core_vertical_layer $::env(PDN_CORE_VERTICAL_LAYER)
        }

        if { [info exists ::env(PDN_CORE_HORIZONTAL_LAYER)] } {
            set pdn_core_horizontal_layer $::env(PDN_CORE_HORIZONTAL_LAYER)
        }

        add_pdn_ring \
            -grid stdcell_grid \
            -layers "$pdn_core_vertical_layer $pdn_core_horizontal_layer" \
            -widths "$::env(PDN_CORE_RING_VWIDTH) $::env(PDN_CORE_RING_HWIDTH)" \
            -spacings "$::env(PDN_CORE_RING_VSPACING) $::env(PDN_CORE_RING_HSPACING)" \
            -core_offset "$::env(PDN_CORE_RING_VOFFSET) $::env(PDN_CORE_RING_HOFFSET)" \
            {*}$arg_list

        if { [info exists ::env(PDN_CORE_VERTICAL_LAYER)] } {
            add_pdn_connect \
                -grid stdcell_grid \
                -layers "$::env(PDN_CORE_VERTICAL_LAYER) $::env(PDN_HORIZONTAL_LAYER)"
        }

        if { [info exists ::env(PDN_CORE_HORIZONTAL_LAYER)] } {
            add_pdn_connect \
                -grid stdcell_grid \
                -layers "$::env(PDN_CORE_HORIZONTAL_LAYER) $::env(PDN_VERTICAL_LAYER)"
        }

        if { [info exists ::env(PDN_CORE_VERTICAL_LAYER)] && [info exists ::env(PDN_CORE_HORIZONTAL_LAYER)] } {
            add_pdn_connect \
                -grid stdcell_grid \
                -layers "$::env(PDN_CORE_VERTICAL_LAYER) $::env(PDN_CORE_HORIZONTAL_LAYER)"
        }

    } else {
        throw APPLICATION "PDN_CORE_RING cannot be used when PDN_MULTILAYER is set to false."
    }
}

# Supply pin boxes of a hard macro on the stripe layer, as {net x_um y1_dbu y2_dbu} in die coordinates (D370).
proc jspe_macro_pins {inst} {
    set dbu [[ord::get_db_block] getDbUnitsPerMicron]
    set bb [$inst getBBox]
    set orient [$inst getOrient]
    set pins [list]
    foreach mt [[$inst getMaster] getMTerms] {
        set sig [$mt getSigType]
        if { $sig == "POWER" } {
            set net $::env(VDD_NET)
        } elseif { $sig == "GROUND" } {
            set net $::env(GND_NET)
        } else {
            continue
        }
        foreach mp [$mt getMPins] {
            foreach box [$mp getGeometry] {
                set l [$box getTechLayer]
                if { $l == "NULL" || [$l getName] != $::env(PDN_VERTICAL_LAYER) } { continue }
                set lx [expr {([$box xMin] + [$box xMax]) / 2.0 / $dbu}]
                if { $orient == "R0" || $orient == "MX" } {
                    set x [expr {[$bb xMin] / double($dbu) + $lx}]
                } elseif { $orient == "MY" || $orient == "R180" } {
                    set x [expr {[$bb xMax] / double($dbu) - $lx}]
                } else {
                    puts "\[WARNING\] Cleo: macro [$inst getName] orientation $orient not handled"
                    continue
                }
                if { $orient == "R0" || $orient == "MY" } {
                    set y1 [expr {[$bb yMin] + [$box yMin]}]
                    set y2 [expr {[$bb yMin] + [$box yMax]}]
                } else {
                    set y1 [expr {[$bb yMax] - [$box yMax]}]
                    set y2 [expr {[$bb yMax] - [$box yMin]}]
                }
                set p [list $net [expr {round($x * 200.0) / 200.0}] $y1 $y2]
                if { [lsearch -exact $pins $p] < 0 } { lappend pins $p }
            }
        }
    }
    return $pins
}

# D130/D370: TT precheck wants every power pin box within 10 um of both die edges, and Magic's LEF keeps one label per
# stripe, so pin boxes on the strap's x overlapping [ylo, yhi] are dropped and, if keep, replaced by one box ylo-yhi.
proc jspe_pin_set {net layer x1 x2 ylo yhi keep} {
    set n 0
    foreach bterm [$net getBTerms] {
        foreach bpin [$bterm getBPins] {
            set boxes {}
            set hit 0
            foreach box [$bpin getBoxes] {
                set l [$box getTechLayer]
                if { $l == $layer && [$box xMin] == $x1 && [$box xMax] == $x2 && [$box yMin] <= $yhi && [$box yMax] >= $ylo } {
                    set hit 1
                    continue
                }
                lappend boxes [list $l [$box xMin] [$box yMin] [$box xMax] [$box yMax]]
            }
            if { !$hit } { continue }
            if { $keep } {
                lappend boxes [list $layer $x1 $ylo $x2 $yhi]
                set keep 0
            }
            incr n
            set status [$bpin getPlacementStatus]
            odb::dbBPin_destroy $bpin
            if { [llength $boxes] == 0 } { continue }
            set nbpin [odb::dbBPin_create $bterm]
            $nbpin setPlacementStatus $status
            foreach r $boxes {
                lassign $r l a b c d
                odb::dbBox_create $nbpin $l $a $b $c $d
            }
        }
    }
    return $n
}

# D128/D370: pdngen keeps core straps clear of a macro's own supply pins, so it cannot join Metal4 straps to Metal4 macro
# pins. After pdngen, one Metal4 special wire per macro pin box joins the core strap past the macro edge the box touches.
# The SRAM's VDD! and VDDARRAY! boxes share a column with a Metal4 OBS bar between them; a wire across it is a short for
# PSM (LibreLane 3.1.0.dev8), so each box gets its own wire: VDD! to the strap above, VDDARRAY! to the rows below.
proc jspe_macro_straps {} {
    set block [ord::get_db_block]
    set dbu [$block getDbUnitsPerMicron]
    set layer [[ord::get_db_tech] findLayer $::env(PDN_VERTICAL_LAYER)]
    set hw [expr {round($::env(PDN_VWIDTH) * $dbu / 2.0)}]
    set ovl [expr {round(1.0 * $dbu)}]
    set reach [expr {round(4.0 * $dbu)}]
    set eps [expr {round(0.01 * $dbu)}]
    foreach inst [$block getInsts] {
        if { [[$inst getMaster] getType] != "BLOCK" } { continue }
        set bb [$inst getBBox]
        foreach pin [jspe_macro_pins $inst] {
            lassign $pin net_name x_um y1 y2
            set net [$block findNet $net_name]
            set x [expr {round($x_um * $dbu)}]
            set x1 [expr {$x - $hw}]
            set x2 [expr {$x + $hw}]
            set top [expr {$y2 >= [$bb yMax] - $eps}]
            set bot [expr {$y1 <= [$bb yMin] + $eps}]
            set hi ""
            set lo ""
            foreach sw [$net getSWires] {
                foreach sb [$sw getWires] {
                    if { [$sb isVia] || [$sb getTechLayer] != $layer } { continue }
                    if { [$sb xMin] > $x || [$sb xMax] < $x } { continue }
                    if { $top && [$sb yMin] >= [$bb yMax] && [$sb yMin] <= [$bb yMax] + $reach } { set hi $sb }
                    if { $bot && [$sb yMax] <= [$bb yMin] && [$sb yMax] >= [$bb yMin] - $reach } { set lo $sb }
                }
            }
            # continue the core strap at its own x (base-pitch stripes sit off the column centre)
            foreach sb [list $hi $lo] {
                if { $sb == "" } { continue }
                set x1 [$sb xMin]
                set x2 [$sb xMax]
            }
            if { $hi != "" } { set y2 [expr {[$hi yMin] + $ovl}] }
            if { $lo != "" } { set y1 [expr {[$lo yMax] - $ovl}] }
            set swire [odb::dbSWire_create $net "ROUTED"]
            odb::dbSBox_create $swire $layer $x1 $y1 $x2 $y2 "STRIPE"
            # pins: a full-height chain keeps one box; a strap cut by the macro is not a pin
            if { $hi != "" && $lo != "" } {
                set pins [jspe_pin_set $net $layer $x1 $x2 [$lo yMin] [$hi yMax] 1]
                set how "pin [$lo yMin]-[$hi yMax]"
            } elseif { $hi != "" || $lo != "" } {
                set sb [expr {$hi != "" ? $hi : $lo}]
                set pins [jspe_pin_set $net $layer $x1 $x2 [$sb yMin] [$sb yMax] 0]
                set how "no pin"
            } else {
                set pins 0
                set how "no core strap"
                puts "\[WARNING\] Cleo: no core strap meets [$inst getName] column x = $x_um ($net_name)"
            }
            puts "\[INFO\] Cleo: $net_name strap over [$inst getName] column x = $x_um, y [expr {$y1 / double($dbu)}]-[expr {$y2 / double($dbu)}], up [expr {$hi != ""}], down [expr {$lo != ""}], $how ($pins pins rebuilt)"
        }
    }
}

if { [info commands jspe_pdngen_stock] == "" } {
    rename pdngen jspe_pdngen_stock
    proc pdngen {args} {
        jspe_pdngen_stock {*}$args
        jspe_macro_straps
    }
}
