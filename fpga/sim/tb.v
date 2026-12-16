`timescale 1ns / 1ps
`default_nettype none
// Arty board stand-in: pull-ups on JC, optional jumpers JC6-JC2 and JC5-JC1 (I2C) and JC1-JC2 (SPI MOSI to MISO)
module tb #(parameter ROM = "images.mem");
  reg        CLK100MHZ = 1'b0, ck_rst = 1'b0, uart_txd_in = 1'b1, i2c_wires = 1'b0, spi_wire = 1'b0;
  reg  [3:0] sw = 4'd0, btn = 4'd0;
  reg  [7:0] ja = 8'hFF;
  wire [3:0] led;
  wire       led0_g, uart_rxd_out;
  wire [7:0] jb, jd;
  wire [7:0] jc;
  always #5 CLK100MHZ = ~CLK100MHZ;
  pullup p[7:0] (jc);
  // a jumper: each end is pulled low while the chip drives the other end low (no feedback loop, no glitches)
  wire [7:0] low = dut.uio_e & ~dut.uio_o;
  assign jc[6] = (i2c_wires & low[2]) ? 1'b0 : 1'bz;
  assign jc[2] = (i2c_wires & low[6]) | (spi_wire & low[1]) ? 1'b0 : 1'bz;
  assign jc[5] = (i2c_wires & low[1]) ? 1'b0 : 1'bz;
  assign jc[1] = (i2c_wires & low[5]) ? 1'b0 : 1'bz;
  fpga_top #(.ROM(ROM), .MS50(25000), .MS40(20000), .DEBMS(1), .DEB100(20)) dut (
      .CLK100MHZ(CLK100MHZ), .ck_rst(ck_rst), .sw(sw), .btn(btn), .led(led), .led0_g(led0_g),
      .uart_txd_in(uart_txd_in), .uart_rxd_out(uart_rxd_out), .ja(ja), .jb(jb), .jc(jc), .jd(jd));
  wire [1:0] i2c = {jc[6], jc[5]};          // SCL, SDA
  wire cs = jc[0], mosi = jc[1], sck = jc[3], pwm = jb[6], h_tx = jb[4], txd = jb[0];
  // +jd=<file>: the JD header as a logic analyzer would see it (tools/expected.py)
  reg [8*256-1:0] jdf;
  initial if ($value$plusargs("jd=%s", jdf)) begin
    $dumpfile(jdf);
    $dumpvars(1, jd);
  end
endmodule
