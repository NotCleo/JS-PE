/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// USB-UART console, 115200 baud 8N1: 2048 characters of output buffer, one character of input.
module cleo_fpga_console #(
    parameter DIV50 = 434,
    parameter DIV48 = 417
) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       sel48,
    input  wire [7:0] d,
    input  wire       wr,               // ignored while full
    output wire       full,
    output reg        txd,
    input  wire       rxd,              // synchronised
    output reg  [7:0] key,
    output reg        key_v
);
  wire [9:0] bt = sel48 ? DIV48 : DIV50;
  (* ram_style = "block" *) reg [7:0] mem [0:2047];
  reg [10:0] wp, rp;
  reg [7:0]  q;
  reg [9:0]  dv;
  reg [3:0]  nb;
  reg [9:0]  sh;
  reg        fresh;                     // q follows rp by one clock
  assign full = wp + 11'd1 == rp;
  always @(posedge clk) begin
    if (wr && !full) mem[wp] <= d;
    q <= mem[rp];
  end
  always @(posedge clk)
    if (!rst_n) begin
      wp <= 11'd0;
      rp <= 11'd0;
      dv <= 10'd0;
      nb <= 4'd0;
      sh <= 10'h3FF;
      txd   <= 1'b1;
      fresh <= 1'b0;
    end else begin
      txd   <= sh[0];
      fresh <= wp != rp;
      if (wr && !full) wp <= wp + 11'd1;
      if (nb != 4'd0) begin
        if (dv != 10'd0) dv <= dv - 10'd1;
        else begin
          dv <= bt - 10'd1;
          sh <= {1'b1, sh[9:1]};
          nb <= nb - 4'd1;
        end
      end else if (fresh && wp != rp) begin
        sh <= {1'b1, q, 1'b0};
        nb <= 4'd10;
        dv <= bt - 10'd1;
        rp <= rp + 11'd1;
        fresh <= 1'b0;
      end
    end

  reg       act, pv;
  reg [9:0] rdv;
  reg [3:0] rnb;
  always @(posedge clk)
    if (!rst_n) begin
      act   <= 1'b0;
      pv    <= 1'b1;
      rdv   <= 10'd0;
      rnb   <= 4'd0;
      key_v <= 1'b0;
      key   <= 8'd0;
    end else begin
      key_v <= 1'b0;
      pv    <= rxd;
      if (!act) begin
        rnb <= 4'd0;
        rdv <= {1'b0, bt[9:1]};
        if (pv && !rxd) act <= 1'b1;
      end else if (rdv != 10'd0) rdv <= rdv - 10'd1;
      else begin
        rdv <= bt - 10'd1;
        rnb <= rnb + 4'd1;
        if (rnb == 4'd0) act <= ~rxd;
        else if (rnb == 4'd9) begin
          act   <= 1'b0;
          key_v <= rxd;
        end else key <= {rxd, key[7:1]};
      end
    end
endmodule
`default_nettype wire
