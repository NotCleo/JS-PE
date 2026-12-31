/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Behavioural models of the Xilinx primitives the design uses, for simulation without Vivado. Not synthesised.
`timescale 1ps / 1ps
module IBUF (input wire I, output wire O);
  assign O = I;
endmodule
module BUFG (input wire I, output wire O);
  assign O = I;
endmodule
module PULLUP (output wire O);
`ifndef SLOW_PULL
  pullup (O);
`endif
endmodule
// SLOW_PULL: the testbench puts one of these on each wire instead. Once nothing drives the wire it stays low for another
// 1 us, about 35 kohm parallel to 35 kohm on 60 pF, and goes through the threshold with three spikes of 20 to 40 ns
module slow_pull (inout wire w);
  reg          up = 1'b1;
  integer      n = 0;
  reg [8*3-1:0] v;
  assign (pull1, pull0) w = up;
  always begin
    #10000;
    $sformat(v, "%v", w);
    if (v == "St0") begin
      up = 1'b0;
      n  = 0;
    end else if (v == "St1") up = 1'b1;
    else if (!up) begin
      n = n + 1;
      if (n == 90) begin
        up = 1'b1; #20000 up = 1'b0; #30000 up = 1'b1; #40000 up = 1'b0; #20000 up = 1'b1; #30000 up = 1'b0; #20000 up = 1'b1;
      end
    end
  end
endmodule
module IOBUF #(parameter DRIVE = 12, parameter SLEW = "SLOW", parameter IOSTANDARD = "DEFAULT") (
    inout wire IO, input wire I, output wire O, input wire T);
  assign IO = T ? 1'bz : I;
  assign O  = IO;
endmodule
module ODDR #(parameter DDR_CLK_EDGE = "OPPOSITE_EDGE") (
    output reg Q, input wire C, input wire CE, input wire D1, input wire D2, input wire R, input wire S);
  initial Q = 1'b0;
  always @(posedge C) if (CE) Q <= D1;
`ifndef VERILATOR                       // lint only
  always @(negedge C) if (CE) Q <= D2;
`endif
endmodule
// glitch-free: the old clock is left while low, the new one joined while low
module BUFGMUX_CTRL (input wire I0, input wire I1, input wire S, output wire O);
  reg e0 = 1'b1, e1 = 1'b0;
  always @(negedge I0) e0 <= ~S & ~e1;
  always @(negedge I1) e1 <= S & ~e0;
  assign O = (I0 & e0) | (I1 & e1);
endmodule
// outputs start with the lock, +lock_us after the input clock; `kill` (hierarchical) drops the lock
module MMCME2_BASE #(
    parameter CLKIN1_PERIOD = 10.0, parameter DIVCLK_DIVIDE = 1, parameter CLKFBOUT_MULT_F = 5.0,
    parameter CLKOUT0_DIVIDE_F = 1.0, parameter CLKOUT1_DIVIDE = 1, parameter CLKOUT2_DIVIDE = 1,
    parameter CLKOUT3_DIVIDE = 1
) (
    input wire CLKIN1, input wire CLKFBIN, input wire RST, input wire PWRDWN,
    output wire CLKFBOUT, output wire CLKFBOUTB, output reg CLKOUT0, output wire CLKOUT0B,
    output reg CLKOUT1, output wire CLKOUT1B, output reg CLKOUT2, output wire CLKOUT2B,
    output wire CLKOUT3, output wire CLKOUT3B, output wire CLKOUT4, output wire CLKOUT5, output wire CLKOUT6,
    output reg LOCKED);
  reg  kill = 1'b0;
  real vco, t0;
  initial begin
    CLKOUT0 = 1'b0;
    CLKOUT1 = 1'b0;
    CLKOUT2 = 1'b0;
    LOCKED  = 1'b0;
    @(posedge CLKIN1) t0 = $realtime;   // the real input period, so two boards can differ by some ppm
    repeat (1000) @(posedge CLKIN1);
    vco = ($realtime - t0) / 1000.0 * DIVCLK_DIVIDE / CLKFBOUT_MULT_F;
    LOCKED = 1'b1;
  end
  always @(kill) if (LOCKED !== 1'bx) LOCKED = ~kill & (vco > 0.0);
`ifndef VERILATOR                       // lint only
  always begin wait (vco > 0.0); #(vco * CLKOUT0_DIVIDE_F / 2.0) CLKOUT0 = ~CLKOUT0; end
  always begin wait (vco > 0.0); #(vco * CLKOUT1_DIVIDE / 2.0) CLKOUT1 = ~CLKOUT1; end
  always begin wait (vco > 0.0); #(vco * CLKOUT2_DIVIDE / 2.0) CLKOUT2 = ~CLKOUT2; end
`endif
  assign CLKFBOUT = CLKIN1;
  assign {CLKFBOUTB, CLKOUT0B, CLKOUT1B, CLKOUT2B, CLKOUT3, CLKOUT3B, CLKOUT4, CLKOUT5, CLKOUT6} = 9'd0;
endmodule
`default_nettype wire
