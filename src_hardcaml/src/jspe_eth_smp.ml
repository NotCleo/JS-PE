(* Translation of src/jspe_eth_smp.v: half-clock sampler, 2 FFs on the falling edge, retimed to the rising edge.
   The negedge flops are a Reg_spec with clock_edge Falling; no reset, as in the source. *)
open Hardcaml
open Signal
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; d : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t = { s_neg : 'a } [@@deriving sexp_of, hardcaml]
end

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let posedge = no_reset i.clk in
  let negedge = Reg_spec.override posedge ~clock_edge:Edge.Falling in
  let n1 = reg negedge i.d -- "n1" in
  let n2 = reg negedge n1 -- "n2" in
  { s_neg = reg posedge n2 }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_eth_smp" create
;;
