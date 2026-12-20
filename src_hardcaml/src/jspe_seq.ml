(* Translation of src/jspe_seq.v: engine sequencer, IR / PF / HR, fetch and prefetch, jump folding, guards,
   event flags, watchers, micro-loop, host control.
   ir, pf, hr are not reset but hold while rst = 1 (they sit in the else branch of the source), hence the
   when_ (~:rst) around the block. The for loop over the 10 event flags is List.init. Only fp has a reset value
   other than 0 (1). *)
open Base
open Hardcaml
open Signal
open Jspe_isa
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; rst : 'a
    ; run_p : 'a
    ; stop_p : 'a
    ; step_p : 'a
    ; exec_p : 'a
    ; exec_word : 'a [@bits 16]
    ; clr_ovr : 'a
    ; clr_ht : 'a
    ; rx_ovf : 'a
    ; lv : 'a [@bits 4]
    ; rise : 'a [@bits 4]
    ; fall : 'a [@bits 4]
    ; tick : 'a
    ; tock : 'a
    ; t_start : 'a
    ; mis : 'a
    ; hrx : 'a
    ; htx : 'a
    ; fb : 'a
    ; fpar : 'a
    ; frun : 'a
    ; fw : 'a
    ; loop_end : 'a
    ; z_n : 'a
    ; cy_n : 'a
    ; flag_we : 'a
    ; opb : 'a [@bits 16]
    ; wr_en : 'a
    ; wr_reg : 'a [@bits 3]
    ; wr_data : 'a [@bits 9]
    ; maddr : 'a [@bits 9]
    ; gnt : 'a
    ; mem_rdata : 'a [@bits 16]
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { ir : 'a [@bits 16]
    ; fire : 'a
    ; ld_done : 'a
    ; st_done : 'a
    ; req : 'a
    ; we : 'a
    ; addr : 'a [@bits 9]
    ; pc : 'a [@bits 9]
    ; l : 'a [@bits 9]
    ; cy : 'a
    ; run : 'a
    ; waiting : 'a
    ; ovr : 'a
    ; halted : 'a
    ; trap : 'a
    ; xm : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let spec = clear_high ~clk:i.clk i.rst in
  let spec_nr = no_reset i.clk in
  let reg_nr = reg_var scope spec_nr in
  let reg_r = reg_var scope spec in
  let ir_r = reg_nr ~width:16 "ir" in
  let hr = reg_nr ~width:16 "hr" in
  let pf_r = reg_nr ~width:16 "pf" in
  let pc_r = reg_r ~width:9 "pc" in
  let l = reg_r ~width:9 "l" in
  let fp_r = reg_var scope (clear_to spec ~width:9 1) ~width:9 "fp" in
  let wv0 = reg_r ~width:9 "wv0" in
  let wv1 = reg_r ~width:9 "wv1" in
  let cc0_r = reg_r ~width:14 "cc0" in
  let cc1_r = reg_r ~width:14 "cc1" in
  let f_r = reg_r ~width:10 "f" in
  let d_r = reg_r ~width:10 "d" in
  let wen = reg_r ~width:2 "wen" in
  let wprev = reg_r ~width:2 "wprev" in
  let cy = reg_r ~width:1 "cy" in
  let run = reg_r ~width:1 "run" in
  let waiting = reg_r ~width:1 "waiting" in
  let ovr = reg_r ~width:1 "ovr" in
  let halted = reg_r ~width:1 "halted" in
  let trap = reg_r ~width:1 "trap" in
  let xm_r = reg_r ~width:1 "xm" in
  let irv_r = reg_r ~width:1 "irv" in
  let hrv_r = reg_r ~width:1 "hrv" in
  let pfv_r = reg_r ~width:1 "pfv" in
  let stepm = reg_r ~width:1 "stepm" in
  let fl_v = reg_r ~width:1 "fl_v" in
  let fl_ld = reg_r ~width:1 "fl_ld" in
  let mo_v = reg_r ~width:1 "mo_v" in
  let z = reg_r ~width:1 "z" in
  let ir = ir_r.value in
  let pf = pf_r.value in
  let pc = pc_r.value in
  let fp = fp_r.value in
  let cc0 = cc0_r.value in
  let cc1 = cc1_r.value in
  let f = f_r.value in
  let d = d_r.value in
  let xm = xm_r.value in
  let irv = irv_r.value in
  let hrv = hrv_r.value in
  let pfv = pfv_r.value in
  let { I.hrx; htx; loop_end; lv; gnt; _ } = i in
  let rst = i.rst in
  (* ---------------- decode *)
  let f_e = ~:(ir.:(15)) -- "f_e" in
  let f_jp = (ir.:[15, 14] ==:. 2) -- "f_jp" in
  let f_jf = (ir.:[15, 12] ==:. 0xC) -- "f_jf" in
  let f_gm = (ir.:[15, 12] ==:. 0xD) -- "f_gm" in
  let f_rx = (ir.:[15, 12] ==:. 0xF) -- "f_rx" in
  let sub = ir.:[11, 10] -- "sub" in
  let gk = ir.:[9, 7] -- "gk" in
  let gn = ir.:[6, 4] -- "gn" in
  let undef_jf = ((ir.:[11, 8] >: cond_mis) |: (ir.:[11, 7] ==:. 1)) -- "undef_jf" in
  let undef_gm =
    ((sub ==:. 1)
     &: gk.:(2)
     |: ((sub ==:. 2)
         &: ((gk ==:. 0)
             &: (gn ==:. 7)
             |: (gk ==:. 4)
             |: ((gk ==:. 5) &: gn.:(2))
             |: (gk.:[2, 1] ==:. 3))))
    -- "undef_gm"
  in
  let undef_rx =
    ((sub ==:. 0)
     &: ((ir.:[9, 6] ==:. 3) |: (ir.:[9, 6] >: alu_rrc))
     |: ((ir.:[11, 9] ==:. 4) &: ir.:(0))
     |: ((ir.:[11, 8] ==:. 0xA) &: (ir.:[7, 3] ==: creg_sig))
     |: (sub ==:. 3))
    -- "undef_rx"
  in
  let undef =
    (f_jf &: undef_jf |: (f_gm &: undef_gm) |: (f_rx &: undef_rx)) -- "undef"
  in
  let is_mem = (f_rx &: (ir.:[11, 9] ==:. 4)) -- "is_mem" in
  let is_st = ir.:(8) -- "is_st" in
  let is_jmpa = (f_rx &: (ir.:[11, 9] ==:. 2)) -- "is_jmpa" in
  let is_call = (f_rx &: (ir.:[11, 9] ==:. 3)) -- "is_call" in
  let is_wcfg = (f_rx &: (ir.:[11, 8] ==:. 0xA)) -- "is_wcfg" in
  let is_ret = matches ir ~mask:i_ret_mask ~value:i_ret_val -- "is_ret" in
  let is_halt = matches ir ~mask:i_halt_mask ~value:i_halt_val -- "is_halt" in
  let is_ovclr = matches ir ~mask:i_ovclr_mask ~value:i_ovclr_val -- "is_ovclr" in
  let is_watch = matches ir ~mask:i_watch_mask ~value:i_watch_val -- "is_watch" in
  (* push, pushh, evt *)
  let is_txw = (f_gm &: ((sub ==:. 1) &: ~:(ir.:(8)) |: (sub ==:. 3))) -- "is_txw" in
  let is_pull = (f_gm &: (sub ==:. 1) &: ir.:(8)) -- "is_pull" in
  (* ---------------- events, condition cells, watchers *)
  let live = concat_msb [ i.tock; i.tick; i.fall; i.rise ] -- "live" in
  let ccv = concat_msb [ hrx; i.mis; i.tock; i.tick; i.fall; i.rise; lv ] -- "ccv" in
  (* cc[8 + {ccv[cc[7:4]], ccv[cc[3:0]]}] *)
  let cell cc =
    bit_at cc.:[11, 8] (bit_at ccv cc.:[7, 4] @: bit_at ccv cc.:[3, 0])
  in
  let cv0 = cell cc0 -- "cv0" in
  let cv1 = cell cc1 -- "cv1" in
  let wrun = (run.value &: ~:xm &: ~:rst) -- "wrun" in
  let wf0 =
    (wrun &: wen.value.:(0) &: (cc0.:(13) ^: cc0.:(12)) &: cv0 &: ~:(wprev.value.:(0)))
    -- "wf0"
  in
  let wf1 =
    (wrun
     &: wen.value.:(1)
     &: (cc1.:(13) ^: cc1.:(12))
     &: cv1
     &: ~:(wprev.value.:(1))
     &: ~:wf0)
    -- "wf1"
  in
  let wf = (wf0 |: wf1) -- "wf" in
  let wcall = mux2 wf0 cc0.:(13) cc1.:(13) -- "wcall" in
  let wabort = (wf &: ~:wcall) -- "wabort" in
  (* ---------------- guard *)
  let g = mux2 (f_e |: f_jp |: f_gm) ir.:[3, 0] g_always -- "g" in
  let evt = (live |: f) -- "evt" in
  let gev_v = (g.:(3) |: (g ==: g_tick) |: (g ==: g_tock)) -- "gev_v" in
  let gev =
    mux2
      g.:(3)
      (gnd @: g.:[2, 0])
      (mux2 (g ==: g_tick) (of_int ~width:4 8) (of_int ~width:4 9))
    -- "gev"
  in
  (* gev is 0 .. 9 *)
  let at_gev v = bit_at v gev in
  let gok = wire_var scope ~default:(at_gev evt) "gok" in
  Always.(
    compile
      [ switch
          g
          [ g_always, [ gok <-- vdd ]
          ; g_hrx, [ gok <-- hrx ]
          ; g_htx, [ gok <-- htx ]
          ; g_c0, [ gok <-- cv0 ]
          ; g_c1, [ gok <-- cv1 ]
          ; g_never, [ gok <-- gnd ]
          ]
      ]);
  let gok = gok.value in
  let act = ((run.value |: xm) &: ~:rst) -- "act" in
  let arm = (act &: irv &: ~:wf &: ~:(mo_v.value)) -- "arm" in
  let trap_now = (arm &: undef) -- "trap_now" in
  let fire = arm &: ~:undef &: gok in
  let wait_now = (arm &: ~:undef &: ~:gok) -- "wait_now" in
  (* ---------------- jumps and micro-loop *)
  let jcond = wire_var scope ~default:i.mis "jcond" in
  Always.(
    compile
      [ switch
          ir.:[11, 8]
          [ cond_true, [ jcond <-- vdd ]
          ; cond_z, [ jcond <-- z.value ]
          ; cond_cy, [ jcond <-- cy.value ]
          ; cond_b, [ jcond <-- i.fb ]
          ; cond_par, [ jcond <-- i.fpar ]
          ; cond_run, [ jcond <-- i.frun ]
          ; cond_w, [ jcond <-- i.fw ]
          ; cond_hrx, [ jcond <-- hrx ]
          ; cond_htx, [ jcond <-- htx ]
          ; cond_c0, [ jcond <-- cv0 ]
          ; cond_c1, [ jcond <-- cv1 ]
          ; cond_ovr, [ jcond <-- ovr.value ]
          ]
      ]);
  let jrel =
    (f_jp
     &: (bit_at lv ir.:[12, 11] ==: ir.:(13))
     |: (f_jf &: (jcond.value ^: ir.:(7))))
    -- "jrel"
  in
  let jabs = (is_jmpa |: is_call |: is_ret) -- "jabs" in
  let jump = (fire &: (jrel |: jabs)) -- "jump" in
  let rr = ir.:[5, 4] -- "rr" in
  let loop = (fire &: f_e &: ~:xm &: (rr <>: loop_none)) -- "loop" in
  let head = (loop &: (rr ==: loop_head)) -- "head" in
  let tail = (loop &: (rr ==: loop_tail)) -- "tail" in
  let loop_adv =
    (loop
     &: ((rr ==: loop_rep)
         &: loop_end
         |: (head &: (loop_end ==: hrv))
         |: (tail &: loop_end)))
    -- "loop_adv"
  in
  let loop_redir =
    (head &: loop_end &: ~:hrv |: (tail &: ~:loop_end &: ~:hrv)) -- "loop_redir"
  in
  let loop_swap = ((head |: tail) &: ~:loop_end &: hrv) -- "loop_swap" in
  let head_first = (head &: ~:loop_end &: ~:hrv) -- "head_first" in
  (* PC + 1 + x: jump target, call link, head +1 / +2, tail -1 *)
  let rel = mux2 f_jp ir.:[10, 4] ir.:[6, 0] -- "rel" in
  let pcx =
    mux2
      f_e
      (mux2 rr.:(0) (of_int ~width:9 0x1FE) (uresize loop_end 9))
      (mux2 (f_jp |: f_jf) (sresize rel 9) (zero 9))
    -- "pcx"
  in
  let pcrel = (pc +: pcx +:. 1) -- "pcrel" in
  (* ---------------- memory instruction and arriving read *)
  let arr_v = (fl_v.value &: ~:rst) -- "arr_v" in
  let arr_f = (arr_v &: ~:(fl_ld.value)) -- "arr_f" in
  let mo_now = ((mo_v.value |: (fire &: is_mem)) &: ~:wf &: ~:rst) -- "mo_now" in
  let mem_req = (mo_now &: act &: ~:arr_v) -- "mem_req" in
  let ld_done = mo_now &: arr_v &: fl_ld.value in
  (* ---------------- next instruction *)
  let redir = (wf |: jump |: loop_redir) -- "redir" in
  let target =
    mux2
      wf0
      wv0.value
      (mux2 wf1 wv1.value (mux2 (jump &: jabs) (mux2 is_ret l.value ir.:[8, 0]) pcrel))
    -- "target"
  in
  let pf_jmp = matches pf ~mask:i_jmp_mask ~value:i_jmp_val -- "pf_jmp" in
  let pf_jmpa = matches pf ~mask:i_jmpa_mask ~value:i_jmpa_val -- "pf_jmpa" in
  let fold_pre =
    (act &: ~:xm &: pfv &: ~:arr_v &: (pf_jmp |: pf_jmpa) &: ~:redir) -- "fold_pre"
  in
  let ftarget =
    mux2 pf_jmp (fp +: sresize pf.:[6, 0] 9 +:. 1) pf.:[8, 0] -- "ftarget"
  in
  let fire_adv = (fire &: ~:is_mem &: ~:jump &: ~:loop) -- "fire_adv" in
  (* ---------------- request: never a function of gnt *)
  let adv_q = ((fire_adv |: loop_adv) &: ~:xm) -- "adv_q" in
  let other =
    (act &: ~:arr_v &: ~:mo_now &: ~:xm &: ~:redir &: ~:fold_pre) -- "other"
  in
  let req_ir = (other &: mux2 adv_q ~:pfv ~:irv) -- "req_ir" in
  let req_pf = (other &: ~:adv_q &: irv &: ~:pfv) -- "req_pf" in
  let req_red = (act &: redir &: ~:xm) -- "req_red" in
  let req_fld = (fold_pre &: ~:mo_now) -- "req_fld" in
  let req = mem_req |: req_red |: req_fld |: req_ir |: req_pf in
  let we = mem_req &: is_st in
  let addr =
    mux2
      mem_req
      i.maddr
      (mux2
         redir
         target
         (mux2 fold_pre ftarget (mux2 req_pf fp (mux2 adv_q fp pc))))
  in
  (* the grant: memory done, advance, prefetch state *)
  let gq = (req &: gnt) -- "gq" in
  let st_done = mem_req &: is_st &: gq in
  let mo_n = (mo_now &: ~:ld_done &: ~:st_done) -- "mo_n" in
  let fold = (fold_pre &: ~:mo_n) -- "fold" in
  let complete = (fire &: ~:is_mem |: ld_done |: st_done) -- "complete" in
  let advance = (fire_adv |: loop_adv |: ld_done |: st_done) -- "advance" in
  let adv = (advance &: ~:xm) -- "adv" in
  let adv_x = (advance &: xm) -- "adv_x" in
  let trapx = (trap_now &: xm) -- "trapx" in
  let take_pf = (adv &: pfv &: ~:fold) -- "take_pf" in
  let take_arr = (adv &: ~:pfv &: arr_f) -- "take_arr" in
  let irv_mid = (take_pf |: (irv &: ~:adv &: ~:adv_x &: ~:trapx)) -- "irv_mid" in
  let arr_ir = (arr_f &: ~:redir &: (take_arr |: ~:irv_mid)) -- "arr_ir" in
  let arr_pf = (arr_f &: ~:redir &: ~:take_arr &: irv_mid) -- "arr_pf" in
  let irv_n = (~:redir &: (irv_mid |: arr_f)) -- "irv_n" in
  let pfv_n = (~:redir &: (arr_pf |: (pfv &: ~:adv &: ~:fold))) -- "pfv_n" in
  (* EXEC: FP <- PC + 1 (PC after this clock), so the stopped program is refetched in order *)
  let fbase =
    mux2 redir target (mux2 fold ftarget (mux2 (i.exec_p &: ~:adv) pc fp)) -- "fbase"
  in
  let fp_n = (fbase +: uresize (redir |: adv |: i.exec_p) 9) -- "fp_n" in
  (* ---------------- event flags (ARCH 6) *)
  let fclr = (~:act |: wait_now |: wabort) -- "fclr" in
  let flags =
    List.init 10 ~f:(fun k ->
      let f_k = f.:(k) in
      let d_k = d.:(k) in
      let live_k = live.:(k) in
      let f_n = wire_var scope ~default:f_k (Printf.sprintf "f_n_%d" k) in
      let d_n = wire_var scope ~default:d_k (Printf.sprintf "d_n_%d" k) in
      Always.(
        compile
          [ if_
              (fire &: gev_v &: (gev ==:. k))
              [ f_n <-- (f_k &: live_k); d_n <-- gnd ]
              [ when_ live_k [ f_n <-- vdd; d_n <-- f_k ] ]
          ; when_
              (if k >= 8 then fclr |: i.t_start else fclr)
              [ f_n <-- gnd; d_n <-- gnd ]
          ]);
      f_n.value, d_n.value)
  in
  let f_n = concat_lsb (List.map flags ~f:fst) -- "f_n" in
  let d_n = concat_lsb (List.map flags ~f:snd) -- "d_n" in
  let ovr_set =
    (fire &: (gev_v &: at_gev d |: (is_txw &: ~:htx) |: (is_pull &: ~:hrx))) -- "ovr_set"
  in
  Always.(
    compile
      [ when_
          ~:rst
          [ (* instruction registers *)
            if_ loop_swap [ ir_r <-- hr.value ]
            @@ elif take_pf [ ir_r <-- pf ]
            @@ [ when_ arr_ir [ ir_r <-- i.mem_rdata ] ]
          ; when_ arr_pf [ pf_r <-- i.mem_rdata ]
          ; when_ (loop_swap |: head_first) [ hr <-- ir ]
          ; irv_r <-- irv_n
          ; pfv_r <-- pfv_n
          ; if_
              (redir |: (loop &: loop_end))
              [ hrv_r <-- gnd ]
              [ when_ head_first [ hrv_r <-- vdd ] ]
          ; if_ redir [ pc_r <-- target ]
            @@ elif loop_swap [ pc_r <-- pcrel ]
            @@ [ when_ adv [ pc_r <-- mux2 (pfv &: fold) ftarget fp ] ]
          ; when_ (redir |: adv |: fold |: i.exec_p) [ fp_r <-- fp_n ]
          ; if_ (wf &: wcall) [ l <-- pc ]
            @@ elif (fire &: is_call) [ l <-- pcrel ]
            @@ [ when_ (i.wr_en &: (i.wr_reg ==: reg_l)) [ l <-- i.wr_data ] ]
          ; (* memory *)
            fl_v <-- (gq &: ~:we)
          ; fl_ld <-- mem_req
          ; mo_v <-- mo_n
          ; (* control *)
            when_ (redir |: adv_x |: trapx) [ xm_r <-- gnd ]
          ; when_
              (trap_now |: (fire &: is_halt) |: (complete &: stepm.value &: ~:xm))
              [ run <-- gnd ]
          ; when_ (complete &: ~:xm |: trap_now) [ stepm <-- gnd ]
          ; when_ (fire &: is_halt) [ halted <-- vdd ]
          ; when_ trap_now [ trap <-- vdd ]
          ; waiting <-- wait_now
          ; when_ (fire &: is_watch) [ wen <-- ir.:[5, 4] ]
          ; wprev <-- cv1 @: cv0
          ; when_
              (fire &: is_wcfg)
              [ switch
                  ir.:[7, 3]
                  [ creg_cc0, [ cc0_r <-- i.opb.:[13, 0] ]
                  ; creg_cc1, [ cc1_r <-- i.opb.:[13, 0] ]
                  ; creg_wv0, [ wv0 <-- i.opb.:[8, 0] ]
                  ; creg_wv1, [ wv1 <-- i.opb.:[8, 0] ]
                  ]
              ]
          ; when_ i.flag_we [ z <-- i.z_n; cy <-- i.cy_n ]
          ; f_r <-- f_n
          ; d_r <-- d_n
          ; ovr
            <-- (i.rx_ovf
                 |: (~:(i.clr_ovr) &: (ovr.value &: ~:(fire &: is_ovclr) |: ovr_set)))
          ; (* host pulses, in the order of the ISS: stop, run, step, exec *)
            when_
              i.stop_p
              [ run <-- gnd
              ; stepm <-- gnd
              ; when_ xm [ xm_r <-- gnd; irv_r <-- gnd; mo_v <-- gnd; fl_v <-- gnd ]
              ]
          ; when_
              (i.run_p |: i.step_p)
              [ run <-- vdd; halted <-- gnd; stepm <-- i.step_p ]
          ; when_
              i.exec_p
              [ ir_r <-- i.exec_word
              ; irv_r <-- vdd
              ; xm_r <-- vdd
              ; pfv_r <-- gnd
              ; hrv_r <-- gnd
              ; fl_v <-- gnd
              ; mo_v <-- gnd
              ]
          ; when_ i.clr_ht [ halted <-- gnd; trap <-- gnd ]
          ]
      ]);
  { ir
  ; fire
  ; ld_done
  ; st_done
  ; req
  ; we
  ; addr
  ; pc
  ; l = l.value
  ; cy = cy.value
  ; run = run.value
  ; waiting = waiting.value
  ; ovr = ovr.value
  ; halted = halted.value
  ; trap = trap.value
  ; xm
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_seq" create
;;
