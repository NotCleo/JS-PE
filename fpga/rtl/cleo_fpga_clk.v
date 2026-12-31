/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// 100 MHz board clock -> clk_sys (50 or 48 MHz, glitch-free switch) and the codec's 12.5 MHz; reset until locked.
// VCO 900 MHz: DS181 allows 600 to 1200 MHz in the -1 and -1L grades. 900/18 = 50, 900/18.75 = 48, 900/72 = 12.5.
module cleo_fpga_clk #(
    parameter RST_CYC = 100000          // clk100 cycles of stable lock before reset is released (1 ms)
) (
    input  wire clk100_pin,
    input  wire btn_rst_n,              // asynchronous, active low
    input  wire sel48,                  // clk_sys register, changes only while Cleo is in reset
    output wire clk100,                 // free running: lock supervision
    output wire clk_sys,
    output wire clk_mclk,
    output wire rst_n,                  // clk_sys, asserted asynchronously
    output wire locked,
    output reg  freq_ok                 // clk_sys measured against clk100: matches sel48
);
  wire ibuf, fb, fb_g, c48, c50, cm, ch;
  IBUF u_ibuf (.I(clk100_pin), .O(ibuf));
  BUFG u_b100 (.I(ibuf), .O(clk100));
  BUFG u_bfb  (.I(fb),   .O(fb_g));
  BUFG u_bm   (.I(cm),   .O(clk_mclk));
  (* DONT_TOUCH = "TRUE" *) wire clk_hub;                         // 50 MHz for the debug hub, connected by build.tcl
  (* DONT_TOUCH = "TRUE" *) BUFG u_bh (.I(ch), .O(clk_hub));
  BUFGMUX_CTRL u_mux (.I0(c50), .I1(c48), .S(sel48), .O(clk_sys));
  MMCME2_BASE #(
      .CLKIN1_PERIOD(10.0), .DIVCLK_DIVIDE(1), .CLKFBOUT_MULT_F(9.0),
      .CLKOUT0_DIVIDE_F(18.75), .CLKOUT1_DIVIDE(18), .CLKOUT2_DIVIDE(72),
      .CLKOUT3_DIVIDE(18)
  ) u_mmcm (
      .CLKIN1(ibuf), .CLKFBIN(fb_g), .RST(1'b0), .PWRDWN(1'b0),
      .CLKFBOUT(fb), .CLKFBOUTB(), .CLKOUT0(c48), .CLKOUT0B(), .CLKOUT1(c50), .CLKOUT1B(),
      .CLKOUT2(cm), .CLKOUT2B(), .CLKOUT3(ch), .CLKOUT3B(), .CLKOUT4(), .CLKOUT5(), .CLKOUT6(), .LOCKED(locked)
  );

  // lock and button, filtered on clk100
  (* ASYNC_REG = "TRUE" *) reg [1:0] lk_s;
  (* ASYNC_REG = "TRUE" *) reg [1:0] bt_s;
  reg [19:0] cnt;
  reg        ok;
  always @(posedge clk100 or negedge locked)
    if (!locked) lk_s <= 2'b00;         // even a short loss counts
    else lk_s <= {lk_s[0], 1'b1};
  always @(posedge clk100) begin
    bt_s <= {bt_s[0], btn_rst_n};
    if (!(lk_s[1] & bt_s[1])) begin
      cnt <= 20'd0;
      ok  <= 1'b0;
    end else if (cnt == RST_CYC) ok <= 1'b1;
    else cnt <= cnt + 20'd1;
  end

  // asserted at once by a lost lock, released on clk_sys
  wire arst_n = ok & locked;
  (* ASYNC_REG = "TRUE" *) reg [2:0] rs;
  always @(posedge clk_sys or negedge arst_n)
    if (!arst_n) rs <= 3'b000;
    else rs <= {rs[1:0], 1'b1};
  assign rst_n = rs[2];

  // clk_sys / 32 counted for 100 us of clk100: 156 at 50 MHz, 150 at 48 MHz
  reg [4:0] div;
  always @(posedge clk_sys) div <= div + 5'd1;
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
  always @(posedge clk_sys) begin
    f50 <= {f50[0], is50};
    f48 <= {f48[0], is48};
    freq_ok <= sel48 ? f48[1] : f50[1];
  end
  wire _unused = &{1'b0, clk_hub};
  initial begin                         // the values of configuration
    lk_s = 2'b00;
    bt_s = 2'b00;
    cnt = 20'd0;
    ok = 1'b0;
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
