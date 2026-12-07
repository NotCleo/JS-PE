import os
import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: runs > 20 s; skipped by make swtest, run by make swtest-all")
    config.addinivalue_line("markers", "nolint: presets engine state directly (no instruction writes it): no "
                                       "read-before-write lint (jspe_lint.py)")


@pytest.fixture(autouse=True)
def _nolint(request, monkeypatch):
    if request.node.get_closest_marker("nolint"):
        monkeypatch.setenv("JSPE_LINT", "off")


# JSPE_PFM=1: every Chip starts with MODE pfm = 1 (prefetch.md), to run the protocol suites in that mode
if os.environ.get("JSPE_PFM") == "1":
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import jspe_iss
    _init = jspe_iss.Chip.__init__

    def _pfm_init(self, *a, **k):
        _init(self, *a, **k)
        self.mode = 1
    jspe_iss.Chip.__init__ = _pfm_init
