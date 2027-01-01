/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Change recorder for the ILA: one sample whenever a pad of Cleo changes, with the clock number, each field on its own
// port so that the ILA shows names. The inputs in a sample are the registered values Cleo itself sees, so
// fpga/tools/check_ila.py can replay them.
module cleo_fpga_rec (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,           // a demo begins: clock number 0
    input  wire [3:0]  demo,
    input  wire [2:0]  state,
    input  wire        chip_rst_n,
    input  wire [7:0]  ui_in,
    input  wire [7:0]  uio_in,
    input  wire [7:0]  uo_out,
    input  wire [7:0]  uio_out,
    input  wire [7:0]  uio_oe,
    output reg  [31:0] rec_time,
    output reg  [3:0]  rec_demo,
    output reg  [2:0]  rec_state,
    output reg         rec_fill,        // demo over: these samples only fill the rest of the ILA buffer
    output reg         rec_rst_n,
    output reg  [7:0]  rec_ui_in,
    output reg  [7:0]  rec_uio_in,
    output reg  [7:0]  rec_uo_out,
    output reg  [7:0]  rec_uio_out,
    output reg  [7:0]  rec_uio_oe,
    output reg         rec_valid,       // store this sample
    output reg         rec_trig
);
  reg  [31:0] t;
  reg         first;
  wire        fill = state >= 3'd3;
  wire [40:0] now  = {chip_rst_n, uio_oe, uio_out, uo_out, uio_in, ui_in};
  wire [40:0] was  = {rec_rst_n, rec_uio_oe, rec_uio_out, rec_uo_out, rec_uio_in, rec_ui_in};
  always @(posedge clk)
    if (!rst_n) begin
      t         <= 32'd0;
      first     <= 1'b0;
      rec_trig  <= 1'b0;
      rec_valid <= 1'b0;
      rec_time <= 32'd0;
      rec_demo  <= 4'd0;
      rec_state <= 3'd0;
      rec_fill  <= 1'b0;
      {rec_rst_n, rec_uio_oe, rec_uio_out, rec_uo_out, rec_uio_in, rec_ui_in} <= 41'd0;
    end else begin
      t         <= start ? 32'd0 : t + 32'd1;
      first     <= start;
      rec_trig  <= first;
      rec_valid <= first | fill | (now != was);
      rec_time <= t;
      rec_demo  <= demo;
      rec_state <= state;
      rec_fill  <= fill;
      {rec_rst_n, rec_uio_oe, rec_uio_out, rec_uo_out, rec_uio_in, rec_ui_in} <= now;
    end
endmodule
`default_nettype wire
