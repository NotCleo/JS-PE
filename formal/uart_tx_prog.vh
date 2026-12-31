  // docs/spec/programs/uart_tx.s, -D BAUD=4545454, 50 MHz: written by scripts/formal_prog.py, do not edit
  localparam BIT = 11, N_PROG = 8, N_INIT = 7;
  function [15:0] prog_word(input [2:0] k);
    case (k)
      3'd0: prog_word = 16'h0003;
      3'd1: prog_word = 16'hD800;
      3'd2: prog_word = 16'hD530;
      3'd3: prog_word = 16'h0401;
      3'd4: prog_word = 16'h1411;
      3'd5: prog_word = 16'h0801;
      3'd6: prog_word = 16'hC77B;
      default: prog_word = 16'hC078;
    endcase
  endfunction
  function [15:0] init_word(input [2:0] k);
    case (k)
      3'd0: init_word = 16'hE00A;
      3'd1: init_word = 16'hD200;
      3'd2: init_word = 16'hE017;
      3'd3: init_word = 16'hFA00;
      3'd4: init_word = 16'hE000;
      3'd5: init_word = 16'hFA08;
      default: init_word = 16'h0800;
    endcase
  endfunction
