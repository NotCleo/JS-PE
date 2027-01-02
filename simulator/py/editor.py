# Runs in the page (Pyodide): checks a program against those on the chip with scripts/fit.py, and loads, starts, stops and removes
# programs with host/jspe.py. The page gives `bridge`: cmd(hex), idle(), read() -> hex and ticks(); read() lets the chip run on.
import glob, json, os, re, shutil, sys, types

ROOT, WORK = "/cleo", "/work"
sys.path[:0] = [os.path.join(ROOT, d) for d in ("sw", "host", "scripts")]
import fit
import jspe
from jspe_asm import Assembler, AsmError

os.makedirs(WORK, exist_ok=True)
for f in glob.glob(fit.PROG + "/*.inc"):
    shutil.copy(f, WORK)
_options = fit.options
locked = set()                            # files of programs on the chip: fit.py may not move them
fit.options = lambda path, word: [] if path in locked else _options(path, word)


class Port:                               # the port of host/jspe.py on the page's wire
    def __init__(self, bridge):
        self.b = bridge

    def cmd(self, d):
        self.b.cmd(bytes(d).hex())

    cmd_noflow = cmd

    def flow(self, on):
        pass

    def txdone(self):
        return bool(self.b.idle())

    def read(self):
        return bytes.fromhex(self.b.read())


class Desk:
    def __init__(self, bridge):
        self.port = Port(bridge)
        jspe.time = types.SimpleNamespace(ticks_ms=lambda: int(bridge.ticks()), ticks_diff=lambda a, b: a - b)
        jspe.UartPort = lambda *a: self.port
        self.reset("{}")

    def reset(self, state):               # state: what examples.py noted after the example's load, {} after a reset of the chip
        s = json.loads(state)
        self.k = jspe.Link(None, s.get("hz", 50_000_000))
        self.run, self.map, self.last = [], fit.DEFAULT, None
        if "link" in s:
            self.k.pads, self.k.idle = ({int(a): v for a, v in s["link"][x].items()} for x in ("pads", "idle"))
            self.k.loaded = s["link"]["loaded"]
            for p in s["files"]:
                path = os.path.join(ROOT, p["file"])
                self.run.append(dict(path=path, defs=p["defs"], engines=p["engines"]))
            self.map = s["slots"]

    def clock(self, hz):
        self.k.clk_hz = hz

    def check(self, req):
        q = json.loads(req)
        self.last = None
        name = re.sub(r"\W", "_", q["name"]) or "program"
        want = q["engine"]                # None: any free one
        others = [] if q["alone"] else [p for p in self.run if want is None or want not in p["engines"]]
        names = {os.path.basename(p["path"]) for p in others}
        n = next(x for x in [name] + ["%s_%d" % (name, k) for k in range(2, 9)] if x + ".s" not in names)
        f = n + ".s"
        path = os.path.join(WORK, f)
        with open(path, "w", encoding="utf-8") as h:
            h.write(q["text"])
        fit._text.pop(path, None)
        for k in [k for k in fit._cache if k[0] == path]:
            del fit._cache[k]
        locked.clear()
        locked.update(p["path"] for p in others)
        defs = {"%s:%s" % (os.path.basename(p["path"]), k): v for p in others for k, v in p["defs"].items()}
        bad, wired = [], set()
        for o in q["defs"].split():
            k, eq, v = o.partition("=")
            if k == "wired":              # pads that two programs share on purpose
                wired |= set(v.split(","))
                continue
            if not eq or not re.fullmatch(r"\w+", k):
                bad.append(("options", "%s: write NAME=value" % o))
            elif not re.search(r"(?m)^\s*\.equ +%s," % k, q["text"]):
                bad.append(("options", "the program has no .equ %s" % k))
            defs["%s:%s" % (f, k)] = v
        own = _options(path, "engine")
        if want is not None and own:
            defs.setdefault("%s:%s" % (f, own[0]), str(want))
        if bad:
            return self.answer(bad)
        m = self.map if others else None
        try:
            us, bad = fit.fit([p["path"] for p in others] + [path], defs, m, self.k.clk_hz, wired)
            if bad:
                return self.answer(bad, others)
            fit.whole(us)                 # the proof: the assembler takes all of them as one image
            u = us[-1]
            if want is not None and want not in u.engines:
                return self.answer([("engines", "%s runs on %s only and has no option for another engine" % (f, " and ".join("E%d" % e for e in u.engines)))])
            a = fit.Build([(path, q["text"])], u.defs, u.map)
            img = a.run()
        except (AsmError, ValueError, KeyError, IndexError) as x:
            return self.answer([("build", str(x) or type(x).__name__)])
        if others:
            img.slotmap = None            # the map stays: the chip refuses to change it while an engine runs
        self.last = dict(path=path, use=u, image=img.bin_bytes(), keep=bool(others), map=u.map)
        late = [dict(line=d["line"], limit=d["n"], worst=d["bound"]) for d in img.deadlines]
        return json.dumps(dict(ok=True, name=n, engines=u.engines, words=fit.spans(u.words), count=len(u.words), data=fit.spans(u.data), pads=fit.pads(u),
                               slots=fit.mapname(u.map), deadlines=late, clock=u.clk, moved=[x.split(":", 1)[1] for x in fit.changes([u])],
                               notes=[x.split(": ", 1)[1] for x in fit.advice(us) if x.startswith(f) and "no .deadline" not in x],
                               keeps=[os.path.basename(p["path"])[:-2] for p in others], listing=img.lst_text()))

    def answer(self, bad, others=()):
        out = []
        for kind, text in bad:
            text = text.replace(WORK + "/", "").replace(ROOT + "/", "").replace("--wired ", "add to the options wired=")
            for p in others:              # locked by this page, not by its source
                b = os.path.basename(p["path"])
                text = text.replace("%s has no ORG option to move it" % b, "%s is on the chip and stays where it is" % b)
            at = re.search(r"\.s:(\d+)", text)
            out.append(dict(kind=kind, text=text, line=int(at[1]) if at else None))
        return json.dumps(dict(ok=False, problems=out))

    def load(self, run):                  # the program of the last check
        x = self.last
        mine = set(x["use"].engines)
        gone = [p for p in self.run if not x["keep"] or mine & set(p["engines"])]
        rest = sorted({e for p in gone for e in p["engines"]} - mine)
        if x["keep"] and rest:
            self.k.remove(*rest)
        with open("/work/image.bin", "wb") as h:
            h.write(x["image"])
        self.k.load("/work/image.bin", keep=x["keep"], run=run)
        self.run = [p for p in self.run if p not in gone] + [dict(path=x["path"], defs=x["use"].defs, engines=x["use"].engines)]
        self.map = x["map"]
        return self.state([e for p in gone for e in p["engines"]] + list(mine))

    def start(self, e):
        self.k.start(*self.all_of(e))
        self.k.sent()
        return self.state([])

    def stop(self, e):
        self.k.stop(*self.all_of(e))
        self.k.sent()
        return self.state([])

    def remove(self, e):
        es = self.all_of(e)
        self.k.remove(*es)
        self.run = [p for p in self.run if e not in p["engines"]]
        return self.state(es)

    def all_of(self, e):                  # a program on two engines starts and stops as one
        return next((p["engines"] for p in self.run if e in p["engines"]), [e])

    def state(self, touched):             # engine -> program, and the pads it drives
        out = {}
        for p in self.run:
            u = fit.use(p["path"], p["defs"], self.map)
            for e in p["engines"]:
                w = sorted(u.words)
                out[e] = dict(program=u.file[:-2], words=fit.spans(w), pads=fit.pads(u))
        return json.dumps(dict(engines=out, touched=sorted(set(touched))))
