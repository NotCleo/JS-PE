# pytest plugin (docs/spec/cycles_design.md): records the ISS of every test chip that boots a wanted image.
# SCN_WANT = json {image sha1: ...}, SCN_OUT = folder; one pickle per test and image: pads, host bytes, clocks
import hashlib, json, os, pickle, re, signal, sys, time
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sw"))
import jspe_iss  # noqa: E402

WANT = json.load(open(os.environ["SCN_WANT"])) if "SCN_WANT" in os.environ else {}
OUT, LIMIT = os.environ.get("SCN_OUT"), float(os.environ.get("SCN_LIMIT", "0"))
node, recs = [None], []
_boot, _step = jspe_iss.Chip.boot, jspe_iss.Chip.step


def sha(img):
    return hashlib.sha1(img.bin_bytes()).hexdigest()


def boot(self, img, *a, **k):
    h = sha(img)
    if h in WANT and not getattr(self, "rec", None):
        self.rec = dict(node=node[0], sha=h, pads=[], host=[], t0=self.cycle)
        recs.append((self, self.rec))
    return _boot(self, img, *a, **k)


def step(self, ui_in=0, uio_in=0, uio_neg=None):
    r = getattr(self, "rec", None)
    if r is None:
        return _step(self, ui_in, uio_in, uio_neg)
    n_in = [len(q) for q in self.host_in]
    head = [q[0] if q else None for q in self.host_in]
    n_out = [len(q) for q in self.host_out]
    t = self.cycle
    _step(self, ui_in, uio_in, uio_neg)
    for e in range(4):
        if len(self.host_in[e]) < n_in[e]:
            r["host"].append((t, "in", e, head[e]))
        if len(self.host_out[e]) > n_out[e]:
            r["host"].append((t, "out", e, self.host_out[e][-1][1]))
    v = (ui_in & 255, uio_in & 255, self.uo, self.uio_out, self.uio_oe)
    if not r["pads"] or r["pads"][-1][1:] != v:   # inputs: sampled at clock t; outputs: valid from clock t + 1
        r["pads"].append((t,) + v)


jspe_iss.Chip.boot, jspe_iss.Chip.step = boot, step


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    node[0] = item.nodeid
    recs.clear()
    if LIMIT:
        def late(*a):
            pytest.skip("over the time limit")
        signal.signal(signal.SIGALRM, late)
        signal.setitimer(signal.ITIMER_REAL, LIMIT)
    t = time.time()
    res = yield
    signal.setitimer(signal.ITIMER_REAL, 0)
    for k, (c, r) in enumerate(recs):
        r.update(ok=res.excinfo is None, end=c.cycle, t_run=getattr(c, "t_run", None), secs=time.time() - t)
        name = re.sub(r"[^A-Za-z0-9_.-]+", "_", item.nodeid.split("/")[-1])
        with open(os.path.join(OUT, "%s__%s__%d.pkl" % (r["sha"][:10], name, k)), "wb") as f:
            pickle.dump(r, f)
