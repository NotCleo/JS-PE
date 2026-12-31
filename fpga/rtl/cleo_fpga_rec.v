/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Change recorder for the ILA: one 80-bit sample whenever a pad of Cleo changes, with the clock number.
// The inputs in a sample are the registered values Cleo itself sees, so fpga/tools/check_ila.py can replay them.
module cleo_fpga_rec (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,           // a demo begins: clock number 0
    input  wire        fill,            // demo over: fill the rest of the ILA buffer
    input  wire [3:0]  demo,
    input  wire        chip_rst_n,
    input  wire [7:0]  ui_in,
    input  wire [7:0]  uio_in,
    input  wire [7:0]  uo_out,
    input  wire [7:0]  uio_out,
    input  wire [7:0]  uio_oe,
    output reg  [79:0] data,            // {clock[31:0], demo[3:0], 0, 0, fill, rst_n, oe, out, uo, uio_in, ui}
    output reg         valid,
    output reg         trig
);
  reg  [31:0] t;
  reg         first;
  wire [40:0] now = {chip_rst_n, uio_oe, uio_out, uo_out, uio_in, ui_in};
  always @(posedge clk)
    if (!rst_n) begin
      t     <= 32'd0;
      data  <= 80'd0;
      valid <= 1'b0;
      trig  <= 1'b0;
      first <= 1'b0;
    end else begin
      t     <= start ? 32'd0 : t + 32'd1;
      first <= start;
      trig  <= first;
      valid <= first | fill | (now != data[40:0]);
      data  <= {t, demo, 2'b00, fill, now};
    end
endmodule
`default_nettype wire
