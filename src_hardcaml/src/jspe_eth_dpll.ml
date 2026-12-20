(* Translation of src/jspe_eth_dpll.v: one RXD sample step of the 10BASE-T decoder, combinational.
   State = {prv, dat, pb, pbv, on, last, run[4:0], phv, ph[9:0]}, ph in 1/32 sample, bit = 256.
   Signed 11-bit arithmetic uses the signed operators (se, sra, >=+, >+); grouped concatenation assignments are
   written as one assignment per variable. *)
open Base
open Hardcaml
open Signal

module I = struct
  type 'a t =
    { s_i : 'a [@bits 22]
    ; x : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { s_o : 'a [@bits 22]
    ; dv : 'a (* data bit x after the SFD *)
    ; sfd : 'a
    ; eof : 'a (* carrier lost after the SFD *)
    }
  [@@deriving sexp_of, hardcaml]
end

let s11 = of_int ~width:11
let half = s11 16
let step = s11 32
let t = s11 256
let mid = s11 208 (* est >= 3/4 bit *)
let lost = s11 336 (* est > 5/4 bit *)
let sq = of_int ~width:5 16

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let s_i = i.s_i in
  let x = i.x in
  let prv = s_i.:(21) -- "prv" in
  let dat = s_i.:(20) -- "dat" in
  let pb = s_i.:(19) -- "pb" in
  let pbv = s_i.:(18) -- "pbv" in
  let on = s_i.:(17) -- "on" in
  let last = s_i.:(16) -- "last" in
  let run = s_i.:[15, 11] -- "run" in
  let phv = s_i.:(10) -- "phv" in
  let ph = s_i.:[9, 0] -- "ph" in
  let edge_x = (x ^: prv) -- "edge_x" in
  let ph1 = (se ph +: step) -- "ph1" in
  let err = (ph1 -: half -: t) -- "err" in
  let err8 = sra (err +:. 4) 3 -- "err8" in
  let phc = (ph1 -: t -: err8) -- "phc" in
  let run1 = mux2 (x <>: last) (run +:. 1) (one 5) -- "run1" in
  let var name default = Jspe_util.wire_var scope ~default name in
  let n_dat = var "n_dat" dat in
  let n_pb = var "n_pb" pb in
  let n_pbv = var "n_pbv" pbv in
  let n_on = var "n_on" on in
  let n_last = var "n_last" last in
  let n_run = var "n_run" run in
  let n_phv = var "n_phv" phv in
  let n_ph = var "n_ph" ph1 in
  let dv = Always.Variable.wire ~default:gnd in
  let sfd = Always.Variable.wire ~default:gnd in
  let eof = Always.Variable.wire ~default:gnd in
  Always.(
    compile
      [ if_
          ~:phv
          [ n_ph <-- se ph
          ; when_ edge_x [ n_phv <-- vdd; n_ph <-- half; n_run <-- one 5; n_last <-- x ]
          ]
        @@ elif
             (edge_x &: (ph1 >=+ mid))
             [ n_ph <-- phc
             ; if_
                 ~:on
                 [ n_run <-- run1; n_last <-- x; n_on <-- (run1 >=: sq) ]
               @@ elif
                    ~:dat
                    [ n_pb <-- x
                    ; n_pbv <-- vdd
                    ; if_
                        (pbv &: pb &: x)
                        [ n_dat <-- vdd; sfd <-- vdd ]
                        [ when_
                            (pbv &: ~:pb &: ~:x)
                            [ n_phv <-- gnd; n_on <-- gnd; n_pbv <-- gnd ]
                        ]
                    ]
                    [ dv <-- vdd ]
             ]
        @@ elif
             (edge_x &: ~:on)
             [ n_ph <-- half; n_run <-- one 5; n_last <-- x ]
             [ when_
                 (~:edge_x &: (ph1 >+ lost))
                 [ eof <-- dat
                 ; n_phv <-- gnd
                 ; n_on <-- gnd
                 ; n_pbv <-- gnd
                 ; n_dat <-- gnd
                 ; n_run <-- zero 5
                 ]
             ]
      ]);
  (* |ph| < 512 by construction (eth_rx.md 3), so n_ph[10] is dropped *)
  { s_o =
      concat_msb
        [ x
        ; n_dat.value
        ; n_pb.value
        ; n_pbv.value
        ; n_on.value
        ; n_last.value
        ; n_run.value
        ; n_phv.value
        ; n_ph.value.:[9, 0]
        ]
  ; dv = dv.value
  ; sfd = sfd.value
  ; eof = eof.value
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_eth_dpll" create
;;
