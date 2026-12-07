# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Family 11 (docs/spec/programs/f11_design.md), RTL == ISS every clock. Y4 HX711 reader <-> emulator.
# Not run with GATES=yes (program-only).

import cocotb

from test_extras import img, start, expect, clean, GL                 # noqa: E402 (sets sys.path)
import f11_layers as fl                                              # noqa: E402


def wire_cross(t, c):
    return 0x80 | (c.uo >> 6 & 1) << 5 | (c.uo >> 7 & 1) << 6, 0xFF   # uo_out[6] -> ui_in[5], uo_out[7] -> ui_in[6]


@cocotb.test(skip=GL)
async def test_y4_hx711(dut):
    b = await start(dut, 1104, img(("hx711", {}), ("hx711_dev", {})), wire_cross)
    b.send(1, fl.hx_emu_bytes(-123456))
    b.send(0, fl.hx_read("B", 32))
    got = await expect(b, 0, 4)
    assert fl.hx_value(got) == -123456 and got[3] == ("ev", 1), got
    assert await expect(b, 1, 1) == [26]
    b.send(0, fl.HX_DOWN)
    assert (await expect(b, 0, 5))[4] == ("ev", 3)
    b.send(1, fl.hx_emu_bytes(99))                                    # discarded: the part is powered down
    assert (await expect(b, 1, 2))[1] == ("ev", 1)
    b.send(1, fl.hx_emu_bytes(0x654321))
    b.send(0, fl.hx_read())
    got = (await expect(b, 0, 9))[5:]
    assert fl.hx_value(got) == 0x654321, got
    clean(b)
