# Records sigrok cases from the cocotb tests (docs/spec/sigrok_check.md); no-op unless JSPE_SIGROK_OUT is set.
import inspect
import json
import os

from cocotb.utils import get_sim_time

OUT = os.environ.get("JSPE_SIGROK_OUT")


def now():
    return get_sim_time(unit="ns")


def case(family, pd, ann, expected, t0, parse="hex", label="", t1=None, div=1):
    # pd: sigrok -P stack, channels written as @uo0 / @ui7 / @uio4; expected: what the parser must return for the
    # annotation lines `ann` over [t0, t1] (sim ns); div: sample every 10 * div ns
    if not OUT:
        return
    test = next(("%s.%s" % (os.path.basename(f.filename)[:-3], f.function)
                 for f in inspect.stack() if f.function.startswith("test_")), "?")
    with open(OUT, "a") as f:
        f.write(json.dumps(dict(test=test, family=family, pd=pd, ann=ann, expected=expected, t0=t0,
                                t1=now() if t1 is None else t1, parse=parse, label=label, div=div)) + "\n")


def uart(pad, expected, t0, baud, dbits=8, parity="none", family="UART", label="", opts="", **kw):
    # parity / framing errors and warnings are annotation lines too: they fail the hex parser
    pd = "uart:rx=@%s:baudrate=%d:data_bits=%d:parity=%s:format=hex%s" % (pad, round(baud), dbits, parity, opts)
    case(family, pd, "uart=rx-data:rx-parity-err:rx-warnings", list(expected), t0,
         label=label or "%s %d %d%s" % (pad, round(baud), dbits, parity[0].upper()), **kw)
