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


def test_tables_anchors_and_images(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    good = "# A `b` & c\n\n## X\n## X\n| a | b |\n|---|---|\n| 1 \\| 2 | `x` |\n\n```\n| 1 |\n```\n[l](#a-b--c) [m](#x-1) [n](#L3)\n"
    out = []
    put(tmp_path / "a.md", good)
    doc_lint.check_tables("a.md", good, out)
    doc_lint.check_anchors("a.md", good, out, {})
    assert out == []
    bad = "| a | b |\n|---|---|\n| `1 | 2` | x |\n| 1 |\n\n[l](a.md#y) [m](a.md#x-2) [n](a.md#L99)\n"
    doc_lint.check_tables("b.md", bad, out)
    doc_lint.check_anchors("b.md", bad, out, {})
    assert [m.split(": ")[0] for m in out] == ["b.md:3", "b.md:4", "b.md", "b.md", "b.md"]
    put(tmp_path / "docs/img/a.png", "x" * 511_999)
    put(tmp_path / "docs/b.svg", "x" * 488_000)
    out = []
    doc_lint.check_images(out)
    assert out == []
    put(tmp_path / "docs/img/a.png", "x" * 512_000)
    doc_lint.check_images(out)
    assert len(out) == 2
