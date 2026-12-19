# Read-before-write lint, two former gaps: apull marked S defined after one shift; tock used through CC0 / CC1.
import pytest
from test_lint import LintError, run

APULL = "        li    R0, #0x0417\n        wcfg  SHCFG, R0\n"         # 8 bits, LSB first, apull
TIMER = "        li    R0, #20\n        mov   P, R0\n        tsync\n"


def cc(k, reg, guard, c=""):
    return (c + "        li    R0, #0x%x\n        wcfg  CC%d, R0\n" % (reg, k) + TIMER + guard)


@pytest.mark.parametrize("code", [
    APULL + "        shin\n        p0 <- out",                            # one bit shifted in, bit 0 never written
    cc(0, 0x0A0D, "        @c0 : p0 <- 1"),                              # A = tock, true when A is
    cc(1, 0x0CD0, "        @c1 : p0 <- 1"),                              # B = tock
    cc(0, 0x1A0D, "        watch #1\nl:      jmp   l"),                   # abort-mode watcher
])
def test_gap_caught(code):
    with pytest.raises(LintError):
        run("", code)


@pytest.mark.parametrize("code", [
    "        li    S, #0x55\n" + APULL + "        p0 <- out\n        p0 <- out",
    "        loop { shin }\n" + APULL + "        p0 <- out",
    cc(0, 0x0A0D, "        @c0 : p0 <- 1", "        li    R0, #5\n        mov   C, R0\n"),
    cc(0, 0x0C0D, "        @c0 : p0 <- 1"),                              # the table ignores A
    cc(0, 0x0A0C, "        @c0 : p0 <- 1\nl:      jmp   l"),                  # tick: no C
])
def test_gap_clean(code):
    run("", code)
