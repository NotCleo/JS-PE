# CI run ids cited by the diagrams; same ids as the docs on main. The final stamp pass moves docs and these together.
GDS_SIGNOFF = "49389605957"   # gds of 15 December: the layout files the sdf, neteq and power runs read (docs/24_misc.md); same netlist as GDS_GL
GDS_GL = "52238805297"        # final gds run: layout, timing, precheck, gl_test 193/193 (08_verification.md 4 and 8)
GDS_GL_SHA = "68f2f6f"
SDF = "52238810741"           # sdf, slow corner (08_verification.md 13)
NETEQ = "52238815277"         # neteq, netlist = RTL (08_verification.md 12)
FULL = "52247960300"          # full.yaml: slow pytest, RND1/RND2, engine lockstep, GL seeds (08_verification.md 2)
MUTATE = "52238849266"        # verify with mutants ticked (08_verification.md 11)
POWER = "52238820059"         # power, activity-based power (15_power.md)
USBIP = "52238834492"         # interop, Linux kernel attaches usb_ls.s over USB/IP, ISS (08_verification.md 15)
ARP = "52238834492"           # interop, Linux ARP over tap0 against the RTL (08_verification.md 15)
TEST = "52238829528"          # test: 193 system tests at RTL, 15 trial tests (05_protocols.md)
VERIFY = "52781676730"        # verify: 4 245 ISS/toolchain tests, 232 formal properties (05_protocols.md)
