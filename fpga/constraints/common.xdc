# Both Arty boards: clock, configuration, asynchronous pins, clock groups. Pins are in <board>.xdc
create_clock -name sys_clk -period 10.000 [get_ports CLK100MHZ]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property BITSTREAM.GENERAL.COMPRESS TRUE [current_design]
set_property BITSTREAM.CONFIG.SPI_BUSWIDTH 4 [current_design]
set_property BITSTREAM.CONFIG.CONFIGRATE 33 [current_design]

# asynchronous pins: inputs go into two-flop synchronizers (jspe_pins s1/s2, jspe_eth_smp n1/n2, the wrapper's own); outputs have no board clock to meet
set_false_path -from [get_ports { ck_rst sw[*] btn[*] uart_txd_in ja[*] jc[*] }]
set_false_path -to [get_ports { led[*] led0_g uart_rxd_out jb[*] jc[*] jd[*] }]

# 50 and 40 MHz share one clock net after the multiplexer and never run together
set_clock_groups -physically_exclusive -group [get_clocks -of_objects [get_pins u_clk/u_mmcm/CLKOUT0]] -group [get_clocks -of_objects [get_pins u_clk/u_mmcm/CLKOUT1]]
# sw2 debounced on the 100 MHz clock, then synchronized (f40) or used as the glitch-free multiplexer's select
set_false_path -from [get_cells sel40_reg]

# keep the chip's synchronizer pairs together
set_property ASYNC_REG TRUE [get_cells -hier -regexp {u_chip/u_pins/s[12]_reg\[.*\]}]
set_property ASYNC_REG TRUE [get_cells -hier -regexp {u_chip/u_esmp/n[12]_reg}]
set_property ASYNC_REG TRUE [get_cells -hier -regexp {u_chip/rst_s_reg\[.*\]}]
