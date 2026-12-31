/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
`timescale 1ns / 1ps
// Both board tops wired like fpga/steps.md says, with models of the parts on board B.
// +demo=<n> switch setting, +dir=<d> for the captures, +kbd, +card: part present, +open=<w> / +swap: wiring faults, +skip0: no wiring check first,
// +chsw: the switches move to demo 1 in the middle of the demo, +rstb: board B is reset, +cut: every wire is pulled for a while
module tb_two_boards;
  parameter MS_US = 50, PEER_BIT = 16, PEER_WD = 40000, CON = 16;
  reg ca = 1'b0, cb = 1'b0;
  always #5.0000 ca = ~ca;
  always #5.0003 cb = ~cb;              // 60 ppm apart

  integer demo, open, limit;
  reg [8*200-1:0] dir, name;
  reg  swap, kbd, card, esc;
  reg  [3:0] sw = 4'd0;
  reg  ck_rst = 1'b1, cpu_resetn = 1'b1, btn0 = 1'b0, wired = 1'b1;
  wire [9:0] ja, jb;
  wire ab_a, ab_b, ba_a, ba_b;
  genvar g;
  generate
    for (g = 0; g < 10; g = g + 1) begin : g_wire
      if (g == 4 || g == 5) tranif1 t0 (ja[g], jb[g], wired && open != g && !swap);
      else tranif1 t0 (ja[g], jb[g], wired && open != g);
    end
  endgenerate
  tranif1 x0 (ja[4], jb[5], wired && swap);
  tranif1 x1 (ja[5], jb[4], wired && swap);
  tranif1 l0 (ab_a, ab_b, wired);
  tranif1 l1 (ba_a, ba_b, wired);

  wire txa, txb, osc, osd, odc, ors, ovd, ovb, scl, sda, mclk, bclk, lrck, dac, adc, pck, pdt, mdc, mdio, prst;
  wire sck, scmd, sd3, srst, sd0;
  wire [3:0] leda;
  wire [7:0] ledb;
  wire r, gr, bl;
  pullup (scl);
  pullup (sda);
`ifdef SLOW_PULL
  generate for (g = 0; g < 10; g = g + 1) begin : g_slow slow_pull sp (.w(ja[g])); end endgenerate
  slow_pull s0 (.w(ab_a));
  slow_pull s1 (.w(ba_a));
  slow_pull s2 (.w(pck));
  slow_pull s3 (.w(pdt));
`else
  pullup (pck);
  pullup (pdt);
`endif
  pullup (mdio);
  pullup (sd0);
  reg rxa = 1'b1;
  arty_top #(.ROM_FILE("rom_a.hex"), .SIM(1), .MS_US(MS_US), .RST_CYC(200), .CON50(CON), .CON48(CON),
             .PEER_BIT(PEER_BIT), .PEER_WD(PEER_WD)) a (
      .CLK100MHZ(ca), .ck_rst(ck_rst), .sw(sw), .btn0(btn0), .uart_txd_in(rxa), .uart_rxd_out(txa), .pmod(ja),
      .peer_out(ab_a), .peer_in(ba_a), .led(leda), .led0_r(r), .led0_g(gr), .led0_b(bl));
  nexys_video_top #(.ROM_FILE("rom_b.hex"), .FONT_FILE("font.hex"), .SIM(1), .MS_US(MS_US), .RST_CYC(200),
                    .CON50(CON), .CON48(CON), .PEER_BIT(PEER_BIT), .PEER_WD(PEER_WD)) b (
      .clk(cb), .cpu_resetn(cpu_resetn), .uart_tx_in(1'b1), .uart_rx_out(txb), .pmod(jb), .peer_in(ab_b),
      .peer_out(ba_b), .led(ledb), .oled_sclk(osc), .oled_sdin(osd), .oled_dc(odc), .oled_res(ors), .oled_vdd(ovd),
      .oled_vbat(ovb), .ac_scl(scl), .ac_sda(sda), .ac_mclk(mclk), .ac_bclk(bclk), .ac_lrclk(lrck),
      .ac_dac_sdata(dac), .ac_adc_sdata(adc), .ps2_clk(pck), .ps2_data(pdt), .eth_mdc(mdc), .eth_mdio(mdio),
      .eth_rst_b(prst), .sd_cclk(sck), .sd_cmd(scmd), .sd_d3(sd3), .sd_reset(srst), .sd_d0(sd0));
  m_codec codec (.scl(scl), .sda(sda), .mclk(mclk), .bclk(bclk), .lrclk(lrck), .dac(dac), .adc(adc));
  m_oled  oled  (.sclk(osc), .sdin(osd), .dc(odc), .res_n(ors), .vdd_n(ovd), .vbat_n(ovb));
  m_phy   phy   (.mdc(mdc), .mdio(mdio), .rst_n(prst));
  m_kbd   key   (.ck(pck), .dt(pdt), .present(kbd));
  m_sd    sd    (.sck(sck), .cs(sd3 !== 1'b0), .di(scmd), .dout(sd0), .power_n(srst), .present(card));
  initial $readmemh("font.hex", oled.font);

  // consoles: characters as the player writes them; lines of board B are marked
  integer fa, fb, ia, ib, na = 0, nb = 0;
  reg [8*160-1:0] la = 0, lb = 0;
  integer verdicts = 0, last_t = 0;
  reg idle = 1'b0, typing = 1'b0;
  always @(posedge a.clk_sys)
    if (a.u_core.u_con.wr && !a.u_core.u_con.full) begin
      if (a.u_core.c_d == 8'h0A) begin
        $display("A %0s", la);
        if (la[8*17-1 -: 8*8] == "Switches" || la[8*8-1:0] == "?" ) idle = 1'b1;
        la = 0;
      end else if (a.u_core.c_d != 8'h0D) la = {la[8*159-1:0], a.u_core.c_d};
      if (la[8*7-1:0] == "Switche") idle = 1'b1;
      if (la[8*13-1:0] == "Esc ends the " || la[8*8-1:0] == "Now type") typing = 1'b1;
    end
  always @(posedge b.clk_sys)
    if (b.u_core.u_con.wr && !b.u_core.u_con.full) begin
      if (b.u_core.c_d == 8'h0A) begin
        $display("                                                              B %0s", lb);
        lb = 0;
      end else if (b.u_core.c_d != 8'h0D) lb = {lb[8*159-1:0], b.u_core.c_d};
    end

  // what the ILA stores
  reg ra = 1'b0, rb = 1'b0;
  always @(posedge a.clk_sys) if (fa != 0) begin
    if (a.u_core.ila_trig) begin ra = a.u_core.ila_data[47:44] == demo[3:0]; na = 0; end
    if (ra && a.u_core.ila_valid && !a.u_core.ila_data[41] && na < 32768) begin
      $fdisplay(fa, "%h", a.u_core.ila_data);
      na = na + 1;
    end
    if (a.u_core.ila_data[41]) ra = 1'b0;
  end
  always @(posedge b.clk_sys) if (fb != 0) begin
    if (b.u_core.ila_trig) begin rb = b.u_core.ila_data[47:44] == demo[3:0]; nb = 0; end
    if (rb && b.u_core.ila_valid && !b.u_core.ila_data[41] && nb < 32768) begin
      $fdisplay(fb, "%h", b.u_core.ila_data);
      nb = nb + 1;
    end
    if (b.u_core.ila_data[41]) rb = 1'b0;
  end

  // outputs must be off while a board is alone; two push-pull drivers on one wire show up as X
  integer clash = 0;
  always @(ja) if (^ja === 1'bx && $time > 20000) begin
    clash = clash + 1;
    if (clash < 5) $display("CLASH on the wires at %0t: %b", $time, ja);
  end

  task keyin(input [7:0] c);
    integer i;
    begin
      rxa = 1'b0;
      repeat (CON) @(posedge a.clk_sys);
      for (i = 0; i < 8; i = i + 1) begin
        rxa = c[i];
        repeat (CON) @(posedge a.clk_sys);
      end
      rxa = 1'b1;
      repeat (3 * CON) @(posedge a.clk_sys);
    end
  endtask

  // the wiring check runs before every demo; +skip0 takes it as passed (it has runs of its own)
  initial if ($test$plusargs("skip0")) begin
    wait (a.link_up === 1'b1);
    @(posedge a.clk_sys);
    #1 a.u_core.u_play.wiring_ok = 1'b1;
  end

  // disturbances in the middle of a demo; afterwards everything has to come up again by itself
  integer hit = 0;
  always @(posedge a.clk_sys) if (a.u_core.state == 3'd2 && a.u_core.demo == demo[3:0] && hit == 0) begin
    hit = 1;
    #700000;
    if ($test$plusargs("chsw")) begin
      sw = 4'd1;
      demo = 1;
    end
    if ($test$plusargs("rstb")) begin
      cpu_resetn = 1'b0;
      #3000 cpu_resetn = 1'b1;
    end
    if ($test$plusargs("cut")) begin
      wired = 1'b0;
      #(20.0 * PEER_WD + 200000.0);
      $display("CUT: drivers on %b %b, link %b %b", a.u_core.w_oe, b.u_core.w_oe, a.link_up, b.link_up);
      wired = 1'b1;
    end
  end

  integer k;
  initial begin
    if (!$value$plusargs("demo=%d", demo)) demo = 0;
    if (!$value$plusargs("open=%d", open)) open = -1;
    if (!$value$plusargs("limit=%d", limit)) limit = 100;
    swap = $test$plusargs("swap");
    kbd  = $test$plusargs("kbd");
    card = $test$plusargs("card");
    fa = 0;
    fb = 0;
    if ($value$plusargs("dir=%s", dir)) begin
      $sformat(name, "%0s/a.hex", dir);
      fa = $fopen(name, "w");
      $sformat(name, "%0s/b.hex", dir);
      fb = $fopen(name, "w");
    end
    sw = demo[3:0];
    #1000;
    ck_rst     = 1'b0;
    cpu_resetn = 1'b0;
    #1000;
    ck_rst     = 1'b1;
    cpu_resetn = 1'b1;
    fork : run
      begin
        wait (idle);
        #400000;                        // board B hears of the end over the link
        disable run;
      end
      begin
        wait (typing);
        if (demo == 1) begin
          #300000;
          keyin("H");
          keyin("i");
          #100000;
        end
        if (demo == 8) #1500000;
        if (demo != 9) keyin(8'h1B);
        wait (0);
      end
      begin
        repeat (limit) #1000000;
        $display("TIME LIMIT");
        disable run;
      end
    join
    if (demo == 9) #1500000;            // one refresh of the status display
    if (demo == 4 || demo == 9) oled.show;
    if (demo == 8) begin
      $display("CODEC frames %0d, MCLK period %0.3f ns, %0d register writes", codec.frames, codec.mper, codec.writes);
      if (fa != 0) begin
        $sformat(name, "%0s/audio.txt", dir);
        k = $fopen(name, "w");
        for (ia = 0; ia < codec.frames && ia < 8192; ia = ia + 1) $fdisplay(k, "%0d", codec.smp[ia]);
        $fclose(k);
      end
    end
    $display("END at %0d us, %0d clashes, samples %0d %0d", $time / 1000, clash, na, nb);
    $finish;
  end
endmodule
`default_nettype wire
