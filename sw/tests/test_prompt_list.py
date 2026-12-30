# scripts/prompt_list.py: the public prompt list shows no private text, and every prompt is in it once.
import json
import os
import re
import subprocess
import sys

import pytest
from harness import ROOT

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import ai_tokens  # noqa: E402
import claude_logs  # noqa: E402
import doc_lint  # noqa: E402
import prompt_list as pl  # noqa: E402

# made-up rules in the format of the private file, one of each kind and more
RULES = pl.Rules("""# comment
sub\tother name\trival-x\t[removed]
sub\tpersonal data\t(?:https?://)?profile\\.example/\\S+\t[redacted]
sub\tsession name\t~?/?[\\w~/.-]*tool-y\\b[\\w/.*-]*|\\bacct-x\\b|\\blogin \\d\\b\t[...]
sub\tsession name\t\\bT[12]\\b(?: and T[12]\\b)*\t[...]
sub\tprivate file name\tnotes/secret(?:/[\\w./*-]*\\w)?/?|HAND\\.off\\.md\t[private file]
sub\twork folder\t~/work(?![\\w-])\t<workdir>
sub\twork copy\t\\bchip-(?:[A-Z]\\b(?:/[A-Z]\\b)*)\t<worktree>
omit\tleave this out|notes on rival-x
omit\t\\bskip\\w*\\b[^.\\n]{0,20}\\bday 9\\b
clause\t\\brivals?\\b|\\bsecret topic\\b
leak\tsession name\t\\bT[12]\\b
leak\taccount name\tacct-x|tool-y
leak\tprivate folder\tnotes/secret
leak\twork folder\t~/work(?![\\w-])|\\bchip-[A-Z]\\b
""".splitlines())
CWD = "/work/cleo-copy"
T0 = 1_795_000_000

SECRETS = [("mail jo.doe+x@example.org now", "example.org", "mail [redacted] now"),
           ("see /home/someone/work/chip/x.md", "someone", "see <workdir>/chip/x.md"),
           ("worktree ~/work/chip-Y, then chip-B/C/D and ~/work.", "chip-", "worktree <workdir>/<worktree>, then <worktree> and <workdir>."),
           ("key ghp" + "_abcdefghijklmnopqrstuvwxyz0123 end", "ghp_", "key [redacted] end"),
           ("key sk-" + "ant-" + "abcDEF123" * 3 + " end", "abcDEF", "key [redacted] end"),
           ("key aB3dE5fG7hJ9kL1mN3pQ5rS7tU9vW1xY3z end", "aB3d", "key [redacted] end"),
           ("me: https://profile.example/jo-doe-1", "jo-doe", "me: [redacted]"),
           ("call +91 98765 43210 today", "98765", "call [redacted] today"),
           ("like https://github.com/x/rival-x does", "rival", "like https://github.com/x/[removed] does"),
           ("tell T1 and T2: go", "T1", "tell [...]: go"),
           ("Rules: be short; no rivals, no mention of the secret topic; check \"all rivals.\"\nNext line", "rival",
            "Rules: be short; [publishing rules].\"\nNext line"),
           ("logs in ~/.tool-y/projects/x", "-y", "logs in [...]"),
           ("(login 1)", "1", "([...])"),
           ("read notes/secret/plan.md first", "plan", "read [private file] first"),
           ("in HAND.off.md, then", "off", "in [private file], then")]


@pytest.mark.parametrize("text,secret,want", SECRETS)
def test_private_text_does_not_leak(text, secret, want):
    got = pl.redact(text, RULES)
    assert secret not in got and got == want and not pl.leaks(got, RULES)


@pytest.mark.parametrize("text", ["gds 50610213595 and 72 (48488557905)", "commit 6fdf0dab7c1e4f5a6b7c8d9e0f1a2b3c4d5e6f70", "sigrok, OpenOCD, pico-examples",
                                  "GRT_RESIZER_SETUP_SLACK_MARGIN 2.0", "docs/spec/programs/uart_tx.s", "A5 trial, A7-100T, 10-12 of 1 878", "0xA5 A64",
                                  "NotCleo/JS-PE, JS-PE/tree/main, JS-PE-style"])
def test_other_text_stays(text):
    assert pl.redact(text, RULES) == text


@pytest.mark.parametrize("text", [
    "leave this out", "Leave this out, please", "LEAVE THIS OUT", "notes on rival-x", "read the notes on rival-x first", "the notes on rival-x, all of them",
    "skip day 9", "skipping day 9 from the totals", "table: skip it on day 9", "Skipped: day 9"])
def test_prompts_left_out_by_content(text):
    assert RULES.omit_rx.search("Task:\n1. first\n2. " + text)


@pytest.mark.parametrize("text", ["leave this in", "no notes on that", "the gds run of day 9 is green", "skip the run. Day 9 is next", "review the RTL and compare it with the ISS"])
def test_other_prompts_are_not_left_out(text):
    assert not RULES.omit_rx.search(text)


def test_left_out_prompts_leave_no_gap(tmp_path, monkeypatch):
    # through main(): the prompt is gone, the numbers have no gap, the page does not call itself complete
    es = [dict(t=T0 + 86400 * i, text=t, sid="s", cwd=CWD, src=[]) for i, t in enumerate(["one", "leave this out: 26 Nov", "two"])]
    (tmp_path / "rules.txt").write_text("omit\tleave this out\n")
    monkeypatch.setenv("CLEO_REDACT", str(tmp_path / "rules.txt"))
    monkeypatch.setattr(pl, "collect", lambda roots: (es, []))
    monkeypatch.setattr(pl, "OUT", str(tmp_path))
    pl.main(["--write", "--logs", str(tmp_path)])
    page = (tmp_path / "prompts.md").read_text()
    assert "26 Nov" not in page and "**2 prompts**" in page and "Days without a prompt in this list: 2026-11-19" in page and "every prompt" not in page.lower()
    assert re.findall(r"^\*\*(\d+)\.\*\*", page, re.M) == ["1", "2"]
    assert "- 1 more prompt is left out as a whole: " in page                    # the page says how many
    # fewer prompts than the page has, or none: the page stays
    for left in (es[:1], []):
        monkeypatch.setattr(pl, "collect", lambda roots: (left, []))
        with pytest.raises(SystemExit, match="written"):
            pl.main(["--write", "--logs", str(tmp_path)])
        assert (tmp_path / "prompts.md").read_text() == page


def test_long_dumps_are_cut_but_not_tasks():
    tree = "\n".join("│   ├── f%d.v" % i for i in range(60))
    assert pl.redact("before\n" + tree + "\nafter") == "before\n[pasted 60 lines of directory tree: %s]\nafter" % pl.ABOUT["directory tree"]
    log = "\n".join("2026-12-01 10:00:%02d ok" % i for i in range(41))
    assert pl.redact(log) == "[pasted 41 lines of log output: %s]" % pl.ABOUT["log output"]
    for t in ("\n".join("├── f%d" % i for i in range(40)), "\n".join("%d. do this" % i for i in range(80))):
        assert pl.redact(t) == t


def git(where, *a):
    subprocess.run(["git", "-C", str(where), "-c", "user.name=t", "-c", "user.email=t@example.org", *a], check=True, capture_output=True)


@pytest.fixture
def project(tmp_path):
    # a checkout "cleo" with a worktree elsewhere, and another project beside it whose name starts the same
    main = tmp_path / "work" / "cleo"
    main.mkdir(parents=True)
    git(main, "init", "-q")
    git(main, "commit", "-q", "--allow-empty", "-m", "x")
    git(main, "worktree", "add", "-q", str(tmp_path / "far"))
    (tmp_path / "work" / "cleo-other").mkdir()
    return claude_logs.Project(str(main))


def test_project_is_found_from_git(project, tmp_path):
    w = str(tmp_path / "work")
    assert project.main == w + "/cleo" and claude_logs.Project(str(tmp_path / "far")).main == w + "/cleo"
    for p in ("/cleo", "/cleo/docs", "/cleo-x", "/cleo-x/sw"):         # cleo-x: a worktree that was removed
        assert project.has(w + p)
    assert project.has(str(tmp_path / "far")) and project.has(str(tmp_path / "far/sw"))
    for p in (w, w + "/cleo-other", w + "/cleo-other/sw", w + "/cleopatra", str(tmp_path / "farther"), "/elsewhere/cleo", "", None):
        assert not project.has(p)


def test_clone_beside_the_checkout_is_the_project(project, tmp_path):
    w = tmp_path / "work"
    git(w / "cleo", "remote", "add", "origin", "git@example.org:me/cleo.git")
    for name, url in (("cleo-d", "https://example.org/me/cleo"), ("cleo-e", "https://example.org/me/another")):
        (w / name).mkdir()
        git(w / name, "init", "-q")
        git(w / name, "remote", "add", "origin", url)
    p = claude_logs.Project(str(w / "cleo"))
    assert p.has(str(w / "cleo-d/sw")) and not p.has(str(w / "cleo-e")) and not p.has(str(w / "cleo-other"))


def test_log_folders(tmp_path, monkeypatch):
    a, b = str(tmp_path / "a"), str(tmp_path / "b")
    os.mkdir(a), os.mkdir(b)
    monkeypatch.setenv("HOME", a)
    monkeypatch.delenv("CLEO_CLAUDE_LOGS", raising=False)
    os.mkdir(a + "/.claude")
    assert claude_logs.roots(["--write"]) == [a + "/.claude"]
    monkeypatch.setenv("CLEO_CLAUDE_LOGS", a + os.pathsep + b)
    assert claude_logs.roots([]) == [a, b]
    assert claude_logs.roots(["--logs", b, "--write"]) == [b]
    for bad in (["--logs", b + "/no"], ["--logs", "--write"]):
        with pytest.raises(SystemExit):
            claude_logs.roots(bad)


def test_tokens_are_not_written_without_all_logs(project, tmp_path, monkeypatch):
    doc = tmp_path / "usage.md"
    monkeypatch.setattr(ai_tokens, "DOC", str(doc))
    monkeypatch.setattr(claude_logs, "Project", lambda: project)
    d = tmp_path / "logs" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", project.main)
    d.mkdir(parents=True)
    run = ["--write", "--logs", str(tmp_path / "logs")]
    for old, log, ok in ((0, False, False), (0, True, True), (10 ** 12, True, False)):
        page = "<!-- ai_tokens:begin -->\n\n| **All** | 1 | {:,} |\n\n<!-- ai_tokens:end -->\n".format(old)
        doc.write_text(page)
        if log:
            (d / "s.jsonl").write_text(json.dumps({"type": "assistant", "timestamp": "2026-12-01T10:00:00Z", "cwd": project.main, "sessionId": "s",
                                                   "message": {"id": "m", "model": "claude-x", "usage": {"input_tokens": 7}}}))
        if ok:
            ai_tokens.main(run)
            assert "| claude-x | 1 | 7 | 0 | 0 | 0 | 7 |" in doc.read_text()
        else:
            with pytest.raises(SystemExit, match="written"):
                ai_tokens.main(run)
            assert doc.read_text() == page


def row(t, text, cwd, **more):
    stamp = pl.datetime.datetime.fromtimestamp(t, pl.datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    return dict({"type": "user", "timestamp": stamp, "cwd": cwd, "sessionId": "s", "message": {"role": "user", "content": text}}, **more)


def logs(tmp_path, project, rows, hist, cwd):
    d = tmp_path / "projects" / re.sub(r"[^A-Za-z0-9]", "-", cwd)
    d.mkdir(parents=True)
    (d / "s.jsonl").write_text("\n".join(map(json.dumps, rows)) + "\n")
    (tmp_path / "history.jsonl").write_text("\n".join(json.dumps({"display": t, "timestamp": s * 1000, "project": cwd, "sessionId": "s", "pastedContents": p})
                                                      for s, t, p in hist) + "\n")
    return pl.collect([str(tmp_path)], project)


def test_only_typed_prompts_and_each_once(tmp_path, project):
    cwd = project.main + "-x"
    row_ = lambda t, text, **more: row(t, text, cwd, **more)
    human = {"origin": {"kind": "human"}}
    rows = [row_(T0, "first", **human), row_(T0 + 1, "a result", origin={"kind": "task-notification"}), row_(T0 + 2, "hook", isMeta=True),
            row_(T0 + 3, "agent text", isSidechain=True), row_(T0 + 4, "This session is being continued from", isCompactSummary=True),
            row_(T0 + 5, [{"type": "tool_result", "content": "x"}]), row_(T0 + 200, "p\nq\nr", **human), row_(T0 + 260, "p\nq\nr", **human),
            row_(T0 + 400, "u\nv\nw", **human), row_(T0 + 900, "first", **human),
            row_(T0 + 950, "<command-name>/protocol</command-name>\n<command-args>uart</command-args>")]
    (tmp_path / "paste-cache").mkdir()
    (tmp_path / "paste-cache" / "ab12.txt").write_text("k\nl\nm")
    hist = [(T0, "first", {}), (T0 + 100, "/clear", {}), (T0 + 4000, "[Pasted text #6 +2 lines]", {"6": {"contentHash": "ab12"}}), (T0 + 200, "[Pasted text #1 +2 lines]", {}), (T0 + 260, "[Pasted text #2 +2 lines]", {}),
            (T0 + 400, "[Pasted text #3 +2 lines]", {}), (T0 + 2000, "[Pasted text #4 +9 lines]", {}), (T0 + 3000, "[Pasted text #5 +1 lines]", {"5": {"content": "x\ny"}})]
    es, ui = logs(tmp_path, project, rows, hist, cwd)
    assert [(round(e["t"] - T0), e["text"]) for e in es] == [(0, "first"), (200, "p\nq\nr"), (400, "u\nv\nw"), (900, "first"), (950, "/protocol uart"),
                                                            (2000, "[Pasted text #4 +9 lines]"), (3000, "x\ny"), (4000, "k\nl\nm")]
    assert [e["text"] for e in ui] == ["/clear"]


    # a mark without text: the planned prompt at that place, only if its number of lines is the same
    es = [dict(text=t) for t in ("one", "[Pasted text #1 +1 lines]", "three", "[Pasted text #1 +5 lines]")]
    pl.fill(es, ["one", "a", "b\nc", "three", "d"])
    assert [(e["text"], e.get("planned")) for e in es] == [("one", None), ("b\nc", True), ("three", None), ("[Pasted text #1 +5 lines]", None)]


def test_other_projects_are_left_out(tmp_path, project):
    cwd = project.main + "-other"
    assert logs(tmp_path, project, [row(T0, "x", cwd)], [(T0, "y", {})], cwd) == ([], [])


def test_page_has_no_source_and_wraps_only_at_spaces():
    text = "word " * 60 + "``` " + "z" * 150
    es = [dict(t=T0, text=text, sid="secret-id", cwd=CWD, src=["/x/log.jsonl"]), dict(t=T0 + 86400 * 3, text="b", sid="s2", cwd=CWD, src=["/x/log.jsonl"])]
    page = pl.pages(es, [], pl.Counter())["prompts.md"]
    assert "secret-id" not in page and "log.jsonl" not in page and CWD not in page
    assert "**2 prompts**" in page and "````text\n" in page
    # a project command shows the text of its file
    path, body = pl.command_file("/phase1-distill", pl.when(es[0]).date())
    assert path == ".claude/commands/phase1-distill.md" and "requirements" in body.lower() and pl.command_file("/goal x", pl.when(es[0]).date()) is None
    assert re.sub(r"\s+", " ", text).strip() in re.sub(r"\s+", " ", page)


def test_months_are_split_when_large(monkeypatch):
    monkeypatch.setattr(pl, "SPLIT", 10)
    es = [dict(t=T0 + 86400 * 20 * i, text="b", sid="s", cwd=CWD, src=[]) for i in range(3)]
    out = pl.pages(es, [], pl.Counter())
    assert len(out) >= 3 and all("(%s)" % f in out["prompts.md"] for f in out if f != "prompts.md")


def test_doc_lint_finds_private_text(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    d = tmp_path / doc_lint.PROMPTS
    d.mkdir(parents=True)
    (d / "prompts.md").write_text("fine\njo@example.org\nnotes/secret/x\nask T1\nacct-x\n~/work/x\nin chip-B\n/home/x\n")
    monkeypatch.setattr(pl, "private_rules", lambda: RULES)
    out = []
    doc_lint.check_prompts(out)
    assert [int(x.split(":")[1]) for x in out] == [2, 3, 4, 5, 6, 7, 8]
    # without the private file, as in CI: the generic rules alone
    monkeypatch.undo()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLEO_REDACT", str(tmp_path / "none.txt"))
    out = []
    doc_lint.check_prompts(out)
    assert [int(x.split(":")[1]) for x in out] == [2, 8]


def test_committed_list_is_clean():
    out = []
    here = os.getcwd()
    os.chdir(ROOT)
    try:
        doc_lint.check_prompts(out)
        assert out == [] and os.path.exists(doc_lint.PROMPTS + "prompts.md")
    finally:
        os.chdir(here)
