# scripts/doc_lint.py stays green when trial tests land: they are counted apart from the headline counts (D538).
import os
import subprocess
import sys
from harness import ROOT

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import doc_lint  # noqa: E402
import page_numbers  # noqa: E402
import new_protocol  # noqa: E402  (doc_lint puts sw/trial on the path)

TEST = "def test_a():\n    pass\n"
EACH = ("import glob\nimport pytest\n\n\n@pytest.mark.parametrize('name', sorted(p[19:-2] for p in glob.glob('docs/spec/programs/*.s')))\n"
        "def test_each(name):\n    pass\n")
BENCH = "import cocotb\n\n\n@cocotb.test()\nasync def t(dut):\n    pass\n"


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def own_protocols_are_not_counted(tmp_path, monkeypatch):
    # new_protocol.py --dry <name> adds a program, an ISS and an RTL test: make check stays green (D568)
    monkeypatch.chdir(tmp_path)
    put(tmp_path / "formal/RESULTS.md", "")
    put(tmp_path / "test/Makefile", "COCOTB_TEST_MODULES = test\n")
    put(tmp_path / "test/test.py", BENCH)
    put(tmp_path / "docs/spec/programs/uart_tx.s", "")
    put(tmp_path / "sw/tests/test_trial_draw.py", TEST)
    put(tmp_path / "sw/tests/test_each.py", EACH)
    before = doc_lint.facts()
    assert (before["all_fast"], before["all_sw"], before["all_cocotb"]) == (2, 2, 1)
    for name, ref in (("myproto", False), ("my_2", True)):
        new_protocol.make(str(tmp_path), name, True, new_protocol.DRAW, ref)
    assert doc_lint.own() == ["my_2", "myproto"]
    assert doc_lint.facts() == before
    # the program may name its side of the bus (D634)
    (tmp_path / "docs/spec/programs/myproto.s").rename(tmp_path / "docs/spec/programs/myproto_dev.s")
    assert doc_lint.own() == ["my_2", "myproto"]
    assert doc_lint.facts() == before
    # a pool id is a trial test and counts; so does a test file without a program
    put(tmp_path / ("docs/spec/programs/%s.s" % doc_lint.POOL[0]), "")
    put(tmp_path / ("sw/tests/test_trial_%s.py" % doc_lint.POOL[0]), TEST)
    put(tmp_path / ("test/test_trial_%s.py" % doc_lint.POOL[0]), BENCH)
    put(tmp_path / "sw/tests/test_trial_noprog.py", TEST)
    after = doc_lint.facts()
    assert doc_lint.own() == ["my_2", "myproto"]
    assert (after["all_fast"], after["all_sw"], after["all_cocotb"], after["trial_cocotb"]) == (5, 5, 2, 1)


def test_trial_tests_are_counted_apart(tmp_path, monkeypatch):
    (tmp_path / "own").mkdir()
    own_protocols_are_not_counted(tmp_path / "own", monkeypatch)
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


def private_names_and_run_index(tmp_path, monkeypatch):
    # local-only file names stay out of tracked files; a run id cited under docs/ needs a line in 24_log_index.md (D575)
    monkeypatch.chdir(tmp_path)
    raw, notes, form = doc_lint.PRIVATE
    a, b, c = "51000000001", "51000000002", "51000000003"
    put(tmp_path / "docs/24_log_index.md", "| [%s](x) |\n" % a)
    put(tmp_path / "docs/a.md", "run %s, run %s. Job 151000000009, 51000000004.5\n" % (a, b))
    put(tmp_path / "docs/spec/b.yaml", "run: %s\n" % c)
    put(tmp_path / "docs/22_decisions.md", "see %s\n" % notes)
    put(tmp_path / "README.md", "%s/x\n%s\n%s.md\n" % (raw, notes, form))
    put(tmp_path / "docs/untracked.md", "51000000005 %s\n" % form)
    subprocess.run(["git", "init", "-q"], check=True)
    subprocess.run(["git", "add", "docs/24_log_index.md", "docs/a.md", "docs/spec", "docs/22_decisions.md", "README.md"], check=True)
    out = []
    doc_lint.check_run_index(out)
    assert out == ["docs/24_log_index.md: run %s is not indexed, cited in %s" % x for x in ((b, "docs/a.md"), (c, "docs/spec/b.yaml"))]
    out = []
    doc_lint.check_private(out)
    assert out == ["README.md:%d: private name %s" % x for x in ((1, raw), (2, notes), (3, form))]


def em_dashes_are_found(tmp_path, monkeypatch):
    # U+2014 fails in every tracked text file except the frozen ones; en dashes, binaries and untracked files pass (D579)
    monkeypatch.chdir(tmp_path)
    dash = chr(0x2014)
    for p in ("a.md", "x/b.py", "src/c.v", "docs/spec/isa.yaml", "new.md"):
        put(tmp_path / p, "one\ntwo %s three, 3\u20134 clk\n" % dash)
    (tmp_path / "p.bin").write_bytes(b"\0" + dash.encode())
    subprocess.run(["git", "init", "-q"], check=True)
    subprocess.run(["git", "add", "a.md", "x", "src", "docs", "p.bin"], check=True)
    out = []
    doc_lint.check_em_dash(out)
    assert out == ["a.md:2: em dash (U+2014)", "x/b.py:2: em dash (U+2014)"]


def mermaid_blocks_are_found(tmp_path, monkeypatch):
    # a fenced Mermaid block fails in every tracked .md file; the word in text, other fences and untracked files pass (D584)
    monkeypatch.chdir(tmp_path)
    block = "%s\ngraph LR\n  A --> B\n```\n"
    put(tmp_path / "a.md", "text\n\n" + block % "```mermaid")
    put(tmp_path / "docs/b.md", "- item\n\n  " + block % "```Mermaid")
    put(tmp_path / "docs/ok.md", "a mermaid diagram, `mermaid`\n\n" + block % "```text")
    put(tmp_path / "x.py", block % "```mermaid")
    put(tmp_path / "new.md", block % "```mermaid")
    subprocess.run(["git", "init", "-q"], check=True)
    subprocess.run(["git", "add", "a.md", "docs", "x.py"], check=True)
    out = []
    doc_lint.check_mermaid(out)
    assert [m.split(": ")[0] for m in out] == ["a.md:3", "docs/b.md:3"]


def bare_placeholders_are_found(tmp_path, monkeypatch):
    # <name> in text fails; in backticks, in a fence (also inside a longer one) and HTML tags pass (D628)
    monkeypatch.chdir(tmp_path)
    put(tmp_path / "a.md", "make B=<block>\n`make B=<block>` <br> <https://x.org>\n````text\n```\n<name>\n````\nuse <test name>.\n")
    put(tmp_path / "CLAUDE.md", "<block>\n")
    subprocess.run(["git", "init", "-q"], check=True)
    subprocess.run(["git", "add", "."], check=True)
    out = []
    doc_lint.check_placeholders(out)
    assert [m.split(" is")[0] for m in out] == ["a.md:1: <block>", "a.md:7: <test name>"]


def stale_and_stray_numbers_are_found(tmp_path, monkeypatch):
    # a number that differs from its source is rewritten, in text, in a table and across <br>; a count that no rule knows is named (D654)
    monkeypatch.chdir(tmp_path)
    put(tmp_path / "README.md", "It has 9 formal properties and 7 system tests.\n\n| a |\n|---|\n| fills 1.5 % of the<br>core |\n")
    put(tmp_path / "docs/21_story.md", "On that day 9 formal properties.\n")
    subprocess.run(["git", "init", "-q"], check=True)
    subprocess.run(["git", "add", "."], check=True)
    monkeypatch.setattr(doc_lint, "DOCS", ["README.md", "docs/21_story.md"])
    monkeypatch.setattr(page_numbers, "CODE", [])
    monkeypatch.setattr(page_numbers, "RULES", "{props} formal properties\nfills {util} % of the core\n")
    monkeypatch.setattr(page_numbers, "blocks", lambda n: [])
    n = {"props": {"shown": "1 232"}, "util": {"shown": "41.1"}}
    pages, stray = page_numbers.results(n)
    assert [p for p, _, _ in pages] == ["README.md"]
    assert pages[0][2] == "It has 1 232 formal properties and 7 system tests.\n\n| a |\n|---|\n| fills 41.1\u00a0% of the<br>core |\n"
    assert stray == ["README.md:1: '7 system tests' is a count that no rule of scripts/page_numbers.py covers"]


def test_tables_anchors_and_images(tmp_path, monkeypatch):
    (tmp_path / "numbers").mkdir()
    stale_and_stray_numbers_are_found(tmp_path / "numbers", monkeypatch)
    (tmp_path / "mermaid").mkdir()
    mermaid_blocks_are_found(tmp_path / "mermaid", monkeypatch)
    (tmp_path / "bare").mkdir()
    bare_placeholders_are_found(tmp_path / "bare", monkeypatch)
    (tmp_path / "names").mkdir()
    private_names_and_run_index(tmp_path / "names", monkeypatch)
    (tmp_path / "dash").mkdir()
    em_dashes_are_found(tmp_path / "dash", monkeypatch)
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


def test_repository_name(tmp_path, monkeypatch):
    # the environment, then the remote "origin", then ours: a fork checks its own links and ours
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    subprocess.run(["git", "init", "-q"], check=True)
    assert doc_lint.repo() == "NotCleo/JS-PE"
    subprocess.run(["git", "remote", "add", "origin", "x"], check=True)
    for url, want in (("https://github.com/me/my.fork", "me/my.fork"), ("https://github.com/me/fork.git", "me/fork"), ("git@github.com:me/fork.git", "me/fork"),
                      ("ssh://git@github.com/me/fork/", "me/fork"), ("/home/x/JS-PE", "NotCleo/JS-PE")):
        subprocess.run(["git", "remote", "set-url", "origin", url], check=True)
        assert doc_lint.repo() == want
    monkeypatch.setenv("GITHUB_REPOSITORY", "ci/repo")
    assert doc_lint.repo() == "ci/repo"


def test_conflict_markers(tmp_path, monkeypatch):  # D662; the markers are built here, so that this file has none
    monkeypatch.chdir(tmp_path)
    own, base, mid, their = (c * 7 for c in "<|=>")
    put(tmp_path / "README.md", f"a\n{own} HEAD\nb\n{base} 1234567\nc\n{mid}\nd\n{their} origin/main\n")
    put(tmp_path / "src/x.v", f"// crlf\r\n{mid}\r\n")  # frozen files too
    put(tmp_path / "ok.rpt", f"{mid}=\n{mid} Corner {mid}\n {own} indented\n| a | b |\n{base}-|\n")
    (tmp_path / "pic.bin").write_bytes(f"\0\n{own} HEAD\n".encode())
    put(tmp_path / "loose.txt", f"{own} HEAD\n")  # not tracked
    subprocess.run("git init -q && git add README.md src ok.rpt pic.bin", shell=True, check=True)
    out = []
    assert doc_lint.check_markers(out) == 3
    assert [x.split(": ")[0] for x in out] == ["README.md:2", "README.md:4", "README.md:6", "README.md:8", "src/x.v:2"]
    monkeypatch.setattr(sys, "argv", ["doc_lint.py", "--markers"])
    assert doc_lint.main() == 1
    put(tmp_path / "README.md", "a\n")
    put(tmp_path / "src/x.v", "\n")
    assert doc_lint.main() == 0
