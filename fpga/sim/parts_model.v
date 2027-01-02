/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
`timescale 1ns / 1ps
// Models of the Nexys Video's parts, only as far as the demos use them. They check what they receive.

// ADAU1761: I2C target at 3B with 16-bit register addresses, I2S receiver, line-in sends a ramp
module m_codec (inout wire scl, inout wire sda, input wire mclk, input wire bclk, input wire lrclk, input wire dac,
                output reg adc);
  parameter [6:0] ADDR = 7'h3B;
  reg [7:0] r [0:255];                  // registers 0x4000-0x40FF
  reg       low = 1'b0;
  reg [7:0] sh;
  reg [15:0] ptr;
  integer   n = 0, by = 0, writes = 0;
  reg       on = 1'b0, rd = 1'b0, sel = 1'b0, nak = 1'b0;
  assign sda = low ? 1'b0 : 1'bz;
  assign scl = 1'bz;
  integer i;
  initial for (i = 0; i < 256; i = i + 1) r[i] = 8'h00;
  wire ds = sda !== 1'b0, cs = scl !== 1'b0;
  always @(negedge ds) if (cs) begin on = 1'b1; n = 0; by = 0; low = 1'b0; end
  always @(posedge ds) if (cs) begin on = 1'b0; sel = 1'b0; low = 1'b0; end
  always @(posedge cs) if (on) begin
    if (n < 8) sh = {sh[6:0], ds};
    else nak = ds;
    n = n + 1;
  end
  always @(negedge cs) if (on) begin
    #300;
    if (n == 8) begin
      if (by == 0) begin
        sel = sh[7:1] == ADDR;
        rd  = sh[0];
        low = sel;
      end else if (sel && !rd) begin
        low = 1'b1;
        if (by == 1) ptr[15:8] = sh;
        else if (by == 2) ptr[7:0] = sh;
        else begin
          if (ptr[15:8] == 8'h40 && (r[0][0] || ptr[7:0] == 8'h00)) r[ptr[7:0]] = sh;
          writes = writes + 1;
          ptr = ptr + 16'd1;
        end
      end else low = 1'b0;
    end else if (n == 9) begin
      n   = 0;
      by  = by + 1;
      low = 1'b0;
      if (rd && by > 1) begin
        ptr = ptr + 16'd1;
        if (nak) sel = 1'b0;
      end
    end
    if (sel && rd && n < 8 && by > 0) low = ~r[ptr[7:0]][7 - n];
  end

  // I2S target: MSB one BCLK after the LRCLK change
  reg [15:0] w, tx;
  reg        ws_d;
  integer    k = 99, frames = 0;
  reg signed [15:0] smp [0:32767];
  reg [15:0] ramp = 16'h0100;
  always @(posedge bclk) begin
    if (k < 16) begin
      w = {w[14:0], dac};
      k = k + 1;
      if (k == 16 && !ws_d) begin
        if (frames < 32768) smp[frames] = w;
        frames = frames + 1;
      end
    end
    if (lrclk !== ws_d) begin
      k = 0;
      ws_d = lrclk;
    end
  end
  initial begin adc = 1'b0; tx = 0; end
  always @(negedge bclk) begin
    #30;
    if (k == 0) begin
      ramp = ramp + 16'd1;
      tx = ramp;
    end
    adc = tx[15];
    tx = {tx[14:0], 1'b0};
  end
  real t0 = 0, mper = 0;
  always @(posedge mclk) begin mper = $realtime - t0; t0 = $realtime; end
endmodule

// SSD1306 128x32, page addressing window as the demos set it
module m_oled (input wire sclk, input wire sdin, input wire dc, input wire res_n, input wire vdd_n, input wire vbat_n);
  reg [7:0] gd [0:511];
  reg [7:0] sh;
  integer   n = 0, p = 0, args = 0, resets = 0, cmds = 0, i;
  reg       on = 1'b0;
  always @(negedge res_n) begin n = 0; p = 0; args = 0; on = 1'b0; resets = resets + 1; end
  always @(posedge sclk) if (res_n === 1'b1 && vdd_n === 1'b0) begin
    sh = {sh[6:0], sdin};
    n  = n + 1;
    if (n == 8) begin
      n = 0;
      if (dc) begin
        gd[p] = sh;
        p = (p + 1) % 512;
      end else begin
        cmds = cmds + 1;
        if (args > 0) args = args - 1;
        else case (sh)
          8'hA8, 8'h8D, 8'hD9, 8'h81, 8'hDA, 8'h20: args = 1;
          8'h21, 8'h22: begin args = 2; p = 0; end
          8'hAF: on = 1'b1;
          8'hAE: on = 1'b0;
          8'hA0, 8'hC0, 8'h40: ;
          default: $display("OLED: unexpected command %02x", sh);
        endcase
      end
    end
  end
  // text back from the pixels
  reg [7:0] font [0:511];
  initial if ($test$plusargs("rom")) ;
  task show;
    integer row, c, g, x, hit;
    reg ok;
    begin
      for (row = 0; row < 4; row = row + 1) begin
        $write("OLED %0d |", row);
        for (c = 0; c < 16; c = c + 1) begin
          hit = -1;
          for (g = 0; g < 64; g = g + 1) begin
            ok = 1'b1;
            for (x = 0; x < 8; x = x + 1) if (gd[row * 128 + c * 8 + x] !== font[g * 8 + x]) ok = 1'b0;
            if (ok && hit < 0) hit = g;
          end
          $write("%c", hit < 0 ? "~" : hit + 32);
        end
        $write("|\n");
      end
      $display("OLED on=%0d resets=%0d", on, resets);
    end
  endtask
endmodule

// clause 22 PHY at address 1, RTL8211E identifiers; drives 100 ns after MDC rises. As in its datasheet it wants 10 ms of
// reset and answers 30 ms later; `deaf`: so many more reads stay without an answer
module m_phy (input wire mdc, inout wire mdio, input wire rst_n);
  integer  deaf = 0;
  realtime low = 0, high = 0;
  reg      up = 1'b0;
  always @(negedge rst_n) begin low = $realtime; up = 1'b0; end
  always @(posedge rst_n) begin
    high = $realtime;
    up   = 1'b1;
    if (high - low < 10.0e6) $display("BAD: PHY reset of %0t", high - low);
  end
  reg        en = 1'b0, d = 1'b1;
  reg [31:0] sh = 32'd0;
  reg [15:0] v;
  integer    n = -1, ones = 0;
  assign mdio = en ? d : 1'bz;
  wire in = mdio !== 1'b0;
  always @(posedge mdc) if (rst_n) begin
    if (n < 0) begin
      if (in) ones = ones + 1;
      else begin
        n  = ones >= 32 ? 1 : -1;
        ones = 0;
        sh = 32'd0;
      end
    end else begin
      sh = {sh[30:0], in};
      n  = n + 1;
    end
    #100;
    if (n == 14 && sh[12:10] == 3'b110 && sh[9:5] == 5'd1) begin       // 01 10 PHYAD REGAD
      v  = sh[4:0] == 5'd2 ? 16'h001C : sh[4:0] == 5'd3 ? 16'hC915 : 16'h0000;
      en = 1'b0;
    end
    if (n == 15 && sh[13:11] == 3'b110 && sh[10:6] == 5'd1) begin
      if (!up || $realtime - high < 30.0e6) $display("BAD: PHY read %0t after its reset", $realtime - high);
      else if (deaf > 0) deaf = deaf - 1;
      else begin en = 1'b1; d = 1'b0; end
    end
    if (en && n >= 16) d = v[31 - n];
    if (n == 32) begin en = 1'b0; n = -1; ones = 0; end
  end
endmodule

// the USB-HID controller of the board and a keyboard behind it. The controller takes every command, with or without a
// keyboard, as on the board; only a keyboard answers, then types "CLEO" and Esc. kind: 0 keyboard, 1 a mouse, 2 a keyboard
// that forgets its ID, 3 one that answers wrongly
module m_kbd (inout wire ck, inout wire dt, input wire hid, input wire present, input wire [1:0] kind);
  reg c = 1'b0, d = 1'b0;               // 1 = pull low
  assign ck = c ? 1'b0 : 1'bz;
  assign dt = d ? 1'b0 : 1'bz;
  wire cl = ck !== 1'b0, dl = dt !== 1'b0;
  localparam H = 30500;                 // half a clock, as measured on the board
  reg [7:0] cmd;
  integer i, idle;
  task send(input [7:0] b);
    begin
      wait (cl && dl);
      #(H);
      for (i = 0; i < 11; i = i + 1) begin
        d = ~(i == 0 ? 1'b0 : i < 9 ? b[i - 1] : i == 9 ? ~^b : 1'b1);
        #(H / 2) c = 1'b1;
        #(H) c = 1'b0;
        #(H / 2);
      end
      d = 1'b0;
      #(H);
    end
  endtask
  task recv;                            // host request: clock released with data low
    begin
      #(H);
      for (i = 0; i < 10; i = i + 1) begin
        c = 1'b1;
        #(H) c = 1'b0;
        #(H / 2) if (i < 8) cmd[i] = dl;
        #(H / 2);
      end
      d = 1'b1;
      c = 1'b1;
      #(H) c = 1'b0;
      #(H) d = 1'b0;
      #(H);
    end
  endtask
  always begin
    wait (hid && !cl);
    wait (cl);
    #100;
    if (!dl) begin
      recv;
      #(4 * H);
      if (present) send(kind == 2'd3 ? 8'hFE : 8'hFA);
      if (present && kind == 2'd1) send(8'h00);
      if (present && kind == 2'd0 && cmd == 8'hF2) begin
        send(8'hAB);
        send(8'h83);
        #200000;
        send(8'h21); send(8'hF0); send(8'h21);
        send(8'h4B); send(8'hF0); send(8'h4B);
        send(8'h24); send(8'h44); send(8'h76);
      end
    end
  end
endmodule

// SDHC card in SPI mode: CMD0, 8, 55, 41 (busy twice), 58, 17
module m_sd (input wire sck, input wire cs, input wire di, output wire dout, input wire power_n, input wire present);
  reg [7:0]  sh, out;
  reg [47:0] c;
  reg [7:0]  q [0:1023];
  integer    n = 0, qw = 0, qr = 0, cb = 0, busy = 2, i, j;
  reg [15:0] crc;
  assign dout = present && !power_n && !cs ? out[7] : 1'bz;
  task put(input [7:0] b); begin q[qw] = b; qw = qw + 1; end endtask
  always @(posedge cs) begin n = 0; cb = 0; qw = 0; qr = 0; out = 8'hFF; end
  initial out = 8'hFF;
  always @(posedge sck) if (!cs && !power_n) begin
    sh = {sh[6:0], di};
    n  = n + 1;
    if (n == 8) begin
      if (cb > 0 || sh[7:6] == 2'b01) begin
        c  = {c[39:0], sh};
        cb = cb + 1;
      end
      if (cb == 6) begin
        cb = 0;
        qw = 0;
        qr = 0;
        put(8'hFF);
        case (c[45:40])
          6'd0:  put(8'h01);
          6'd8:  begin put(8'h01); put(8'h00); put(8'h00); put(8'h01); put(8'hAA); end
          6'd55: put(8'h01);
          6'd41: begin put(busy > 0 ? 8'h01 : 8'h00); busy = busy - 1; end
          6'd58: begin put(8'h00); put(8'hC0); put(8'hFF); put(8'h80); put(8'h00); end
          6'd17: begin
            put(8'h00); put(8'hFF); put(8'hFE);
            crc = 16'd0;
            for (i = 0; i < 512; i = i + 1) begin
              put(i == 510 ? 8'h55 : i == 511 ? 8'hAA : i[7:0]);
              crc = crc ^ {q[qw - 1], 8'h00};
              for (j = 0; j < 8; j = j + 1) crc = crc[15] ? {crc[14:0], 1'b0} ^ 16'h1021 : {crc[14:0], 1'b0};
            end
            put(crc[15:8]); put(crc[7:0]);
          end
          default: put(8'h04);
        endcase
      end
    end
  end
  always @(negedge sck) if (!cs) begin
    if (n == 8) begin
      n = 0;
      if (qr < qw) begin out = q[qr]; qr = qr + 1; end
      else out = 8'hFF;
    end else out = {out[6:0], 1'b1};
  end
endmodule
`default_nettype wire
