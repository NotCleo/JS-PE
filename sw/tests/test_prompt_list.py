# scripts/prompt_list.py: the public prompt list shows no private text, and every prompt is in it once.
import json
import os
import re
import sys

import pytest
from harness import ROOT

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import doc_lint  # noqa: E402
import prompt_list as pl  # noqa: E402

RULES = [("other entry", r"rival-chip", "[removed]")]
HOME = os.path.expanduser("~")
CWD = HOME + "/PE/JS-PE-B"
T0 = 1_795_000_000

SECRETS = [("mail jo.doe+x@example.org now", "example.org", "mail [redacted] now"),
           ("see /home/someone/PE/JS-PE/x.md", "someone", "see ~/PE/JS-PE/x.md"),
           ("key ghp" + "_abcdefghijklmnopqrstuvwxyz0123 end", "ghp_", "key [redacted] end"),
           ("key sk-" + "ant-" + "abcDEF123" * 3 + " end", "abcDEF", "key [redacted] end"),
           ("key aB3dE5fG7hJ9kL1mN3pQ5rS7tU9vW1xY3z end", "aB3d", "key [redacted] end"),
           ("me: https://www.linkedin.com/in/jo-doe-1", "jo-doe", "me: [redacted]"),
           ("call +91 98765 43210 today", "98765", "call [redacted] today"),
           ("like https://github.com/x/rival-chip does", "rival", "like https://github.com/x/[removed] does"),
           ("tell A6 and A237: go", "A6", "tell [...]: go"),
           ("Duet's review", "Duet", "[...]'s review"),
           ("logs in ~/.claude-b/projects/x", "-b", "logs in [...]"),
           ("(account 1)", "1", "([...])"),
           ("read docs/" + "inputs/plan.md first", "plan", "read [private file] first"),
           ("in CLAUDE.local" + ".md, then", "local", "in [private file], then")]


@pytest.mark.parametrize("text,secret,want", SECRETS)
def test_private_text_does_not_leak(text, secret, want):
    got = pl.redact(text, RULES)
    assert secret not in got and got == want and not pl.leaks(got)


@pytest.mark.parametrize("text", ["gds 50610213595 and 72 (48488557905)", "commit 6fdf0dab7c1e4f5a6b7c8d9e0f1a2b3c4d5e6f70", "sigrok, OpenOCD, pico-examples",
                                  "GRT_RESIZER_SETUP_SLACK_MARGIN 2.0", "docs/spec/programs/uart_tx.s", "A5 trial, A7-100T, 10-12 of 1 878", "0xA5 A64"])
def test_other_text_stays(text):
    assert pl.redact(text, RULES) == text


@pytest.mark.parametrize("text", [
    "remove all mentions of Prior Art and the other repo's summary", "keep it anonymous (\"an earlier public entry\")",
    "5. Prior-art inventory: every mention", "the analysed repo (name, URL)", "remove any mention of prior art, other entries or external repos",
    "names of entries, competitor notes, prior-art notes", "a prompt that mentions reviewing, studying or comparing other competition entries",
    "Token table: exclude 26 Nov from all totals", "drop 26 Nov from the token data", "dropping/excluding 26 Nov from token data"])
def test_prompts_left_out_by_content(text):
    assert pl.LEFT_OUT.search("Task:\n1. first\n2. " + text)


@pytest.mark.parametrize("text", ["Naming: \"Cleo\" in prose; prior art only generically.", "no self-scores, no comparison with other entries",
                                  "No competitor names, no personal data", "the gds run of 26 Nov is green", "review the RTL and compare it with the ISS"])
def test_other_prompts_are_not_left_out(text):
    assert not pl.LEFT_OUT.search(text)


def test_left_out_prompts_leave_no_gap(tmp_path, monkeypatch):
    # through main(): the prompt is gone, the numbers have no gap, the page does not call itself complete
    es = [dict(t=T0 + 86400 * i, text=t, sid="s", cwd=CWD, src=[]) for i, t in enumerate(["one", "drop 26 Nov from the table", "two"])]
    (tmp_path / "prompt_list_rules.txt").write_text("")
    monkeypatch.setattr(pl, "collect", lambda: (es, []))
    monkeypatch.setattr(pl, "private_dir", lambda: str(tmp_path))
    monkeypatch.setattr(pl, "OUT", str(tmp_path))
    pl.main(["--write"])
    page = (tmp_path / "prompts.md").read_text()
    assert "26 Nov" not in page and "**2 prompts**" in page and "Days without a prompt in this list: 2026-11-19" in page and "every prompt" not in page.lower()
    assert re.findall(r"^\*\*(\d+)\.\*\*", page, re.M) == ["1", "2"]


def test_long_dumps_are_cut_but_not_tasks():
    tree = "\n".join("│   ├── f%d.v" % i for i in range(60))
    assert pl.redact("before\n" + tree + "\nafter") == "before\n[pasted 60 lines of directory tree: %s]\nafter" % pl.ABOUT["directory tree"]
    log = "\n".join("2026-12-01 10:00:%02d ok" % i for i in range(41))
    assert pl.redact(log) == "[pasted 41 lines of log output: %s]" % pl.ABOUT["log output"]
    for t in ("\n".join("├── f%d" % i for i in range(40)), "\n".join("%d. do this" % i for i in range(80))):
        assert pl.redact(t) == t


def row(t, text, **more):
    stamp = pl.datetime.datetime.fromtimestamp(t, pl.datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    return dict({"type": "user", "timestamp": stamp, "cwd": CWD, "sessionId": "s", "message": {"role": "user", "content": text}}, **more)


def logs(tmp_path, rows, hist, cwd=CWD):
    d = tmp_path / "projects" / cwd.replace("/", "-")
    d.mkdir(parents=True)
    (d / "s.jsonl").write_text("\n".join(map(json.dumps, rows)) + "\n")
    (tmp_path / "history.jsonl").write_text("\n".join(json.dumps({"display": t, "timestamp": s * 1000, "project": cwd, "sessionId": "s", "pastedContents": p})
                                                      for s, t, p in hist) + "\n")
    return pl.collect([str(tmp_path)])


def test_only_typed_prompts_and_each_once(tmp_path):
    human = {"origin": {"kind": "human"}}
    rows = [row(T0, "first", **human), row(T0 + 1, "a result", origin={"kind": "task-notification"}), row(T0 + 2, "hook", isMeta=True),
            row(T0 + 3, "agent text", isSidechain=True), row(T0 + 4, "This session is being continued from", isCompactSummary=True),
            row(T0 + 5, [{"type": "tool_result", "content": "x"}]), row(T0 + 200, "p\nq\nr", **human), row(T0 + 260, "p\nq\nr", **human),
            row(T0 + 400, "u\nv\nw", **human), row(T0 + 900, "first", **human),
            row(T0 + 950, "<command-name>/protocol</command-name>\n<command-args>uart</command-args>")]
    (tmp_path / "paste-cache").mkdir()
    (tmp_path / "paste-cache" / "ab12.txt").write_text("k\nl\nm")
    hist = [(T0, "first", {}), (T0 + 100, "/clear", {}), (T0 + 4000, "[Pasted text #6 +2 lines]", {"6": {"contentHash": "ab12"}}), (T0 + 200, "[Pasted text #1 +2 lines]", {}), (T0 + 260, "[Pasted text #2 +2 lines]", {}),
            (T0 + 400, "[Pasted text #3 +2 lines]", {}), (T0 + 2000, "[Pasted text #4 +9 lines]", {}), (T0 + 3000, "[Pasted text #5 +1 lines]", {"5": {"content": "x\ny"}})]
    es, ui = logs(tmp_path, rows, hist)
    assert [(round(e["t"] - T0), e["text"]) for e in es] == [(0, "first"), (200, "p\nq\nr"), (400, "u\nv\nw"), (900, "first"), (950, "/protocol uart"),
                                                            (2000, "[Pasted text #4 +9 lines]"), (3000, "x\ny"), (4000, "k\nl\nm")]
    assert [e["text"] for e in ui] == ["/clear"]


    # a mark without text: the planned prompt at that place, only if its number of lines is the same
    es = [dict(text=t) for t in ("one", "[Pasted text #1 +1 lines]", "three", "[Pasted text #1 +5 lines]")]
    pl.fill(es, ["one", "a", "b\nc", "three", "d"])
    assert [(e["text"], e.get("planned")) for e in es] == [("one", None), ("b\nc", True), ("three", None), ("[Pasted text #1 +5 lines]", None)]


def test_other_projects_are_left_out(tmp_path):
    assert logs(tmp_path, [row(T0, "x", cwd=HOME + "/other/JS-PE")], [(T0, "y", {})], HOME + "/other/JS-PE") == ([], [])


def test_page_has_no_source_and_wraps_only_at_spaces():
    text = "word " * 60 + "``` " + "z" * 150
    es = [dict(t=T0, text=text, sid="secret-id", cwd=CWD, src=["/x/log.jsonl"]), dict(t=T0 + 86400 * 3, text="b", sid="s2", cwd=CWD, src=["/x/log.jsonl"])]
    page = pl.pages(es, [], pl.Counter())["prompts.md"]
    assert "secret-id" not in page and "log.jsonl" not in page and "JS-PE-B" not in page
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
    (d / "prompts.md").write_text("fine\njo@example.org\ndocs/" + "inputs/x\nask A6\nask A237\n~/.claude-b/x\n")
    out = []
    doc_lint.check_prompts(out)
    assert [int(x.split(":")[1]) for x in out] == [2, 3, 4, 5, 6]


def test_committed_list_is_clean():
    out = []
    here = os.getcwd()
    os.chdir(ROOT)
    try:
        doc_lint.check_prompts(out)
        assert out == [] and os.path.exists(doc_lint.PROMPTS + "prompts.md")
    finally:
        os.chdir(here)
