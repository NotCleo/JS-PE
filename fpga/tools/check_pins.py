# SPDX-License-Identifier: Apache-2.0
# Every pin and I/O standard of our constraint files against Digilent's master files.
import os
import re
import sys

C = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "constr")
PMOD = ["ja[%d]" % k for k in range(8)] + ["jb[0]", "jb[1]"]
MAP = {"arty.xdc": ("Arty-A7-100-Master.xdc", {"btn0": "btn[0]", "peer_out": "jb[2]", "peer_in": "jb[3]"}),
       "nexys_video.xdc": ("Nexys-Video-Master.xdc", {"peer_in": "jb[2]", "peer_out": "jb[3]", "ac_scl": "scl",
                                                      "ac_sda": "sda", "sd_d0": "sd_d[0]", "sd_d3": "sd_d[3]"})}
LINE = re.compile(r"^[#\s]*set_property\s+-dict\s*\{\s*PACKAGE_PIN\s+(\w+)\s+IOSTANDARD\s+(\w+)([^}]*)\}\s*"
                  r"\[\s*get_ports\s+\{?\s*(\w+(?:\[\d+\])?)\s*\}?\s*\]", re.M)


def pins(path):
    return {n: (p, s, "PULLUP" in rest.upper()) for p, s, rest, n in LINE.findall(open(path).read())}


def main():
    bad = 0
    for ours, (master, names) in MAP.items():
        m = pins(os.path.join(C, "digilent", master))
        o = pins(os.path.join(C, ours))
        names = dict(names, **{"pmod[%d]" % k: v for k, v in enumerate(PMOD)})
        for n, (p, s, _) in o.items():
            want = m.get(names.get(n, n))
            if want is None or want[:2] != (p, s):
                print("%s: %s is %s %s, master file: %s" % (ours, n, p, s, want))
                bad += 1
        if len({p for p, _, _ in o.values()}) != len(o):
            print("%s: a pin is used twice" % ours)
            bad += 1
        print("%s: %d pins equal to %s" % (ours, len(o), master))
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
