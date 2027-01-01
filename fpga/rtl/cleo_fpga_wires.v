/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// The ten wires between the two Cleos, inside the FPGA: a wire is high unless a side pulls it low, as with a pull-up.
// Both sides arrive registered, one bit per wire and side, so a change of one side never glitches.
// clash: one side pushed a wire high while the other pulled it low for more than 100 ns (sticky until reset).
module cleo_fpga_wires (
    input  wire       clk_hub,
    input  wire       ok_n,
    input  wire [9:0] a_lvl,            // 0 = pulled or driven low, 1 = high or let go
    input  wire [9:0] a_hi,             // 1 = driven high
    input  wire [9:0] b_lvl,
    input  wire [9:0] b_hi,
    output wire [9:0] wire_level,
    output reg        clash
);
  assign wire_level = a_lvl & b_lvl;
  wire [9:0] bad = (a_hi & ~b_lvl) | (b_hi & ~a_lvl);
  (* ASYNC_REG = "TRUE" *) reg [9:0] s1, s2;
  reg [9:0] c1, c2, c3, c4, c5;
  always @(posedge clk_hub or negedge ok_n)
    if (!ok_n) begin
      s1 <= 10'd0;
      s2 <= 10'd0;
      c1 <= 10'd0;
      c2 <= 10'd0;
      c3 <= 10'd0;
      c4 <= 10'd0;
      c5 <= 10'd0;
      clash <= 1'b0;
    end else begin
      s1 <= bad;
      s2 <= s1;
      c1 <= s2;
      c2 <= c1 & s2;
      c3 <= c2 & s2;
      c4 <= c3 & s2;
      c5 <= c4 & s2;
      if (|(c5 & s2)) clash <= 1'b1;
    end
endmodule
`default_nettype wire
