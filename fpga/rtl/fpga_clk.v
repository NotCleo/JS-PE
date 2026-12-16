`default_nettype none
// 100 MHz board clock -> 50 MHz, or 40 MHz with sel40 = 1 (glitch-free clock multiplexer). sel40 is a debounced switch.
module fpga_clk (
    input  wire clk100,
    input  wire rst,       // active high, asynchronous
    input  wire sel40,
    output wire clk,
    output wire locked
);
`ifdef SIM
  reg c50 = 1'b0, c40 = 1'b0, lk = 1'b0;
  always #10 c50 = ~c50;
  always #12.5 c40 = ~c40;
  always @(posedge clk100 or posedge rst) lk <= rst ? 1'b0 : 1'b1;
  assign clk    = sel40 ? c40 : c50;
  assign locked = lk;
`else
  wire fb, c50, c40;
  MMCME2_BASE #(
      .CLKIN1_PERIOD   (10.0),
      .CLKFBOUT_MULT_F (10.0),
      .DIVCLK_DIVIDE   (1),
      .CLKOUT0_DIVIDE_F(20.0),
      .CLKOUT1_DIVIDE  (25)
  ) u_mmcm (
      .CLKIN1   (clk100),
      .RST      (rst),
      .PWRDWN   (1'b0),
      .CLKFBIN  (fb),
      .CLKFBOUT (fb),
      .CLKOUT0  (c50),
      .CLKOUT1  (c40),
      .LOCKED   (locked),
      .CLKFBOUTB(), .CLKOUT0B(), .CLKOUT1B(), .CLKOUT2(), .CLKOUT2B(), .CLKOUT3(), .CLKOUT3B(),
      .CLKOUT4  (), .CLKOUT5 (), .CLKOUT6 ()
  );
  BUFGMUX_CTRL u_mux (.I0(c50), .I1(c40), .S(sel40), .O(clk));
`endif
endmodule
