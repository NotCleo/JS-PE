(* Translation of src/jspe_eth_rx.v: 10BASE-T receiver, two samples per clock, DPLL, SFD, CRC, slot ring.
   The frame state clears on (!rst_n || !en), one synchronous clear signal here. sb loads rxb in that clear, so it is
   written as the last assignment instead of a constant clear value. The port comments of we[3:0] are in the source. *)
open Base
open Hardcaml
open Signal
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; rst_n : 'a
    ; we : 'a [@bits 4] (* [0] ERXCFG, [1] ERXB, [2] ERXS, [3] ERXCMD *)
    ; wdata : 'a [@bits 16]
    ; s_neg : 'a
    ; s_pos : 'a
    ; lp : 'a (* TXP pad register, the source with loop = 1 *)
    ; gnt : 'a
    ; mem_rdata : 'a [@bits 16]
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { cfg : 'a [@bits 5]
    ; rxb : 'a [@bits 9]
    ; slots : 'a [@bits 12]
    ; st : 'a [@bits 14]
    ; bad : 'a
    ; req : 'a
    ; x_we : 'a
    ; addr : 'a [@bits 9]
    ; x_wdata : 'a [@bits 16]
    ; sig_set : 'a [@bits 8]
    ; sig_clr : 'a [@bits 8]
    }
  [@@deriving sexp_of, hardcaml]
end

let fs_idle = of_int ~width:2 0
let fs_frame = of_int ~width:2 1
let fs_close = of_int ~width:2 2
let res = of_int ~width:32 0xDEBB20E3

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let { I.we; wdata; gnt; mem_rdata; _ } = i in
  (* ---------------- host registers ---------------- *)
  let host = reg_var scope (clear_low ~clk:i.clk i.rst_n) in
  let en_r = host ~width:1 "en" in
  let loop = host ~width:1 "loop" in
  let rxg = host ~width:3 "rxg" in
  let rxb = host ~width:9 "rxb" in
  let sw_r = host ~width:9 "sw" in
  let ns = host ~width:3 "ns" in
  let drop = host ~width:8 "drop" in
  let und = host ~width:1 "und" in
  let en = en_r.value in
  let sw = sw_r.value in
  let cfg_we = (we.:(0) &: ~:(en &: wdata.:(0))) -- "cfg_we" in
  let rxb_we = (we.:(1) &: ~:en) -- "rxb_we" in
  let sw_ok = (wdata.:[8, 0] >=:. 3) -- "sw_ok" in
  let sw_we = (we.:(2) &: ~:en &: sw_ok) -- "sw_we" in
  let cmd_clr = (we.:(3) &: en &: wdata.:(1)) -- "cmd_clr" in
  let bad =
    we.:(0) &: en &: wdata.:(0) |: (we.:(1) &: en) |: (we.:(2) &: (en |: ~:sw_ok))
  in
  let g_oh = binary_to_onehot rxg.value -- "g_oh" in
  (* ---------------- frame registers, cleared with the block off ---------------- *)
  let clr = (~:(i.rst_n) |: ~:en) -- "clr" in
  let frame = reg_var scope (clear_high ~clk:i.clk clr) in
  let d = frame ~width:22 "d" in
  let fs = frame ~width:2 "fs" in
  let ign = frame ~width:1 "ign" in
  let o_pend = frame ~width:1 "o_pend" in
  let rd_fl = frame ~width:1 "rd_fl" in
  let ok = frame ~width:1 "ok" in
  let dropf = frame ~width:1 "dropf" in
  let len_r = frame ~width:11 "len" in
  let bc = frame ~width:3 "bc" in
  let hb = frame ~width:1 "hb" in
  let crcok = frame ~width:1 "crcok" in
  let trunc = frame ~width:1 "trunc" in
  let wn = frame ~width:9 "wn" in
  let wa = frame ~width:9 "wa" in
  let cnt_r = frame ~width:2 "cnt" in
  let setq = frame ~width:1 "setq" in
  let ki = frame ~width:3 "ki" in
  (* datapath, no reset (sb: see the header) *)
  let data = reg_var scope (no_reset i.clk) in
  let sb = data ~width:9 "sb" in
  let sh = data ~width:8 "sh" in
  let lo = data ~width:8 "lo" in
  let buf0 = data ~width:16 "buf0" in
  let buf1 = data ~width:16 "buf1" in
  (* ---------------- decoder: two steps, the falling-edge sample first ---------------- *)
  let x0 = mux2 loop.value i.lp i.s_neg -- "x0" in
  let x1 = mux2 loop.value i.lp i.s_pos -- "x1" in
  let d1 = Jspe_eth_dpll.hierarchical ~instance:"u_d0" scope { s_i = d.value; x = x0 } in
  let d2 = Jspe_eth_dpll.hierarchical ~instance:"u_d1" scope { s_i = d1.s_o; x = x1 } in
  (* at most one of dv / sfd / eof per clock (eth_rx.md 3) *)
  let dv = (d1.dv |: d2.dv) -- "dv" in
  let dbit = mux2 d1.dv x0 x1 -- "dbit" in
  let sfd = (d1.sfd |: d2.sfd) -- "sfd" in
  let eof = (d1.eof |: d2.eof) -- "eof" in
  (* ---------------- frame state ---------------- *)
  let len = len_r.value in
  let cnt = cnt_r.value in
  let closing = (fs.value ==: fs_close) -- "closing" in
  let framing = (fs.value ==: fs_frame) -- "framing" in
  let cap = mux2 (sw ==:. 0) (zero 9) (sw -:. 1) -- "cap" in
  let align = ((bc.value <>:. 0) &: ~:(crcok.value)) -- "align" in
  let status =
    concat_msb [ vdd; len <:. 64; trunc.value; align; crcok.value; len ] -- "status"
  in
  let rq_r = o_pend.value -- "rq_r" in
  let rq_d = (ok.value &: (cnt <>:. 0)) -- "rq_d" in
  let rq_s = (closing &: ok.value &: (len <>:. 0)) -- "rq_s" in
  let req = en &: (rq_r |: rq_d |: rq_s) in
  let addr = mux2 rq_r sb.value (mux2 rq_d (sb.value +:. 1 +: wa.value) sb.value) in
  let x_wdata = mux2 rq_d buf0.value status in
  let take_r = (gnt &: rq_r) -- "take_r" in
  let take_d = (gnt &: ~:rq_r &: rq_d) -- "take_d" in
  let take_s = (gnt &: ~:rq_r &: ~:rq_d &: rq_s) -- "take_s" in
  let full_ret = (rd_fl.value &: mem_rdata.:(15)) -- "full_ret" in
  let ok_ret = (rd_fl.value &: ~:(mem_rdata.:(15))) -- "ok_ret" in
  let fin =
    (closing
     &: ~:(o_pend.value)
     &: ~:(rd_fl.value)
     &: (~:(ok.value) |: (len ==:. 0)))
    -- "fin"
  in
  let start = (sfd &: ~:closing) -- "start" in
  let sfd_ign = (sfd &: closing) -- "sfd_ign" in
  let bstep = (dv &: framing &: ~:(ign.value)) -- "bstep" in
  let fend = (eof &: framing &: ~:(ign.value)) -- "fend" in
  (* CRC and packer *)
  let crc =
    Jspe_eth_crc.hierarchical
      ~instance:"u_crc"
      scope
      { clk = i.clk; init = start; step = bstep; bit_i = dbit }
  in
  let sh_n = (dbit @: sh.value.:[7, 1]) -- "sh_n" in
  let byte_done = (bstep &: (bc.value ==:. 7)) -- "byte_done" in
  let push = (byte_done &: hb.value |: (fend &: hb.value)) -- "push" in
  let pw = mux2 fend (zero 8 @: lo.value) (sh_n @: lo.value) -- "pw" in
  let live =
    (push &: ~:(trunc.value) &: ~:(dropf.value |: full_ret)) -- "live"
  in
  let room = (wn.value <: cap) -- "room" in
  let full0 = (cnt ==:. 2) -- "full0" in
  let push_ok = (live &: room &: ~:full0) -- "push_ok" in
  let dinc = (ue full_ret +: ue sfd_ign) -- "dinc" in
  let dsum = (ue drop.value +: uresize dinc 9) -- "dsum" in
  Always.(
    compile
      [ when_
          cfg_we
          [ rxg <-- wdata.:[4, 2]; loop <-- wdata.:(1); en_r <-- wdata.:(0) ]
      ; when_ rxb_we [ rxb <-- wdata.:[8, 0] ]
      ; when_ sw_we [ ns <-- wdata.:[11, 9]; sw_r <-- wdata.:[8, 0] ]
      ; if_
          cmd_clr
          [ drop <-- zero 8; und <-- gnd ]
          [ when_
              en
              [ drop <-- mux2 dsum.:(8) (ones 8) dsum.:[7, 0]
              ; when_ (live &: room &: full0) [ und <-- vdd ]
              ]
          ]
      ]);
  Always.(
    compile
      [ d <-- d2.s_o
      ; setq <-- take_s
      ; rd_fl <-- take_r
      ; if_ start [ fs <-- fs_frame ]
        @@ elif fend [ fs <-- fs_close ]
        @@ [ when_ (take_s |: fin) [ fs <-- fs_idle ] ]
      ; if_ start [ ok <-- gnd ]
        @@ elif (take_s |: fin) [ ok <-- gnd ]
        @@ [ when_ ok_ret [ ok <-- vdd ] ]
      ; if_ start [ dropf <-- gnd ] [ when_ full_ret [ dropf <-- vdd ] ]
      ; if_ start [ o_pend <-- vdd ] [ when_ take_r [ o_pend <-- gnd ] ]
      ; if_
          sfd_ign
          [ ign <-- vdd ]
          [ when_ (start |: (eof &: ign.value)) [ ign <-- gnd ] ]
      ; when_
          take_s
          [ ki <-- mux2 (ki.value ==: ns.value) (zero 3) (ki.value +:. 1)
          ; sb <-- mux2 (ki.value ==: ns.value) rxb.value (sb.value +: sw)
          ]
      ; if_
          start
          [ len_r <-- zero 11
          ; bc <-- zero 3
          ; hb <-- gnd
          ; crcok <-- gnd
          ; trunc <-- gnd
          ; wn <-- zero 9
          ; wa <-- zero 9
          ; cnt_r <-- zero 2
          ]
          [ when_ bstep [ bc <-- bc.value +:. 1 ]
          ; when_
              byte_done
              [ when_ (len <>:. 0x7FF) [ len_r <-- len +:. 1 ]
              ; crcok <-- (crc.crc_n ==: res)
              ; hb <-- ~:(hb.value)
              ]
          ; when_ (live &: (~:room |: full0)) [ trunc <-- vdd ]
          ; when_ push_ok [ wn <-- wn.value +:. 1 ]
          ; when_ take_d [ wa <-- wa.value +:. 1 ]
          ; if_
              full_ret
              [ cnt_r <-- zero 2 ]
              [ cnt_r <-- cnt -: ue take_d +: ue push_ok ]
          ]
      ; when_ clr [ sb <-- rxb.value ]
      ]);
  (* datapath (no reset): byte shift register, low byte, word buffer *)
  Always.(
    compile
      [ when_ bstep [ sh <-- sh_n ]
      ; when_ (byte_done &: ~:(hb.value)) [ lo <-- sh_n ]
      ; if_
          take_d
          [ buf0 <-- mux2 (cnt ==:. 2) buf1.value pw ]
          [ when_ (push_ok &: (cnt ==:. 0)) [ buf0 <-- pw ] ]
      ; when_ (push_ok &: (cnt ==:. 1) &: ~:take_d) [ buf1 <-- pw ]
      ]);
  { cfg = concat_msb [ rxg.value; loop.value; en ]
  ; rxb = rxb.value
  ; slots = ns.value @: sw
  ; st = concat_msb [ ki.value; d.value.:(20); d.value.:(17); und.value; drop.value ]
  ; bad
  ; req
  ; x_we = ~:rq_r
  ; addr
  ; x_wdata
  ; sig_set = fill (setq.value &: en) 8 &: g_oh
  ; sig_clr = fill (we.:(3) &: en &: wdata.:(0)) 8 &: g_oh
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_eth_rx" create
;;
