/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Block-RAM stand-in for the IHP macro: same module name and ports, so src/ is used as it is.
// Only what jspe_mem.v uses: one port, no bit mask, no BIST. Equality with the IHP model: fpga/formal/run.py.
module RM_IHPSG13_1P_512x16_c2_bm_bist (
    input  wire        A_CLK,
    input  wire        A_MEN,
    input  wire        A_WEN,
    input  wire        A_REN,
    input  wire [8:0]  A_ADDR,
    input  wire [15:0] A_DIN,
    input  wire        A_DLY,
    output wire [15:0] A_DOUT,
    input  wire [15:0] A_BM,
    input  wire        A_BIST_CLK,
    input  wire        A_BIST_EN,
    input  wire        A_BIST_MEN,
    input  wire        A_BIST_WEN,
    input  wire        A_BIST_REN,
    input  wire [8:0]  A_BIST_ADDR,
    input  wire [15:0] A_BIST_DIN,
    input  wire [15:0] A_BIST_BM
`ifdef FORMAL
    , input  wire [8:0]  fv_a,
    output wire [15:0] fv_w
`endif
);
  (* ram_style = "block" *) reg [15:0] mem [0:511];
  reg [15:0] q;
`ifndef FORMAL
  integer k;
  initial for (k = 0; k < 512; k = k + 1) mem[k] = 16'd0;       // as the FPGA configures it; the macro starts undefined
`endif
  always @(posedge A_CLK)
    if (A_MEN) begin
      if (A_WEN) mem[A_ADDR] <= A_DIN;
      if (A_REN) q <= mem[A_ADDR];
    end
  assign A_DOUT = q;
`ifdef FORMAL
  assign fv_w = mem[fv_a];
`endif
  wire _unused = &{1'b0, A_DLY, A_BM, A_BIST_CLK, A_BIST_EN, A_BIST_MEN, A_BIST_WEN, A_BIST_REN, A_BIST_ADDR,
                   A_BIST_DIN, A_BIST_BM};
endmodule
`default_nettype wire
