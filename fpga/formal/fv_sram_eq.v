/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// fpga/rtl/cleo_sram_bram.v against IHP's model of the macro, driven the way src/jspe_mem.v drives it (one port, no
// mask, read whenever not write). One arbitrary address stands for all 512.
module fv_sram_eq (
    input wire        clk,
    input wire        en,
    input wire        we,
    input wire [8:0]  addr,
    input wire [15:0] wdata
);
  wire [15:0] qi, qb, wi, wb;
  (* anyconst *) reg [8:0] a;
  SRAM_1P_behavioral_bm_bist #(.P_DATA_WIDTH(16), .P_ADDR_WIDTH(9)) u_ihp (
      .fv_a(a), .fv_w(wi), .A_CLK(clk), .A_MEN(en), .A_WEN(we), .A_REN(~we), .A_ADDR(addr), .A_DIN(wdata),
      .A_DLY(1'b1), .A_DOUT(qi), .A_BM(16'hFFFF), .A_BIST_CLK(1'b0), .A_BIST_EN(1'b0), .A_BIST_MEN(1'b0),
      .A_BIST_WEN(1'b0), .A_BIST_REN(1'b0), .A_BIST_ADDR(9'd0), .A_BIST_DIN(16'd0), .A_BIST_BM(16'd0));
  RM_IHPSG13_1P_512x16_c2_bm_bist u_bram (
      .fv_a(a), .fv_w(wb), .A_CLK(clk), .A_MEN(en), .A_WEN(we), .A_REN(~we), .A_ADDR(addr), .A_DIN(wdata),
      .A_DLY(1'b1), .A_DOUT(qb), .A_BM(16'hFFFF), .A_BIST_CLK(1'b0), .A_BIST_EN(1'b0), .A_BIST_MEN(1'b0),
      .A_BIST_WEN(1'b0), .A_BIST_REN(1'b0), .A_BIST_ADDR(9'd0), .A_BIST_DIN(16'd0), .A_BIST_BM(16'd0));
  reg w = 1'b0, r = 1'b0;               // a has been written; the outputs hold a read of a after that
  always @(posedge clk) begin
    if (en && we && addr == a) w <= 1'b1;
    if (en && !we) r <= addr == a && w;
  end
  always @(*) begin
    if (w) a_word: assert (wi == wb);
    if (r) a_dout: assert (qi == qb);
    c_read: cover (r && qi == 16'hA55A);
  end
endmodule
`default_nettype wire
