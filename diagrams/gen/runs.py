# CI run ids cited by the diagrams; same ids as the docs on main. The final stamp pass moves docs and these together.
GDS_SIGNOFF = "49389605957"   # gds of 15 December: the layout files the sdf, neteq and power runs read (docs/24_misc.md); same netlist as GDS_GL
GDS_GL = "52278803811"        # gds run of the tag submission-v2, the final layout: layout, timing, precheck, its own gl_test 193/193 (08_verification.md 4 and 8)
GDS_GL_SHA = "98e6bea"
SDF = "52238810741"           # sdf, slow corner (08_verification.md 13)
NETEQ = "52238815277"         # neteq, netlist = RTL (08_verification.md 12)
FULL = "53146843151"          # full.yaml: slow pytest, RND1/RND2, engine lockstep, GL seeds (08_verification.md 2)
MUTATE = "52238849266"        # verify with mutants ticked (08_verification.md 11)
POWER = "52238820059"         # power, activity-based power (15_power.md)
USBIP = "53067001058"         # interop, Linux kernel attaches usb_ls.s over USB/IP, ISS (08_verification.md 15)
ARP = "53067001058"           # interop on main, Linux ARP and ping over tap0 against the RTL (08_verification.md 15)
TEST = "53067000979"          # test on main: 217 system tests at RTL, 15 trial tests, and the 2 of the Joybus demo (08_verification.md 2)
VERIFY = "52781676730"        # verify: 4 245 ISS/toolchain tests, 232 formal properties (05_protocols.md)
