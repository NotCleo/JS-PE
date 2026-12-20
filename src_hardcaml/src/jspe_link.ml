(* Translation of src/jspe_link.v: host link, 8N1 receiver, parser, host registers, memory client, transmitter.
   The always blocks keep their statements and order. The for loop that finds the lowest notice is a fold of muxes.
   Registers without reset in the source (rx_sh, op, a0, a1, wr_paddr, wr_pdata, pm, tx_sh, b2, rp_kind, rp_word,
   rd_addr) have none here. Ports [sig] = record field [sig_]. *)
open Base
open Hardcaml
open Signal
open Jspe_isa
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; rst_n : 'a
    ; h_rx_s : 'a
    ; rx_free : 'a [@bits 12]
    ; tx_rdata : 'a [@bits 36]
    ; tx_empty : 'a [@bits 4]
    ; e_stat : 'a [@bits 64]
    ; e_ovr : 'a [@bits 4]
    ; e_halt : 'a [@bits 4]
    ; e_trap : 'a [@bits 4]
    ; e_xm : 'a [@bits 4]
    ; sig_ : 'a [@bits 8] [@rtlname "sig"]
    ; lvl : 'a [@bits 16]
    ; h_gnt : 'a
    ; mem_rdata : 'a [@bits 16]
    ; fd_cfg : 'a [@bits 7]
    ; fd_ptr : 'a [@bits 9]
    ; fd_len : 'a [@bits 11]
    ; fd_bad : 'a
    ; erx_cfg : 'a [@bits 5]
    ; erx_b : 'a [@bits 9]
    ; erx_s : 'a [@bits 12]
    ; erx_st : 'a [@bits 14]
    ; erx_bad : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { h_tx : 'a
    ; h_rdy : 'a
    ; rx_wr : 'a [@bits 4]
    ; rx_wdata : 'a [@bits 8]
    ; rx_ovf : 'a [@bits 4]
    ; tx_rd : 'a [@bits 4]
    ; e_run : 'a [@bits 4]
    ; e_stop : 'a [@bits 4]
    ; e_step : 'a [@bits 4]
    ; e_rst : 'a [@bits 4]
    ; e_exec : 'a [@bits 4]
    ; exec_word : 'a [@bits 16]
    ; e_clr : 'a [@bits 8]
    ; slotmap : 'a [@bits 8]
    ; filt : 'a [@bits 16]
    ; pad_we : 'a
    ; pad_idx : 'a [@bits 4]
    ; pad_wdata : 'a [@bits 7]
    ; sig_we : 'a
    ; sig_wdata : 'a [@bits 8]
    ; h_req : 'a
    ; h_we : 'a
    ; h_addr : 'a [@bits 9]
    ; h_wdata : 'a [@bits 16]
    ; fd_we : 'a [@bits 3]
    ; fd_wdata : 'a [@bits 16]
    ; erx_we : 'a [@bits 4] (* [0] ERXCFG, [1] ERXB, [2] ERXS, [3] ERXCMD; data on fd_wdata *)
    }
  [@@deriving sexp_of, hardcaml]
end

(* function bm1: bit time B - 1 from LINK[1:0] *)
let bm1 rate = mux rate (List.map [ 15; 7; 3; 15 ] ~f:(of_int ~width:4))

let rx_idle = of_int ~width:2 0
let rx_bits = of_int ~width:2 1
let rx_wait = of_int ~width:2 2
let p_data = of_int ~width:2 0
let p_op = of_int ~width:2 1
let p_args = of_int ~width:2 2
let p_wrd = of_int ~width:2 3

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let spec = clear_low ~clk:i.clk i.rst_n in
  let rst ~width name = reg_var scope spec ~width name in
  let nr ~width name = reg_var scope (no_reset i.clk) ~width name in
  let comb name default = wire_var scope ~default name in
  let { I.h_rx_s; rx_free; e_stat; e_xm; h_gnt; _ } = i in
  (* ---------------- registers: receiver *)
  let rate = rst ~width:2 "rate" in
  let rx_st = rst ~width:2 "rx_st" in
  let rx_rt = rst ~width:2 "rx_rt" in
  let rx_cnt = rst ~width:4 "rx_cnt" in
  let rx_i_r = rst ~width:4 "rx_i" in
  let rx_sh = nr ~width:8 "rx_sh" in
  (* parser *)
  let p_st_r = rst ~width:2 "p_st" in
  let op_r = nr ~width:8 "op" in
  let a0_r = nr ~width:8 "a0" in
  let a1_r = nr ~width:8 "a1" in
  let need = rst ~width:2 "need" in
  let argi = rst ~width:2 "argi" in
  let sel_v = rst ~width:1 "sel_v" in
  let wr_lo_v = rst ~width:1 "wr_lo_v" in
  let sel = rst ~width:2 "sel" in
  let wr_addr = rst ~width:9 "wr_addr" in
  let wr_left = rst ~width:9 "wr_left" in
  let pk = rst ~width:3 "pk" in
  let pm = nr ~width:4 "pm" in
  let slotmap = reg_var scope (Reg_spec.override spec ~clear_to:hreg_slotmap_reset.:[7, 0]) ~width:8 "slotmap" in
  let filt = rst ~width:16 "filt" in
  let wr_pend = rst ~width:1 "wr_pend" in
  let wr_paddr = nr ~width:9 "wr_paddr" in
  let wr_pdata = nr ~width:16 "wr_pdata" in
  (* reply *)
  let rp_act = rst ~width:1 "rp_act" in
  let rp_have = rst ~width:1 "rp_have" in
  let rp_hi = rst ~width:1 "rp_hi" in
  let rd_fl = rst ~width:1 "rd_fl" in
  let rp_hdr = rst ~width:2 "rp_hdr" in
  let rp_kind = nr ~width:2 "rp_kind" in
  let rd_left = rst ~width:9 "rd_left" in
  let rd_addr = nr ~width:9 "rd_addr" in
  let rp_word = nr ~width:16 "rp_word" in
  (* notices, streams, transmitter *)
  let fl_prev = rst ~width:12 "fl_prev" in
  let nt = rst ~width:13 "nt" in
  let cur_v = rst ~width:1 "cur_v" in
  let cur = rst ~width:2 "cur" in
  let served = rst ~width:3 "served" in
  let tx_busy = rst ~width:1 "tx_busy" in
  let b2v = rst ~width:1 "b2v" in
  let tx_n = rst ~width:4 "tx_n" in
  let tx_q = rst ~width:4 "tx_q" in
  let tx_rt = rst ~width:2 "tx_rt" in
  let tx_sh = nr ~width:9 "tx_sh" in
  let b2 = nr ~width:8 "b2" in
  let h_tx = reg_var scope (clear_to spec ~width:1 1) ~width:1 "h_tx" in
  let h_rdy = rst ~width:1 "h_rdy" in
  (* ---------------- receiver ---------------- *)
  let rx_i = rx_i_r.value in
  let in_bits = rx_st.value ==: rx_bits in
  let rx_bm1 = bm1 rx_rt.value -- "rx_bm1" in
  let rx_smp = (in_bits &: (rx_cnt.value ==:. 0)) -- "rx_smp" in
  let rx_stop = (rx_smp &: (rx_i ==:. 9)) -- "rx_stop" in
  let b_vld = (rx_stop &: h_rx_s) -- "b_vld" in
  let rx_ferr = (rx_stop &: ~:h_rx_s) -- "rx_ferr" in
  let rx_brk = (rx_ferr &: (rx_sh.value ==:. 0)) -- "rx_brk" in
  let b = rx_sh.value -- "b" in
  let rx_st_n = comb "rx_st_n" rx_st.value in
  Always.(
    compile
      [ if_ (rx_st.value ==: rx_idle) [ when_ ~:h_rx_s [ rx_st_n <-- rx_bits ] ]
        @@ elif
             (rx_st.value ==: rx_bits)
             [ when_
                 (rx_smp &: ((rx_i ==:. 0) &: h_rx_s |: (rx_i ==:. 9)))
                 [ rx_st_n <-- mux2 ((rx_i ==:. 9) &: ~:h_rx_s) rx_wait rx_idle ]
             ]
        @@ elif
             (rx_st.value ==: rx_wait)
             [ when_ h_rx_s [ rx_st_n <-- rx_idle ] ]
             [ rx_st_n <-- rx_idle ]
      ]);
  (* ---------------- parser ---------------- *)
  let p_st = p_st_r.value in
  let op = op_r.value in
  let a0 = a0_r.value in
  let a1 = a1_r.value in
  let op_n2 = (b.:[7, 2] ==:. 0b011000) -- "op_n2" in
  let op_n3 = ((b ==: h2c_wrmem) |: (b ==: h2c_rdmem) |: (b ==: h2c_wrreg)) -- "op_n3" in
  let op_n1 = (b ==: h2c_rdreg) -- "op_n1" in
  let op_eng = ((b.:[7, 5] ==:. 1) |: (b.:[7, 5] ==:. 2)) -- "op_eng" in
  let op_n0 = ((b.:[7, 2] ==:. 0) |: op_eng |: (b ==: h2c_sync)) -- "op_n0" in
  let op_ok = (op_n0 |: op_n1 |: op_n2 |: op_n3) -- "op_ok" in
  let args_done =
    ((p_st ==: p_args) &: (argi.value +:. 1 ==: need.value)) -- "args_done"
  in
  let b_op = b_vld &: (p_st ==: p_op) in
  let b_args = b_vld &: (p_st ==: p_args) in
  let b_wrd = b_vld &: (p_st ==: p_wrd) in
  let cmd0 = (b_op &: op_n0) -- "cmd0" in
  let cmd = (b_vld &: args_done) -- "cmd" in
  (* command strobes, in the clock of the stop sample of the last byte *)
  let do_sync = (cmd0 &: (b ==: h2c_sync)) -- "do_sync" in
  let do_sel = (cmd0 &: (b.:[7, 2] ==:. 0)) -- "do_sel" in
  let do_engop = (cmd0 &: op_eng) -- "do_engop" in
  let do_exec = (cmd &: (op.:[7, 2] ==:. 0b011000)) -- "do_exec" in
  let do_wrmem = (cmd &: (op ==: h2c_wrmem)) -- "do_wrmem" in
  let do_rdmem = (cmd &: (op ==: h2c_rdmem)) -- "do_rdmem" in
  let do_wrreg = (cmd &: (op ==: h2c_wrreg)) -- "do_wrreg" in
  let do_rdreg = (cmd &: (op ==: h2c_rdreg)) -- "do_rdreg" in
  let wr_word = (b_wrd &: wr_lo_v.value) -- "wr_word" in
  let m = b.:[3, 0] -- "m" in
  let op_hi = b.:[7, 4] -- "op_hi" in
  let ex_oh = binary_to_onehot op.:[1, 0] -- "ex_oh" in
  let e_runs =
    concat_msb [ e_stat.:(57); e_stat.:(41); e_stat.:(25); e_stat.:(9) ] -- "e_runs"
  in
  let busy_any = any (e_runs |: e_xm) -- "busy_any" in
  let ex_bad = (do_exec &: any (ex_oh &: (e_runs |: e_xm))) -- "ex_bad" in
  let run_or_step = (op_hi ==:. 3) |: (op_hi ==:. 4) in
  let rs_bad = (do_engop &: run_or_step &: any (m &: e_xm)) -- "rs_bad" in
  let sm_bad = (do_wrreg &: (a0 ==: hreg_slotmap) &: busy_any) -- "sm_bad" in
  (* a new bit time applies to a byte that starts in this clock (either direction) *)
  let rate_n =
    mux2 (do_wrreg &: (a0 ==: hreg_link)) a1.:[1, 0] rate.value -- "rate_n"
  in
  let btm1 = bm1 rate_n -- "btm1" in
  Always.(
    compile
      [ rx_st <-- rx_st_n.value
      ; if_
          ((rx_st.value ==: rx_idle) &: ~:h_rx_s)
          [ rx_rt <-- rate_n; rx_cnt <-- srl btm1 1; rx_i_r <-- zero 4 ]
          [ when_
              in_bits
              [ if_
                  rx_smp
                  [ rx_cnt <-- rx_bm1; rx_i_r <-- rx_i +:. 1 ]
                  [ rx_cnt <-- rx_cnt.value -:. 1 ]
              ]
          ]
      ; when_
          (rx_smp &: (rx_i <>:. 0) &: (rx_i <>:. 9))
          [ rx_sh <-- h_rx_s @: rx_sh.value.:[7, 1] ]
      ]);
  let p_st_n = comb "p_st_n" p_st in
  Always.(
    compile
      [ if_
          rx_brk
          [ p_st_n <-- p_data ]
          [ when_
              b_vld
              [ switch
                  p_st
                  [ p_data, [ when_ (b ==: h_esc) [ p_st_n <-- p_op ] ]
                  ; ( p_op
                    , [ p_st_n <-- mux2 (op_ok &: ~:op_n0 &: (b <>: h_esc)) p_args p_data ]
                    )
                  ; ( p_args
                    , [ when_ args_done [ p_st_n <-- mux2 (op ==: h2c_wrmem) p_wrd p_data ]
                      ] )
                  ; ( p_wrd
                    , [ when_ (wr_lo_v.value &: (wr_left.value ==:. 1)) [ p_st_n <-- p_data ]
                      ] )
                  ]
              ]
          ]
      ]);
  let p_st_n = p_st_n.value in
  let data_byte =
    (b_vld &: ((p_st ==: p_data) &: (b <>: h_esc) |: ((p_st ==: p_op) &: (b ==: h_esc))))
    -- "data_byte"
  in
  let op_bad = (b_op &: (b <>: h_esc) &: ~:op_ok) -- "op_bad" in
  let sel_v_n = (sel_v.value |: do_sel) -- "sel_v_n" in
  let sel_n = mux2 do_sel b.:[1, 0] sel.value -- "sel_n" in
  (* stream data and host register strobes (combinational, the receiving blocks register them) *)
  let sel_oh = binary_to_onehot sel.value -- "sel_oh" in
  let rx_full =
    concat_lsb (List.init 4 ~f:(fun k -> slice rx_free ~w:3 k ==:. 0)) -- "rx_full"
  in
  let rx_wr = fill (data_byte &: sel_v.value) 4 &: sel_oh in
  (* memory write pending (one word) *)
  let h_we = wr_pend.value in
  let h_written = h_gnt &: h_we in
  let wr_lost = (wr_word &: wr_pend.value &: ~:h_written) -- "wr_lost" in
  Always.(
    compile
      [ p_st_r <-- p_st_n
      ; sel_v <-- sel_v_n
      ; sel <-- sel_n
      ; when_
          b_op
          [ need
            <-- mux2
                  op_n2
                  (of_int ~width:2 2)
                  (mux2 op_n3 (of_int ~width:2 3) (of_int ~width:2 1))
          ; argi <-- zero 2
          ]
      ; when_ b_args [ argi <-- argi.value +:. 1 ]
      ; when_
          do_wrmem
          [ wr_addr <-- a1.:(0) @: a0; wr_left <-- ue b +:. 1; wr_lo_v <-- gnd ]
      ; when_
          b_wrd
          [ wr_lo_v <-- ~:(wr_lo_v.value)
          ; when_
              wr_lo_v.value
              [ wr_addr <-- wr_addr.value +:. 1; wr_left <-- wr_left.value -:. 1 ]
          ]
      ; rate <-- rate_n
      ; when_ (do_wrreg &: (a0 ==: hreg_slotmap) &: ~:busy_any) [ slotmap <-- a1 ]
      ; when_ (do_wrreg &: (a0 ==: hreg_filt)) [ filt <-- b @: a1 ]
      ; if_ wr_word [ wr_pend <-- vdd ] [ when_ h_written [ wr_pend <-- gnd ] ]
      ; pk
        <-- mux2 do_engop op_hi.:[2, 0] (mux2 (do_exec &: ~:ex_bad) (of_int ~width:3 6) (zero 3))
      ]);
  Always.(
    compile
      [ when_ b_op [ op_r <-- b ]
      ; when_ (b_args &: (argi.value ==:. 0)) [ a0_r <-- b ]
      ; when_ (b_args &: (argi.value ==:. 1)) [ a1_r <-- b ]
      ; (* a0 holds the low byte of a WRMEM word *)
        when_ (b_wrd &: ~:(wr_lo_v.value)) [ a0_r <-- b ]
      ; when_ wr_word [ wr_paddr <-- wr_addr.value; wr_pdata <-- b @: a0 ]
      ; pm <-- mux2 do_engop (m &: mux2 run_or_step ~:e_xm (ones 4)) ex_oh
      ]);
  (* engine pulses, one clock after the stop sample: 2 stop, 3 run, 4 step, 5 rst, 6 exec *)
  let pulse kind = fill (pk.value ==:. kind) 4 &: pm.value in
  (* ---------------- reply (RDMEM / RDREG / SYNC), one RDMEM word buffered ---------------- *)
  let rp_code =
    mux2 rp_kind.value.:(1) c2h_rdmem (mux2 rp_kind.value.:(0) c2h_rdreg c2h_sync)
    -- "rp_code"
  in
  let reg_rd = comb "reg_rd" (zero 16) in
  let read v = [ Always.(reg_rd <-- uresize v 16) ] in
  Always.(
    compile
      [ switch
          b
          [ hreg_id, read hreg_id_reset
          ; hreg_link, read rate.value
          ; hreg_slotmap, read slotmap.value
          ; hreg_sig, read i.sig_
          ; hreg_pins, read i.lvl
          ; hreg_est0, read e_stat.:[15, 0]
          ; hreg_est1, read e_stat.:[31, 16]
          ; hreg_est2, read e_stat.:[47, 32]
          ; hreg_est3, read e_stat.:[63, 48]
          ; hreg_feed, read i.fd_cfg
          ; hreg_faddr, read i.fd_ptr
          ; hreg_flen, read i.fd_len
          ; hreg_erxcfg, read i.erx_cfg
          ; hreg_erxb, read i.erx_b
          ; hreg_erxs, read i.erx_s
          ; hreg_erxst, read i.erx_st
          ]
      ]);
  let rp_new = (do_rdmem |: do_rdreg |: do_sync) -- "rp_new" in
  let rd_req =
    (~:(rp_have.value) &: ~:(rd_fl.value) &: (rd_left.value <>:. 0)) -- "rd_req"
  in
  let rd_gnt = (h_gnt &: ~:(wr_pend.value) &: rd_req) -- "rd_gnt" in
  (* ---------------- notices: pending flags, lowest code first ---------------- *)
  let fl_now = concat_msb [ i.e_trap; i.e_halt; i.e_ovr ] -- "fl_now" in
  let err =
    (rx_ferr
     |: (data_byte &: ~:(sel_v.value))
     |: op_bad
     |: wr_lost
     |: ex_bad
     |: rs_bad
     |: sm_bad
     |: i.fd_bad
     |: i.erx_bad)
    -- "err"
  in
  let nt_all = (nt.value |: (err @: (fl_now &: ~:(fl_prev.value)))) -- "nt_all" in
  let nt_low = (nt_all &: (~:nt_all +:. 1)) -- "nt_low" in
  let nt_code =
    List.fold
      (List.rev (List.range 0 13))
      ~init:(zero 4)
      ~f:(fun code k -> mux2 nt_all.:(k) (of_int ~width:4 k) code)
    -- "nt_code"
  in
  (* ---------------- stream scheduler ---------------- *)
  let wait_s = ~:(i.tx_empty) -- "wait_s" in
  let cur_oh = binary_to_onehot cur.value -- "cur_oh" in
  let sw_need =
    (~:(cur_v.value)
     |: ~:(any (wait_s &: cur_oh))
     |: (served.value.:(2) &: any (wait_s &: ~:cur_oh)))
    -- "sw_need"
  in
  (* round robin: first waiting engine above cur, else the lowest waiting *)
  let above =
    mux2 cur_v.value (wait_s &: ~:(sll cur_oh 1 -:. 1)) wait_s -- "above"
  in
  let pool = mux2 (any above) above wait_s -- "pool" in
  let nxt =
    let n = of_int ~width:2 in
    mux2 pool.:(0) (n 0) (mux2 pool.:(1) (n 1) (mux2 pool.:(2) (n 2) (n 3))) -- "nxt"
  in
  let ent = mux cur.value (List.init 4 ~f:(slice i.tx_rdata ~w:9)) -- "ent" in
  (* ---------------- transmitter ---------------- *)
  let tx_bm1 = bm1 tx_rt.value -- "tx_bm1" in
  let tx_ld = comb "tx_ld" gnd in
  let ld_b2 = comb "ld_b2" gnd in
  let take_rp = comb "take_rp" gnd in
  let take_nt = comb "take_nt" gnd in
  let take_st = comb "take_st" gnd in
  let sw_st = comb "sw_st" gnd in
  let tx_byte = comb "tx_byte" h_esc in
  let b2_n = comb "b2_n" h_esc in
  Always.(
    compile
      [ when_
          ~:(tx_busy.value)
          [ if_ b2v.value [ tx_ld <-- vdd; tx_byte <-- b2.value; ld_b2 <-- vdd ]
            @@ elif rp_new [ tx_ld <-- vdd; take_rp <-- vdd ]
            @@ elif
                 rp_act.value
                 [ when_
                     ((rp_hdr.value <>:. 0) |: rp_have.value)
                     [ tx_ld <-- vdd
                     ; take_rp <-- vdd
                     ; tx_byte
                       <-- mux2
                             (rp_hdr.value ==:. 2)
                             h_esc
                             (mux2
                                (rp_hdr.value ==:. 1)
                                rp_code
                                (mux2
                                   rp_hi.value
                                   rp_word.value.:[15, 8]
                                   rp_word.value.:[7, 0]))
                     ]
                 ]
            @@ elif
                 (any nt_all)
                 [ tx_ld <-- vdd
                 ; take_nt <-- vdd
                 ; b2_n <-- (c2h_ovr |: (zero 4 @: nt_code))
                 ]
                 [ when_
                     (any wait_s)
                     [ tx_ld <-- vdd
                     ; if_
                         sw_need
                         [ sw_st <-- vdd; b2_n <-- zero 6 @: nxt ]
                         [ take_st <-- vdd
                         ; if_
                             ent.:(8)
                             [ b2_n <-- (c2h_event |: (zero 2 @: ent.:[5, 0])) ]
                             [ when_
                                 (ent.:[7, 0] <>: h_esc)
                                 [ tx_byte <-- ent.:[7, 0] ]
                             ]
                         ]
                     ]
                 ]
          ]
      ]);
  let tx_ld = tx_ld.value in
  let take_rp = take_rp.value in
  let take_nt = take_nt.value in
  let take_st = take_st.value in
  let sw_st = sw_st.value in
  let b2_set =
    (take_nt |: sw_st |: (take_st &: (ent.:(8) |: (ent.:[7, 0] ==: h_esc)))) -- "b2_set"
  in
  let tx_bit = mux2 (tx_n.value ==:. 0) gnd tx_sh.value.:(0) -- "tx_bit" in
  let tx_txd = mux2 tx_ld gnd (mux2 tx_busy.value tx_bit vdd) -- "tx_txd" in
  (* data state or after an ESC (the next byte may be a literal), D080 *)
  let h_rdy_n =
    (((p_st_n ==: p_data) |: (p_st_n ==: p_op))
     &: sel_v_n
     &: mux sel_n (List.init 4 ~f:(fun k -> rx_free.:[(3 * k) + 2, (3 * k) + 1] ==:. 0)))
    -- "h_rdy_n"
  in
  let tx_bit_end = tx_q.value ==: tx_bm1 in
  Always.(
    compile
      [ h_tx <-- tx_txd
      ; h_rdy <-- h_rdy_n
      ; fl_prev <-- fl_now
      ; nt <-- (nt_all &: ~:(fill take_nt 13 &: nt_low))
      ; (* memory reads for RDMEM *)
        rd_fl <-- rd_gnt
      ; when_ rd_gnt [ rd_left <-- rd_left.value -:. 1 ]
      ; when_ rd_fl.value [ rp_have <-- vdd ]
      ; when_
          take_rp
          [ if_
              (rp_hdr.value <>:. 0)
              [ rp_hdr <-- rp_hdr.value -:. 1 ]
              [ rp_hi <-- ~:(rp_hi.value)
              ; when_
                  rp_hi.value
                  [ rp_have <-- gnd; when_ (rd_left.value ==:. 0) [ rp_act <-- gnd ] ]
              ]
          ]
      ; when_
          rp_new
          [ rp_act <-- vdd
          ; rp_hdr <-- mux2 take_rp (of_int ~width:2 1) (of_int ~width:2 2)
          ; rp_hi <-- gnd
          ; rp_have <-- ~:do_rdmem
          ; rd_left <-- mux2 do_rdmem (ue b +:. 1) (zero 9)
          ; rd_fl <-- gnd
          ]
      ; (* streams *)
        if_
          sw_st
          [ cur_v <-- vdd; cur <-- nxt; served <-- zero 3 ]
          [ when_ (take_st &: ~:(served.value.:(2))) [ served <-- served.value +:. 1 ] ]
      ; (* second byte of an escape sequence *)
        if_ ld_b2.value [ b2v <-- gnd ] [ when_ b2_set [ b2v <-- vdd ] ]
      ; (* UART transmit, 8N1, B clk per bit *)
        if_
          tx_ld
          [ tx_busy <-- vdd; tx_n <-- zero 4; tx_q <-- one 4; tx_rt <-- rate_n ]
          [ when_
              tx_busy.value
              [ if_
                  tx_bit_end
                  [ tx_q <-- zero 4
                  ; when_ (tx_n.value ==:. 9) [ tx_busy <-- gnd ]
                  ; tx_n <-- tx_n.value +:. 1
                  ]
                  [ tx_q <-- tx_q.value +:. 1 ]
              ]
          ]
      ]);
  Always.(
    compile
      [ if_
          tx_ld
          [ tx_sh <-- vdd @: tx_byte.value ]
          [ when_
              (tx_busy.value &: tx_bit_end &: (tx_n.value <>:. 0))
              [ tx_sh <-- vdd @: tx_sh.value.:[8, 1] ]
          ]
      ; when_ b2_set [ b2 <-- b2_n.value ]
      ; if_
          rp_new
          [ rp_kind <-- do_rdmem @: do_rdreg
          ; rp_word <-- mux2 do_sync hreg_id_reset reg_rd.value
          ; rd_addr <-- a1.:(0) @: a0
          ]
          [ when_ rd_gnt [ rd_addr <-- rd_addr.value +:. 1 ]
          ; when_ rd_fl.value [ rp_word <-- i.mem_rdata ]
          ]
      ]);
  let wr_hit reg = a0 ==: reg in
  { h_tx = h_tx.value
  ; h_rdy = h_rdy.value
  ; rx_wr
  ; rx_wdata = b
  ; rx_ovf = rx_wr &: rx_full
  ; tx_rd = fill take_st 4 &: cur_oh
  ; e_run = pulse 3
  ; e_stop = pulse 2
  ; e_step = pulse 4
  ; e_rst = pulse 5
  ; e_exec = pulse 6
  ; exec_word = b @: a0 (* unchanged until the next byte's first data sample *)
  ; e_clr = fill (do_wrreg &: wr_hit hreg_eclr) 8 &: a1
  ; slotmap = slotmap.value
  ; filt = filt.value
  ; pad_we =
      do_wrreg &: (a0.:[7, 4] ==: hreg_pad_uo.:[7, 4]) &: (a0.:[3, 1] <>:. 0b010)
  ; pad_idx = a0.:[3, 0]
  ; pad_wdata = a1.:[6, 0]
  ; sig_we = do_wrreg &: wr_hit hreg_sig
  ; sig_wdata = a1
  ; h_req = wr_pend.value |: rd_req
  ; h_we
  ; h_addr = mux2 wr_pend.value wr_paddr.value rd_addr.value
  ; h_wdata = wr_pdata.value
  ; fd_we =
      fill do_wrreg 3
      &: concat_msb [ wr_hit hreg_flen; wr_hit hreg_faddr; wr_hit hreg_feed ]
  ; fd_wdata = b @: a1
  ; erx_we =
      fill do_wrreg 4
      &: concat_msb
           [ wr_hit hreg_erxcmd; wr_hit hreg_erxs; wr_hit hreg_erxb; wr_hit hreg_erxcfg ]
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_link" create
;;
