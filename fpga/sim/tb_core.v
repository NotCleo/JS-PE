/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
`timescale 1ns / 1ps
// The shared wrapper alone, against a board link driven from here: reset and lock, clock switch, handshake, safe outputs,
// console. Every check prints ok or FAIL; the last line says how many failed.
`define UNTIL(c, us) begin w = 0; while (!(c) && w < us) begin #1000 w = w + 1; end end
module tb_core;
  localparam BIT = 32, WD = 20000, CON = 16;
  reg clk100 = 1'b0, btn_rst_n = 1'b1, run_clk = 1'b1;
  always #5 if (run_clk) clk100 = ~clk100;
  reg  [3:0] sw = 4'd1;
  reg        rxd = 1'b1;
  wire       txd;
  wire [9:0] pmod;
  wire       p_out, p_in;
  wire [2:0] route, state;
  wire [7:0] uo, uio_out, uio_oe, disp_d;
  wire       disp_wr, disp_own, c100, clk, mclk, rst_n, up, wiring_ok;
  wire [5:0] disp_pos;
  wire [3:0] demo;
  cleo_fpga_core #(
      .ROLE_B(0), .ROM_FILE("rom_a.hex"), .BUILD_ID(32'h0ABCDEF1), .SIM(1), .MS_US(20), .RST_CYC(500), .CON50(CON),
      .CON48(CON), .PEER_BIT(BIT), .PEER_WD(WD)
  ) dut (
      .clk100_pin(clk100), .btn_rst_n(btn_rst_n), .sw(sw), .btn(1'b0), .uart_rx(rxd), .uart_tx(txd), .pmod(pmod),
      .peer_out(p_out), .peer_in(p_in), .route(route), .uo(uo), .uio_out(uio_out), .uio_oe(uio_oe), .dev_uio(8'hFF),
      .dev_ui6(1'b0), .disp_d(disp_d), .disp_wr(disp_wr), .disp_pos(disp_pos), .disp_own(disp_own), .clk100(c100),
      .clk_sys(clk), .clk_mclk(mclk), .rst_n(rst_n), .link_up(up), .demo(demo), .state(state), .wiring_ok(wiring_ok));

  integer fails = 0;
  task check(input ok, input [8*60-1:0] what);
    begin
      $display("%s  %0s", ok ? "ok  " : "FAIL", what);
      if (!ok) fails = fails + 1;
    end
  endtask

  // is a pad driven? Pulled low from outside it reads 0, or X against a driver
  reg probe = 1'b0;
  assign pmod = probe ? 10'd0 : 10'bz;
  // nothing may drive while the boards have not shaken hands, whatever the rest does
  integer early = 0, seen_on = 0;
  always @(dut.w_oe or up or rst_n) #0.1 begin
    if (dut.w_oe !== 10'd0 && !(up && rst_n)) early = early + 1;
    if (dut.w_oe !== 10'd0) seen_on = seen_on + 1;
  end

  // the other board: a frame generator of its own
  reg  [39:0] ptx = 40'd0;
  reg         alive = 1'b0, spoil = 1'b0;
  wire        plow, pup;
  wire [39:0] prx;
  reg         prst = 1'b0;
  reg         pc = 1'b0;
  always #10.001 pc = ~pc;
  cleo_fpga_peer #(.BIT50(BIT), .BIT48(BIT), .WD(WD)) other (
      .clk(pc), .rst_n(prst), .sel48(1'b0), .tx(ptx), .line_low(plow), .line_i(p_out), .rx(prx), .up(pup));
  assign p_in = alive && (plow ^ spoil) ? 1'b0 : 1'bz;
  // follows like board B: takes the run number, state = run, every step already reached
  always @(posedge pc) ptx <= {prx[39:32], 5'd0, prx[26:24] == 3'd0 ? 3'd0 : prx[26:24] == 3'd1 ? 3'd1 : 3'd2,
                               prx[26:24] == 3'd0 ? 8'd0 : 8'hFF, 16'd0};

  // shortest high and low time of clk_sys
  real last = 0, tmin = 1000, t, per;
  always @(clk) if (rst_n === 1'b1) begin
    t = $realtime;
    if (last > 0 && t - last < tmin) tmin = t - last;
    last = t;
  end
  task period(output real p);
    real a;
    begin
      @(posedge clk) a = $realtime;
      repeat (100) @(posedge clk);
      p = ($realtime - a) / 100.0;
    end
  endtask

  // console at the pin
  reg [8*400-1:0] text = 0;
  reg [7:0] c;
  integer i, j, w;
  always @(negedge txd) if (rst_n === 1'b1) begin
    #(20.0 * CON * 1.5);
    for (i = 0; i < 8; i = i + 1) begin
      c[i] = txd;
      #(20.0 * CON);
    end
    if (c >= 8'h20) text = {text[8*399-1:0], c};
  end
  task key(input [7:0] k);
    begin
      rxd = 1'b0;
      #(20.0 * CON);
      for (j = 0; j < 8; j = j + 1) begin
        rxd = k[j];
        #(20.0 * CON);
      end
      rxd = 1'b1;
      #(40.0 * CON);
    end
  endtask
  function has(input [8*24-1:0] s, input integer n);
    integer p;
    reg [8*24-1:0] m;
    begin
      has = 1'b0;
      m = (192'd1 << 8 * n) - 1;
      for (p = 0; p < 370; p = p + 1) if (((text >> 8 * p) & m) == (s & m)) has = 1'b1;
    end
  endfunction

  initial begin
    #2000;
    check(dut.u_clk.locked === 1'b0 && rst_n === 1'b0, "reset is held before the clock is locked");
    check(dut.w_oe === 10'd0 && p_out !== 1'b0, "no pad drives before the clock is locked");
    wait (dut.u_clk.locked);
    #2000;
    check(rst_n === 1'b0, "reset is still held just after the lock");
    wait (rst_n);
    check(dut.chip_rst_n === 1'b0, "Cleo starts in reset");
    #100000;
    period(per);
    check(per > 19.99 && per < 20.01, "clk_sys is 50 MHz");
    check(!up && route == 3'd0, "no board link, no demo");
    probe = 1'b1;
    #100 check(pmod === 10'd0, "all ten wires are high-impedance while the board is alone");
    probe = 1'b0;
    #100 check(pmod === 10'h3FF, "and pulled up");
    `UNTIL(has("build ABCDEF1", 13), 600)
    check(has("build ABCDEF1", 13), "the console prints the build number");

    alive = 1'b1;
    prst  = 1'b1;
    spoil = 1'b1;
    #400000 check(!up, "garbage on the board link is not a handshake");
    spoil = 1'b0;
    `UNTIL(up, 1000)
    check(up, "good frames bring the link up");
    @(posedge clk) #1 dut.u_play.wiring_ok = 1'b1;
    `UNTIL(route == 3'd1, 4000)
    check(route == 3'd1 && demo == 4'd1, "the demo of the switches runs");
    #2000 check(dut.w_oe === 10'b0000000001, "the UART demo drives one wire of board A");
    check(pmod[0] === 1'b1, "and its idle level is high");

    alive = 1'b0;
    #(20.0 * WD + 300000.0);
    check(!up && dut.w_oe === 10'd0 && route == 3'd0, "link lost: every output is off again");
    probe = 1'b1;
    #100 check(pmod === 10'd0, "high-impedance at the pads");
    probe = 1'b0;

    alive = 1'b1;
    wait (up);
    @(posedge clk) #1 dut.u_play.wiring_ok = 1'b1;
    `UNTIL(route == 3'd1, 6000)
    check(dut.w_oe === 10'b0000000001, "link back: the demo starts again by itself");
    dut.u_clk.u_mmcm.kill = 1'b1;
    #1 check(rst_n === 1'b0 && dut.w_oe === 10'd0, "lock lost: reset and outputs off without a clock edge");
    dut.u_clk.u_mmcm.kill = 1'b0;
    #3000 check(rst_n === 1'b0, "reset waits for a stable lock");
    wait (rst_n);
    check(1'b1, "and is released");

    // clock switch: only with Cleo in reset
    alive = 1'b0;
    `UNTIL(!up, 1000)
    #100000;
    check(dut.chip_rst_n === 1'b0, "Cleo in reset again");
    @(posedge clk) #1 dut.u_play.sel48 = 1'b1;
    #300000 period(per);
    check(per > 20.82 && per < 20.85 && dut.freq_ok, "clk_sys is 48 MHz after the switch and measured so");
    @(posedge clk) #1 dut.u_play.sel48 = 1'b0;
    #300000 period(per);
    check(per > 19.99 && per < 20.01 && dut.freq_ok, "and 50 MHz after switching back");
    check(tmin > 9.99, "no clock pulse shorter than half a period in the whole run");

    btn_rst_n = 1'b0;
    #1000 check(rst_n === 1'b0, "the reset button resets");
    btn_rst_n = 1'b1;
    check(early == 0 && seen_on > 0, "no output was ever on without lock and handshake");
    $display("%0d checks failed", fails);
    $finish;
  end
  initial begin
    #30000000;
    $display("FAIL  time limit");
    $finish;
  end
endmodule
`default_nettype wire
