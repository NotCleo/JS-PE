/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Board A: Arty A7-100T. Pins and lamps only; everything else is cleo_fpga_core.
module arty_top #(
    parameter ROM_FILE = "rom_a.hex",
    parameter BUILD_ID = 32'd0,
    parameter SIM      = 0,
    parameter MS_US    = 1000,
    parameter RST_CYC  = 100000,
    parameter CON50    = 434,
    parameter CON48    = 417,
    parameter PEER_BIT = 128,
    parameter PEER_WD  = 250000
) (
    input  wire       CLK100MHZ,
    input  wire       ck_rst,
    input  wire [3:0] sw,
    input  wire       btn0,
    input  wire       uart_txd_in,
    output wire       uart_rxd_out,
    inout  wire [9:0] pmod,             // JA1-4, JA7-10, JB1, JB2
    inout  wire       peer_out,         // JB3
    inout  wire       peer_in,          // JB4
    output wire [3:0] led,
    output wire       led0_r, led0_g, led0_b
);
  wire       clk_sys, rst_n, link_up, wiring_ok;
  wire [2:0] state;
  wire       clk100, clk_mclk;
  wire [3:0] demo;
  wire [2:0] route;
  wire [7:0] uo, uio_out, uio_oe, disp_d;
  wire       disp_wr, disp_own;
  wire [5:0] disp_pos;
  cleo_fpga_core #(
      .ROLE_B(0), .ROM_FILE(ROM_FILE), .BUILD_ID(BUILD_ID), .SIM(SIM), .MS_US(MS_US), .RST_CYC(RST_CYC),
      .CON50(CON50), .CON48(CON48), .PEER_BIT(PEER_BIT), .PEER_WD(PEER_WD)
  ) u_core (
      .clk100_pin(CLK100MHZ), .btn_rst_n(ck_rst), .sw(sw), .btn(btn0), .uart_rx(uart_txd_in), .uart_tx(uart_rxd_out),
      .pmod(pmod), .peer_out(peer_out), .peer_in(peer_in), .route(route), .uo(uo), .uio_out(uio_out),
      .uio_oe(uio_oe), .dev_uio(8'hFF), .dev_ui6(1'b0), .disp_d(disp_d), .disp_wr(disp_wr), .disp_pos(disp_pos),
      .disp_own(disp_own), .clk100(clk100), .clk_sys(clk_sys), .clk_mclk(clk_mclk), .rst_n(rst_n),
      .link_up(link_up), .demo(demo), .state(state), .wiring_ok(wiring_ok));

  // LD4 clock alive, LD5 board B answers, LD6 wiring checked, LD7 demo running; LD0 green pass, red fail, blue skip
  reg [24:0] n;
  always @(posedge clk_sys)
    if (!rst_n) n <= 25'd0;
    else n <= n + 25'd1;
  wire dim = n[14:12] == 3'd0;          // the RGB LED is very bright
  assign led    = {state == 3'd2, wiring_ok, link_up, n[24]};
  assign led0_g = dim & (state == 3'd3);
  assign led0_r = dim & (state == 3'd4);
  assign led0_b = dim & (state == 3'd5);
  wire _unused = &{1'b0, clk100, clk_mclk, demo, route, uo, uio_out, uio_oe, disp_d, disp_wr, disp_own, disp_pos};
endmodule
`default_nettype wire
