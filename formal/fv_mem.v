`default_nettype none
// jspe_mem against ARCH 2.3 (I-15): rdata in the clock after `en & ~we` at address A = the last word written to A.
// Flop build (JSPE_MEM_FLOP): A is 7 bits, addr[8:7] ignored (aliasing). SRAM build: wrapper + the PDK behavioural model.
module fv_mem (
    input wire        clk,
    input wire        en,
    input wire        we,
    input wire [8:0]  addr,
    input wire [15:0] wdata
);
`ifdef JSPE_MEM_FLOP
  localparam AW = 7;
`else
  localparam AW = 9;
`endif
  wire [15:0] rdata;
  jspe_mem dut (.clk(clk), .en(en), .we(we), .addr(addr), .wdata(wdata), .rdata(rdata));

  // ghost word of one symbolic address
  (* anyconst *) reg [AW-1:0] a;
  reg [15:0] g;
  reg        gv = 1'b0, rq = 1'b0, wo = 1'b0;
  wire hit = addr[AW-1:0] == a;
  always @(posedge clk) begin
    if (en && we && hit) g <= wdata;
    if (en && we && hit) gv <= 1'b1;
    rq <= en && !we && hit;
    if (en && we && !hit && gv) wo <= 1'b1;   // cover helper: a write elsewhere after the write to A
  end

  always @(*) begin
    if (rq && gv) a_rd: assert (rdata == g);          // read returns the last write to its address (ARCH 2.3)
    c_rd:      cover (rq && gv);
    c_rd_wo:   cover (rq && gv && wo && addr[AW-1:0] != a);
  end
endmodule
