`default_nettype none
`timescale 1ns / 1ps

/* This testbench just instantiates the module and makes some convenient wires
   that can be driven / tested by the cocotb test.py.
*/
module tb ();

`ifdef JSPE_POWER
  // power.yaml (D453): the cell pins (OpenSTA matches activity by pin), only while the test holds vcd_on; VCD named by +vcd=
  reg           vcd_on = 1'b0;
  reg [8*512-1:0] pwr_file;
  initial begin
    if (!$value$plusargs("vcd=%s", pwr_file)) pwr_file = "power.vcd";
    $dumpfile(pwr_file);
    @(posedge vcd_on) $dumpvars(2, user_project);
    @(negedge vcd_on) $dumpoff;
    $dumpflush;
  end
`elsif JSPE_SIGROK
`else
  // Dump the signals to a FST file. You can view it with gtkwave or surfer.
  initial begin
    $dumpfile("tb.fst");
    $dumpvars(0, tb);
    #1;
  end
`endif

`ifdef JSPE_GL_RAND
  // GL random power-up (D441): one seeded stream for every flop (test/gl_rand.v) and the SRAM model; seed printed
  integer jspe_seed;
  reg     jspe_seeded;
  function [31:0] jspe_rand;
    input dummy;
    begin
      if (jspe_seeded !== 1'b1) begin
        jspe_seeded = 1'b1;
        if (!$value$plusargs("JSPE_SEED=%d", jspe_seed)) jspe_seed = 1;
        $display("GL random power-up: JSPE_SEED=%0d", jspe_seed);
        $fflush;
      end
      jspe_rand = $random(jspe_seed);
    end
  endfunction
`endif

`ifdef JSPE_SDF
  // sdf.yaml (D454, D635): slow- or fast-corner SDF on the netlist, timing checks by scripts/sdf_prep.py + test/sdf_check.v
  integer tchk_n, tchk_start, x_n;
  real    setup_min, hold_min;
  reg [8*64-1:0] setup_at, hold_at;
  reg [8*512-1:0] sdf_file;
  initial begin
    tchk_n     = 0;
    tchk_start = 0;
    x_n        = 0;
    setup_min  = 1000.0;
    hold_min   = 1000.0;
    if (!$value$plusargs("sdf=%s", sdf_file)) sdf_file = "top.sdf";
    $sdf_annotate(sdf_file, user_project);
  end
  task tchk(input [8*8-1:0] kind, input real dt, input [8*64-1:0] name);
    begin
      if ($realtime <= 10.0) tchk_start = tchk_start + 1;    // first clock edge, random power-up state
      else tchk_n = tchk_n + 1;
      if ($realtime > 10.0 && tchk_n <= 200) $display("TCHK %0s %0s %.3f ns at %.3f ns", kind, name, dt, $realtime);
    end
  endtask
  jspe_sdf_checks u_checks ();
  final $display("TCHK summary: %0d violations, %0d at the first clock edge, %0d X captured after 150 ns; least margin setup %.3f ns (%0s), hold %.3f ns (%0s)",
                 tchk_n, tchk_start, x_n, setup_min, setup_at, hold_min, hold_at);
`endif

  // Wire up the inputs and outputs:
  reg clk;
  reg rst_n;
  reg ena;
  reg [7:0] ui_in;
  reg [7:0] uio_in;
  wire [7:0] uo_out;
  wire [7:0] uio_out;
  wire [7:0] uio_oe;

`ifdef JSPE_SIGROK
  // make sigrok: pads only, VCD named by +vcd=
  reg [8*512-1:0] vcd_file;
  initial begin
    if (!$value$plusargs("vcd=%s", vcd_file)) vcd_file = "sigrok.vcd";
    $dumpfile(vcd_file);
    $dumpvars(0, ui_in, uio_in, uo_out, uio_out, uio_oe);
  end
`endif

`ifdef JSPE_SDF
  // inputs reach the pads 4 ns after the bench sets them = set_input_delay of the SDC; at 0 ns they would beat the clock tree
  // no clock for the first 40 ns: an edge before the logic has settled loads X and undoes the random power-up (D441)
  real in_delay, clk_hold, t_clk, t_rst, pad_max;
  reg  clk_on;
  reg [17:0] in_d;
  initial begin
    if (!$value$plusargs("in_delay=%f", in_delay)) in_delay = 4.0;
    pad_max = 0.0;
    if (!$value$plusargs("clk_hold=%f", clk_hold)) clk_hold = 40.0;
    clk_on = (clk_hold == 0.0);
    if (!clk_on) begin
      #(clk_hold);
      @(negedge clk) clk_on = 1'b1;
    end
  end
  wire clk_p = clk & clk_on;
  always @(ui_in, uio_in, ena, rst_n) in_d <= #(in_delay) {ui_in, uio_in, ena, rst_n};
  always @(posedge clk) t_clk = $realtime;
  always @(posedge rst_n) t_rst = $realtime;
  always @(posedge user_project.\rst_s[0] ) if ($realtime > 100.0)
    $display("SDF reset: rst_n set at %.3f ns, first synchronizer flop high %.3f ns later", t_rst, $realtime - t_rst);
  always @(uo_out, uio_out, uio_oe) if ($realtime > 100.0 && $realtime - t_clk > pad_max) pad_max = $realtime - t_clk;
  final $display("SDF pads: latest change %.3f ns after the rising clock edge, inputs delayed %.3f ns", pad_max, in_delay);
  wire [7:0] ui_p = in_d[17:10], uio_p = in_d[9:2];
  wire ena_p = in_d[1], rst_p = in_d[0];
`define JSPE_IN(pad, late) late
`else
`define JSPE_IN(pad, late) pad
`endif

  tt_um_notcleo_jspe user_project (
      .ui_in  (`JSPE_IN(ui_in, ui_p)),  // Dedicated inputs
      .uo_out (uo_out),   // Dedicated outputs
      .uio_in (`JSPE_IN(uio_in, uio_p)),  // IOs: Input path
      .uio_out(uio_out),  // IOs: Output path
      .uio_oe (uio_oe),   // IOs: Enable path (active high: 0=input, 1=output)
      .ena    (`JSPE_IN(ena, ena_p)),  // enable - goes high when design is selected
      .clk    (`JSPE_IN(clk, clk_p)),  // clock
      .rst_n  (`JSPE_IN(rst_n, rst_p))  // not reset
  );

endmodule
