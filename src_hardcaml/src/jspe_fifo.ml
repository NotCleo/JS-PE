(* Translation of src/jspe_fifo.v: stream FIFO, depth 4, head always in entry 0.
   Parameter W is the functor argument; Hardcaml has no Verilog parameters, so each width is its own module:
   jspe_fifo for the default W = 8, jspe_fifo_w<W> for the others. *)
open Base
open Hardcaml
open Signal
open Jspe_util

module type Params = sig
  val w : int
end

module Make (P : Params) = struct
  module I = struct
    type 'a t =
      { clk : 'a
      ; wr : 'a
      ; wdata : 'a [@bits P.w]
      ; rd : 'a
      ; flush : 'a
      }
    [@@deriving sexp_of, hardcaml]
  end

  module O = struct
    type 'a t =
      { rdata : 'a [@bits P.w]
      ; empty : 'a
      ; full : 'a
      ; free : 'a [@bits 3]
      }
    [@@deriving sexp_of, hardcaml]
  end

  let name = if P.w = 8 then "jspe_fifo" else Printf.sprintf "jspe_fifo_w%d" P.w

  let create scope (i : _ I.t) : _ O.t =
    let ( -- ) = Scope.naming scope in
    (* thermometer: v[k] = entry k valid *)
    let v_r = reg_var scope (clear_high ~clk:i.clk i.flush) ~width:4 "v" in
    let m = Array.init 4 ~f:(fun k -> reg_var scope (no_reset i.clk) ~width:P.w (Printf.sprintf "m%d" k)) in
    let v = v_r.value in
    (* limits follow the registered levels *)
    let pop = (i.rd &: v.:(0)) -- "pop" in
    let push = (i.wr &: ~:(v.:(3))) -- "push" in
    (* entry k takes wdata when it is at or behind the write position *)
    let ld = (fill push 4 &: ~:(mux2 pop (gnd @: v.:[3, 1]) v)) -- "ld" in
    Always.(
      compile
        [ if_
            (push &: ~:pop)
            [ v_r <-- v.:[2, 0] @: vdd ]
            [ when_ (pop &: ~:push) [ v_r <-- gnd @: v.:[3, 1] ] ]
        ; if_ ld.:(0) [ m.(0) <-- i.wdata ] [ when_ pop [ m.(0) <-- m.(1).value ] ]
        ; if_ ld.:(1) [ m.(1) <-- i.wdata ] [ when_ pop [ m.(1) <-- m.(2).value ] ]
        ; if_ ld.:(2) [ m.(2) <-- i.wdata ] [ when_ pop [ m.(2) <-- m.(3).value ] ]
        ; when_ ld.:(3) [ m.(3) <-- i.wdata ]
        ]);
    { rdata = m.(0).value
    ; empty = ~:(v.:(0))
    ; full = v.:(3)
    ; free =
        concat_msb
          [ ~:(v.:(0)); v.:(0) &: ~:(v.:(2)); v.:(0) &: ~:(v.:(1)) |: (v.:(2) &: ~:(v.:(3))) ]
    }
  ;;

  let hierarchical ?instance scope =
    let module H = Hierarchy.In_scope (I) (O) in
    H.hierarchical ?instance ~scope ~name create
  ;;
end

module W8 = Make (struct
    let w = 8
  end)

module W9 = Make (struct
    let w = 9
  end)
