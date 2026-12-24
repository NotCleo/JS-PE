# CI run ids cited by the diagrams; same ids as the docs on main. The final stamp pass moves docs and these together.
GDS_SIGNOFF = "49389605957"   # gds, Gate 2 sign-off netlist, src = tag rtl-freeze (VERIFICATION.md 4, SDF_SIM.md, NETLIST_EQUIV.md)
GDS_GL = "50610213595"        # gds on main, gl_test 191/191 (VERIFICATION.md 8)
GDS_GL_SHA = "50c9b86"
SDF = "50610217136"           # sdf, slow corner on the Gate 2 netlist (SDF_SIM.md)
NETEQ = "50610219945"         # neteq, Gate 2 netlist = RTL (NETLIST_EQUIV.md)
FULL = "48608906344"          # full.yaml: slow pytest, RND1/RND2, engine lockstep, GL seeds (VERIFICATION.md 2)
MUTATE = "50354262902"        # verify with mutants ticked (MUTATION.md)
POWER = "50610223642"         # power, activity-based power on the Gate 2 netlist (POWER.md)
USBIP = "48482964318"         # interop, Linux kernel attaches usb_ls.s over USB/IP, ISS (INTEROP.md)
ARP = "49995903953"           # interop, Linux ARP over tap0 against the RTL (INTEROP.md)
TEST = "51509019979"          # test on branch applications 6b83d65: 193 system tests at RTL, 15 trial tests (FLEXIBILITY_TRIAL.md)
VERIFY = "51509019978"        # verify on branch applications 6b83d65: 4 085 ISS/toolchain tests, 232 formal properties (FLEXIBILITY_TRIAL.md)
