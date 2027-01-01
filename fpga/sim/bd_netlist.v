// Written by fpga/sim/bd_netlist.py from Vivado's netlist of the block design: 27ca554003fb6423
`default_nettype wire
`timescale 1ps / 1ps
module cleo_nexys
   (ac_adc_sdata,
    ac_bclk,
    ac_dac_sdata,
    ac_lrclk,
    ac_mclk,
    ac_scl,
    ac_sda,
    btnc,
    clk,
    cpu_resetn,
    eth_mdc,
    eth_mdio,
    eth_rst_b,
    led,
    oled_dc,
    oled_res,
    oled_sclk,
    oled_sdin,
    oled_vbat,
    oled_vdd,
    ps2_clk,
    ps2_data,
    sd_cclk,
    sd_cmd,
    sd_d0,
    sd_d3,
    sd_reset,
    sw,
    uart_rx_out,
    uart_tx_in);
  input ac_adc_sdata;
  output ac_bclk;
  output ac_dac_sdata;
  output ac_lrclk;
  output ac_mclk;
  inout ac_scl;
  inout ac_sda;
  input btnc;
  input clk;
  input cpu_resetn;
  output eth_mdc;
  inout eth_mdio;
  output eth_rst_b;
  output [7:0]led;
  output oled_dc;
  output oled_res;
  output oled_sclk;
  output oled_sdin;
  output oled_vbat;
  output oled_vdd;
  inout ps2_clk;
  inout ps2_data;
  output sd_cclk;
  output sd_cmd;
  input sd_d0;
  output sd_d3;
  output sd_reset;
  input [3:0]sw;
  output uart_rx_out;
  input uart_tx_in;

  wire a_cleo_rst_n;
  wire [7:0]a_cleo_ui_in;
  wire [7:0]a_cleo_uio_in;
  wire [7:0]a_cleo_uio_oe;
  wire [7:0]a_cleo_uio_out;
  wire [7:0]a_cleo_uo_out;
  wire a_clk48;
  wire a_clk50;
  wire [7:0]a_con_d;
  wire a_con_full;
  wire a_con_wr;
  wire [3:0]a_demo;
  wire a_fill;
  wire a_freq_ok;
  wire a_host_rst_n;
  wire a_link;
  wire a_rst_n;
  wire a_sel48;
  wire [2:0]a_st;
  wire [2:0]a_state;
  wire [31:0]a_time;
  wire a_trig;
  wire [7:0]a_ui_in;
  wire [7:0]a_uio_in;
  wire [7:0]a_uio_oe;
  wire [7:0]a_uio_out;
  wire [7:0]a_uo_out;
  wire a_valid;
  wire [9:0]a_w_hi;
  wire [9:0]a_w_lvl;
  wire ac_adc_sdata;
  wire ac_bclk;
  wire ac_dac_sdata;
  wire ac_lrclk;
  wire ac_mclk;
  wire ac_scl;
  wire ac_sda;
  wire b_cleo_rst_n;
  wire [7:0]b_cleo_ui_in;
  wire [7:0]b_cleo_uio_in;
  wire [7:0]b_cleo_uio_oe;
  wire [7:0]b_cleo_uio_out;
  wire [7:0]b_cleo_uo_out;
  wire b_clk48;
  wire b_clk50;
  wire [7:0]b_con_d;
  wire b_con_full;
  wire b_con_wr;
  wire [3:0]b_demo;
  wire b_fill;
  wire b_freq_ok;
  wire b_host_rst_n;
  wire b_link;
  wire b_rst_n;
  wire b_sel48;
  wire [2:0]b_st;
  wire [2:0]b_state;
  wire [31:0]b_time;
  wire b_trig;
  wire [7:0]b_ui_in;
  wire [7:0]b_uio_in;
  wire [7:0]b_uio_oe;
  wire [7:0]b_uio_out;
  wire [7:0]b_uo_out;
  wire b_valid;
  wire [9:0]b_w_hi;
  wire [9:0]b_w_lvl;
  wire btnc;
  wire clash;
  wire clk;
  wire clk100;
  wire clk_a;
  wire clk_b;
  wire clk_hub;
  wire clk_mclk;
  wire cpu_resetn;
  wire [3:0]demo;
  wire dev_ui6;
  wire [7:0]dev_uio;
  wire disp_own;
  wire [5:0]disp_pos;
  wire disp_wr;
  wire eth_mdc;
  wire eth_mdio;
  wire eth_rst_b;
  wire go;
  wire hub_rst_n;
  wire [31:0]jtag_M_AXI_ARADDR;
  wire [1:0]jtag_M_AXI_ARBURST;
  wire [3:0]jtag_M_AXI_ARCACHE;
  wire [0:0]jtag_M_AXI_ARID;
  wire [7:0]jtag_M_AXI_ARLEN;
  wire jtag_M_AXI_ARLOCK;
  wire [2:0]jtag_M_AXI_ARPROT;
  wire jtag_M_AXI_ARREADY;
  wire [2:0]jtag_M_AXI_ARSIZE;
  wire jtag_M_AXI_ARVALID;
  wire [31:0]jtag_M_AXI_AWADDR;
  wire [1:0]jtag_M_AXI_AWBURST;
  wire [3:0]jtag_M_AXI_AWCACHE;
  wire [0:0]jtag_M_AXI_AWID;
  wire [7:0]jtag_M_AXI_AWLEN;
  wire jtag_M_AXI_AWLOCK;
  wire [2:0]jtag_M_AXI_AWPROT;
  wire jtag_M_AXI_AWREADY;
  wire [2:0]jtag_M_AXI_AWSIZE;
  wire jtag_M_AXI_AWVALID;
  wire [0:0]jtag_M_AXI_BID;
  wire jtag_M_AXI_BREADY;
  wire [1:0]jtag_M_AXI_BRESP;
  wire jtag_M_AXI_BVALID;
  wire [31:0]jtag_M_AXI_RDATA;
  wire [0:0]jtag_M_AXI_RID;
  wire jtag_M_AXI_RLAST;
  wire jtag_M_AXI_RREADY;
  wire [1:0]jtag_M_AXI_RRESP;
  wire jtag_M_AXI_RVALID;
  wire [31:0]jtag_M_AXI_WDATA;
  wire jtag_M_AXI_WLAST;
  wire jtag_M_AXI_WREADY;
  wire [3:0]jtag_M_AXI_WSTRB;
  wire jtag_M_AXI_WVALID;
  wire [7:0]key_d;
  wire key_t;
  wire [7:0]led;
  wire link_ab;
  wire link_ba;
  wire locked_a;
  wire locked_b;
  wire [16:0]mem_addr;
  wire mem_en;
  wire [31:0]mem_rdata;
  wire [31:0]mem_wdata;
  wire [3:0]mem_we;
  wire ok_n;
  wire oled_dc;
  wire oled_res;
  wire oled_sclk;
  wire oled_sdin;
  wire oled_vbat;
  wire oled_vdd;
  wire [0:0]\^one ;
  wire [7:0]\^ones ;
  wire phy_ok;
  wire ps2_clk;
  wire ps2_data;
  wire remote;
  wire [31:0]results;
  wire [2:0]route;
  wire [3:0]run;
  wire sd_cclk;
  wire sd_cmd;
  wire sd_d0;
  wire sd_d3;
  wire sd_reset;
  wire [3:0]sel;
  wire start_t;
  wire [3:0]sw;
  wire uart_rx_out;
  wire uart_tx_in;
  wire [7:0]win;
  wire [9:0]wire_level;
  wire [0:0]\^zero ;
  wire [3:0]\^zero4 ;
  wire [7:0]\^zero8 ;

  tt_um_notcleo_jspe cleo_a
       (.clk(clk_a),
        .ena(\^one ),
        .rst_n(a_cleo_rst_n),
        .ui_in(a_cleo_ui_in),
        .uio_in(a_cleo_uio_in),
        .uio_oe(a_cleo_uio_oe),
        .uio_out(a_cleo_uio_out),
        .uo_out(a_cleo_uo_out));
  tt_um_notcleo_jspe cleo_b
       (.clk(clk_b),
        .ena(\^one ),
        .rst_n(b_cleo_rst_n),
        .ui_in(b_cleo_ui_in),
        .uio_in(b_cleo_uio_in),
        .uio_oe(b_cleo_uio_oe),
        .uio_out(b_cleo_uio_out),
        .uo_out(b_cleo_uo_out));
  cleo_fpga_clkin #(.RST_CYC(100000)) clkin
       (.clk100(clk100),
        .clk100_pin(clk),
        .clk_hub(clk_hub),
        .cpu_resetn(cpu_resetn),
        .hub_rst_n(hub_rst_n),
        .locked_a(locked_a),
        .locked_b(locked_b),
        .ok_n(ok_n));
  cleo_fpga_clksw clksw_a
       (.clk(clk_a),
        .clk100(clk100),
        .clk48(a_clk48),
        .clk50(a_clk50),
        .freq_ok(a_freq_ok),
        .ok_n(ok_n),
        .rst_n(a_host_rst_n),
        .sel48(a_sel48));
  cleo_fpga_clksw clksw_b
       (.clk(clk_b),
        .clk100(clk100),
        .clk48(b_clk48),
        .clk50(b_clk50),
        .freq_ok(b_freq_ok),
        .ok_n(ok_n),
        .rst_n(b_host_rst_n),
        .sel48(b_sel48));
  cleo_fpga_host #(.ROLE_B(0), .ROM_FILE("rom_a.mem"), .ROM_AW(14), .MS_US(1000), .PEER_BIT(128), .PEER_WD(250000)) host_a
       (.aux_ok(go),
        .c_rst_n(a_cleo_rst_n),
        .c_ui_in(a_cleo_ui_in),
        .c_uio_in(a_cleo_uio_in),
        .c_uio_oe(a_cleo_uio_oe),
        .c_uio_out(a_cleo_uio_out),
        .c_uo_out(a_cleo_uo_out),
        .clk(clk_a),
        .con_d(a_con_d),
        .con_full(a_con_full),
        .con_wr(a_con_wr),
        .demo(demo),
        .dev_ui6(\^zero ),
        .dev_uio(\^ones ),
        .freq_ok(a_freq_ok),
        .key_d(key_d),
        .key_t(key_t),
        .link_up(a_link),
        .peer_in(link_ba),
        .peer_out(link_ab),
        .rec_demo(a_demo),
        .rec_fill(a_fill),
        .rec_rst_n(a_rst_n),
        .rec_state(a_state),
        .rec_time(a_time),
        .rec_trig(a_trig),
        .rec_ui_in(a_ui_in),
        .rec_uio_in(a_uio_in),
        .rec_uio_oe(a_uio_oe),
        .rec_uio_out(a_uio_out),
        .rec_uo_out(a_uo_out),
        .rec_valid(a_valid),
        .remote(remote),
        .res(results),
        .rst_n(a_host_rst_n),
        .run(run),
        .sel(sel),
        .sel48(a_sel48),
        .start_t(start_t),
        .state(a_st),
        .w_hi(a_w_hi),
        .w_in(wire_level),
        .w_lvl(a_w_lvl),
        .win(win));
  cleo_fpga_host #(.ROLE_B(1), .ROM_FILE("rom_b.mem"), .ROM_AW(14), .MS_US(1000), .PEER_BIT(128), .PEER_WD(250000)) host_b
       (.aux_ok(phy_ok),
        .c_rst_n(b_cleo_rst_n),
        .c_ui_in(b_cleo_ui_in),
        .c_uio_in(b_cleo_uio_in),
        .c_uio_oe(b_cleo_uio_oe),
        .c_uio_out(b_cleo_uio_out),
        .c_uo_out(b_cleo_uo_out),
        .clk(clk_b),
        .con_d(b_con_d),
        .con_full(b_con_full),
        .con_wr(b_con_wr),
        .dev_ui6(dev_ui6),
        .dev_uio(dev_uio),
        .disp_own(disp_own),
        .disp_pos(disp_pos),
        .disp_wr(disp_wr),
        .freq_ok(b_freq_ok),
        .key_d(\^zero8 ),
        .key_t(\^zero ),
        .link_up(b_link),
        .peer_in(link_ab),
        .peer_out(link_ba),
        .rec_demo(b_demo),
        .rec_fill(b_fill),
        .rec_rst_n(b_rst_n),
        .rec_state(b_state),
        .rec_time(b_time),
        .rec_trig(b_trig),
        .rec_ui_in(b_ui_in),
        .rec_uio_in(b_uio_in),
        .rec_uio_oe(b_uio_oe),
        .rec_uio_out(b_uio_out),
        .rec_uo_out(b_uo_out),
        .rec_valid(b_valid),
        .remote(\^zero ),
        .route(route),
        .rst_n(b_host_rst_n),
        .sel(\^zero4 ),
        .sel48(b_sel48),
        .start_t(\^zero ),
        .state(b_st),
        .w_hi(b_w_hi),
        .w_in(wire_level),
        .w_lvl(b_w_lvl),
        .win(win));
  m_ila #(.DEPTH(32768)) ila_a
       (.clk(clk_a),
        .probe0(a_time),
        .probe1(a_demo),
        .probe10(a_valid),
        .probe11(a_trig),
        .probe2(a_state),
        .probe3(a_fill),
        .probe4(a_rst_n),
        .probe5(a_ui_in),
        .probe6(a_uio_in),
        .probe7(a_uo_out),
        .probe8(a_uio_out),
        .probe9(a_uio_oe));
  m_ila #(.DEPTH(65536)) ila_b
       (.clk(clk_b),
        .probe0(b_time),
        .probe1(b_demo),
        .probe10(b_valid),
        .probe11(b_trig),
        .probe2(b_state),
        .probe3(b_fill),
        .probe4(b_rst_n),
        .probe5(b_ui_in),
        .probe6(b_uio_in),
        .probe7(b_uo_out),
        .probe8(b_uio_out),
        .probe9(b_uio_oe));
  m_jtag jtag
       (.aclk(clk_hub),
        .aresetn(hub_rst_n),
        .m_axi_araddr(jtag_M_AXI_ARADDR),
        .m_axi_arburst(jtag_M_AXI_ARBURST),
        .m_axi_arcache(jtag_M_AXI_ARCACHE),
        .m_axi_arid(jtag_M_AXI_ARID),
        .m_axi_arlen(jtag_M_AXI_ARLEN),
        .m_axi_arlock(jtag_M_AXI_ARLOCK),
        .m_axi_arprot(jtag_M_AXI_ARPROT),
        .m_axi_arready(jtag_M_AXI_ARREADY),
        .m_axi_arsize(jtag_M_AXI_ARSIZE),
        .m_axi_arvalid(jtag_M_AXI_ARVALID),
        .m_axi_awaddr(jtag_M_AXI_AWADDR),
        .m_axi_awburst(jtag_M_AXI_AWBURST),
        .m_axi_awcache(jtag_M_AXI_AWCACHE),
        .m_axi_awid(jtag_M_AXI_AWID),
        .m_axi_awlen(jtag_M_AXI_AWLEN),
        .m_axi_awlock(jtag_M_AXI_AWLOCK),
        .m_axi_awprot(jtag_M_AXI_AWPROT),
        .m_axi_awready(jtag_M_AXI_AWREADY),
        .m_axi_awsize(jtag_M_AXI_AWSIZE),
        .m_axi_awvalid(jtag_M_AXI_AWVALID),
        .m_axi_bid(jtag_M_AXI_BID),
        .m_axi_bready(jtag_M_AXI_BREADY),
        .m_axi_bresp(jtag_M_AXI_BRESP),
        .m_axi_bvalid(jtag_M_AXI_BVALID),
        .m_axi_rdata(jtag_M_AXI_RDATA),
        .m_axi_rid(jtag_M_AXI_RID),
        .m_axi_rlast(jtag_M_AXI_RLAST),
        .m_axi_rready(jtag_M_AXI_RREADY),
        .m_axi_rresp(jtag_M_AXI_RRESP),
        .m_axi_rvalid(jtag_M_AXI_RVALID),
        .m_axi_wdata(jtag_M_AXI_WDATA),
        .m_axi_wlast(jtag_M_AXI_WLAST),
        .m_axi_wready(jtag_M_AXI_WREADY),
        .m_axi_wstrb(jtag_M_AXI_WSTRB),
        .m_axi_wvalid(jtag_M_AXI_WVALID));
  cleo_fpga_mclk mclk
       (.ac_mclk(ac_mclk),
        .clk_mclk(clk_mclk));
  m_mem mem
       (.bram_addr_a(mem_addr),
        .bram_en_a(mem_en),
        .bram_rddata_a(mem_rdata),
        .bram_we_a(mem_we),
        .bram_wrdata_a(mem_wdata),
        .s_axi_aclk(clk_hub),
        .s_axi_araddr(jtag_M_AXI_ARADDR[16:0]),
        .s_axi_arburst(jtag_M_AXI_ARBURST),
        .s_axi_arcache(jtag_M_AXI_ARCACHE),
        .s_axi_aresetn(hub_rst_n),
        .s_axi_arid(jtag_M_AXI_ARID),
        .s_axi_arlen(jtag_M_AXI_ARLEN),
        .s_axi_arlock(jtag_M_AXI_ARLOCK),
        .s_axi_arprot(jtag_M_AXI_ARPROT),
        .s_axi_arready(jtag_M_AXI_ARREADY),
        .s_axi_arsize(jtag_M_AXI_ARSIZE),
        .s_axi_arvalid(jtag_M_AXI_ARVALID),
        .s_axi_awaddr(jtag_M_AXI_AWADDR[16:0]),
        .s_axi_awburst(jtag_M_AXI_AWBURST),
        .s_axi_awcache(jtag_M_AXI_AWCACHE),
        .s_axi_awid(jtag_M_AXI_AWID),
        .s_axi_awlen(jtag_M_AXI_AWLEN),
        .s_axi_awlock(jtag_M_AXI_AWLOCK),
        .s_axi_awprot(jtag_M_AXI_AWPROT),
        .s_axi_awready(jtag_M_AXI_AWREADY),
        .s_axi_awsize(jtag_M_AXI_AWSIZE),
        .s_axi_awvalid(jtag_M_AXI_AWVALID),
        .s_axi_bid(jtag_M_AXI_BID),
        .s_axi_bready(jtag_M_AXI_BREADY),
        .s_axi_bresp(jtag_M_AXI_BRESP),
        .s_axi_bvalid(jtag_M_AXI_BVALID),
        .s_axi_rdata(jtag_M_AXI_RDATA),
        .s_axi_rid(jtag_M_AXI_RID),
        .s_axi_rlast(jtag_M_AXI_RLAST),
        .s_axi_rready(jtag_M_AXI_RREADY),
        .s_axi_rresp(jtag_M_AXI_RRESP),
        .s_axi_rvalid(jtag_M_AXI_RVALID),
        .s_axi_wdata(jtag_M_AXI_WDATA),
        .s_axi_wlast(jtag_M_AXI_WLAST),
        .s_axi_wready(jtag_M_AXI_WREADY),
        .s_axi_wstrb(jtag_M_AXI_WSTRB),
        .s_axi_wvalid(jtag_M_AXI_WVALID));
  m_const #(.W(1), .V(1'H1)) one
       (.dout(\^one ));
  m_const #(.W(8), .V(8'HFF)) ones
       (.dout(\^ones ));
  cleo_fpga_panel #(.SIM(0), .UART_DIV(434), .HOLD_CYC(750000000)) panel
       (.a_clk(clk_a),
        .a_con_d(a_con_d),
        .a_con_full(a_con_full),
        .a_con_wr(a_con_wr),
        .a_demo(demo),
        .a_link(a_link),
        .a_res(results),
        .a_rst_n(a_host_rst_n),
        .a_run(run),
        .a_state(a_st),
        .b_clk(clk_b),
        .b_con_d(b_con_d),
        .b_con_full(b_con_full),
        .b_con_wr(b_con_wr),
        .b_link(b_link),
        .b_rst_n(b_host_rst_n),
        .b_state(b_st),
        .btnc(btnc),
        .clash(clash),
        .clk(clk_hub),
        .go(go),
        .key_d(key_d),
        .key_t(key_t),
        .led(led),
        .mem_addr(mem_addr),
        .mem_en(mem_en),
        .mem_rdata(mem_rdata),
        .mem_wdata(mem_wdata),
        .mem_we(mem_we),
        .ok_n(ok_n),
        .remote(remote),
        .rst_n(hub_rst_n),
        .sel(sel),
        .start_t(start_t),
        .sw(sw),
        .uart_rx(uart_tx_in),
        .uart_tx(uart_rx_out),
        .win(win));
  cleo_fpga_parts #(.MS_US(1000), .FONT_FILE("font.mem")) parts
       (.ac_adc(ac_adc_sdata),
        .ac_bclk(ac_bclk),
        .ac_dac(ac_dac_sdata),
        .ac_lrclk(ac_lrclk),
        .ac_scl(ac_scl),
        .ac_sda(ac_sda),
        .clk(clk_b),
        .dev_ui6(dev_ui6),
        .dev_uio(dev_uio),
        .disp_d(b_con_d),
        .disp_own(disp_own),
        .disp_pos(disp_pos),
        .disp_wr(disp_wr),
        .eth_mdc(eth_mdc),
        .eth_mdio(eth_mdio),
        .eth_rst_n(eth_rst_b),
        .link_up(b_link),
        .oled_dc(oled_dc),
        .oled_res_n(oled_res),
        .oled_sclk(oled_sclk),
        .oled_sdin(oled_sdin),
        .oled_vbat_n(oled_vbat),
        .oled_vdd_n(oled_vdd),
        .phy_ok(phy_ok),
        .ps2_clk(ps2_clk),
        .ps2_data(ps2_data),
        .route(route),
        .rst_n(b_host_rst_n),
        .sd_cmd(sd_cmd),
        .sd_cs(sd_d3),
        .sd_d0(sd_d0),
        .sd_reset(sd_reset),
        .sd_sck(sd_cclk),
        .uio_oe(b_cleo_uio_oe),
        .uio_out(b_cleo_uio_out),
        .uo(b_cleo_uo_out));
  cleo_fpga_wires wires
       (.a_hi(a_w_hi),
        .a_lvl(a_w_lvl),
        .b_hi(b_w_hi),
        .b_lvl(b_w_lvl),
        .clash(clash),
        .clk_hub(clk_hub),
        .ok_n(ok_n),
        .wire_level(wire_level));
  m_wiz #(.DIVCLK_DIVIDE(8), .CLKFBOUT_MULT_F(63.875), .CLKOUT0_DIVIDE_F(16.625), .CLKOUT1_DIVIDE(16)) wiz_a
       (.clk_in1(clk100),
        .clk_out1(a_clk48),
        .clk_out2(a_clk50),
        .locked(locked_a));
  m_wiz #(.DIVCLK_DIVIDE(1), .CLKFBOUT_MULT_F(9.000), .CLKOUT0_DIVIDE_F(18.750), .CLKOUT1_DIVIDE(18), .CLKOUT2_DIVIDE(72), .CLKOUT3_DIVIDE(18)) wiz_b
       (.clk_in1(clk100),
        .clk_out1(b_clk48),
        .clk_out2(b_clk50),
        .clk_out3(clk_mclk),
        .clk_out4(clk_hub),
        .locked(locked_b));
  m_const #(.W(1), .V(1'H0)) zero
       (.dout(\^zero ));
  m_const #(.W(4), .V(4'H0)) zero4
       (.dout(\^zero4 ));
  m_const #(.W(8), .V(8'H00)) zero8
       (.dout(\^zero8 ));
endmodule
