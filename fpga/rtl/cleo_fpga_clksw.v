/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// The clock of one Cleo: 50 or 48 MHz without a glitch, its reset, and a measurement of it against the 100 MHz clock.
module cleo_fpga_clksw (
    input  wire clk50,
    input  wire clk48,
    input  wire sel48,                  // clk register, changes only while Cleo is in reset
    input  wire clk100,
    input  wire ok_n,
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 clk CLK", X_INTERFACE_PARAMETER = "FREQ_HZ 50000000, ASSOCIATED_RESET rst_n" *)
    output wire clk,
    output wire rst_n,                  // asserted asynchronously, released on clk
    output reg  freq_ok                 // the measured frequency fits sel48
);
  BUFGMUX_CTRL u_mux (.I0(clk50), .I1(clk48), .S(sel48), .O(clk));
  (* ASYNC_REG = "TRUE" *) reg [2:0] rs;
  always @(posedge clk or negedge ok_n)
    if (!ok_n) rs <= 3'b000;
    else rs <= {rs[1:0], 1'b1};
  assign rst_n = rs[2];

  // clk / 32 counted for 100 us of clk100: 155.9 to 156.3 at 50 MHz, 150 at 48 MHz
  reg [4:0] div;
  always @(posedge clk) div <= div + 5'd1;
  (* ASYNC_REG = "TRUE" *) reg [2:0] dv_s;
  reg [13:0] gate;
  reg [8:0]  n;
  reg        is50, is48;
  wire       tick = dv_s[1] & ~dv_s[2];
  always @(posedge clk100) begin
    dv_s <= {dv_s[1:0], div[4]};
    if (gate == 14'd9999) begin
      gate <= 14'd0;
      n    <= {8'd0, tick};
      is50 <= (n >= 9'd155) & (n <= 9'd158);
      is48 <= (n >= 9'd148) & (n <= 9'd151);
    end else begin
      gate <= gate + 14'd1;
      n    <= n + {8'd0, tick};
    end
  end
  (* ASYNC_REG = "TRUE" *) reg [1:0] f50, f48;
  always @(posedge clk) begin
    f50 <= {f50[0], is50};
    f48 <= {f48[0], is48};
    freq_ok <= sel48 ? f48[1] : f50[1];
  end
  initial begin
    rs = 3'b000;
    div = 5'd0;
    dv_s = 3'd0;
    gate = 14'd0;
    n = 9'd0;
    is50 = 1'b0;
    is48 = 1'b0;
  end
endmodule
`default_nettype wire
