/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Nexys Video: the on-board parts Cleo can be switched to (route 3-7), and their power and reset lines.
// A part that is not selected gets no drive from Cleo.
module cleo_fpga_parts #(
    parameter MS_US     = 1000,
    parameter FONT_FILE = "font.hex"
) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       link_up,
    input  wire [2:0] route,
    input  wire [7:0] uo,
    input  wire [7:0] uio_out,
    input  wire [7:0] uio_oe,
    output reg  [7:0] dev_uio,
    output wire       dev_ui6,
    input  wire [7:0] disp_d,
    input  wire       disp_wr,
    input  wire [5:0] disp_pos,
    input  wire       disp_own,
    // OLED
    output wire       oled_sclk, oled_sdin, oled_dc, oled_res_n, oled_vdd_n, oled_vbat_n,
    // codec
    inout  wire       ac_scl, ac_sda,
    output wire       ac_bclk, ac_lrclk, ac_dac,
    input  wire       ac_adc,
    // PS/2 of the USB-HID controller
    inout  wire       ps2_clk, ps2_data,
    // Ethernet PHY management
    output wire       eth_mdc,
    inout  wire       eth_mdio,
    output reg        eth_rst_n,
    output reg        phy_ok,          // its registers may be read
    // microSD
    output wire       sd_sck, sd_cmd, sd_cs, sd_reset,
    input  wire       sd_d0
);
  wire en      = rst_n & link_up;
  wire r_oled  = en && route == 3'd3;
  wire r_codec = en && route == 3'd4;
  wire r_ps2   = en && route == 3'd5;
  wire r_phy   = en && route == 3'd6;
  wire r_sd    = en && route == 3'd7;
  wire [7:0] pad = uio_out | ~uio_oe;   // own level of a pad that goes to an output-only line

  // open-drain buses: only ever pulled low
  assign ac_scl   = r_codec & ~pad[6] ? 1'b0 : 1'bz;
  assign ac_sda   = r_codec & ~pad[5] ? 1'b0 : 1'bz;
  assign ps2_clk  = r_ps2 & ~pad[6] ? 1'b0 : 1'bz;
  assign ps2_data = r_ps2 & ~pad[5] ? 1'b0 : 1'bz;
  assign ac_bclk  = r_codec ? uo[6] : 1'bz;
  assign ac_lrclk = r_codec ? uo[7] : 1'bz;
  assign ac_dac   = r_codec ? uo[3] : 1'bz;
  assign dev_ui6  = ac_adc;
  assign eth_mdc  = r_phy ? pad[4] : 1'b0;
  assign eth_mdio = r_phy & uio_oe[5] ? uio_out[5] : 1'bz;
  assign sd_sck   = r_sd ? pad[3] : 1'bz;
  assign sd_cmd   = r_sd ? pad[1] : 1'bz;
  assign sd_cs    = r_sd ? pad[0] : 1'bz;
  assign sd_reset = ~r_sd;              // 0 = the slot has power

  always @(*) begin
    dev_uio = pad;
    case (route)
      3'd4: begin
        dev_uio[6] = ac_scl;
        dev_uio[5] = ac_sda;
      end
      3'd5: begin
        dev_uio[6] = ps2_clk;
        dev_uio[5] = ps2_data;
      end
      3'd6: dev_uio[5] = eth_mdio;
      3'd7: dev_uio[2] = sd_d0;
      default: ;
    endcase
  end

  // PHY reset: low for 20 ms (the datasheet asks for 10 ms), then 40 ms until the first access (it asks for 30 ms)
  reg [21:0] t;
  always @(posedge clk)
    if (!rst_n) begin
      t         <= 22'd0;
      eth_rst_n <= 1'b0;
      phy_ok    <= 1'b0;
    end else begin
      if (t == 20 * 50 * MS_US) eth_rst_n <= 1'b1;
      if (t == 60 * 50 * MS_US) phy_ok <= 1'b1;
      else t <= t + 22'd1;
    end

  // OLED: CS# is tied low on the board; Cleo's CS0 pad selects command / data, its CS1 pad frames the data
  cleo_fpga_oled #(.MS_US(MS_US), .FONT_FILE(FONT_FILE)) u_oled (
      .clk(clk), .rst_n(rst_n), .d(disp_d), .wr(disp_wr), .pos(disp_pos), .own(disp_own),
      .c_sclk(r_oled & uio_oe[3] & uio_out[3]), .c_sdin(r_oled & pad[1]), .c_dc(~r_oled | pad[0]),
      .sclk(oled_sclk), .sdin(oled_sdin), .dc(oled_dc), .res_n(oled_res_n), .vdd_n(oled_vdd_n),
      .vbat_n(oled_vbat_n));
  wire _unused = &{1'b0, uo[5:4], uo[2:0]};
endmodule
`default_nettype wire
