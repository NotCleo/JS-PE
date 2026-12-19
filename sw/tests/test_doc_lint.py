# scripts/doc_lint.py stays green when trial tests land: they are counted apart from the headline counts (D538).
import os
import sys
from harness import ROOT

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import doc_lint  # noqa: E402

TEST = "def test_a():\n    pass\n"
BENCH = "import cocotb\n\n\n@cocotb.test()\nasync def t(dut):\n    pass\n"


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_trial_tests_are_counted_apart(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    put(tmp_path / "formal/RESULTS.md", "")
    put(tmp_path / "sw/tests/test_old.py", TEST)
    put(tmp_path / "sw/tests/test_trial_draw.py", TEST)          # not a pool id: a headline test
    put(tmp_path / "test/test_old.py", BENCH)
    before = doc_lint.facts()
    assert (before["sw_all"], before["cocotb"], before["trial_sw"], before["trial_cocotb"]) == (2, 1, 0, 0)
    pid = doc_lint.POOL[0]
    put(tmp_path / ("sw/tests/test_trial_%s.py" % pid), TEST + TEST.replace("_a", "_b"))
    put(tmp_path / ("test/test_trial_%s.py" % pid), BENCH)
    put(tmp_path / doc_lint.POST_FREEZE[0], TEST)
    after = doc_lint.facts()
    assert (after["sw_all"], after["cocotb"]) == (2, 1)
    assert (after["trial_sw"], after["trial_cocotb"], after["post_sw"]) == (2, 1, 1)
