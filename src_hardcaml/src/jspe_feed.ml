(* Translation of src/jspe_feed.v: memory -> engine RX FIFO feeder on the arbiter's host leg.
   Nothing expressed differently; the word buffer [w] has no reset, as in the source. *)
open Hardcaml
open Signal
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; rst_n : 'a
    ; we : 'a [@bits 3] (* [0] FEED, [1] FADDR, [2] FLEN *)
    ; wdata : 'a [@bits 16]
    ; l_req : 'a
    ; gnt : 'a
    ; mem_rdata : 'a [@bits 16]
    ; rx_full : 'a [@bits 4]
    ; l_wr : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { cfg : 'a [@bits 7]
    ; ptr : 'a [@bits 9]
    ; len : 'a [@bits 11]
    ; bad : 'a
    ; req : 'a
    ; wr : 'a [@bits 4]
    ; wbyte : 'a [@bits 8]
    ; set : 'a [@bits 8]
    }
  [@@deriving sexp_of, hardcaml]
end

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let spec = clear_low ~clk:i.clk i.rst_n in
  let en = reg_var scope spec ~width:1 "en" in
  let eng = reg_var scope spec ~width:2 "eng" in
  let dsig = reg_var scope spec ~width:1 "dsig" in
  let sidx = reg_var scope spec ~width:3 "sidx" in
  let ptr = reg_var scope spec ~width:9 "ptr" in
  let len = reg_var scope spec ~width:11 "len" in
  let fl = reg_var scope spec ~width:1 "fl" in
  let have = reg_var scope spec ~width:1 "have" in
  let hi = reg_var scope spec ~width:1 "hi" in
  let w = reg_var scope (no_reset i.clk) ~width:16 "w" in
  let busy = (en.value |: fl.value) -- "busy" in
  let a_we = (i.we.:(1) &: ~:busy) -- "a_we" in
  let l_we = (i.we.:(2) &: ~:busy) -- "l_we" in
  let done_ = (en.value &: (len.value ==:. 0)) -- "done" in
  (* one read per word: buffer empty, nothing in flight, link idle on the host leg *)
  let req =
    en.value &: (len.value <>:. 0) &: ~:(have.value) &: ~:(fl.value) &: ~:(i.l_req)
  in
  let take = (req &: i.gnt) -- "take" in
  let go =
    (en.value
     &: have.value
     &: (len.value <>:. 0)
     &: ~:(bit_at i.rx_full eng.value)
     &: ~:(i.l_wr))
    -- "go"
  in
  Always.(
    compile
      [ if_
          i.we.:(0)
          [ en <-- i.wdata.:(0)
          ; eng <-- i.wdata.:[2, 1]
          ; dsig <-- i.wdata.:(3)
          ; sidx <-- i.wdata.:[6, 4]
          ]
          [ when_ done_ [ en <-- gnd ] ]
      ; if_ a_we [ ptr <-- i.wdata.:[8, 0] ] [ when_ take [ ptr <-- ptr.value +:. 1 ] ]
      ; if_ l_we [ len <-- i.wdata.:[10, 0] ] [ when_ go [ len <-- len.value -:. 1 ] ]
      ; fl <-- take
      ; if_
          a_we
          [ have <-- gnd; hi <-- gnd ]
          [ if_
              fl.value
              [ have <-- vdd; hi <-- gnd ]
              [ when_ go [ have <-- ~:(hi.value); hi <-- ~:(hi.value) ] ]
          ]
      ; when_ fl.value [ w <-- i.mem_rdata ]
      ]);
  { cfg = concat_msb [ sidx.value; dsig.value; eng.value; en.value ]
  ; ptr = ptr.value
  ; len = len.value
  ; bad = (i.we.:(1) |: i.we.:(2)) &: busy
  ; req
  ; wr = fill go 4 &: binary_to_onehot eng.value
  ; wbyte = mux2 hi.value w.value.:[15, 8] w.value.:[7, 0]
  ; set = fill (done_ &: dsig.value) 8 &: binary_to_onehot sidx.value
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_feed" create
;;
