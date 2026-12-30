"""Fixed seeds of the differential test, about a minute on 4 cores. More: diff_test.py."""
import os

import cleo_ref
import diff_test
import plant
import pytest

JOBS = min(12, os.cpu_count() or 1)


def test_model_imports_nothing():
    src = open(cleo_ref.__file__).read()
    assert not [x for x in src.splitlines() if x.strip().startswith(('import ', 'from '))]


@pytest.mark.parametrize('levels,n', [(['directed'], len(diff_test.directed())), (['single'], len(diff_test.INS)),
                                      (['short', 'long', 'chip', 'link'], 3)])
def test_programs(levels, n):
    assert diff_test.sweep(levels, 0, n, JOBS) == []


def test_shipped_programs():
    assert diff_test.sweep(['uart_rx', 'spi_tgt', 'i2c_ctrl', 'can'], 0, 1, JOBS) == []


def test_planted_faults_are_found():
    """The comparison can fail: five faults that the directed programs must notice."""
    names = {'no fold': 'jmp folded', 'addi carry': 'addi keeps', 'watcher1 wins': 'both watchers', 'MIS polarity LD': 'MIS',
             'st after wb': 'st [rb+1]!'}
    cases = [name for name, _, _ in diff_test.directed()]
    for fault, start in names.items():
        k = [i for i, name in enumerate(cases) if name.startswith(start)]
        plant.REC[:] = [plant.record(('directed', k[0]))]
        n = [i for i, f in enumerate(plant.FAULTS) if f[0] == fault]
        name, text, noticed = plant.try_fault((n[0], 10 ** 9, [0]))
        assert noticed, (name, text)
