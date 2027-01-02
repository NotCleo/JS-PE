import datetime
import hashlib
import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "sw", "trial"))
import draw as dr                                                              # noqa: E402

# drand quicknet round 34623604, a published round used only as a test vector
RND = "dd36f166d27b073708d1fc44b1864d30258fb43ddcb2fd5ad31c8b80195c0d93"
SIG = ("8dd22ef4e282ff6bbb10eb050dfeaef9920b592814a76af7eb4c29cd4b388fee618215f7088ef0046741b7c10fe72c38")


def doc():
    return open(os.path.join(ROOT, "docs", "06_flexibility_trial.md")).read()


def test_pool_is_25_and_equals_the_published_table():
    assert len(dr.POOL) == len(set(dr.POOL)) == 25
    assert re.findall(r"^\| \d+ \| `(\w+)` \|", doc(), re.M) == dr.POOL


def test_round_is_the_published_instant():
    at = datetime.datetime.fromtimestamp(dr.GENESIS + (dr.ROUND - 1) * dr.PERIOD, datetime.timezone.utc)
    assert at.isoformat() == "2026-12-17T12:00:00+00:00"
    assert str(dr.ROUND) in doc() and dr.CHAIN in doc()


def test_draw_is_deterministic(capsys):
    assert dr.draw(RND) == dr.draw(RND.upper()) == sorted(
        dr.POOL, key=lambda p: hashlib.sha256(bytes.fromhex(RND) + p.encode()).digest())[:5]
    assert dr.draw(RND) == PINNED
    dr.main([RND, SIG])
    assert capsys.readouterr().out.split() == [x for k, p in enumerate(PINNED) for x in (str(k + 1), p)]
    assert dr.draw(RND * 2) != PINNED


def test_draw_rejects_bad_input():
    with pytest.raises(ValueError):
        dr.draw("00" * 16)
    with pytest.raises(SystemExit):
        dr.main(["00" * 32, SIG])


def test_toolchain_unchanged_since_the_draw():
    # criterion 6: the draw commit against the working files; needs the history (CI: fetch-depth 0)
    def git(*a):
        return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
    if git("cat-file", "-e", "b99c079^{commit}").returncode:
        pytest.skip("no git history of the draw")
    r = git("diff", "--exit-code", "--stat", "b99c079", "--", "sw/jspe_asm.py", "sw/jspe_iss.py", "sw/gen_isa.py",
            "docs/spec/isa.yaml")
    assert r.returncode == 0, r.stdout + r.stderr


PINNED = ["maple", "pt2262", "sd1bit", "tdm", "iec"]
