/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Byte level of Cleo's host link (docs/spec/hostif.md): 8N1, 16 clk per bit both ways.
module cleo_fpga_hostlink (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] tx_d,
    input  wire       tx_go,            // only while tx_busy = 0
    output wire       tx_busy,
    output reg        h_rx,             // to Cleo ui_in[3]
    input  wire       h_tx,             // from Cleo uo_out[4], same clock
    output reg  [7:0] rx_d,
    output reg        rx_v
);
  reg [9:0] sh;
  reg [3:0] nb, dv;
  assign tx_busy = nb != 4'd0;
  always @(posedge clk)
    if (!rst_n) begin
      sh   <= 10'h3FF;
      nb   <= 4'd0;
      dv   <= 4'd0;
      h_rx <= 1'b1;
    end else begin
      h_rx <= tx_busy ? sh[0] : 1'b1;
      if (!tx_busy) begin
        dv <= 4'd0;
        if (tx_go) begin
          sh <= {1'b1, tx_d, 1'b0};
          nb <= 4'd10;
        end
      end else begin
        dv <= dv + 4'd1;
        if (dv == 4'd15) begin
          sh <= {1'b1, sh[9:1]};
          nb <= nb - 4'd1;
        end
      end
    end

  reg       act;
  reg [3:0] rdv, rnb;
  reg [7:0] rs;
  always @(posedge clk)
    if (!rst_n) begin
      act  <= 1'b0;
      rx_v <= 1'b0;
      rdv  <= 4'd0;
      rnb  <= 4'd0;
    end else begin
      rx_v <= 1'b0;
      if (!act) begin
        rnb <= 4'd0;
        rdv <= 4'd8;
        if (!h_tx) act <= 1'b1;
      end else begin
        rdv <= rdv + 4'd1;
        if (rdv == 4'd15) begin
          rnb <= rnb + 4'd1;
          if (rnb == 4'd9) begin
            act  <= 1'b0;
            rx_v <= h_tx;
            rx_d <= rs;
          end else rs <= {h_tx, rs[7:1]};
          if (rnb == 4'd0 && h_tx) act <= 1'b0;
        end
      end
    end
endmodule
`default_nettype wire
