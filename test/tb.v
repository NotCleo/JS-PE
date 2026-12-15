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
  // sdf.yaml (D454): slow-corner SDF on the netlist, timing checks by scripts/sdf_prep.py + test/sdf_check.v
  integer tchk_n, tchk_start;
  real    setup_min, hold_min;
  reg [8*64-1:0] setup_at, hold_at;
  reg [8*512-1:0] sdf_file;
  initial begin
    tchk_n     = 0;
    tchk_start = 0;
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
  final $display("TCHK summary: %0d violations, %0d at the first clock edge; least margin setup %.3f ns (%0s), hold %.3f ns (%0s)",
                 tchk_n, tchk_start, setup_min, setup_at, hold_min, hold_at);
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

  tt_um_notcleo_jspe user_project (
      .ui_in  (ui_in),    // Dedicated inputs
      .uo_out (uo_out),   // Dedicated outputs
      .uio_in (uio_in),   // IOs: Input path
      .uio_out(uio_out),  // IOs: Output path
      .uio_oe (uio_oe),   // IOs: Enable path (active high: 0=input, 1=output)
      .ena    (ena),      // enable - goes high when design is selected
      .clk    (clk),      // clock
      .rst_n  (rst_n)     // not reset
  );

endmodule
