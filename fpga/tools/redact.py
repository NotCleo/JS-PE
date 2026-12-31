# SPDX-License-Identifier: Apache-2.0
# Takes personal details out of text files before they are shared: user, machine and home folder names, host ids, cable
# serial numbers, process lines. usage: redact.py <file or folder> ...; .log, .rpt, .txt and .csv files are changed in place
import getpass
import os
import re
import socket
import sys


def rules():
    user, host = getpass.getuser(), socket.gethostname()
    r = [(r"^(#|\|)? ?(Host|User|Hostname|Command|Current directory|Working directory|Process ID|Running On|Swap Physical|"
          r"Host memory|Journal file|Log file|Session|CPU.*|Platform)\s*:.*$", r"\1 \2: (removed)")]
    r += [(re.escape(os.path.expanduser("~")), "~"), (r"(~|/home/[^/\s\"']+)/[^\s\"']*?/?(?=(fpga|src|build)/)", ""), (r"/home/[^/\s\"']+", "/home/user"), (r"/tmp/[^\s\"']*/", "/tmp/"),
          (r"\b(Digilent/)?(210\d{3}[0-9A-F]{6,8})\b", "SERIAL")]
    for n, x in ((user, "user"), (host, "host")):
        if len(n) > 2 and n not in ("root", "user", "host"):
            r.append((r"\b%s\b" % re.escape(n), x))
    return [(re.compile(a, re.M), b) for a, b in r]


def clean(s, r=None):
    for a, b in r or rules():
        s = a.sub(b, s)
    return s


def main(argv):
    r = rules()
    for top in argv:
        files = [top] if os.path.isfile(top) else [os.path.join(d, f) for d, _, fs in os.walk(top) for f in fs]
        for p in files:
            if not p.endswith((".log", ".rpt", ".txt", ".csv")):
                continue
            s = open(p, errors="replace").read()
            t = clean(s, r)
            if s != t:
                open(p, "w").write(t)
                print("cleaned " + os.path.basename(p))


if __name__ == "__main__":
    main(sys.argv[1:])
