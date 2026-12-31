/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Joybus console in plain logic, the partner of joybus_dev.s in the hot-swap demo: sends one command byte (0 identify,
// 1 state) and hands on the bytes of the reply. A reply that is not whole bytes and a stop bit adds the byte EE.
module cleo_fpga_joybus (
    input  wire       clk,              // 50 MHz
    input  wire       rst_n,
    input  wire       go,
    input  wire       cmd,
    input  wire       line,             // synchronised level
    output wire       drive,
    output wire       level,
    output reg  [7:0] d,
    output reg        v
);
  localparam [9:0] US = 10'd50;
  localparam I = 2'd0, T = 2'd1, R = 2'd2;
  reg [1:0] st;
  reg [9:0] t;
  reg [8:0] sh;
  reg [3:0] n;
  reg       prev, wt;
  reg [6:0] b;
  wire [9:0] low = sh[8] ? US : 3 * US;
  // the released line is pushed up for 0.2 us: the pull-up alone is slow, and nobody else drives during a command
  assign drive = st == T && t < low + 10'd10;
  assign level = t >= low;
  always @(posedge clk)
    if (!rst_n) begin
      st   <= I;
      t    <= 10'd0;
      sh   <= 9'd0;
      n    <= 4'd0;
      prev <= 1'b1;
      wt   <= 1'b0;
      b    <= 7'd0;
      d    <= 8'd0;
      v    <= 1'b0;
    end else begin
      v    <= 1'b0;
      prev <= line;
      t    <= t + 10'd1;
      case (st)
        I: begin
          t  <= 10'd0;
          n  <= 4'd0;
          wt <= 1'b0;
          sh <= {7'd0, cmd, 1'b1};      // eight bits and the stop bit
          if (go) st <= T;
        end
        T:
          if (n == 4'd8 ? t == 2 * US : t == 4 * US - 1) begin
            t  <= 10'd0;
            sh <= {sh[7:0], 1'b1};
            n  <= n + 4'd1;
            if (n == 4'd8) begin
              st <= R;
              n  <= 4'd0;
            end
          end
        default:                        // the level 2.6 us after each fall; no fall for 14 us ends the reply
          if (prev && !line && !wt) begin
            t  <= 10'd0;
            wt <= 1'b1;
          end else if (wt && t == 10'd130) begin
            wt <= 1'b0;
            b  <= {b[5:0], line};
            n  <= n == 4'd7 ? 4'd0 : n + 4'd1;
            if (n == 4'd7) begin
              d <= {b[6:0], line};
              v <= 1'b1;
            end
          end else if (t == 14 * US) begin
            st <= I;
            if (n != 4'd1) begin
              d <= 8'hEE;
              v <= 1'b1;
            end
          end
      endcase
    end
endmodule
`default_nettype wire
