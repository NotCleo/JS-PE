/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Cleo -> host bytes sorted into queues (hostif.md 4): 0-3 the engines' streams, 4 replies; 5 is the console's keyboard.
// An item is 9 bits: [8] = 1 an event code (queues 0-3) or a reply's code byte (queue 4).
module cleo_fpga_queues (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       flush,
    input  wire       chip_rst,         // parser back to "no stream"
    input  wire [7:0] rx_d,
    input  wire       rx_v,
    input  wire [9:0] rd_len,           // bytes of the RDMEM reply on its way
    input  wire [3:0] discard,          // streams dropped on purpose
    input  wire [7:0] key_d,
    input  wire       key_v,
    input  wire [2:0] sel,
    input  wire       pop,
    output wire [8:0] item,             // valid 2 clk after sel / pop settle
    output wire [5:0] avail,
    output reg        err,              // notice from Cleo, or a queue overflow (sticky until flush)
    output reg  [7:0] err_code
);
  localparam S_DATA = 2'd0, S_ESC = 2'd1, S_RAW = 2'd2;
  reg [1:0] st;
  reg [9:0] left;
  reg [2:0] cur;                        // [2] = no stream yet
  reg       wr;
  reg [2:0] wq;
  reg [8:0] wd;
  reg       kp;
  reg [7:0] kd;

  (* ram_style = "block" *) reg [8:0] mem [0:2047];
  reg [7:0] wp [0:5];
  reg [7:0] rp [0:5];
  wire      full = wp[wq] + 8'd1 == rp[wq];
  genvar g;
  generate
    for (g = 0; g < 6; g = g + 1) begin : g_av
      assign avail[g] = wp[g] != rp[g];
    end
  endgenerate

  integer i;
  always @(posedge clk)
    if (!rst_n) begin
      st   <= S_DATA;
      cur  <= 3'd4;
      left <= 10'd0;
      wr   <= 1'b0;
      kp   <= 1'b0;
      err  <= 1'b0;
      err_code <= 8'd0;
      for (i = 0; i < 6; i = i + 1) begin
        wp[i] <= 8'd0;
        rp[i] <= 8'd0;
      end
    end else begin
      wr <= 1'b0;
      if (key_v) begin
        kp <= 1'b1;
        kd <= key_d;
      end
      if (rx_v) begin
        case (st)
          S_DATA:
            if (rx_d == 8'h1B) st <= S_ESC;
            else begin
              wr <= ~cur[2] & ~discard[cur[1:0]];
              wq <= cur;
              wd <= {1'b0, rx_d};
            end
          S_ESC: begin
            st <= S_DATA;
            if (rx_d == 8'h1B) begin
              wr <= ~cur[2] & ~discard[cur[1:0]];
              wq <= cur;
              wd <= {1'b0, rx_d};
            end else if (rx_d[7:2] == 6'd0) cur <= {1'b0, rx_d[1:0]};
            else if (rx_d[7:6] == 2'b01) begin
              wr <= ~cur[2] & ~discard[cur[1:0]];
              wq <= cur;
              wd <= {3'b100, rx_d[5:0]};
            end else if (rx_d[7:6] == 2'b11) begin
              wr   <= 1'b1;
              wq   <= 3'd4;
              wd   <= {1'b1, rx_d};
              left <= rx_d[5:0] == 6'd1 ? rd_len : 10'd2;
              st   <= S_RAW;
            end else begin
              err      <= 1'b1;
              err_code <= rx_d;
            end
          end
          default: begin
            wr   <= 1'b1;
            wq   <= 3'd4;
            wd   <= {1'b0, rx_d};
            left <= left - 10'd1;
            if (left == 10'd1) st <= S_DATA;
          end
        endcase
      end else if (kp && !wr) begin
        wr <= 1'b1;
        wq <= 3'd5;
        wd <= {1'b0, kd};
        kp <= 1'b0;
      end
      if (wr) begin
        if (!full) wp[wq] <= wp[wq] + 8'd1;
        else if (wq != 3'd5) begin
          err      <= 1'b1;
          err_code <= {5'h1F, wq};
        end
      end
      if (pop) rp[sel] <= rp[sel] + 8'd1;
      if (chip_rst) begin
        st  <= S_DATA;
        cur <= 3'd4;
      end
      if (flush) begin                  // the parser keeps its stream: Cleo announces only changes
        wr       <= 1'b0;
        err      <= 1'b0;
        err_code <= 8'd0;
        for (i = 0; i < 6; i = i + 1) begin
          wp[i] <= 8'd0;
          rp[i] <= 8'd0;
        end
      end
    end

  reg [8:0] q;
  always @(posedge clk) begin
    if (wr && !full) mem[{wq, wp[wq]}] <= wd;
    q <= mem[{sel, rp[sel]}];
  end
  assign item = q;
endmodule
`default_nettype wire
