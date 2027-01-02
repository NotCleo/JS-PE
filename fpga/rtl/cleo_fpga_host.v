/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Everything around one Cleo: two-flop synchronisers on every input, the ten wires to the other Cleo, the player, the
// link to the other host and the recorder. Cleo itself stands beside it in the block design, unchanged.
// ROLE_B = 0: Cleo A, follows the switches. ROLE_B = 1: Cleo B, follows A and can be switched to the board's parts.
module cleo_fpga_host #(
    parameter ROLE_B   = 0,
    parameter ROM_FILE = "rom_a.mem",
    parameter ROM_AW   = 14,
    parameter BUILD_ID = 0,
    parameter MS_US    = 1000,
    parameter PEER_BIT = 128,
    parameter PEER_WD  = 250000
) (
    input  wire        clk,
    input  wire        rst_n,
    output wire        sel48,
    input  wire        freq_ok,
    // Cleo's pads
    output reg  [7:0]  c_ui_in,
    output reg  [7:0]  c_uio_in,
    output wire        c_rst_n,
    input  wire [7:0]  c_uo_out,
    input  wire [7:0]  c_uio_out,
    input  wire [7:0]  c_uio_oe,
    // wires: UART A>B, UART B>A, SCL, SDA, CS, MOSI, MISO, SCK, SWCLK, SWDIO
    output reg  [9:0]  w_lvl,
    output reg  [9:0]  w_hi,
    input  wire [9:0]  w_in,
    output wire        peer_out,
    input  wire        peer_in,
    // the board's parts (B)
    output wire [2:0]  route,           // 1 SPI/I2C/UART wires, 2 SWD wires, 3-7 parts on the board
    input  wire [7:0]  dev_uio,         // raw levels, 1 where nothing is connected
    input  wire        dev_ui6,
    output wire        disp_wr,
    output wire [5:0]  disp_pos,
    output wire        disp_own,
    // panel: switches, start, hold, keyboard, console
    input  wire [3:0]  sel,             // steady before start_t changes
    input  wire        start_t,         // every change starts a demo
    input  wire        remote,          // no demo waits for a person
    input  wire        aux_ok,          // A: the first self-test may start; B: the Ethernet PHY is out of its reset
    input  wire [7:0]  win,             // where the recording begins, steady during a demo
    input  wire [7:0]  key_d,           // steady before key_t changes
    input  wire        key_t,
    output wire [7:0]  con_d,
    output wire        con_wr,
    input  wire        con_full,
    output wire [3:0]  demo,
    output wire [2:0]  state,
    output wire [3:0]  run,
    output wire [31:0] res,
    output wire        link_up,
    // recorder, to the ILA
    output wire [31:0] rec_time,
    output wire [3:0]  rec_demo,
    output wire [2:0]  rec_state,
    output wire        rec_fill,
    output wire        rec_rst_n,
    output wire [7:0]  rec_ui_in,
    output wire [7:0]  rec_uio_in,
    output wire [7:0]  rec_uo_out,
    output wire [7:0]  rec_uio_out,
    output wire [7:0]  rec_uio_oe,
    output wire        rec_valid,
    output wire        rec_trig
);
  // ---------------- synchronisers
  localparam NS = 10 + 8 + 1 + 1 + 3 + 1 + 8;
  (* ASYNC_REG = "TRUE" *) reg [NS-1:0] s1, s2;
  always @(posedge clk)
    if (!rst_n) begin
      s1 <= {12'd0, 20'hFFFFF};
      s2 <= {12'd0, 20'hFFFFF};
    end else begin
      s1 <= {win, aux_ok, remote, key_t, start_t, peer_in, dev_ui6, dev_uio, w_in};
      s2 <= s1;
    end
  // open-drain lines rise slowly and an FPGA input has no hysteresis: a level counts after 5 equal samples (100 ns)
  wire [4:0]  od = {s2[8], s2[16], s2[15], s2[3:2]};
  reg  [19:0] h;
  reg  [4:0]  odf;
  integer     m;
  always @(posedge clk)
    if (!rst_n) begin
      h   <= 20'hFFFFF;
      odf <= 5'h1F;
    end else begin
      h <= {h[14:0], od};
      for (m = 0; m < 5; m = m + 1)
        if ({h[m], h[m + 5], h[m + 10], h[m + 15]} == {4{od[m]}}) odf[m] <= od[m];
    end
  wire       d_od   = route == 3'd4 || route == 3'd5;            // codec and PS/2; the PHY's data line is driven
  wire [9:0] w_s    = {s2[9:4], odf[1:0], s2[1:0]};
  wire [7:0] d_s    = {s2[17], d_od ? odf[3:2] : s2[16:15], s2[14:10]};
  wire       ui6_s  = s2[18];
  wire       peer_s = s2[19];

  // start and keys: a change of the toggle; the first value after a reset is not one
  reg        st_d, kt_d, live, start_p, key_v;
  reg [1:0]  lv;
  reg [7:0]  key;
  always @(posedge clk)
    if (!rst_n) begin
      st_d    <= 1'b0;
      kt_d    <= 1'b0;
      lv      <= 2'd0;
      live    <= 1'b0;
      start_p <= 1'b0;
      key_v   <= 1'b0;
      key     <= 8'd0;
    end else begin
      if (lv != 2'd3) lv <= lv + 2'd1;
      live    <= lv == 2'd3;
      st_d    <= s2[20];
      kt_d    <= s2[21];
      start_p <= live & (st_d ^ s2[20]);
      key_v   <= live & (kt_d ^ s2[21]);
      if (kt_d ^ s2[21]) key <= key_d;
    end

  // ---------------- Cleo's inputs
  wire h_rx;
  wire wired = route == 3'd1 || route == 3'd2;
  always @(*) begin
    c_ui_in    = 8'h00;
    c_ui_in[3] = h_rx;
    c_ui_in[6] = ui6_s;
    c_ui_in[7] = wired ? w_s[ROLE_B ? 0 : 1] : 1'b1;
    c_uio_in   = 8'hFF;
    if (route == 3'd1) begin
      c_uio_in[6] = w_s[2];
      c_uio_in[5] = w_s[3];
      c_uio_in[0] = w_s[4];
      c_uio_in[1] = w_s[5];
      c_uio_in[2] = w_s[6];
      c_uio_in[3] = w_s[7];
      c_uio_in[7] = odf[4];             // Joybus of the hot-swap demo, on the SWCLK wire
    end else if (route == 3'd2) begin
      c_uio_in[3] = w_s[8];
      c_uio_in[1] = w_s[9];
    end else if (route != 3'd0) c_uio_in = d_s;
  end

  // ---------------- Cleo's pads onto the wires; the self-test pulls wires low by itself
  wire [9:0] wire_low, w_o, w_oe;
  wire       on  = link_up & wired;
  wire       spi = route == 3'd1;
  wire       joy_go, joy_cmd, joy_drive, joy_level, joy_v;
  wire [7:0] joy_d;
  // a released Joybus line is pushed up for 0.2 us, as on a board without an outside pull-up. The sides never talk at once
  reg  [3:0] push;
  always @(posedge clk)
    if (!rst_n) push <= 4'd0;
    else if (c_uio_oe[7]) push <= 4'd10;
    else if (push != 4'd0) push <= push - 4'd1;
  assign w_o  = {c_uio_out[1], ~spi ? c_uio_out[3] : ROLE_B ? joy_level : c_uio_out[7] | ~c_uio_oe[7],
                 c_uio_out[3], c_uio_out[2], c_uio_out[1], c_uio_out[0], c_uio_out[5], c_uio_out[6], c_uo_out[0],
                 c_uo_out[0]} & ~wire_low;
  assign w_oe = ({10{on}} & {~spi & c_uio_oe[1], ~spi ? c_uio_oe[3] : ROLE_B ? joy_drive : c_uio_oe[7] | push != 4'd0,
                 {6{spi}} & {c_uio_oe[3], c_uio_oe[2], c_uio_oe[1], c_uio_oe[0], c_uio_oe[5], c_uio_oe[6]},
                 ROLE_B ? 2'b10 : 2'b01}) | ({10{link_up}} & wire_low);
  always @(posedge clk)
    if (!rst_n) begin
      w_lvl <= 10'h3FF;
      w_hi  <= 10'd0;
    end else begin
      w_lvl <= w_o | ~w_oe;
      w_hi  <= w_o & w_oe;
    end
  generate
    if (ROLE_B) begin : g_joy
      cleo_fpga_joybus u_joy (
          .clk(clk), .rst_n(rst_n & on), .go(joy_go), .cmd(joy_cmd), .line(odf[4]), .drive(joy_drive),
          .level(joy_level), .d(joy_d), .v(joy_v));
    end else begin : g_nojoy
      assign {joy_drive, joy_level, joy_d, joy_v} = 11'd0;
      wire _unused_joy = &{1'b0, joy_go, joy_cmd};
    end
  endgenerate

  // ---------------- the host itself
  wire [7:0]  tx_d, rx_d, err_code;
  wire        tx_go, tx_busy, rx_v, q_flush, q_pop, q_err, rec_start, peer_low;
  wire [2:0]  q_sel;
  wire [8:0]  q_item;
  wire [5:0]  q_avail;
  wire [9:0]  rd_len;
  wire [3:0]  discard;
  wire [39:0] p_tx, p_rx;
  cleo_fpga_hostlink u_link (
      .clk(clk), .rst_n(rst_n), .tx_d(tx_d), .tx_go(tx_go), .tx_busy(tx_busy), .h_rx(h_rx),
      .h_tx(c_uo_out[4] | ~c_rst_n), .rx_d(rx_d), .rx_v(rx_v));
  cleo_fpga_queues u_q (
      .clk(clk), .rst_n(rst_n), .flush(q_flush), .chip_rst(~c_rst_n), .rx_d(rx_d), .rx_v(rx_v),
      .rd_len(rd_len), .discard(discard), .key_d(ROLE_B ? joy_d : key), .key_v(ROLE_B ? joy_v : key_v), .sel(q_sel),
      .pop(q_pop), .item(q_item), .avail(q_avail), .err(q_err), .err_code(err_code));
  cleo_fpga_player #(
      .ROLE_B(ROLE_B), .ROM_FILE(ROM_FILE), .ROM_AW(ROM_AW), .MS_US(MS_US), .BUILD_ID(BUILD_ID)
  ) u_play (
      .clk(clk), .rst_n(rst_n), .tx_d(tx_d), .tx_go(tx_go), .tx_busy(tx_busy), .h_rdy(c_uo_out[5]),
      .chip_rst_n(c_rst_n), .sel48(sel48), .route(route), .rec_start(rec_start), .q_flush(q_flush), .q_sel(q_sel),
      .q_pop(q_pop), .q_item(q_item), .q_avail(q_avail), .q_err(q_err), .q_err_code(err_code), .rd_len(rd_len),
      .discard(discard), .c_d(con_d), .c_wr(con_wr), .c_full(con_full), .o_wr(disp_wr), .o_pos(disp_pos),
      .o_own(disp_own), .p_tx(p_tx), .p_rx(p_rx), .p_up(link_up), .wires(w_s), .wire_low(wire_low), .sw(sel),
      .btn(start_p), .remote(s2[22]), .freq_ok(freq_ok), .aux_ok(s2[23]), .demo(demo), .state(state),
      .joy_go(joy_go), .joy_cmd(joy_cmd), .res(res), .run(run));
  cleo_fpga_peer #(.BIT50(PEER_BIT), .BIT48(PEER_BIT * 24 / 25), .WD(PEER_WD)) u_peer (
      .clk(clk), .rst_n(rst_n), .sel48(sel48), .tx(p_tx), .line_low(peer_low), .line_i(peer_s), .rx(p_rx),
      .up(link_up));
  assign peer_out = ~peer_low;

  cleo_fpga_rec u_rec (
      .clk(clk), .rst_n(rst_n), .start(rec_start), .win(s2[31:24]), .demo(demo), .state(state), .chip_rst_n(c_rst_n),
      .ui_in(c_ui_in), .uio_in(c_uio_in), .uo_out(c_uo_out), .uio_out(c_uio_out), .uio_oe(c_uio_oe),
      .rec_time(rec_time), .rec_demo(rec_demo), .rec_state(rec_state), .rec_fill(rec_fill), .rec_rst_n(rec_rst_n),
      .rec_ui_in(rec_ui_in), .rec_uio_in(rec_uio_in), .rec_uo_out(rec_uo_out), .rec_uio_out(rec_uio_out),
      .rec_uio_oe(rec_uio_oe), .rec_valid(rec_valid), .rec_trig(rec_trig));
  wire _unused = &{1'b0, c_uo_out[7:6], c_uo_out[3:1], c_uio_out[4]};
endmodule
`default_nettype wire
