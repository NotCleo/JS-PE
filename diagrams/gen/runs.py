# CI run ids cited by the diagrams; same ids as the docs on main. The final stamp pass moves docs and these together.
GDS_SIGNOFF = "49389605957"   # gds, Gate 2 sign-off netlist, src = tag rtl-freeze (VERIFICATION.md 4, SDF_SIM.md, NETLIST_EQUIV.md)
GDS_GL = "50574104214"        # gds on main, gl_test 191/191 (VERIFICATION.md 8)
GDS_GL_SHA = "7d1918a"
SDF = "49666909540"           # sdf, slow corner on the Gate 2 netlist (SDF_SIM.md)
NETEQ = "49625708540"         # neteq, Gate 2 netlist = RTL (NETLIST_EQUIV.md)
FULL = "48608906344"          # full.yaml: slow pytest, RND1/RND2, engine lockstep, GL seeds (VERIFICATION.md 2)
MUTATE = "50354262902"        # verify with mutants ticked (MUTATION.md)
POWER = "49619252415"         # power, activity-based power on the Gate 2 netlist (POWER.md)
USBIP = "48482964318"         # interop, Linux kernel attaches usb_ls.s over USB/IP, ISS (INTEROP.md)
ARP = "49995903953"           # interop, Linux ARP over tap0 against the RTL (INTEROP.md)
TEST = "50590445576"          # test on main f3e8061: 191 system tests at RTL, 15 trial tests (FLEXIBILITY_TRIAL.md)
VERIFY = "50590445578"        # verify on main f3e8061: 4 062 ISS/toolchain tests, 232 formal properties (FLEXIBILITY_TRIAL.md)
