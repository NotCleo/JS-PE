/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Characters from one clock to another: 2048 bytes, Gray-coded pointers. q is valid two clocks after pop.
module cleo_fpga_fifo (
    input  wire       wclk,
    input  wire       wrst_n,
    input  wire [7:0] d,
    input  wire       wr,               // ignored while full
    output wire       full,
    input  wire       rclk,
    input  wire       rrst_n,
    output reg  [7:0] q,
    input  wire       pop,
    output wire       empty
);
  (* ram_style = "block" *) reg [7:0] mem [0:2047];
  reg  [11:0] wp, rp, wg, rg;
  (* ASYNC_REG = "TRUE" *) reg [11:0] wg1, wg2, rg1, rg2;
  wire [11:0] wn = wp + 12'd1;
  wire [11:0] rn = rp + 12'd1;
  assign full  = wg == {~rg2[11:10], rg2[9:0]};
  assign empty = rg == wg2;
  always @(posedge wclk) if (wr && !full) mem[wp[10:0]] <= d;
  always @(posedge wclk)
    if (!wrst_n) begin
      wp  <= 12'd0;
      wg  <= 12'd0;
      rg1 <= 12'd0;
      rg2 <= 12'd0;
    end else begin
      rg1 <= rg;
      rg2 <= rg1;
      if (wr && !full) begin
        wp <= wn;
        wg <= wn ^ {1'b0, wn[11:1]};
      end
    end
  always @(posedge rclk) q <= mem[rp[10:0]];
  always @(posedge rclk)
    if (!rrst_n) begin
      rp  <= 12'd0;
      rg  <= 12'd0;
      wg1 <= 12'd0;
      wg2 <= 12'd0;
    end else begin
      wg1 <= wg;
      wg2 <= wg1;
      if (pop && !empty) begin
        rp <= rn;
        rg <= rn ^ {1'b0, rn[11:1]};
      end
    end
endmodule
`default_nettype wire
