/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Cleo on an FPGA board, the part both boards share: Cleo from src/ unchanged, its clock and reset, two-flop
// synchronisers on every input, the ten Pmod wires with their tri-states and pull-ups, the player, the board link with its
// watchdog, the console and the recorder. No pad drives before the clock is locked and both boards exchange frames.
module cleo_fpga_core #(
    parameter ROLE_B   = 0,
    parameter ROM_FILE = "rom_a.hex",
    parameter ROM_AW   = 14,
    parameter BUILD_ID = 32'd0,
    parameter SIM      = 0,
    parameter MS_US    = 1000,
    parameter RST_CYC  = 100000,
    parameter CON50    = 434,
    parameter CON48    = 417,
    parameter PEER_BIT = 128,
    parameter PEER_WD  = 250000
) (
    input  wire        clk100_pin,
    input  wire        btn_rst_n,
    input  wire [3:0]  sw,
    input  wire        btn,
    input  wire        uart_rx,
    output wire        uart_tx,
    inout  wire [9:0]  pmod,            // UART A>B, UART B>A, SCL, SDA, CS, MOSI, MISO, SCK, SWCLK, SWDIO
    inout  wire        peer_out,
    inout  wire        peer_in,
    // on-board parts (board B)
    output wire [2:0]  route,           // 1 SPI/I2C/UART wires, 2 SWD wires, 3-7 on-board parts
    output wire [7:0]  uo,
    output wire [7:0]  uio_out,
    output wire [7:0]  uio_oe,
    input  wire [7:0]  dev_uio,         // raw levels, 1 where nothing is connected
    input  wire        dev_ui6,
    output wire [7:0]  disp_d,
    output wire        disp_wr,
    output wire [5:0]  disp_pos,
    output wire        disp_own,
    // clocks and status
    output wire        clk100,
    output wire        clk_sys,
    output wire        clk_mclk,
    output wire        rst_n,
    output wire        link_up,
    output wire [3:0]  demo,
    output wire [2:0]  state,
    output wire        wiring_ok
);
  wire sel48, freq_ok, locked;
  cleo_fpga_clk #(.RST_CYC(RST_CYC)) u_clk (
      .clk100_pin(clk100_pin), .btn_rst_n(btn_rst_n), .sel48(sel48), .clk100(clk100), .clk_sys(clk_sys),
      .clk_mclk(clk_mclk), .rst_n(rst_n), .locked(locked), .freq_ok(freq_ok));

  // ---------------- pads
  wire [9:0] w_o, w_oe, w_raw;
  wire       peer_low, peer_raw;
  genvar g;
  generate
    for (g = 0; g < 10; g = g + 1) begin : g_pad
      IOBUF #(.DRIVE(4), .SLEW("SLOW"), .IOSTANDARD("LVCMOS33")) u_io (
          .IO(pmod[g]), .I(w_o[g]), .O(w_raw[g]), .T(~w_oe[g]));
      PULLUP u_pu (.O(pmod[g]));
    end
  endgenerate
  IOBUF #(.DRIVE(4), .SLEW("SLOW"), .IOSTANDARD("LVCMOS33")) u_pout (
      .IO(peer_out), .I(1'b0), .O(), .T(~(peer_low & rst_n)));
  IOBUF #(.DRIVE(4), .SLEW("SLOW"), .IOSTANDARD("LVCMOS33")) u_pin (
      .IO(peer_in), .I(1'b0), .O(peer_raw), .T(1'b1));
  PULLUP u_ppo (.O(peer_out));
  PULLUP u_ppi (.O(peer_in));

  // ---------------- synchronisers: wires, on-board parts, board link, console, switches, button
  localparam NS = 10 + 8 + 1 + 1 + 1 + 4 + 1;
  (* ASYNC_REG = "TRUE" *) reg [NS-1:0] s1, s2;
  always @(posedge clk_sys)
    if (!rst_n) begin
      s1 <= {1'b0, 4'd0, 21'h1FFFFF};
      s2 <= {1'b0, 4'd0, 21'h1FFFFF};
    end else begin
      s1 <= {btn, sw, uart_rx, peer_raw, dev_ui6, dev_uio, w_raw};
      s2 <= s1;
    end
  // open-drain lines rise slowly and an FPGA input has no hysteresis: a level counts after 5 equal samples (100 ns)
  wire [4:0]  od = {s2[8], s2[16], s2[15], s2[3:2]};
  reg  [19:0] h;
  reg  [4:0]  odf;
  integer     m;
  always @(posedge clk_sys)
    if (!rst_n) begin
      h   <= 20'hFFFFF;
      odf <= 5'h1F;
    end else begin
      h <= {h[14:0], od};
      for (m = 0; m < 5; m = m + 1)
        if ({h[m], h[m + 5], h[m + 10], h[m + 15]} == {4{od[m]}}) odf[m] <= od[m];
    end
  wire       d_od    = route == 3'd4 || route == 3'd5;           // codec and PS/2; the PHY's data line is driven
  wire [9:0] w_s     = {s2[9:4], odf[1:0], s2[1:0]};
  wire [7:0] d_s     = {s2[17], d_od ? odf[3:2] : s2[16:15], s2[14:10]};
  wire       ui6_s   = s2[18];
  wire       peer_s  = s2[19];
  wire       con_s   = s2[20];

  // switches and button: stable for about 10 ms
  reg [18:0] db;
  reg [4:0]  cand, stab;
  reg        btn_p;
  always @(posedge clk_sys)
    if (!rst_n) begin
      db    <= 19'd0;
      cand  <= 5'd0;
      stab  <= 5'd0;
      btn_p <= 1'b0;
    end else begin
      btn_p <= 1'b0;
      cand  <= s2[25:21];
      if (cand != s2[25:21]) db <= 19'd0;
      else if (db[SIM ? 8 : 18]) begin
        stab  <= cand;
        btn_p <= cand[4] & ~stab[4];
      end else db <= db + 19'd1;
    end

  // ---------------- Cleo
  wire       chip_rst_n, h_rx;
  reg  [7:0] ui_in, uio_in;
  wire       wired = route == 3'd1 || route == 3'd2;
  always @(*) begin
    ui_in    = 8'h00;
    ui_in[3] = h_rx;
    ui_in[6] = ui6_s;
    ui_in[7] = wired ? w_s[ROLE_B ? 0 : 1] : 1'b1;
    uio_in   = 8'hFF;
    if (route == 3'd1) begin
      uio_in[6] = w_s[2];
      uio_in[5] = w_s[3];
      uio_in[0] = w_s[4];
      uio_in[1] = w_s[5];
      uio_in[2] = w_s[6];
      uio_in[3] = w_s[7];
      uio_in[7] = odf[4];               // Joybus of the hot-swap demo, on JB1
    end else if (route == 3'd2) begin
      uio_in[3] = w_s[8];
      uio_in[1] = w_s[9];
    end else if (route != 3'd0) uio_in = d_s;
  end
  tt_um_notcleo_jspe u_cleo (
      .ui_in(ui_in), .uo_out(uo), .uio_in(uio_in), .uio_out(uio_out), .uio_oe(uio_oe), .ena(1'b1), .clk(clk_sys),
      .rst_n(chip_rst_n));

  // ---------------- Cleo's pads onto the wires; the wiring check pulls wires low by itself
  wire [9:0] wire_low;
  wire       on = rst_n & link_up & wired;
  wire       spi = route == 3'd1;
  wire       joy_go, joy_cmd, joy_drive, joy_level, joy_v;
  wire [7:0] joy_d;
  // Joybus has bits that are high for 1 us only: a released line is pushed up for 0.2 us. The two sides never talk at once
  reg  [3:0] push;
  always @(posedge clk_sys)
    if (!rst_n) push <= 4'd0;
    else if (uio_oe[7]) push <= 4'd10;
    else if (push != 4'd0) push <= push - 4'd1;
  assign w_o  = {uio_out[1], ~spi ? uio_out[3] : ROLE_B ? joy_level : uio_out[7] | ~uio_oe[7],
                 uio_out[3], uio_out[2], uio_out[1], uio_out[0], uio_out[5], uio_out[6], uo[0], uo[0]} & ~wire_low;
  assign w_oe = ({10{on}} & {~spi & uio_oe[1], ~spi ? uio_oe[3] : ROLE_B ? joy_drive : uio_oe[7] | push != 4'd0,
                 {6{spi}} & {uio_oe[3], uio_oe[2], uio_oe[1], uio_oe[0], uio_oe[5], uio_oe[6]},
                 ROLE_B ? 2'b10 : 2'b01}) | ({10{rst_n & link_up}} & wire_low);
  generate
    if (ROLE_B) begin : g_joy
      cleo_fpga_joybus u_joy (
          .clk(clk_sys), .rst_n(rst_n & on), .go(joy_go), .cmd(joy_cmd), .line(odf[4]), .drive(joy_drive),
          .level(joy_level), .d(joy_d), .v(joy_v));
    end else begin : g_nojoy
      assign {joy_drive, joy_level, joy_d, joy_v} = 11'd0;
      wire _unused_joy = &{1'b0, joy_go, joy_cmd};
    end
  endgenerate

  // ---------------- host side
  wire [7:0]  tx_d, rx_d, key, err_code, c_d;
  wire        tx_go, tx_busy, rx_v, key_v, q_flush, q_pop, q_err, c_wr, c_full, rec_start;
  wire [2:0]  q_sel;
  wire [8:0]  q_item;
  wire [5:0]  q_avail;
  wire [9:0]  rd_len;
  wire [3:0]  discard;
  wire [39:0] p_tx, p_rx;
  cleo_fpga_hostlink u_link (
      .clk(clk_sys), .rst_n(rst_n), .tx_d(tx_d), .tx_go(tx_go), .tx_busy(tx_busy), .h_rx(h_rx),
      .h_tx(uo[4] | ~chip_rst_n), .rx_d(rx_d), .rx_v(rx_v));
  cleo_fpga_queues u_q (
      .clk(clk_sys), .rst_n(rst_n), .flush(q_flush), .chip_rst(~chip_rst_n), .rx_d(rx_d), .rx_v(rx_v),
      .rd_len(rd_len), .discard(discard), .key_d(ROLE_B ? joy_d : key), .key_v(ROLE_B ? joy_v : key_v), .sel(q_sel), .pop(q_pop), .item(q_item),
      .avail(q_avail), .err(q_err), .err_code(err_code));
  cleo_fpga_player #(
      .ROLE_B(ROLE_B), .ROM_FILE(ROM_FILE), .ROM_AW(ROM_AW), .MS_US(MS_US), .BUILD_ID(BUILD_ID), .SIM(SIM)
  ) u_play (
      .clk(clk_sys), .rst_n(rst_n), .tx_d(tx_d), .tx_go(tx_go), .tx_busy(tx_busy), .h_rdy(uo[5]),
      .chip_rst_n(chip_rst_n), .sel48(sel48), .route(route), .rec_start(rec_start), .q_flush(q_flush), .q_sel(q_sel),
      .q_pop(q_pop), .q_item(q_item), .q_avail(q_avail), .q_err(q_err), .q_err_code(err_code), .rd_len(rd_len),
      .discard(discard), .c_d(c_d), .c_wr(c_wr), .c_full(c_full), .o_wr(disp_wr), .o_pos(disp_pos), .o_own(disp_own),
      .p_tx(p_tx), .p_rx(p_rx), .p_up(link_up), .wires(w_s), .wire_low(wire_low), .sw(stab[3:0]), .btn(btn_p),
      .freq_ok(freq_ok), .demo(demo), .state(state), .wiring_ok(wiring_ok), .joy_go(joy_go),
      .joy_cmd(joy_cmd));
  assign disp_d = c_d;
  cleo_fpga_peer #(.BIT50(PEER_BIT), .BIT48(PEER_BIT * 24 / 25), .WD(PEER_WD)) u_peer (
      .clk(clk_sys), .rst_n(rst_n), .sel48(sel48), .tx(p_tx), .line_low(peer_low), .line_i(peer_s), .rx(p_rx),
      .up(link_up));
  cleo_fpga_console #(.DIV50(CON50), .DIV48(CON48)) u_con (
      .clk(clk_sys), .rst_n(rst_n), .sel48(sel48), .d(c_d), .wr(c_wr), .full(c_full), .txd(uart_tx), .rxd(con_s),
      .key(key), .key_v(key_v));

  // ---------------- recorder: these three nets are the ILA's probes (fpga/vivado/build.tcl)
  (* DONT_TOUCH = "TRUE" *) wire [79:0] ila_data;
  (* DONT_TOUCH = "TRUE" *) wire        ila_valid;
  (* DONT_TOUCH = "TRUE" *) wire        ila_trig;
  cleo_fpga_rec u_rec (
      .clk(clk_sys), .rst_n(rst_n), .start(rec_start), .fill(state >= 3'd3), .demo(demo), .chip_rst_n(chip_rst_n),
      .ui_in(ui_in), .uio_in(uio_in), .uo_out(uo), .uio_out(uio_out), .uio_oe(uio_oe), .data(ila_data),
      .valid(ila_valid), .trig(ila_trig));

  wire _unused = &{1'b0, locked, ila_data, ila_valid, ila_trig, uo[7:6], uo[3:1], uio_out[4]};
endmodule
`default_nettype wire
