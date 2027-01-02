# sw/trial/new_protocol.py and sw/trial/template keep working (docs/06_flexibility_trial.md run checklist): both kinds of
# row render, nothing is written for a pool id before the draw, and the stub program assembles and passes its ISS test.
import datetime
import importlib.util
import os
import py_compile
import shutil
import sys
import types
import pytest
import harness
from harness import ROOT

sys.path.insert(0, os.path.join(ROOT, "sw", "trial"))
import new_protocol as npr                                            # noqa: E402
from draw import POOL                                                 # noqa: E402

UTC = datetime.timezone.utc
AFTER = npr.DRAW + datetime.timedelta(seconds=1)


def tree(tmp):
    for d in ("docs/spec/programs", "sw/tests", "test"):
        os.makedirs(tmp / d)
    for f in ("docs/06_flexibility_trial.md", "test/Makefile"):
        shutil.copy(os.path.join(ROOT, f), tmp / f)
    return str(tmp)


def test_nothing_for_a_pool_id_before_the_draw():
    before = npr.DRAW - datetime.timedelta(seconds=1)
    for pid in POOL:
        with pytest.raises(SystemExit):
            npr.refuse_before_draw(pid, before)
        npr.refuse_before_draw(pid, npr.DRAW)
    npr.refuse_before_draw("zzdry", before)


def test_every_pool_row_is_found_and_rows_1_to_15_name_a_decoder(tmp_path):
    root = tree(tmp_path)
    for k, pid in enumerate(POOL):
        r = npr.pool_row(root, pid)
        assert r["ROW"] == str(k + 1)
        assert bool(r["DECODER"]) == (k < 15), (pid, r["CHECKED"])


@pytest.mark.parametrize("pid, dry, ref", [("zzdry", True, False), ("zzref", True, True), ("dcf77", False, False),
                                           ("hdlc", False, False)])
def test_render_and_stub_passes_the_iss_test(tmp_path, monkeypatch, pid, dry, ref):
    root = tree(tmp_path)
    sigrok = npr.make(root, pid, dry, AFTER, ref)
    assert sigrok == (pid in ("zzdry", "dcf77"))
    names = ["docs/spec/programs/%s.s" % pid, "docs/spec/programs/%s_design.md" % pid, "sw/tests/test_trial_%s.py" % pid,
             "test/test_trial_%s.py" % pid]
    for n in names:
        assert os.path.exists(os.path.join(root, n)), n
        text = open(os.path.join(root, n)).read()
        assert "#@" not in text, n
    ref_file = os.path.join(root, "sw/tests/trial_%s_ref.py" % pid)
    assert os.path.exists(ref_file) == (not sigrok)
    for n in names + ([ref_file] if not sigrok else []):
        if n.endswith(".py"):
            py_compile.compile(os.path.join(root, n), doraise=True)
    assert open(os.path.join(root, "test/Makefile")).read().count("test_trial_%s" % pid) == 1
    monkeypatch.setattr(harness, "PROG", os.path.join(root, "docs/spec/programs"))
    spec = importlib.util.spec_from_file_location("t_" + pid, os.path.join(root, "sw/tests/test_trial_%s.py" % pid))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.test_bytes_arrive_back_to_back()
    # a pad that stays low, then one that rises at cycle 10: low before the first edge (D466)
    idle = types.SimpleNamespace(uo=0, cycle=0)
    p = m.Partner()
    p.step(idle)
    assert p.edges == [] and p.level(0) == 0 and p.frames() == []
    idle.uo, idle.cycle = 1, 10
    p.step(idle)
    assert (p.level(9), p.level(10)) == (0, 1)
    if not sigrok:
        spec = importlib.util.spec_from_file_location("r_" + pid, ref_file)
        r = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(r)
        assert r.level([], 0) == 0 and r.decode([]) == []
        assert (r.level([(10, 1)], 9), r.level([(10, 1)], 10)) == (0, 1)


def test_second_run_refuses_to_overwrite(tmp_path):
    root = tree(tmp_path)
    npr.make(root, "zzdry", True, AFTER)
    with pytest.raises(SystemExit):
        npr.make(root, "zzdry", True, AFTER)
