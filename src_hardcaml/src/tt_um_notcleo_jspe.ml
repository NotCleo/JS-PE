(* Translation of src/tt_um_notcleo_jspe.v: the chip top with the Tiny Tapeout pin interface.
   The generate loop g_eng[e] is Array.init; its instances are named g_eng_<e>_u_rx / u_tx / u_eng. Blocks that feed
   each other are declared as wires first, as in the source. [mem] selects the memory of jspe_mem
   (`ifdef JSPE_MEM_FLOP in the source). *)
open Base
open Hardcaml
open Signal
open Jspe_util
module Rx_fifo = Jspe_fifo.W8
module Tx_fifo = Jspe_fifo.W9

module I = struct
  type 'a t =
    { ui_in : 'a [@bits 8]
    ; uio_in : 'a [@bits 8]
    ; ena : 'a
    ; clk : 'a
    ; rst_n : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { uo_out : 'a [@bits 8]
    ; uio_out : 'a [@bits 8]
    ; uio_oe : 'a [@bits 8]
    }
  [@@deriving sexp_of, hardcaml]
end

let name = "tt_um_notcleo_jspe"

let create ?mem scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let clk = i.clk in
  let rst_s =
    reg_fb (no_reset clk) ~width:2 ~f:(fun rst_s -> rst_s.:(0) @: i.rst_n) -- "rst_s"
  in
  let rst_i = rst_s.:(1) -- "rst_i" in
  (* outputs of the blocks *)
  let pins = Jspe_pins.O.Of_signal.wires () in
  let link = Jspe_link.O.Of_signal.wires () in
  let erx = Jspe_eth_rx.O.Of_signal.wires () in
  let feed = Jspe_feed.O.Of_signal.wires () in
  let arb = Jspe_arb.O.Of_signal.wires () in
  let engines = Array.init 4 ~f:(fun _ -> Jspe_engine.O.Of_signal.wires ()) in
  let rx_fifos = Array.init 4 ~f:(fun _ -> Rx_fifo.O.Of_signal.wires ()) in
  let tx_fifos = Array.init 4 ~f:(fun _ -> Tx_fifo.O.Of_signal.wires ()) in
  (* engine or FIFO e at the low-first slice *)
  let bus array name ~f = concat_lsb (List.map (Array.to_list array) ~f) -- name in
  let lvl_raw = pins.lvl_raw -- "lvl_raw" in
  let mem_rdata = wire 16 -- "mem_rdata" in
  let sig_ = wire 8 -- "sig" in
  let lfsr = wire 32 -- "lfsr" in
  (* host leg of the arbiter: link > RX > feeder (D249, D422); f_req implies neither of the others *)
  let l_hreq = link.h_req -- "l_hreq" in
  let x_req = erx.req -- "x_req" in
  let f_req = feed.req -- "f_req" in
  let h_gnt = arb.h_gnt -- "h_gnt" in
  let x_sel = (x_req &: ~:l_hreq) -- "x_sel" in
  let h_req = (l_hreq |: x_req |: f_req) -- "h_req" in
  let h_addr = mux2 f_req feed.ptr (mux2 x_sel erx.addr link.h_addr) -- "h_addr" in
  let h_we = mux2 x_sel erx.x_we link.h_we -- "h_we" in
  let h_wdata = mux2 x_sel erx.x_wdata link.h_wdata -- "h_wdata" in
  let rx_wdata = mux2 (any feed.wr) feed.wbyte link.rx_wdata -- "rx_wdata" in
  let eng_rst = (fill ~:rst_i 4 |: link.e_rst) -- "eng_rst" in
  let rx_full = bus rx_fifos "rx_full" ~f:(fun o -> o.full) in
  Jspe_pins.O.Of_signal.(
    pins
    <== Jspe_pins.hierarchical
          ~instance:"u_pins"
          scope
          { clk
          ; rst_n = rst_i
          ; ui_in = i.ui_in
          ; uio_in = i.uio_in
          ; filt = link.filt
          ; e_val = bus engines "e_val" ~f:(fun o -> o.val_)
          ; e_oe = bus engines "e_oe" ~f:(fun o -> o.oe)
          ; pad_we = link.pad_we
          ; pad_idx = link.pad_idx
          ; pad_wdata = link.pad_wdata
          ; h_tx = link.h_tx
          ; h_rdy = link.h_rdy
          });
  Jspe_link.O.Of_signal.(
    link
    <== Jspe_link.hierarchical
          ~instance:"u_link"
          scope
          { clk
          ; rst_n = rst_i
          ; h_rx_s = lvl_raw.:(3)
          ; rx_free = bus rx_fifos "rx_free" ~f:(fun o -> o.free)
          ; tx_rdata = bus tx_fifos "tx_rdata" ~f:(fun o -> o.rdata)
          ; tx_empty = bus tx_fifos "tx_empty" ~f:(fun o -> o.empty)
          ; e_stat = bus engines "e_stat" ~f:(fun o -> o.stat)
          ; e_ovr = bus engines "e_ovr" ~f:(fun o -> o.ovr)
          ; e_halt = bus engines "e_halt" ~f:(fun o -> o.halted)
          ; e_trap = bus engines "e_trap" ~f:(fun o -> o.trap)
          ; e_xm = bus engines "e_xm" ~f:(fun o -> o.xm)
          ; sig_
          ; lvl = lvl_raw
          ; h_gnt = h_gnt &: l_hreq
          ; mem_rdata
          ; fd_cfg = feed.cfg
          ; fd_ptr = feed.ptr
          ; fd_len = feed.len
          ; fd_bad = feed.bad
          ; erx_cfg = erx.cfg
          ; erx_b = erx.rxb
          ; erx_s = erx.slots
          ; erx_st = erx.st
          ; erx_bad = erx.bad
          });
  let smp =
    Jspe_eth_smp.hierarchical ~instance:"u_esmp" scope { clk; d = i.uio_in.:(2) }
  in
  Jspe_eth_rx.O.Of_signal.(
    erx
    <== Jspe_eth_rx.hierarchical
          ~instance:"u_erx"
          scope
          { clk
          ; rst_n = rst_i
          ; we = link.erx_we
          ; wdata = link.fd_wdata
          ; s_neg = smp.s_neg
          ; s_pos = lvl_raw.:(10)
          ; lp = pins.uio_out.:(0) &: pins.uio_oe.:(0)
          ; gnt = h_gnt &: x_sel
          ; mem_rdata
          });
  Jspe_feed.O.Of_signal.(
    feed
    <== Jspe_feed.hierarchical
          ~instance:"u_feed"
          scope
          { clk
          ; rst_n = rst_i
          ; we = link.fd_we
          ; wdata = link.fd_wdata
          ; l_req = l_hreq |: x_req
          ; gnt = h_gnt
          ; mem_rdata
          ; rx_full
          ; l_wr = any link.rx_wr
          });
  for e = 0 to 3 do
    let instance s = Printf.sprintf "g_eng_%d_%s" e s in
    let eng = engines.(e) in
    let rx = rx_fifos.(e) in
    let tx = tx_fifos.(e) in
    Rx_fifo.O.Of_signal.(
      rx
      <== Rx_fifo.hierarchical
            ~instance:(instance "u_rx")
            scope
            { clk
            ; wr = link.rx_wr.:(e) |: feed.wr.:(e)
            ; wdata = rx_wdata
            ; rd = eng.rx_rd
            ; flush = eng_rst.:(e)
            });
    Tx_fifo.O.Of_signal.(
      tx
      <== Tx_fifo.hierarchical
            ~instance:(instance "u_tx")
            scope
            { clk
            ; wr = eng.tx_wr
            ; wdata = eng.tx_wdata
            ; rd = link.tx_rd.:(e)
            ; flush = eng_rst.:(e)
            });
    Jspe_engine.O.Of_signal.(
      eng
      <== Jspe_engine.hierarchical
            ~instance:(instance "u_eng")
            scope
            { clk
            ; rst = eng_rst.:(e)
            ; run = link.e_run.:(e)
            ; stop = link.e_stop.:(e)
            ; step = link.e_step.:(e)
            ; exec = link.e_exec.:(e)
            ; exec_word = link.exec_word
            ; lvl = pins.lvl
            ; sig_
            ; gnt = arb.e_gnt.:(e)
            ; mem_rdata
            ; rx_rdata = rx.rdata
            ; rx_empty = rx.empty
            ; rx_ovf = link.rx_ovf.:(e)
            ; tx_full = tx.full
            ; tx_empty = tx.empty
            ; lfsr
            ; clr_ovr = link.e_clr.:(e)
            ; clr_ht = link.e_clr.:(4 + e)
            })
  done;
  Jspe_arb.O.Of_signal.(
    arb
    <== Jspe_arb.hierarchical
          ~instance:"u_arb"
          scope
          { clk
          ; rst_n = rst_i
          ; slotmap = link.slotmap
          ; e_req = bus engines "e_req" ~f:(fun o -> o.req)
          ; e_we = bus engines "e_we" ~f:(fun o -> o.we)
          ; e_addr = bus engines "e_addr" ~f:(fun o -> o.addr)
          ; e_wdata = bus engines "e_wdata" ~f:(fun o -> o.wdata)
          ; h_req
          ; h_we
          ; h_addr
          ; h_wdata
          });
  let memory =
    Jspe_mem.hierarchical
      ~instance:"u_mem"
      ?mem
      scope
      { clk; en = arb.mem_en; we = arb.mem_we; addr = arb.mem_addr; wdata = arb.mem_wdata }
  in
  mem_rdata <== memory.rdata;
  let flags =
    Jspe_sig.hierarchical
      ~instance:"u_sig"
      scope
      { clk
      ; rst_n = rst_i
      ; e_set = bus engines "e_sig_set" ~f:(fun o -> o.sig_set) |: uresize feed.set 32
      ; e_clr = bus engines "e_sig_clr" ~f:(fun o -> o.sig_clr) |: uresize erx.sig_clr 32
      ; x_set = erx.sig_set
      ; sig_we = link.sig_we
      ; sig_wdata = link.sig_wdata
      }
  in
  sig_ <== flags.sig_;
  let shared_lfsr =
    Jspe_lfsr.hierarchical
      ~instance:"u_lfsr"
      scope
      { clk
      ; rst_n = rst_i
      ; e_step = bus engines "e_lf_step" ~f:(fun o -> o.lf_step)
      ; e_bit = bus engines "e_lf_bit" ~f:(fun o -> o.lf_bit)
      ; e_we = bus engines "e_lf_we" ~f:(fun o -> o.lf_we)
      ; e_idx = bus engines "e_lf_idx" ~f:(fun o -> o.lf_idx)
      ; e_wdata = bus engines "e_lf_wdata" ~f:(fun o -> o.lf_wdata)
      }
  in
  lfsr <== shared_lfsr.lfsr;
  { uo_out = pins.uo_out; uio_out = pins.uio_out; uio_oe = pins.uio_oe }
;;
