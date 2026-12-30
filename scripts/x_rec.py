#!/usr/bin/env python3
# usage: x_rec.py <netlist.v> <out.v>   (D637)
# Verilog recorder for scripts/x_sat.py, a second top module beside tb (test/Makefile, X_REC_V=<out.v>). One line per clock
# into +xrec=<file>: the 18 inputs the rising edge samples (rst_n ena ui_in uio_in), uio_in[2] at the falling edge after it
# (Ethernet RX sampler), then the 24 outputs. From clock +xfrom=<n> on also every register and the SRAM read data into <file>.state, after that falling edge, in netlist order
import re
import sys

regs = [m.group(1).strip().lstrip("\\") for m in
        re.finditer(r"^ sg13cmos5l_s?dfr\w+ (\\\S+|\w+) \(", open(sys.argv[1]).read(), re.M)]
U = "tb.user_project."
name = lambda r: r if re.fullmatch(r"[A-Za-z_]\w*", r) else "\\%s " % r
with open(sys.argv[2], "w") as o:
    o.write("""`timescale 1ns / 1ps
module jspe_x_rec;
  integer f, s, n = 0, from = 2000000000;
  reg [8*400-1:0] file;
  reg [17:0] ins;
  reg        fall;
  initial begin
    if (!$value$plusargs("xrec=%%s", file)) file = "x.rec";
    if (!$value$plusargs("xfrom=%%d", from)) from = 2000000000;
    f = $fopen(file, "w");
    s = $fopen({file, ".state"}, "w");
  end
  always @(posedge tb.clk) ins = {tb.rst_n, tb.ena, tb.ui_in, tb.uio_in};
  always @(negedge tb.clk) begin
    fall = tb.uio_in[2];
    $fwrite(f, "%%b%%b %%b\\n", ins, fall, {tb.uo_out, tb.uio_out, tb.uio_oe});   // at the edge: a failed test ends here
    #1;                                    // the falling-edge registers have their new value
    if (n >= from) $fwrite(s, "%%0d %%b\\n", n, {%s});
    if (n %% 1000 == 0 || n >= from) begin $fflush(f); $fflush(s); end
    n = n + 1;
  end
endmodule
""" % (",\n      ".join([U + name(r) + ".Q" for r in regs] + [U + "\\u_mem.u_sram .A_DOUT"])))
print("%d registers" % len(regs))
