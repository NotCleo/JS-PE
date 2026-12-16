# Arty A7-100T, pin names and locations from Digilent's Arty-A7-100-Master.xdc
create_clock -name sys_clk -period 10.000 [get_ports CLK100MHZ]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property BITSTREAM.GENERAL.COMPRESS TRUE [current_design]
set_property BITSTREAM.CONFIG.SPI_BUSWIDTH 4 [current_design]
set_property BITSTREAM.CONFIG.CONFIGRATE 33 [current_design]

set_property -dict { PACKAGE_PIN E3   IOSTANDARD LVCMOS33 } [get_ports { CLK100MHZ }]
set_property -dict { PACKAGE_PIN C2   IOSTANDARD LVCMOS33 } [get_ports { ck_rst }]
set_property -dict { PACKAGE_PIN A8   IOSTANDARD LVCMOS33 } [get_ports { sw[0] }]
set_property -dict { PACKAGE_PIN C11  IOSTANDARD LVCMOS33 } [get_ports { sw[1] }]
set_property -dict { PACKAGE_PIN C10  IOSTANDARD LVCMOS33 } [get_ports { sw[2] }]
set_property -dict { PACKAGE_PIN A10  IOSTANDARD LVCMOS33 } [get_ports { sw[3] }]
set_property -dict { PACKAGE_PIN D9   IOSTANDARD LVCMOS33 } [get_ports { btn[0] }]
set_property -dict { PACKAGE_PIN C9   IOSTANDARD LVCMOS33 } [get_ports { btn[1] }]
set_property -dict { PACKAGE_PIN B9   IOSTANDARD LVCMOS33 } [get_ports { btn[2] }]
set_property -dict { PACKAGE_PIN B8   IOSTANDARD LVCMOS33 } [get_ports { btn[3] }]
set_property -dict { PACKAGE_PIN H5   IOSTANDARD LVCMOS33 } [get_ports { led[0] }]
set_property -dict { PACKAGE_PIN J5   IOSTANDARD LVCMOS33 } [get_ports { led[1] }]
set_property -dict { PACKAGE_PIN T9   IOSTANDARD LVCMOS33 } [get_ports { led[2] }]
set_property -dict { PACKAGE_PIN T10  IOSTANDARD LVCMOS33 } [get_ports { led[3] }]
set_property -dict { PACKAGE_PIN F6   IOSTANDARD LVCMOS33 } [get_ports { led0_g }]
set_property -dict { PACKAGE_PIN D10  IOSTANDARD LVCMOS33 } [get_ports { uart_rxd_out }]
set_property -dict { PACKAGE_PIN A9   IOSTANDARD LVCMOS33 } [get_ports { uart_txd_in }]

# JA = ui_in (pin 4 unused: ui_in[3] is the host link), open = 1
set_property -dict { PACKAGE_PIN G13  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[0] }]
set_property -dict { PACKAGE_PIN B11  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[1] }]
set_property -dict { PACKAGE_PIN A11  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[2] }]
set_property -dict { PACKAGE_PIN D12  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[3] }]
set_property -dict { PACKAGE_PIN D13  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[4] }]
set_property -dict { PACKAGE_PIN B18  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[5] }]
set_property -dict { PACKAGE_PIN A18  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[6] }]
set_property -dict { PACKAGE_PIN K16  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[7] }]

# JB = uo_out
set_property -dict { PACKAGE_PIN E15  IOSTANDARD LVCMOS33 } [get_ports { jb[0] }]
set_property -dict { PACKAGE_PIN E16  IOSTANDARD LVCMOS33 } [get_ports { jb[1] }]
set_property -dict { PACKAGE_PIN D15  IOSTANDARD LVCMOS33 } [get_ports { jb[2] }]
set_property -dict { PACKAGE_PIN C15  IOSTANDARD LVCMOS33 } [get_ports { jb[3] }]
set_property -dict { PACKAGE_PIN J17  IOSTANDARD LVCMOS33 } [get_ports { jb[4] }]
set_property -dict { PACKAGE_PIN J18  IOSTANDARD LVCMOS33 } [get_ports { jb[5] }]
set_property -dict { PACKAGE_PIN K15  IOSTANDARD LVCMOS33 } [get_ports { jb[6] }]
set_property -dict { PACKAGE_PIN J15  IOSTANDARD LVCMOS33 } [get_ports { jb[7] }]

# JC = uio, weak pull-ups (about 10 to 40 kOhm) so that an open-drain bus idles high
set_property -dict { PACKAGE_PIN U12  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[0] }]
set_property -dict { PACKAGE_PIN V12  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[1] }]
set_property -dict { PACKAGE_PIN V10  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[2] }]
set_property -dict { PACKAGE_PIN V11  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[3] }]
set_property -dict { PACKAGE_PIN U14  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[4] }]
set_property -dict { PACKAGE_PIN V14  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[5] }]
set_property -dict { PACKAGE_PIN T13  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[6] }]
set_property -dict { PACKAGE_PIN U13  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[7] }]

# JD = logic-analyzer header
set_property -dict { PACKAGE_PIN D4   IOSTANDARD LVCMOS33 } [get_ports { jd[0] }]
set_property -dict { PACKAGE_PIN D3   IOSTANDARD LVCMOS33 } [get_ports { jd[1] }]
set_property -dict { PACKAGE_PIN F4   IOSTANDARD LVCMOS33 } [get_ports { jd[2] }]
set_property -dict { PACKAGE_PIN F3   IOSTANDARD LVCMOS33 } [get_ports { jd[3] }]
set_property -dict { PACKAGE_PIN E2   IOSTANDARD LVCMOS33 } [get_ports { jd[4] }]
set_property -dict { PACKAGE_PIN D2   IOSTANDARD LVCMOS33 } [get_ports { jd[5] }]
set_property -dict { PACKAGE_PIN H2   IOSTANDARD LVCMOS33 } [get_ports { jd[6] }]
set_property -dict { PACKAGE_PIN G2   IOSTANDARD LVCMOS33 } [get_ports { jd[7] }]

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
