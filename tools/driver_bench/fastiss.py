# The simulator under PyPy. sw/jspe_iss.py copies records through __dict__ three times a clock, which PyPy does slowly;
# here the module is loaded with those lines written out, in memory only: the file stays as it is. Import this first.
import importlib.util
import os
import platform
import sys

SW = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "sw")
LINES = [("n = SimpleNamespace(**self.__dict__)", "n = _copy(self)"),
         ("self.__dict__.update(n.__dict__)", "_copy_back(self, n)")]
_shapes, _copies = {}, {}


def record(**k):
    names = tuple(k)
    c = _shapes.get(names)
    if c is None:
        ns = {}
        exec("class Record:\n def __init__(self, %s):\n%s" % (
            ", ".join(names), "".join("  self.%s = %s\n" % (n, n) for n in names)), ns)
        c = _shapes[names] = ns["Record"]
    return c(**k)


class State:
    pass


def _mover(names):
    ns = {}
    exec("def move(a, b):\n" + "".join(" a.%s = b.%s\n" % (n, n) for n in names), ns)
    return ns["move"]


def _copy(eng):
    n = len(eng.__dict__)
    if n not in _copies:
        _copies[n] = _mover(list(eng.__dict__))
    new = State()
    _copies[n](new, eng)
    return new


def _copy_back(eng, new):
    n = len(new.__dict__)
    if n not in _copies:
        _copies[n] = _mover(list(new.__dict__))
    _copies[n](eng, new)


def load():
    spec = importlib.util.spec_from_file_location("jspe_iss", SW + "/jspe_iss.py")
    src = open(spec.origin).read()
    for old, new in LINES:
        assert src.count(old) == 1, "sw/jspe_iss.py has changed: %s" % old
        src = src.replace(old, new)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, SW)
    sys.modules["jspe_iss"] = m
    m._copy, m._copy_back = _copy, _copy_back
    exec(compile(src, spec.origin, "exec"), m.__dict__)
    m.SimpleNamespace = record


if platform.python_implementation() == "PyPy" or os.environ.get("FASTISS"):
    load()
