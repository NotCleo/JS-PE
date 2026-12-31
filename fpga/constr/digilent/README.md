# Board constraint files from Digilent

`Arty-A7-100-Master.xdc` and `Nexys-Video-Master.xdc` are the official master constraint files, copied unchanged from the public repository `Digilent/digilent-xdc`. Copyright (c) 2017 Digilent, MIT licence: [LICENSE.txt](LICENSE.txt).

They are here only as the reference: `fpga/tools/check_pins.py` compares every pin and I/O standard of [arty.xdc](../arty.xdc) and [nexys_video.xdc](../nexys_video.xdc) with them. The builds do not read them.
