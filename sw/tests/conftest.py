import os
import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: runs > 20 s; skipped by make swtest, run by make swtest-all")
    config.addinivalue_line("markers", "nolint: presets engine state directly (no instruction writes it): no "
                                       "read-before-write lint (jspe_lint.py)")
    if os.environ.get("JSPE_COVER"):                             # functional coverage of the ISS: iss_cover.py
        import iss_cover
        iss_cover.start()


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session):                            # pytest -q: no "bringing up nodes..." from xdist, which prints it twice
    dist = session.config.pluginmanager.getplugin("terminaldistreporter")
    if dist and session.config.option.verbose < 0:
        dist.ensure_show_status = lambda: None


def pytest_runtest_logfinish(nodeid):
    if os.environ.get("JSPE_COVER"):
        import iss_cover
        iss_cover.end_of_test(nodeid)


def pytest_sessionfinish(session):
    if os.environ.get("JSPE_COVER"):
        import iss_cover
        iss_cover.save(os.environ["JSPE_COVER"], os.environ.get("PYTEST_XDIST_WORKER", "main"))


@pytest.fixture(autouse=True)
def _nolint(request, monkeypatch):
    if request.node.get_closest_marker("nolint"):
        monkeypatch.setenv("JSPE_LINT", "off")
