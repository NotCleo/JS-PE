import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))
import margin as mg                                               # noqa: E402

B = 16


@pytest.mark.parametrize("s,err,ok", [(8, 0.0, True), (8, 5.5, True), (8, 6.0, False), (8, -4.0, True),
                                      (8, -4.5, False), (15, 0.0, True), (3, 3.0, False)])
def test_uart_point_on_both_sides_of_the_boundary(s, err, ok):
    assert mg.uart_point(B, s, err) is ok
    lo, hi = mg.derived(B, err)
    assert (lo <= s <= hi) is ok


def test_predicted_region_uses_the_assembler_bounds():
    b0, arm = mg.uart_bounds(B)
    assert (b0, arm) == (5, 1)
    assert mg.predicted(B, 8, 0.0, b0, arm) and not mg.predicted(B, 4, 0.0, b0, arm)
    assert not mg.predicted(B, 8, 0.0, b0, 12)                    # a later start guard would cut the top


def test_span_and_tolerance():
    assert mg.span([3, 4, 5, 9]) == "3-5, 9" and mg.span([]) == "none"
    assert mg.tolerance({-2.0: True, -1.0: False, 0.0: True, 1.0: True, 2.0: False}) == (0.0, 1.0)


@pytest.mark.parametrize("period,lead,ok", [(25, 12, True), (10, 7, True), (9, 7, False), (14, 6, False)])
def test_spi_point_on_both_sides_of_the_boundary(period, lead, ok):
    assert mg.spi_point(period, lead) is ok and mg.spi_derived(period, lead) is ok
    assert mg.spi_predicted(period, lead) is (ok and period >= 14)
