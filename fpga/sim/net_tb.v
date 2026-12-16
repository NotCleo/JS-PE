`timescale 1ns / 1ps
// Post-synthesis netlist in Vivado's simulator: image 0 must send its greeting, then echo "Cleo!" (make -C fpga netsim)
module net_tb;
  reg clk = 0, ck_rst = 0, rx = 1;
  reg [3:0] btn = 0;
  wire tx, led0_g;
  wire [3:0] led;
  wire [7:0] jb, jc, jd;
  always #5 clk = ~clk;
  pullup p[7:0] (jc);
  fpga_top dut (.CLK100MHZ(clk), .ck_rst(ck_rst), .sw(4'd0), .btn(btn), .led(led), .led0_g(led0_g), .uart_txd_in(rx),
                .uart_rxd_out(tx), .ja(8'hFF), .jb(jb), .jc(jc), .jd(jd));
  reg [8*21-1:0] want = {"Cleo FPGA echo", 8'd13, 8'd10, "Cleo!"};
  reg [7:0] c, t;
  integer n = 0, i, k, m, bad = 0;
  always begin
    @(negedge tx) #13020;
    for (i = 0; i < 8; i = i + 1) begin c[i] = tx; #8680; end
    if (tx !== 1'b1 || c !== want[8*(20-n) +: 8]) begin bad = bad + 1; $display("NETSIM char %0d = %h", n, c); end
    n = n + 1;
  end
  initial begin
    #3000 ck_rst = 1;
    #400000 btn = 4'd1;
    #300000 btn = 4'd0;
    wait (n == 16);
    for (k = 0; k < 5; k = k + 1) begin
      t = want[8*(4-k) +: 8];
      rx = 0; #8680;
      for (m = 0; m < 8; m = m + 1) begin rx = t[m]; #8680; end
      rx = 1; #8680;
    end
    wait (n == 21);
    #1000 $display("RESULT netlist echo: %0d characters, %0d wrong, led %b", n, bad, led);
    $finish;
  end
  initial #12000000 begin $display("RESULT netlist echo: TIMEOUT after %0d characters, led %b", n, led); $finish; end
endmodule
