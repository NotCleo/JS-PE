`default_nettype none
// pfm request select (D435). Synthesis (JSPE_PFSEL_CELLS, src/config.json) uses library mux2 cells that ABC
// cannot merge, so STA case analysis pfm = 1 blocks the pfm = 0 request cone at S; sim, formal, lint use the RTL mux
module jspe_pfsel (
    input  wire       pfm,
    input  wire       req_0,
    input  wire       we_0,
    input  wire [8:0] addr_0,
    input  wire       req_p,
    input  wire       we_p,
    input  wire [8:0] addr_p,
    output wire       req,
    output wire       we,
    output wire [8:0] addr
);
`ifdef JSPE_PFSEL_CELLS
  wire [10:0] d0 = {req_0, we_0, addr_0};
  wire [10:0] d1 = {req_p, we_p, addr_p};
  wire [10:0] y;
  genvar i;
  generate
    for (i = 0; i < 11; i = i + 1) begin : g_mux
      sg13cmos5l_mux2_1 u_mux (.A0(d0[i]), .A1(d1[i]), .S(pfm), .X(y[i]));
    end
  endgenerate
  assign {req, we, addr} = y;
`else
  assign req  = pfm ? req_p : req_0;
  assign we   = pfm ? we_p : we_0;
  assign addr = pfm ? addr_p : addr_0;
`endif
endmodule
