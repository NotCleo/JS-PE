/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// The codec's master clock at its pin: 12.5 MHz = 256 x 48.83 kHz, from the MMCM that also makes Cleo B's clock.
module cleo_fpga_mclk (
    input  wire clk_mclk,
    output wire ac_mclk
);
  ODDR #(.DDR_CLK_EDGE("SAME_EDGE")) u_mclk (
      .Q(ac_mclk), .C(clk_mclk), .CE(1'b1), .D1(1'b1), .D2(1'b0), .R(1'b0), .S(1'b0));
endmodule
`default_nettype wire
