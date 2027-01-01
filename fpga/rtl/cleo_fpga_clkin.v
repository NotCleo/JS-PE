/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// The board's 100 MHz clock for both Clocking Wizards, and one reset for everything: released when both are locked and
// the CPU RESET button is up for RST_CYC clocks, asserted at once by a lost lock. hub_rst_n ignores the button, so the
// console over JTAG stays alive while it is pressed.
module cleo_fpga_clkin #(
    parameter RST_CYC = 100000          // 1 ms
) (
    input  wire clk100_pin,
    input  wire cpu_resetn,
    input  wire locked_a,
    input  wire locked_b,
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 clk_hub CLK", X_INTERFACE_PARAMETER = "ASSOCIATED_RESET hub_rst_n" *)
    input  wire clk_hub,                // 50 MHz, never switched
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 clk100 CLK", X_INTERFACE_PARAMETER = "FREQ_HZ 100000000" *)
    output wire clk100,
    output wire ok_n,                   // 0 = reset, asynchronous
    output wire hub_rst_n
);
  wire ibuf;
  IBUF u_ibuf (.I(clk100_pin), .O(ibuf));
  BUFG u_bufg (.I(ibuf), .O(clk100));

  wire locked = locked_a & locked_b;
  (* ASYNC_REG = "TRUE" *) reg [1:0] lk_s, bt_s;
  reg [19:0] cnt;
  reg        ok;
  always @(posedge clk100 or negedge locked)
    if (!locked) lk_s <= 2'b00;         // even a short loss counts
    else lk_s <= {lk_s[0], 1'b1};
  always @(posedge clk100) begin
    bt_s <= {bt_s[0], cpu_resetn};
    if (!(lk_s[1] & bt_s[1])) begin
      cnt <= 20'd0;
      ok  <= 1'b0;
    end else if (cnt == RST_CYC) ok <= 1'b1;
    else cnt <= cnt + 20'd1;
  end
  assign ok_n = ok & locked;

  (* ASYNC_REG = "TRUE" *) reg [2:0] hs;
  always @(posedge clk_hub or negedge locked)
    if (!locked) hs <= 3'b000;
    else hs <= {hs[1:0], 1'b1};
  assign hub_rst_n = hs[2];
  initial begin                         // the values of configuration
    lk_s = 2'b00;
    bt_s = 2'b00;
    cnt = 20'd0;
    ok = 1'b0;
    hs = 3'b000;
  end
endmodule
`default_nettype wire
