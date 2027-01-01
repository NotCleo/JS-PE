# The generated clocks of both MMCMs come from their IPs. Only used in implementation.
create_clock -name clk100 -period 10.000 [get_ports clk]
set a48 [get_clocks -of_objects [get_pins cleo_nexys_i/wiz_a/inst/mmcm_adv_inst/CLKOUT0]]
set a50 [get_clocks -of_objects [get_pins cleo_nexys_i/wiz_a/inst/mmcm_adv_inst/CLKOUT1]]
set b48 [get_clocks -of_objects [get_pins cleo_nexys_i/wiz_b/inst/mmcm_adv_inst/CLKOUT0]]
set b50 [get_clocks -of_objects [get_pins cleo_nexys_i/wiz_b/inst/mmcm_adv_inst/CLKOUT1]]
set mck [get_clocks -of_objects [get_pins cleo_nexys_i/wiz_b/inst/mmcm_adv_inst/CLKOUT2]]
set hub [get_clocks -of_objects [get_pins cleo_nexys_i/wiz_b/inst/mmcm_adv_inst/CLKOUT3]]
# 50 and 48 MHz share the global buffer of a Cleo, never both
set_clock_groups -physically_exclusive -group $a50 -group $a48
set_clock_groups -physically_exclusive -group $b50 -group $b48
# every crossing goes through a two-flop synchroniser, a FIFO with Gray-coded pointers, a value that stands still while it
# is looked at, or the debug hub's own FIFOs
set_clock_groups -asynchronous -group [list $a50 $a48] -group [list $b50 $b48] -group $mck -group $hub -group clk100
# inputs are asynchronous and synchronised; outputs only need to be close to each other (fastest pad: 6.25 MHz)
set_false_path -from [get_ports * -filter {DIRECTION != OUT && NAME != clk}]
set_max_delay -datapath_only 20.0 -from [get_clocks [list $b50 $b48 $hub]] -to [get_ports * -filter {DIRECTION != IN && NAME != ac_mclk}]
# the debug hub runs on the clock that is never switched
set_property C_CLK_INPUT_FREQ_HZ 50000000 [get_debug_cores dbg_hub]
set_property C_ENABLE_CLK_DIVIDER false [get_debug_cores dbg_hub]
set_property C_USER_SCAN_CHAIN 1 [get_debug_cores dbg_hub]
connect_debug_port dbg_hub/clk [get_nets -of_objects [get_pins cleo_nexys_i/wiz_b/inst/clkout4_buf/O]]
