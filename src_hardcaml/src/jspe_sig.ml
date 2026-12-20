(* Translation of src/jspe_sig.v: inter-engine signal flags G0-G7.
   The output port [sig] is the record field [sig_] ([sig] is an OCaml keyword). *)
open Base
open Hardcaml
open Signal
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; rst_n : 'a
    ; e_set : 'a [@bits 32]
    ; e_clr : 'a [@bits 32]
    ; x_set : 'a [@bits 8]
    ; sig_we : 'a
    ; sig_wdata : 'a [@bits 8]
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t = { sig_ : 'a [@bits 8] [@rtlname "sig"] } [@@deriving sexp_of, hardcaml]
end

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  (* engine k at [8k +: 8] *)
  let merge bus = reduce ~f:( |: ) (List.init 4 ~f:(slice bus ~w:8)) in
  let s = merge i.e_set -- "s" in
  let c = merge i.e_clr -- "c" in
  let sig_ = reg_var scope (clear_low ~clk:i.clk i.rst_n) ~width:8 "sig" in
  (* clear wins over set, x_set wins over clear, a host write replaces the result *)
  Always.(
    compile
      [ if_
          i.sig_we
          [ sig_ <-- i.sig_wdata ]
          [ sig_ <-- ((sig_.value |: s) &: ~:c |: i.x_set) ]
      ]);
  { sig_ = sig_.value }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_sig" create
;;
