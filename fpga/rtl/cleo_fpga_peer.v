/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Board-to-board status link: one wire each way, open-drain with pull-ups, so a swapped wire is never a short circuit.
// A frame (8 bytes, 8N1, 128 clk per bit) goes out all the time and is the heartbeat; the watchdog is on its absence.
module cleo_fpga_peer #(
    parameter BIT50 = 128,              // clk per bit at 50 MHz
    parameter BIT48 = 123,
    parameter WD    = 250000            // clk without a good frame until the link counts as down (5 ms)
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        sel48,
    input  wire [39:0] tx,              // {demo, run, flags, state, step, aux}
    output reg         line_low,        // 1 = pull the wire low
    input  wire        line_i,          // synchronised
    output reg  [39:0] rx,
    output reg         up
);
  localparam [7:0] MAGIC = 8'hC5, VER = 8'h01;
  wire [7:0] bt = sel48 ? BIT48[7:0] : BIT50[7:0];

  function [7:0] crc8;                  // CRC-8 0x07
    input [7:0] c;
    input [7:0] d;
    integer k;
    begin
      crc8 = c ^ d;
      for (k = 0; k < 8; k = k + 1) crc8 = crc8[7] ? {crc8[6:0], 1'b0} ^ 8'h07 : {crc8[6:0], 1'b0};
    end
  endfunction

  reg [7:0]  dv;
  reg [3:0]  nb;
  reg [2:0]  by;
  reg [39:0] hold;
  reg [7:0]  c;
  reg [9:0]  sh;
  reg [7:0]  b;
  always @(*)
    case (by)
      3'd0: b = MAGIC;
      3'd1: b = VER;
      3'd7: b = c;
      default: b = hold[39:32];
    endcase
  always @(posedge clk)
    if (!rst_n) begin
      dv <= 8'd0;
      nb <= 4'd0;
      by <= 3'd0;
      c  <= 8'd0;
      sh <= 10'h3FF;
      hold     <= 40'd0;
      line_low <= 1'b0;
    end else begin
      line_low <= ~sh[0];
      if (dv != 8'd0) dv <= dv - 8'd1;
      else begin
        dv <= bt - 8'd1;
        if (nb != 4'd0) begin
          sh <= {1'b1, sh[9:1]};
          nb <= nb - 4'd1;
        end else begin
          // one idle bit between bytes, then the next byte
          sh <= {1'b1, b, 1'b0};
          nb <= 4'd10;
          by <= by + 3'd1;
          if (by == 3'd0) hold <= tx;
          else if (by >= 3'd2) hold <= {hold[31:0], 8'd0};
          c <= by == 3'd0 ? crc8(8'd0, b) : crc8(c, b);
        end
      end
    end

  reg        act, pv;
  reg [7:0]  rdv;
  reg [3:0]  rnb;
  reg [7:0]  rs;
  reg        bv;
  reg [2:0]  rby;
  reg [7:0]  rc;
  reg [39:0] rh;
  reg [2:0]  good;
  reg [23:0] wd;
  always @(posedge clk)
    if (!rst_n) begin
      act  <= 1'b0;
      pv   <= 1'b1;
      bv   <= 1'b0;
      rdv  <= 8'd0;
      rnb  <= 4'd0;
      rby  <= 3'd0;
      rc   <= 8'd0;
      good <= 3'd0;
      wd   <= 24'd0;
      up   <= 1'b0;
      rx   <= 40'd0;
    end else begin
      bv <= 1'b0;
      pv <= line_i;
      if (!act) begin
        rnb <= 4'd0;
        rdv <= {1'b0, bt[7:1]} + {2'b00, bt[7:2]};   // sample late: falls are fast, rises slow
        if (pv && !line_i) act <= 1'b1;
      end else if (rdv != 8'd0) rdv <= rdv - 8'd1;
      else begin
        rdv <= bt - 8'd1;
        rnb <= rnb + 4'd1;
        if (rnb == 4'd0) act <= ~line_i;
        else if (rnb == 4'd9) begin
          act <= 1'b0;
          bv  <= line_i;
          if (!line_i) rby <= 3'd0;
        end else rs <= {line_i, rs[7:1]};
      end
      if (wd != WD) wd <= wd + 24'd1;
      else begin
        up   <= 1'b0;
        good <= 3'd0;
      end
      if (bv) begin
        rby <= rby + 3'd1;
        rc  <= rby == 3'd0 ? crc8(8'd0, rs) : crc8(rc, rs);
        case (rby)
          3'd0: if (rs != MAGIC) rby <= 3'd0;
          3'd1: if (rs != VER) rby <= 3'd0;
          3'd7:
            if (rs == rc) begin
              rx <= rh;
              wd <= 24'd0;
              if (good == 3'd3) up <= 1'b1;
              else good <= good + 3'd1;
            end
          default: rh <= {rh[31:0], rs};
        endcase
      end
    end
endmodule
`default_nettype wire
