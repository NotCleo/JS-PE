"""Fixed seeds of the differential test, about a minute on 4 cores. More: diff_test.py."""
import os

import cleo_ref
import diff_test
import pytest

JOBS = min(12, os.cpu_count() or 1)


def test_model_imports_nothing_from_the_repository():
    src = open(cleo_ref.__file__).read()
    assert not [x for x in src.splitlines() if x.startswith(('import ', 'from '))]


@pytest.mark.parametrize('levels,n', [(['single'], 67), (['short', 'long', 'chip', 'link'], 3)])
def test_random_programs(levels, n):
    assert diff_test.sweep(levels, 0, n, JOBS) == []


def test_shipped_programs():
    names = ['uart_rx', 'spi_tgt', 'i2c_ctrl', 'can']
    assert diff_test.sweep(names, 0, 1, JOBS) == []


def test_a_planted_fault_is_found(monkeypatch):
    """The comparison can fail: a model that never reports the run limit must differ."""
    monkeypatch.setattr(cleo_ref.Engine, 'limit', lambda self: 0)
    assert diff_test.sweep(['single'], 0, 134, 1, show=1, only=('jrun', 'jnrun'))
