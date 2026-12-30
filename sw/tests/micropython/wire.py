# MicroPython side of sw/tests/run_micropython.py (D637): the board's hardware is the simulator in another process. One
# request and one answer per call, as JSON lines on two pipes; an answer also carries what the DMA wrote meanwhile.
import json
import os
import uctypes

_r = open(int(os.getenv("WIRE_R")), "rb")
_w = open(int(os.getenv("WIRE_W")), "wb")
ERRORS = {"ValueError": ValueError, "OSError": OSError, "TimeoutError": OSError}


def enc(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, (bytes, bytearray)):
        return {"b": v.hex()}
    if isinstance(v, dict):
        return {"d": dict((k, enc(x)) for k, x in v.items())}
    if hasattr(v, "_id"):
        return {"o": v._id}
    return [enc(x) for x in v]


def dec(v):
    if isinstance(v, dict):
        return bytes.fromhex(v["b"]) if "b" in v else proxy(v["o"])
    return v


def call(target, name, *a, **k):
    _w.write((json.dumps([target, name, enc(a), enc(k)["d"]]) + "\n").encode())
    d = json.loads(_r.readline())
    for at, data in d.get("dma", ()):
        data = bytes.fromhex(data)
        uctypes.bytearray_at(at, len(data))[:] = data
    if "x" in d:
        raise ERRORS.get(d["x"][0], RuntimeError)(d["x"][1])
    return dec(d["r"])


def proxy(i):
    class P:
        _id = i

        def __getattr__(self, n):
            return call(i, "get " + n)

        def __setattr__(self, n, v):
            call(i, "set " + n, v)

        def __call__(self, *a, **k):
            return call(i, "()", *a, **k)
    return P()
