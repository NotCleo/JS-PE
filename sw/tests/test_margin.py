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
    assert mg.span_step([3, 4, 5, 9], 1) == "3-5, 9" and mg.span_step([], 1) == "none"
    assert mg.tolerance({-2.0: True, -1.0: False, 0.0: True, 1.0: True, 2.0: False}) == (0.0, 1.0)
    assert mg.tolerance({0.0: False}) is None and mg.window(None, 1) == "none (fails at 0 %)"
    assert mg.window((-1.0, 2.0), 1) == "-1.0 .. +2.0 %"


@pytest.mark.parametrize("period,lead,ok", [(25, 12, True), (10, 7, True), (9, 7, False), (14, 6, False)])
def test_spi_point_on_both_sides_of_the_boundary(period, lead, ok):
    assert mg.spi_point(period, lead) is ok and mg.spi_derived(period, lead) is ok
    assert mg.spi_predicted(period, lead) is (ok and period >= 14)


@pytest.mark.parametrize("s,err,ok", [(70, -1.8, True), (70, 2.3, True), (86, 0.0, False)])
def test_can_point_holds_the_measured_window(s, err, ok):
    assert mg.can_point(s, err) is ok
    assert mg.can_derived(s, err)                                 # theory passes all three


def test_can_theory_ends_where_expected():
    assert mg.can_derived(70, -2.1) and mg.can_derived(70, 2.6)
    assert not mg.can_derived(70, -2.2) and not mg.can_derived(70, 2.7)


def test_can_assembler_bound_and_span():
    assert mg.can_bound() == 21
    assert mg.span_step([26, 29, 32, 50], 3) == "26-32, 50" and mg.span_step([], 3) == "none"
