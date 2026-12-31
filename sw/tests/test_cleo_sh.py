# cleo.sh: its command line, and the list of everything that can be started (docs/spec/entry_points.md)
import os
import re
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(ROOT, "docs", "spec", "entry_points.md")


def sh(*args, cwd=ROOT, **env):
    r = subprocess.run([os.path.join(ROOT, "cleo.sh"), *args], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, env={**os.environ, **env})
    return r.returncode, r.stdout + r.stderr


def read(*path):
    return open(os.path.join(ROOT, *path), encoding="utf-8").read()


def tasks():
    body = read("cleo.sh").split("tasks() {")[1].split("\n}")[0]
    return re.findall(r"(?m)^#? *run ([a-z-]+) +# [^|]+\|[^|]+\| \S", body)


def entry_points():
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    out = {"make " + t for t in re.findall(r"(?m)^([a-z][a-z0-9-]*):(?!=)", read("Makefile"))}
    for f in files:
        if f.endswith("/Makefile") or f.endswith(".sh") or re.match(r"\.github/workflows/|host/examples/.*\.py$", f):
            out.add(f)
        elif f.endswith(".py") and not re.search(r"^(sw|test)/(.*/)?test_|(^|/)template/", f) and \
                re.search(r"sys\.argv|__name__ == .__main__.|\A#!", read(f)):
            out.add(f)
    return out - {"cleo.sh"}


def test_every_entry_point_is_in_the_audit():
    page = read("docs", "spec", "entry_points.md")
    use, internal = page.split("## Internal")
    row = r"(?m)^\| (?:\[[^\]]*\]\(\.\./\.\./([^)]+)\)|`([a-z][a-z0-9-]*)`) \| (.+) \|$"
    reach = {a or "make " + b: c for a, b, c in re.findall(row, use)}
    inner = {a or "make " + b: c for a, b, c in re.findall(row, internal)}
    assert not set(reach) & set(inner)
    assert set(reach) | set(inner) == entry_points() | {"scripts/tutorial_check.py"}
    assert {t for c in reach.values() for t in re.findall(r"`([a-z-]+)`", c)} <= set(tasks())
    assert "**Reachable: %d.**" % len(reach) in page and "**Internal: %d.**" % len(inner) in page


def test_list_shows_every_task_and_help_its_commands():
    rc, out = sh("list")
    assert rc == 0 and len(tasks()) > 40
    for t in tasks():
        assert re.search(r"(?m)^%s +\S" % t, out), t


@pytest.mark.parametrize("task, text", [("run-protocol", "sw/jspe_asm.py"), ("setup", "This machine"), ("software", "make swtest"),
                                        ("netlist-test", "make gl-fetch"), ("board", "mpremote run"), ("everything", "make swtest-all")])
def test_help_runs_nothing(task, text):
    rc, out = sh("help", task)
    assert rc == 0 and text in out and "PASS  " not in out


@pytest.mark.parametrize("args", [["nonsense"], ["check", "X=1"], ["--nonsense"], ["check", "--jobs", "0"], ["scenario", "PROTOCOL=a;b"],
                                  ["run-protocol", "BACKEND=board"], ["check", "--log"]])
def test_wrong_command_line_is_status_2(args):
    assert sh(*args)[0] == 2


def test_two_tasks_from_another_folder(tmp_path):  # both only explain, so nothing has to be installed
    rc, out = sh("gate-level", "layout", "--jobs", "3", "--log", "logs", cwd=tmp_path)
    assert rc == 0, out
    assert re.search(r"NOT RUN +gate-level .*\nNOT RUN +layout ", out)
    log = next((tmp_path / "logs").glob("*-gate-level.log")).read_text()
    assert "gh workflow run gds.yaml" in log and "\033" not in out + log


def test_shell_takes_a_command_line_or_words():
    assert "$ X=1 make help" in sh("--dry-run", "shell", "X=1 make help")[1]
    assert "$ echo a\\ b" in sh("--dry-run", "shell", "echo", "a b")[1]


def test_without_setup_it_names_the_command_and_ends_with_2(tmp_path):
    rc, out = sh("assemble", "--log", str(tmp_path), CLEO_VENV=str(tmp_path / "none"))
    assert rc == 2 and "Setup is missing" in out and "./cleo.sh setup" in out
