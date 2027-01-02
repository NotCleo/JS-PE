# SPDX-License-Identifier: Apache-2.0
# Creates the Vivado 2023.2 project of the Nexys Video prototype from the sources in this repository: block design, pins,
# ILAs. Sources are copied into the project, so the folder can be moved.
# GUI: Tools > Run Tcl Script. Shell:
#   vivado -mode batch -source fpga/vivado/create_project.tcl -tclargs <folder> <build id, 7 hex digits> [build]
# "build" also runs synthesis and implementation, checks the timing and writes the reports (fpga/vivado/build.tcl).
set cleo_here [file dirname [file normalize [info script]]]
set cleo_root [file normalize $cleo_here/../..]
lassign $argv cleo_dir id build   ;# own names: the IP scripts of Vivado use "dir"
if {$cleo_dir eq ""} { set cleo_dir $cleo_root/build/fpga/cleo_nexys }
if {$id eq ""} { set id 0000000 }
set cleo_dir [file normalize $cleo_dir]
if {[file exists $cleo_dir/cleo_nexys.xpr]} { error "$cleo_dir/cleo_nexys.xpr exists: open it, or choose another folder" }
if {![string match 2023.2* [version -short]]} { puts "NOTE made for Vivado 2023.2, this is [version -short]" }

# player programs and font; Vivado puts its own Python in front, which does not start outside of it
set python /usr/bin/python3
if {![file executable $python]} { set python python3 }
# the sources go into the project by our own copy: import_files would keep the names of the folders they come from
set cleo_src $cleo_dir/cleo_nexys.srcs/sources_1/imports
set cleo_xdc $cleo_dir/cleo_nexys.srcs/constrs_1/imports
create_project cleo_nexys $cleo_dir -part xc7a200tsbg484-1
file mkdir $cleo_src/cleo $cleo_src/fpga $cleo_src/mem $cleo_src/hdl $cleo_xdc
puts [exec env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH $python $cleo_root/fpga/tools/gen_rom.py $cleo_src/mem]
file delete {*}[glob -nocomplain $cleo_src/mem/*.map]

set_property target_language Verilog [current_project]
set_property default_lib xil_defaultlib [current_project]
set_property -dict {board_part {}} [current_project]
set src {}
set f [open $cleo_root/info.yaml]
foreach l [split [read $f] "\n"] {       ;# Cleo's sources as info.yaml lists them, without the macro's black box
  if {[regexp {^\s+- "([a-z0-9_A-Z]+\.v)"} $l -> v] && ![string match RM_IHPSG13* $v]} { lappend src $cleo_root/src/$v }
}
close $f
file copy {*}$src $cleo_root/src/jspe_isa.vh $cleo_src/cleo
file copy {*}[lsort [glob $cleo_root/fpga/rtl/*.v]] $cleo_src/fpga
file copy $cleo_root/fpga/constr/nexys_video.xdc $cleo_root/fpga/constr/timing.xdc $cleo_xdc
add_files -fileset sources_1 -norecurse [lsort [glob $cleo_src/cleo/* $cleo_src/fpga/* $cleo_src/mem/*.mem]]
set_property file_type {Memory Initialization Files} [get_files *.mem]
add_files -fileset constrs_1 -norecurse [list $cleo_xdc/nexys_video.xdc $cleo_xdc/timing.xdc]
set_property used_in_synthesis false [get_files timing.xdc]
set_property include_dirs [file dirname [get_files jspe_isa.vh]] [current_fileset]
update_compile_order -fileset sources_1

# ---------------- block design
scan $id %x num
create_bd_design cleo_nexys
proc mod {name ref args} {
  set c [create_bd_cell -type module -reference $ref $name]
  if {[llength $args]} { set_property -dict $args $c }
}
proc ip {name vlnv args} {
  set c [create_bd_cell -type ip -vlnv xilinx.com:ip:$vlnv $name]
  if {[llength $args]} { set_property -dict $args $c }
}
# net <name> <pin or port> ...: an input or output "@name" is a port of the board
proc net {name args} {
  set l {}
  foreach p $args {
    lappend l [expr {[string match @* $p] ? [get_bd_ports [string range $p 1 end]] : [get_bd_pins $p]}]
  }
  connect_bd_net -net $name {*}$l
}
foreach {d n w} {I clk 0 I cpu_resetn 0 I sw 4 I btnc 0 I uart_tx_in 0 O uart_rx_out 0 O led 8
                 O oled_sclk 0 O oled_sdin 0 O oled_dc 0 O oled_res 0 O oled_vdd 0 O oled_vbat 0
                 IO ac_scl 0 IO ac_sda 0 O ac_mclk 0 O ac_bclk 0 O ac_lrclk 0 O ac_dac_sdata 0 I ac_adc_sdata 0
                 IO ps2_clk 0 IO ps2_data 0 O eth_mdc 0 IO eth_mdio 0 O eth_rst_b 0
                 O sd_cclk 0 O sd_cmd 0 O sd_d3 0 O sd_reset 0 I sd_d0 0} {
  if {$w} { create_bd_port -dir $d -from [expr {$w - 1}] -to 0 $n } else { create_bd_port -dir $d $n }
}

mod cleo_a tt_um_notcleo_jspe
mod cleo_b tt_um_notcleo_jspe
mod host_a cleo_fpga_host CONFIG.ROLE_B 0 CONFIG.ROM_FILE rom_a.mem CONFIG.BUILD_ID $num
mod host_b cleo_fpga_host CONFIG.ROLE_B 1 CONFIG.ROM_FILE rom_b.mem CONFIG.BUILD_ID $num
mod wires cleo_fpga_wires
mod parts cleo_fpga_parts CONFIG.FONT_FILE font.mem
mod panel cleo_fpga_panel CONFIG.BUILD_ID $num
mod clkin cleo_fpga_clkin
mod clksw_a cleo_fpga_clksw
mod clksw_b cleo_fpga_clksw
mod mclk cleo_fpga_mclk

# Cleo A: 100 / 8 x 63.875 = 798.4375 MHz, / 16 = 49.902 MHz and / 16.625 = 48.026 MHz.
# Cleo B: 100 x 9 = 900 MHz, / 18 = 50 MHz, / 18.75 = 48 MHz, / 72 = 12.5 MHz for the codec; / 18 = 50 MHz never switched
ip wiz_a clk_wiz:6.0 CONFIG.PRIM_SOURCE No_buffer CONFIG.USE_RESET false CONFIG.USE_LOCKED true CONFIG.OVERRIDE_MMCM true \
  CONFIG.CLKOUT2_USED true CONFIG.NUM_OUT_CLKS 2 \
  CONFIG.CLKOUT1_REQUESTED_OUT_FREQ 48.026 CONFIG.CLKOUT2_REQUESTED_OUT_FREQ 49.902 \
  CONFIG.MMCM_DIVCLK_DIVIDE 8 CONFIG.MMCM_CLKFBOUT_MULT_F 63.875 CONFIG.MMCM_CLKOUT0_DIVIDE_F 16.625 CONFIG.MMCM_CLKOUT1_DIVIDE 16
ip wiz_b clk_wiz:6.0 CONFIG.PRIM_SOURCE No_buffer CONFIG.USE_RESET false CONFIG.USE_LOCKED true CONFIG.OVERRIDE_MMCM true \
  CONFIG.CLKOUT2_USED true CONFIG.CLKOUT3_USED true CONFIG.CLKOUT4_USED true CONFIG.NUM_OUT_CLKS 4 \
  CONFIG.CLKOUT1_REQUESTED_OUT_FREQ 48 CONFIG.CLKOUT2_REQUESTED_OUT_FREQ 50 CONFIG.CLKOUT3_REQUESTED_OUT_FREQ 12.5 \
  CONFIG.CLKOUT4_REQUESTED_OUT_FREQ 50 CONFIG.MMCM_DIVCLK_DIVIDE 1 CONFIG.MMCM_CLKFBOUT_MULT_F 9.0 \
  CONFIG.MMCM_CLKOUT0_DIVIDE_F 18.75 CONFIG.MMCM_CLKOUT1_DIVIDE 18 CONFIG.MMCM_CLKOUT2_DIVIDE 72 CONFIG.MMCM_CLKOUT3_DIVIDE 18

ip jtag jtag_axi:1.2 CONFIG.PROTOCOL 0 CONFIG.M_HAS_BURST 1
ip mem axi_bram_ctrl:4.1 CONFIG.SINGLE_PORT_BRAM 1 CONFIG.DATA_WIDTH 32

# one ILA per Cleo (B, with the parts of the board, has more to store): every pad, the demo and the clock number, stored only when a pad changes
set probes {time 32 demo 4 state 3 fill 1 rst_n 1 ui_in 8 uio_in 8 uo_out 8 uio_out 8 uio_oe 8 valid 1 trig 1}
foreach x {a b} {
  set c [list CONFIG.C_MONITOR_TYPE Native CONFIG.C_DATA_DEPTH [expr {$x eq "b" ? 65536 : 32768}] CONFIG.C_NUM_OF_PROBES [expr {[llength $probes] / 2}] \
         CONFIG.C_EN_STRG_QUAL 1 CONFIG.ALL_PROBE_SAME_MU true CONFIG.ALL_PROBE_SAME_MU_CNT 2 CONFIG.C_INPUT_PIPE_STAGES 1]
  set k 0
  foreach {p w} $probes { lappend c CONFIG.C_PROBE${k}_WIDTH $w; incr k }
  ip ila_$x ila:6.2 {*}$c
  set k 0
  foreach {p w} $probes { net ${x}_$p host_$x/rec_$p ila_$x/probe$k; incr k }
}

# clocks and reset
net clk @clk clkin/clk100_pin
net cpu_resetn @cpu_resetn clkin/cpu_resetn
net clk100 clkin/clk100 wiz_a/clk_in1 wiz_b/clk_in1 clksw_a/clk100 clksw_b/clk100
net locked_a wiz_a/locked clkin/locked_a
net locked_b wiz_b/locked clkin/locked_b
net clk_hub wiz_b/clk_out4 clkin/clk_hub wires/clk_hub panel/clk jtag/aclk mem/s_axi_aclk
net clk_mclk wiz_b/clk_out3 mclk/clk_mclk
net ok_n clkin/ok_n clksw_a/ok_n clksw_b/ok_n wires/ok_n panel/ok_n
net hub_rst_n clkin/hub_rst_n panel/rst_n jtag/aresetn mem/s_axi_aresetn
foreach x {a b} {
  net ${x}_clk48 wiz_$x/clk_out1 clksw_$x/clk48
  net ${x}_clk50 wiz_$x/clk_out2 clksw_$x/clk50
  net ${x}_sel48 host_$x/sel48 clksw_$x/sel48
  net ${x}_freq_ok clksw_$x/freq_ok host_$x/freq_ok
  set more [expr {$x eq "b" ? "parts/clk" : ""}]
  net clk_$x clksw_$x/clk host_$x/clk cleo_$x/clk ila_$x/clk panel/${x}_clk {*}$more
  set more [expr {$x eq "b" ? "parts/rst_n" : ""}]
  net ${x}_host_rst_n clksw_$x/rst_n host_$x/rst_n panel/${x}_rst_n {*}$more
  # Cleo, unchanged, beside its host
  net ${x}_cleo_rst_n host_$x/c_rst_n cleo_$x/rst_n
  net ${x}_cleo_ui_in host_$x/c_ui_in cleo_$x/ui_in
  net ${x}_cleo_uio_in host_$x/c_uio_in cleo_$x/uio_in
  set more [expr {$x eq "b" ? "parts/uo" : ""}]
  net ${x}_cleo_uo_out cleo_$x/uo_out host_$x/c_uo_out {*}$more
  foreach p {uio_out uio_oe} {
    set more [expr {$x eq "b" ? "parts/$p" : ""}]
    net ${x}_cleo_$p cleo_$x/$p host_$x/c_$p {*}$more
  }
  net ${x}_con_d host_$x/con_d panel/${x}_con_d {*}[expr {$x eq "b" ? "parts/disp_d" : ""}]
  net ${x}_con_wr host_$x/con_wr panel/${x}_con_wr
  net ${x}_con_full panel/${x}_con_full host_$x/con_full
  net ${x}_w_lvl host_$x/w_lvl wires/${x}_lvl
  net ${x}_w_hi host_$x/w_hi wires/${x}_hi
  net ${x}_st host_$x/state panel/${x}_state
  net ${x}_link host_$x/link_up panel/${x}_link {*}[expr {$x eq "b" ? "parts/link_up" : ""}]
}
ip one xlconstant:1.1 CONFIG.CONST_WIDTH 1 CONFIG.CONST_VAL 1
ip ones xlconstant:1.1 CONFIG.CONST_WIDTH 8 CONFIG.CONST_VAL 255
ip zero4 xlconstant:1.1 CONFIG.CONST_WIDTH 4 CONFIG.CONST_VAL 0
ip zero8 xlconstant:1.1 CONFIG.CONST_WIDTH 8 CONFIG.CONST_VAL 0
ip zero xlconstant:1.1 CONFIG.CONST_WIDTH 1 CONFIG.CONST_VAL 0
net wire_level wires/wire_level host_a/w_in host_b/w_in
net clash wires/clash panel/clash
net link_ab host_a/peer_out host_b/peer_in
net link_ba host_b/peer_out host_a/peer_in
net one one/dout cleo_a/ena cleo_b/ena
net ones ones/dout host_a/dev_uio
net zero4 zero4/dout host_b/sel
net zero8 zero8/dout host_b/key_d
net zero zero/dout host_a/dev_ui6 host_b/start_t host_b/key_t host_b/remote

# switches, buttons, console
net sel panel/sel host_a/sel
net start_t panel/start_t host_a/start_t
net remote panel/remote host_a/remote
net go panel/go host_a/aux_ok
net phy_ok parts/phy_ok host_b/aux_ok
net win panel/win host_a/win host_b/win
net key_d panel/key_d host_a/key_d
net key_t panel/key_t host_a/key_t
net demo host_a/demo panel/a_demo
net run host_a/run panel/a_run
net results host_a/res panel/a_res
net sw @sw panel/sw
net btnc @btnc panel/btnc
net led panel/led @led
net uart_tx_in @uart_tx_in panel/uart_rx
net uart_rx_out panel/uart_tx @uart_rx_out
connect_bd_intf_net [get_bd_intf_pins jtag/M_AXI] [get_bd_intf_pins mem/S_AXI]
foreach {a b} {bram_en_a mem_en bram_we_a mem_we bram_addr_a mem_addr bram_wrdata_a mem_wdata} { net $b mem/$a panel/$b }
net mem_rdata panel/mem_rdata mem/bram_rddata_a

# the parts of the board, at Cleo B
foreach p {route disp_wr disp_pos disp_own} { net $p host_b/$p parts/$p }
foreach p {dev_uio dev_ui6} { net $p parts/$p host_b/$p }
net ac_mclk mclk/ac_mclk @ac_mclk
foreach {a b} {oled_sclk oled_sclk oled_sdin oled_sdin oled_dc oled_dc oled_res_n oled_res oled_vdd_n oled_vdd
               oled_vbat_n oled_vbat ac_scl ac_scl ac_sda ac_sda ac_bclk ac_bclk ac_lrclk ac_lrclk ac_dac ac_dac_sdata
               ps2_clk ps2_clk ps2_data ps2_data eth_mdc eth_mdc eth_mdio eth_mdio eth_rst_n eth_rst_b sd_sck sd_cclk
               sd_cmd sd_cmd sd_cs sd_d3 sd_reset sd_reset} { net $b parts/$a @$b }
net ac_adc_sdata @ac_adc_sdata parts/ac_adc
net sd_d0 @sd_d0 parts/sd_d0

assign_bd_address -offset 0x00000000 -range 128K -target_address_space [get_bd_addr_spaces jtag/Data] [get_bd_addr_segs mem/S_AXI/Mem0]
regenerate_bd_layout
validate_bd_design
save_bd_design
set bd [get_files cleo_nexys.bd]
set_property synth_checkpoint_mode None $bd
generate_target all $bd
set f [open [make_wrapper -files $bd -top]]
set s [read $f]; close $f
set f [open $cleo_src/hdl/cleo_nexys_wrapper.v w]
puts $f "// written by Vivado (make_wrapper) for the block design cleo_nexys"
puts $f [string range $s [string first "`timescale" $s] end]
close $f
add_files -fileset sources_1 -norecurse $cleo_src/hdl/cleo_nexys_wrapper.v
set_property top cleo_nexys_wrapper [current_fileset]
update_compile_order -fileset sources_1
puts "RESULT project $cleo_dir/cleo_nexys.xpr"
if {$build eq "build"} { source $cleo_here/build.tcl }
