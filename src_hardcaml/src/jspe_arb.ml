(* Translation of src/jspe_arb.v: memory port arbiter, strict time division by slot.
   Nothing expressed differently. *)
open Base
open Hardcaml
open Signal
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; rst_n : 'a
    ; slotmap : 'a [@bits 8]
    ; e_req : 'a [@bits 4]
    ; e_we : 'a [@bits 4]
    ; e_addr : 'a [@bits 36]
    ; e_wdata : 'a [@bits 64]
    ; h_req : 'a
    ; h_we : 'a
    ; h_addr : 'a [@bits 9]
    ; h_wdata : 'a [@bits 16]
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { e_gnt : 'a [@bits 4]
    ; h_gnt : 'a
    ; mem_en : 'a
    ; mem_we : 'a
    ; mem_addr : 'a [@bits 9]
    ; mem_wdata : 'a [@bits 16]
    }
  [@@deriving sexp_of, hardcaml]
end

let aw = 9
let dw = 16

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let slot = reg_fb (clear_low ~clk:i.clk i.rst_n) ~width:2 ~f:(fun slot -> slot +:. 1) in
  let slot = slot -- "slot" in
  let own = mux slot (List.init 4 ~f:(slice i.slotmap ~w:2)) -- "own" in
  let own1h = binary_to_onehot own -- "own1h" in
  let e_gnt = i.e_req &: own1h in
  let e_any = any e_gnt -- "e_any" in
  let h_gnt = i.h_req &: ~:e_any in
  (* one-hot AND-OR, 0 when nothing is granted *)
  let and_or ~w e_bus h_bus =
    reduce
      ~f:( |: )
      (List.init 4 ~f:(fun k -> fill e_gnt.:(k) w &: slice e_bus ~w k)
       @ [ fill h_gnt w &: h_bus ])
  in
  { e_gnt
  ; h_gnt
  ; mem_en = e_any |: i.h_req
  ; mem_we = any (e_gnt &: i.e_we) |: (h_gnt &: i.h_we)
  ; mem_addr = and_or ~w:aw i.e_addr i.h_addr
  ; mem_wdata = and_or ~w:dw i.e_wdata i.h_wdata
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_arb" create
;;
