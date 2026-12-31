/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Board B: Nexys Video. The shared core plus the on-board parts, one bitstream for every demo.
module nexys_video_top #(
    parameter ROM_FILE  = "rom_b.hex",
    parameter FONT_FILE = "font.hex",
    parameter BUILD_ID  = 32'd0,
    parameter SIM       = 0,
    parameter MS_US     = 1000,
    parameter RST_CYC   = 100000,
    parameter CON50     = 434,
    parameter CON48     = 417,
    parameter PEER_BIT  = 128,
    parameter PEER_WD   = 250000
) (
    input  wire       clk,
    input  wire       cpu_resetn,
    input  wire       uart_tx_in,
    output wire       uart_rx_out,
    inout  wire [9:0] pmod,             // JA1-4, JA7-10, JB1, JB2
    inout  wire       peer_in,          // JB3
    inout  wire       peer_out,         // JB4
    output wire [7:0] led,
    output wire       oled_sclk, oled_sdin, oled_dc, oled_res, oled_vdd, oled_vbat,
    inout  wire       ac_scl, ac_sda,
    output wire       ac_mclk, ac_bclk, ac_lrclk, ac_dac_sdata,
    input  wire       ac_adc_sdata,
    inout  wire       ps2_clk, ps2_data,
    output wire       eth_mdc,
    inout  wire       eth_mdio,
    output wire       eth_rst_b,
    output wire       sd_cclk, sd_cmd, sd_d3, sd_reset,
    input  wire       sd_d0
);
  wire       clk_sys, rst_n, link_up, wiring_ok, clk100, clk_mclk;
  wire [2:0] state, route;
  wire [3:0] demo;
  wire [7:0] uo, uio_out, uio_oe, disp_d, dev_uio;
  wire       disp_wr, disp_own, dev_ui6;
  wire [5:0] disp_pos;
  cleo_fpga_core #(
      .ROLE_B(1), .ROM_FILE(ROM_FILE), .BUILD_ID(BUILD_ID), .SIM(SIM), .MS_US(MS_US), .RST_CYC(RST_CYC),
      .CON50(CON50), .CON48(CON48), .PEER_BIT(PEER_BIT), .PEER_WD(PEER_WD)
  ) u_core (
      .clk100_pin(clk), .btn_rst_n(cpu_resetn), .sw(4'd0), .btn(1'b0), .uart_rx(uart_tx_in), .uart_tx(uart_rx_out),
      .pmod(pmod), .peer_out(peer_out), .peer_in(peer_in), .route(route), .uo(uo), .uio_out(uio_out),
      .uio_oe(uio_oe), .dev_uio(dev_uio), .dev_ui6(dev_ui6), .disp_d(disp_d), .disp_wr(disp_wr),
      .disp_pos(disp_pos), .disp_own(disp_own), .clk100(clk100), .clk_sys(clk_sys), .clk_mclk(clk_mclk),
      .rst_n(rst_n), .link_up(link_up), .demo(demo), .state(state), .wiring_ok(wiring_ok));

  cleo_fpga_parts #(.MS_US(MS_US), .FONT_FILE(FONT_FILE)) u_parts (
      .clk(clk_sys), .rst_n(rst_n), .link_up(link_up), .route(route), .uo(uo), .uio_out(uio_out), .uio_oe(uio_oe),
      .dev_uio(dev_uio), .dev_ui6(dev_ui6), .disp_d(disp_d), .disp_wr(disp_wr), .disp_pos(disp_pos),
      .disp_own(disp_own), .oled_sclk(oled_sclk), .oled_sdin(oled_sdin), .oled_dc(oled_dc), .oled_res_n(oled_res),
      .oled_vdd_n(oled_vdd), .oled_vbat_n(oled_vbat), .ac_scl(ac_scl), .ac_sda(ac_sda), .ac_bclk(ac_bclk),
      .ac_lrclk(ac_lrclk), .ac_dac(ac_dac_sdata), .ac_adc(ac_adc_sdata), .ps2_clk(ps2_clk), .ps2_data(ps2_data),
      .eth_mdc(eth_mdc), .eth_mdio(eth_mdio), .eth_rst_n(eth_rst_b), .sd_clk(sd_cclk), .sd_cmd(sd_cmd),
      .sd_cs(sd_d3), .sd_reset(sd_reset), .sd_d0(sd_d0));

  // codec master clock: 12.5 MHz = 256 x 48.83 kHz, from the MMCM that also makes Cleo's clock
  ODDR #(.DDR_CLK_EDGE("SAME_EDGE")) u_mclk (
      .Q(ac_mclk), .C(clk_mclk), .CE(1'b1), .D1(1'b1), .D2(1'b0), .R(1'b0), .S(1'b0));

  // LD7 pass, LD6 fail, LD5 running, LD4 link, LD3-LD0 demo number
  assign led = {state == 3'd3, state == 3'd4, state == 3'd2, link_up, demo};
  wire _unused = &{1'b0, clk100, wiring_ok};
endmodule
`default_nettype wire
