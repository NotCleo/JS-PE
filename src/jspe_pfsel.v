`default_nettype none
// pfm request select (D435): its own synthesis block (SYNTH_KEEP_HIERARCHY_MODULES), so case analysis
// on pfm blocks the pfm = 0 request cone at this mux in the final netlist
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
  assign req  = pfm ? req_p : req_0;
  assign we   = pfm ? we_p : we_0;
  assign addr = pfm ? addr_p : addr_0;
endmodule
