/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// 128x32 OLED (SSD1306, 4-wire SPI, CS# tied low): power-up sequence of the board manual, then four lines of 16
// characters from a text buffer. own = 0: after a reset pulse Cleo's pads drive the display instead.
module cleo_fpga_oled #(
    parameter MS_US     = 1000,
    parameter FONT_FILE = "font.hex"
) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] d,
    input  wire       wr,
    input  wire [5:0] pos,
    input  wire       own,
    input  wire       c_sclk,           // Cleo's side
    input  wire       c_sdin,
    input  wire       c_dc,
    output reg        sclk,
    output reg        sdin,
    output reg        dc,
    output reg        res_n,
    output reg        vdd_n,
    output reg        vbat_n
);
  // board manual, OLED section: 8D 14, D9 F1, 81 0F, A0, C0, DA 02, 20 00; A8 1F = 32 rows; full window; AF
  localparam NI = 23;
  function [7:0] init;
    input [4:0] k;
    case (k)
      5'd0:  init = 8'hAE;
      5'd1:  init = 8'hA8;
      5'd2:  init = 8'h1F;
      5'd3:  init = 8'h8D;
      5'd4:  init = 8'h14;
      5'd5:  init = 8'hD9;
      5'd6:  init = 8'hF1;
      5'd7:  init = 8'h81;
      5'd8:  init = 8'h0F;
      5'd9:  init = 8'hA0;
      5'd10: init = 8'hC0;
      5'd11: init = 8'hDA;
      5'd12: init = 8'h02;
      5'd13: init = 8'h20;
      5'd14: init = 8'h00;
      5'd15: init = 8'h21;
      5'd16: init = 8'h00;
      5'd17: init = 8'h7F;
      5'd18: init = 8'h22;
      5'd19: init = 8'h00;
      5'd20: init = 8'h03;
      5'd21: init = 8'h40;
      default: init = 8'hAF;
    endcase
  endfunction

  reg [7:0] text [0:63];
  reg [7:0] font [0:511];
  integer i;
  initial begin
    $readmemh(FONT_FILE, font);
    for (i = 0; i < 64; i = i + 1) text[i] = 8'h20;
  end
  always @(posedge clk) if (wr) text[pos] <= d;

  localparam S_VDD = 3'd0, S_RES = 3'd1, S_GAP = 3'd2, S_INIT = 3'd3, S_VBAT = 3'd4, S_DRAW = 3'd5, S_CLEO = 3'd6;
  reg [2:0]  st;
  reg [22:0] t;
  reg        own_d;
  reg [8:0]  col;                       // {character[5:0], column[2:0]}
  reg [4:0]  k;
  reg [7:0]  ch, fb, sh;
  reg [1:0]  ph;
  reg [2:0]  bitn;
  reg [2:0]  dv;
  reg        busy;
  wire [5:0] glyph = ch[5:0] ^ 6'h20;   // 0x20-0x5F -> 0-63
  wire [7:0] cmd = init(k);
  localparam [22:0] MS = MS_US * 50;
  always @(posedge clk) begin
    ch <= text[col[8:3]];
    fb <= font[{glyph, col[2:0]}];
  end

  always @(posedge clk)
    if (!rst_n) begin
      st     <= S_VDD;
      t      <= 23'd0;
      own_d  <= 1'b1;
      vdd_n  <= 1'b1;
      vbat_n <= 1'b1;
      res_n  <= 1'b0;
      sclk   <= 1'b0;
      sdin   <= 1'b0;
      dc     <= 1'b0;
      busy   <= 1'b0;
      col    <= 9'd0;
      k      <= 5'd0;
      sh     <= 8'd0;
      ph     <= 2'd0;
      bitn   <= 3'd0;
      dv     <= 3'd0;
    end else begin
      own_d <= own;
      t     <= t + 23'd1;
      if (busy) begin                   // one byte, 6.25 MHz, data changes on the falling edge
        dv <= dv + 3'd1;
        if (dv == 3'd3) sclk <= 1'b1;
        if (dv == 3'd7) begin
          sclk <= 1'b0;
          sdin <= sh[6];
          sh   <= {sh[6:0], 1'b0};
          bitn <= bitn - 3'd1;
          if (bitn == 3'd0) busy <= 1'b0;
        end
      end else
        case (st)
          S_VDD: begin
            vdd_n <= 1'b0;
            if (t == MS) begin
              st <= S_RES;
              t  <= 23'd0;
            end
          end
          S_RES: begin                  // at least 3 us low
            res_n <= 1'b0;
            sclk  <= 1'b0;
            if (t == 23'd500) begin
              res_n <= 1'b1;
              st    <= S_GAP;
              t     <= 23'd0;
            end
          end
          S_GAP:
            if (t == 23'd500) begin
              k  <= 5'd0;
              st <= own ? S_INIT : S_CLEO;
            end
          S_INIT: begin
            dc   <= 1'b0;
            sh   <= cmd;
            sdin <= cmd[7];
            bitn <= 3'd7;
            dv   <= 3'd0;
            busy <= 1'b1;
            k    <= k + 5'd1;
            if (k == NI - 1) begin
              st <= vbat_n ? S_VBAT : S_DRAW;
              t  <= 23'd0;
            end
            col <= 9'd0;
            ph  <= 2'd0;
          end
          S_VBAT: begin
            vbat_n <= 1'b0;
            if (t == 100 * MS) st <= S_DRAW;
          end
          S_DRAW: begin                 // text and font are read in two clocks
            ph <= ph + 2'd1;
            if (ph == 2'd3) begin
              dc   <= 1'b1;
              sh   <= fb;
              sdin <= fb[7];
              bitn <= 3'd7;
              dv   <= 3'd0;
              busy <= 1'b1;
              col  <= col + 9'd1;
            end
          end
          default: begin                // Cleo
            sclk <= c_sclk;
            sdin <= c_sdin;
            dc   <= c_dc;
          end
        endcase
      if (own != own_d) begin
        st   <= st == S_VDD ? S_VDD : S_RES;
        t    <= 23'd0;
        busy <= 1'b0;
      end
    end
  wire _unused = &{1'b0, ch, sh};
endmodule
`default_nettype wire
