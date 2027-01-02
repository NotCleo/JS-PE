CLEO ON ONE NEXYS VIDEO, RUN OVER SSH

For a Linux machine with Vivado 2023.2 that has a Nexys Video on its USB, powered on.
Nobody has to be at the board: no switch, no button, no screen, no typing.

1. Unzip, and go into the folder (a path without spaces):

     unzip cleo-nexys-remote.zip
     cd cleo-nexys-remote

2. Run these two lines. Vivado may be in another place, for example /opt/Xilinx:

     source /tools/Xilinx/Vivado/2023.2/settings64.sh
     vivado -mode batch -nojournal -source run.tcl

3. Wait for the table at the end. Send back the file results.zip from this folder.

A connection that may drop: type "tmux" before step 2. "tmux attach" brings the screen back.

WHAT IT DOES
It checks the files, finds the one cable with an xc7a200t behind it, loads the design into the
FPGA and runs 13 demos: each one on its own, recorded, then all in a row three times, then
one of them over and over for 60 seconds. We expect 3 to 5 minutes. The design is gone when the board is
switched off; the memory on the board is not changed.

MORE THAN ONE BOARD
It then stops and lists the cables. Name the right one:

     vivado -mode batch -nojournal -source run.tcl -tclargs 210276XXXXXX

FILES
  run.tcl       the script
  cleo.bit      the design for the FPGA
  cleo.ltx      the names and places of the signals inside cleo.bit. Vivado needs it to find the
                two logic analyzers (ILA) and to name what they recorded. Without it the FPGA
                would run, but nothing could be recorded.
  SHA256SUMS    checksums, run.tcl looks at them first
  README.txt    this page

RESULTS
  results/results.txt       one line per demo and run: PASS, FAIL or SKIP, and why
  results/console.txt       all that the demos said
  results/vivado.log        Vivado's own messages
  results/demoNN_a.csv      what Cleo A did in demo NN; _b is Cleo B
           .vcd             the same for other programs
  results.zip               all of it; this is the file to send

Please write down whether a USB keyboard is plugged into the board.

SKIP is right for the keyboard (D9) and the microSD card (D11) when none is plugged in. FAIL is a
result too: send the file. Names of user, machine, network and cable are taken out of it.
A second run keeps the earlier results as results_old_1.

The script writes only into this folder. Vivado itself keeps settings in ~/.Xilinx and short-lived files
in /tmp, as always.
The last words of a run that could not go on are "CLEO: STOPPED:" and the reason.
