# Both boards. MMCM outputs get their clocks from the 100 MHz input; clk50 and clk48 share the global buffer, never both.
create_clock -name clk100 -period 10.000 [get_ports -quiet {CLK100MHZ clk}]
set c50 [get_clocks -of_objects [get_pins u_core/u_clk/u_mmcm/CLKOUT1]]
set c48 [get_clocks -of_objects [get_pins u_core/u_clk/u_mmcm/CLKOUT0]]
set cm [get_clocks -of_objects [get_pins u_core/u_clk/u_mmcm/CLKOUT2]]
set ch [get_clocks -of_objects [get_pins u_core/u_clk/u_mmcm/CLKOUT3]]
set_clock_groups -physically_exclusive -group $c50 -group $c48
# every crossing goes through a two-flop synchroniser or the debug hub's own FIFOs
set_clock_groups -asynchronous -group clk100 -group [list $c50 $c48]
set_clock_groups -asynchronous -group $cm -group [list $c50 $c48] -group clk100 -group $ch
# inputs are asynchronous and synchronised; outputs only need to be close to each other (fastest pad: 6.25 MHz)
set_false_path -from [get_ports * -filter {DIRECTION != OUT && NAME != CLK100MHZ && NAME != clk}]
set_max_delay -datapath_only 20.0 -from [get_clocks [list $c50 $c48]] -to [get_ports * -filter {DIRECTION != IN}]
