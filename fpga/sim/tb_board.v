/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
`timescale 1ns / 1ps
// The whole block design with models of the board's parts and of AMD's IPs, used as the capture script uses the board:
// over JTAG. +demo=<n>, +dir=<d> for the results, +kbd, +card: part present, +btn: started with switches and BTNC,
// +uart: typed on the USB-UART, +nohid: no USB-HID controller, +kind=<1-3>: another keyboard (parts_model.v), +deaf=<n>: the
// PHY misses n reads, +win=<n>: where the recorders begin, +remote: as vivado/run.tcl does it, with the remote bit set while the switches, BTNC and
// the USB-UART's input never rest; then +demo=15 means the demos 0 to 12, each started on its own, with both ILAs armed.
// In the middle of a demo: +chg BTNC with the switches at 1, +rst CPU RESET, +unlock an MMCM loses its lock, +cut the
// link between the hosts is gone for a while; the self-test follows, or demo 1
module tb_board;
  // the ROMs, texts and times of the hosts are those of the board. Only what comes before a demo is shorter: see ONLY_SIM in
  // run.py, which puts it into the netlist
  parameter DIV = 16;
  localparam PEER_WD = 250000;
  reg clk = 1'b0;
  always #5 clk = ~clk;
  integer demo, limit;
  reg [8*200-1:0] dir, name;
  reg kbd, card, hid;
  reg [1:0] kind;
  reg [7:0] win;
  reg [3:0] sw = 4'd0;
  reg cpu_resetn = 1'b1, btnc = 1'b0, rx = 1'b1;
  wire tx, osc, osd, odc, ors, ovd, ovb, scl, sda, mclk, bclk, lrck, dac, adc, pck, pdt, mdc, mdio, prst;
  wire sck, scmd, sd3, srst, sd0;
  wire [7:0] led;
  pullup (scl);
  pullup (sda);
  pullup (pck);
  pullup (pdt);
  pullup (mdio);
  pullup (sd0);
  cleo_nexys dut (
      .clk(clk), .cpu_resetn(cpu_resetn), .sw(sw), .btnc(btnc), .uart_tx_in(rx), .uart_rx_out(tx), .led(led),
      .oled_sclk(osc), .oled_sdin(osd), .oled_dc(odc), .oled_res(ors), .oled_vdd(ovd), .oled_vbat(ovb), .ac_scl(scl),
      .ac_sda(sda), .ac_mclk(mclk), .ac_bclk(bclk), .ac_lrclk(lrck), .ac_dac_sdata(dac), .ac_adc_sdata(adc),
      .ps2_clk(pck), .ps2_data(pdt), .eth_mdc(mdc), .eth_mdio(mdio), .eth_rst_b(prst), .sd_cclk(sck), .sd_cmd(scmd),
      .sd_d3(sd3), .sd_reset(srst), .sd_d0(sd0));
  m_codec codec (.scl(scl), .sda(sda), .mclk(mclk), .bclk(bclk), .lrclk(lrck), .dac(dac), .adc(adc));
  m_oled  oled  (.sclk(osc), .sdin(osd), .dc(odc), .res_n(ors), .vdd_n(ovd), .vbat_n(ovb));
  m_phy   phy   (.mdc(mdc), .mdio(mdio), .rst_n(prst));
  m_kbd   key   (.ck(pck), .dt(pdt), .hid(hid), .present(kbd), .kind(kind));
  m_sd    sd    (.sck(sck), .cs(sd3 !== 1'b0), .di(scmd), .dout(sd0), .power_n(srst), .present(card));
  initial $readmemh("font.mem", oled.font);

  // ---------------- the console as the script reads it, and as the USB-UART sends it
  integer fc, fu, nu = 0;
  reg [31:0] rp = 0, wp = 0;
  reg [8*80-1:0] last = 0;
  reg [8*200-1:0] line = 0;
  reg typing = 1'b0;
  integer i, j, n, words;
  reg [7:0] c;
  reg [31:0] wd [0:255];
  task text;                            // everything that is new
    begin
      dut.jtag.rd(32'h10008, 1);
      wp = dut.jtag.d[0];
      if (wp < rp) rp = 0;              // a lost clock restarts the console
      while (rp != wp) begin
        words = ((wp - 1) >> 2) - (rp >> 2) + 1;
        if (words > 64) words = 64;
        if (words > 16384 - rp[15:2]) words = 16384 - rp[15:2];
        dut.jtag.rd({16'd0, rp[15:2], 2'b00}, words);
        for (i = 0; i < words; i = i + 1)
          for (j = rp[1:0]; j < 4 && rp != wp; j = j + 1) begin
            c  = dut.jtag.d[i][8*j +: 8];
            rp = rp + 1;
            if (fc != 0) $fwrite(fc, "%c", c);
            if (c == 8'h0A) begin
              $display("T %0s", line);
              line = 0;
            end else if (c != 8'h0D) line = {line[8*199-1:0], c};
            if (line[8*13-1:0] == "Esc ends the ") typing = 1'b1;
          end
      end
    end
  endtask
  always @(negedge tx) if ($time > 5000) begin : rxd
    reg [7:0] b;
    integer k;
    #(20.0 * DIV * 1.5);
    for (k = 0; k < 8; k = k + 1) begin
      b[k] = tx;
      #(20.0 * DIV);
    end
    if (fu != 0) $fwrite(fu, "%c", b);
  end
  task keys(input [7:0] k);
    begin
      if ($test$plusargs("uart")) begin
        rx = 1'b0;
        #(20.0 * DIV);
        for (i = 0; i < 8; i = i + 1) begin
          rx = k[i];
          #(20.0 * DIV);
        end
        rx = 1'b1;
        #(60.0 * DIV);
      end else begin
        dut.jtag.d[0] = k;
        dut.jtag.wr(32'h10400, 1);
      end
    end
  endtask

  // ---------------- status and control, as in run.tcl
  reg [31:0] st;
  reg [3:0]  run0;
  reg        stop = 1'b0;
  reg        remote = 1'b0;
  task status;
    begin
      dut.jtag.rd(32'h1000C, 1);
      st = dut.jtag.d[0];
    end
  endtask
  task control(input [31:0] v);
    begin
      dut.jtag.d[0] = v;
      dut.jtag.wr(32'h10014, 1);
    end
  endtask
  task finish_demo;                     // a new run, and both sides say how it ended
    reg end_;
    begin
      end_ = 1'b0;
      while (!end_ && !stop) begin
        #20000 text;
        status;
        end_ = st[15:12] != run0 && st[18:16] >= 3 && st[22:20] >= 3;
        if (typing && !remote && demo != 15) begin
          typing = 1'b0;
          if (demo == 1) begin
            #300000;
            keys("H");
            keys("i");
            #100000;
          end
          if (demo == 8) #3000000;
          if (demo != 9) keys(8'h1B);
        end
      end
      run0 = st[15:12];
      while ((dut.ila_a.busy || dut.ila_b.busy) && !stop) #20000;
    end
  endtask

  // ---------------- nobody is at the board, and its switches, its button and its USB-UART do what they want
  initial begin : noise
    wait (remote);
    while (remote) begin
      #37000 sw = $random;
      btnc = 1'b1;
      rx   = 1'b0;
      #23000 btnc = 1'b0;
      #(20.0 * DIV) rx = 1'b1;
    end
    btnc = 1'b0;
    rx   = 1'b1;
  end

  // ---------------- disturbances
  integer hit = 0;
  always @(posedge dut.clk_a) if (dut.host_a.state == 3'd2 && dut.host_a.demo == demo[3:0] && hit == 0) begin
    hit = 1;
    #500000;
    if ($test$plusargs("chg")) begin
      sw = 4'd1;
      demo = 1;
      #20000 btnc = 1'b1;
      #20000 btnc = 1'b0;
    end
    if ($test$plusargs("rst")) begin
      cpu_resetn = 1'b0;
      #3000 cpu_resetn = 1'b1;
    end
    if ($test$plusargs("unlock")) begin
      dut.wiz_a.u_mmcm.kill = 1'b1;
      #10 $display("UNLOCK: reset %b %b, wires %b %b", dut.a_host_rst_n, dut.b_host_rst_n, dut.a_w_lvl, dut.b_w_lvl);
      #3000 dut.wiz_a.u_mmcm.kill = 1'b0;
    end
    if ($test$plusargs("cut")) begin
      force dut.link_ba = 1'b1;
      #(20.0 * PEER_WD + 100000.0);
      $display("CUT: link %b, routes %0d %0d", dut.a_link, dut.host_a.route, dut.host_b.route);
      release dut.link_ba;
    end
    if (sw == 4'd1 || $test$plusargs("rst") || $test$plusargs("unlock") || $test$plusargs("cut")) run0 = 4'hF;
  end

  initial begin
    repeat (2) #1000000;
    while (limit > 0) begin
      #1000000 limit = limit - 1;
    end
    $display("TIME LIMIT");
    stop = 1'b1;
  end

  integer k;
  initial begin
    if (!$value$plusargs("demo=%d", demo)) demo = 0;
    if (!$value$plusargs("limit=%d", limit)) limit = 400;
    if (!$value$plusargs("deaf=%d", i)) i = 0;
    phy.deaf = i;
    if (!$value$plusargs("kind=%d", kind)) kind = 2'd0;
    if (!$value$plusargs("win=%d", win)) win = 8'd0;
    hid  = !$test$plusargs("nohid");
    kbd  = $test$plusargs("kbd");
    card = $test$plusargs("card");
    fc = 0;
    fu = 0;
    if (!$value$plusargs("dir=%s", dir)) dir = ".";
    $sformat(name, "%0s/console.txt", dir);
    fc = $fopen(name, "w");
    $sformat(name, "%0s/uart.txt", dir);
    fu = $fopen(name, "w");
    #1000 cpu_resetn = 1'b0;
    #1000 cpu_resetn = 1'b1;
    run0 = 4'd0;
    if (demo == 0) begin                // the self-test starts by itself
      dut.ila_a.arm;
      dut.ila_b.arm;
      wait (dut.hub_rst_n);
      #3000000;
      if (dut.host_a.state != 3'd0) $display("BAD: the self-test did not wait for the recorders");
      control(32'h80);
    end else begin
      if ($test$plusargs("remote")) begin
        wait (dut.hub_rst_n);
        #1000000 control(32'hA0);       // remote bit first, then the self-test may start
      end
      wait (dut.a_link === 1'b1);
      // the script and BTNC also end the wait before the first self-test; +remote and +btn have that test first
      if ($test$plusargs("remote") || $test$plusargs("btn")) begin
        wait (dut.host_a.state == 3'd2);
        #50000 run0 = dut.host_a.run;
        status;
        if (st[11:8] != 0 || st[18:16] != 2) $display("BAD status %h", st);
      end else #1000000;
      if ($test$plusargs("remote")) begin
        control(32'h20);                // first of all, then the self-test may end
        #1000 remote = 1'b1;
        run0 = 4'd0;
        finish_demo;
      end
      if (!remote || demo != 15) begin
        dut.ila_a.arm;
        dut.ila_b.arm;
        if ($test$plusargs("btn")) begin
          sw = demo[3:0];
          #20000 btnc = 1'b1;
          #20000 btnc = 1'b0;
        end else control({16'd0, win, 2'd0, remote, 1'b1, demo[3:0]});
      end
    end
    if (demo == 15 && remote)
      for (k = 0; k < 13 && !stop; k = k + 1) begin
        dut.ila_a.arm;
        dut.ila_b.arm;
        #200000;
        status;
        if (st[15:12] != run0 || !st[0]) $display("BAD: something started before demo %0d, status %h", k, st);
        control(32'h30 | k);
        finish_demo;
        if (st[11:8] != k) $display("BAD: demo %0d ran instead of %0d", st[11:8], k);
        $sformat(name, "%0s/d%02d_a.hex", dir, k);
        dut.ila_a.save(name);
        $sformat(name, "%0s/d%02d_b.hex", dir, k);
        dut.ila_b.save(name);
      end
    else if (demo == 15)
      for (k = 0; k < 13 && !stop; k = k + 1) finish_demo;
    else if ($test$plusargs("nodemo")) #2000000;
    else finish_demo;
    if (demo == 15 && remote) begin     // the board is its own again
      control(32'h40);
      remote = 1'b0;
      #100000 sw = 4'd14;
      #20000 btnc = 1'b1;
      #20000 btnc = 1'b0;
    end
    if (demo == 15) #2000000;
    #3500000 text;                     // A prints the result 1.4 ms after the end, when both ILAs are full
    dut.jtag.rd(32'h10000, 5);
    $display("REGISTERS %h %h %h %h %h", dut.jtag.d[0], dut.jtag.d[1], dut.jtag.d[2], dut.jtag.d[3], dut.jtag.d[4]);
    $display("LED %b", led);
    if (demo == 0) #45000000;           // the display's supply takes 100 ms after power-up
    if (demo == 0 || demo == 4 || demo == 9) begin
      #3000000 oled.show;
    end
    if (demo == 8 || demo == 15) begin
      $display("CODEC frames %0d, MCLK period %0.3f ns, %0d register writes", codec.frames, codec.mper, codec.writes);
      $sformat(name, "%0s/audio.txt", dir);
      k = $fopen(name, "w");
      for (i = 0; i < codec.frames && i < 32768; i = i + 1) $fdisplay(k, "%0d", codec.smp[i]);
      $fclose(k);
    end
    if (demo != 15) begin
      $sformat(name, "%0s/a.hex", dir);
      dut.ila_a.save(name);
      $sformat(name, "%0s/b.hex", dir);
      dut.ila_b.save(name);
    end
    while (dut.panel.up != dut.panel.wp[15:0]) #10000;
    #20000;
    $fclose(fc);
    $fclose(fu);
    $display("END at %0d us, clash %b", $time / 1000, dut.clash);
    $finish;
  end
endmodule
`default_nettype wire
