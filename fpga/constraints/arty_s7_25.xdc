# Arty S7-25, pin names and locations from Digilent's Arty-S7-25-Master.xdc (rev. E)

set_property -dict { PACKAGE_PIN R2   IOSTANDARD SSTL135 } [get_ports { CLK100MHZ }]
set_property -dict { PACKAGE_PIN C18  IOSTANDARD LVCMOS33 } [get_ports { ck_rst }]
set_property -dict { PACKAGE_PIN H14  IOSTANDARD LVCMOS33 } [get_ports { sw[0] }]
set_property -dict { PACKAGE_PIN H18  IOSTANDARD LVCMOS33 } [get_ports { sw[1] }]
set_property -dict { PACKAGE_PIN G18  IOSTANDARD LVCMOS33 } [get_ports { sw[2] }]
set_property -dict { PACKAGE_PIN M5   IOSTANDARD SSTL135 } [get_ports { sw[3] }]
set_property -dict { PACKAGE_PIN G15  IOSTANDARD LVCMOS33 } [get_ports { btn[0] }]
set_property -dict { PACKAGE_PIN K16  IOSTANDARD LVCMOS33 } [get_ports { btn[1] }]
set_property -dict { PACKAGE_PIN J16  IOSTANDARD LVCMOS33 } [get_ports { btn[2] }]
set_property -dict { PACKAGE_PIN H13  IOSTANDARD LVCMOS33 } [get_ports { btn[3] }]
set_property -dict { PACKAGE_PIN E18  IOSTANDARD LVCMOS33 } [get_ports { led[0] }]
set_property -dict { PACKAGE_PIN F13  IOSTANDARD LVCMOS33 } [get_ports { led[1] }]
set_property -dict { PACKAGE_PIN E13  IOSTANDARD LVCMOS33 } [get_ports { led[2] }]
set_property -dict { PACKAGE_PIN H15  IOSTANDARD LVCMOS33 } [get_ports { led[3] }]
set_property -dict { PACKAGE_PIN G17  IOSTANDARD LVCMOS33 } [get_ports { led0_g }]
set_property -dict { PACKAGE_PIN R12  IOSTANDARD LVCMOS33 } [get_ports { uart_rxd_out }]
set_property -dict { PACKAGE_PIN V12  IOSTANDARD LVCMOS33 } [get_ports { uart_txd_in }]

# bank 34 (clock, sw[3]) runs at 1.35 V; M5 is also its VREF pin, so the reference is made inside the FPGA (Digilent's setting)
set_property INTERNAL_VREF 0.675 [get_iobanks 34]

# JA = ui_in (pin 4 unused: ui_in[3] is the host link), open = 1
set_property -dict { PACKAGE_PIN L17  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[0] }]
set_property -dict { PACKAGE_PIN L18  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[1] }]
set_property -dict { PACKAGE_PIN M14  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[2] }]
set_property -dict { PACKAGE_PIN N14  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[3] }]
set_property -dict { PACKAGE_PIN M16  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[4] }]
set_property -dict { PACKAGE_PIN M17  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[5] }]
set_property -dict { PACKAGE_PIN M18  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[6] }]
set_property -dict { PACKAGE_PIN N18  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ja[7] }]

# JB = uo_out
set_property -dict { PACKAGE_PIN P17  IOSTANDARD LVCMOS33 } [get_ports { jb[0] }]
set_property -dict { PACKAGE_PIN P18  IOSTANDARD LVCMOS33 } [get_ports { jb[1] }]
set_property -dict { PACKAGE_PIN R18  IOSTANDARD LVCMOS33 } [get_ports { jb[2] }]
set_property -dict { PACKAGE_PIN T18  IOSTANDARD LVCMOS33 } [get_ports { jb[3] }]
set_property -dict { PACKAGE_PIN P14  IOSTANDARD LVCMOS33 } [get_ports { jb[4] }]
set_property -dict { PACKAGE_PIN P15  IOSTANDARD LVCMOS33 } [get_ports { jb[5] }]
set_property -dict { PACKAGE_PIN N15  IOSTANDARD LVCMOS33 } [get_ports { jb[6] }]
set_property -dict { PACKAGE_PIN P16  IOSTANDARD LVCMOS33 } [get_ports { jb[7] }]

# JC = uio, weak pull-ups (about 10 to 40 kOhm) so that an open-drain bus idles high
set_property -dict { PACKAGE_PIN U15  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[0] }]
set_property -dict { PACKAGE_PIN V16  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[1] }]
set_property -dict { PACKAGE_PIN U17  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[2] }]
set_property -dict { PACKAGE_PIN U18  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[3] }]
set_property -dict { PACKAGE_PIN U16  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[4] }]
set_property -dict { PACKAGE_PIN P13  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[5] }]
set_property -dict { PACKAGE_PIN R13  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[6] }]
set_property -dict { PACKAGE_PIN V14  IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { jc[7] }]

# JD = logic-analyzer header
set_property -dict { PACKAGE_PIN V15  IOSTANDARD LVCMOS33 } [get_ports { jd[0] }]
set_property -dict { PACKAGE_PIN U12  IOSTANDARD LVCMOS33 } [get_ports { jd[1] }]
set_property -dict { PACKAGE_PIN V13  IOSTANDARD LVCMOS33 } [get_ports { jd[2] }]
set_property -dict { PACKAGE_PIN T12  IOSTANDARD LVCMOS33 } [get_ports { jd[3] }]
set_property -dict { PACKAGE_PIN T13  IOSTANDARD LVCMOS33 } [get_ports { jd[4] }]
set_property -dict { PACKAGE_PIN R11  IOSTANDARD LVCMOS33 } [get_ports { jd[5] }]
set_property -dict { PACKAGE_PIN T11  IOSTANDARD LVCMOS33 } [get_ports { jd[6] }]
set_property -dict { PACKAGE_PIN U11  IOSTANDARD LVCMOS33 } [get_ports { jd[7] }]
