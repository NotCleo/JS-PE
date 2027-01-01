# SPDX-License-Identifier: Apache-2.0
# Puts the files of a release together from a built project (create_project.tcl ... build):
#   cleo-nexys-remote.zip  run.tcl, cleo.bit, cleo.ltx, SHA256SUMS, README.txt: all that is needed beside the board
#   cleo_nexys.xpr.zip     the project: our sources, the block design, the settings of AMD's IPs, the reports. AMD's licence does
#                          not allow passing on its generated HDL and netlists; Vivado makes them again with "Generate Output Products"
#   steps.md, SHA256SUMS
# usage: release.py <project folder> <output folder> [tag: links of steps.md point to it instead of main]
import getpass
import hashlib
import os
import re
import shutil
import socket
import sys
import zipfile

F = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(F, "tools"))
import redact                                                    # noqa: E402


def private(b):
    return [x for x in {getpass.getuser(), socket.gethostname()} if len(x) > 2 and x not in ("user", "host", "root")
            and re.search(rb"(?<![a-zA-Z])%s(?![a-zA-Z])" % re.escape(x.encode()), b, re.I)] + (["/home/"] if re.search(rb"/home/(?!user\b)[a-z0-9]", b) else [])


ZIPS = {"cleo_nexys": "cleo_nexys.xpr.zip", "cleo-nexys-remote": "cleo-nexys-remote.zip"}


def sums(d, files):
    with open(os.path.join(d, "SHA256SUMS"), "w") as f:
        for n in files:
            f.write("%s  %s\n" % (hashlib.sha256(open(os.path.join(d, n), "rb").read()).hexdigest(), n))


def pack(z, top):
    bad = 0
    for d, _, fs in sorted(os.walk(top)):
        for n in sorted(fs):
            p = os.path.join(d, n)
            rel = os.path.relpath(p, os.path.dirname(top))
            if n.endswith(".rpt"):
                t = redact.clean(open(p, errors="replace").read())
                open(p, "w").write(t)
            w = private(open(p, "rb").read()) + private(rel.encode())
            if w:
                print("PRIVATE %s: %s" % (rel, ", ".join(w)))
                bad += 1
            if n.endswith((".dcp", ".vhd", ".vhdl", ".edf", ".edn")) or "/.gen" in p:
                print("NOT OURS " + rel)
                bad += 1
            z.write(p, rel)
    return bad


def main(prj, out, ref="main"):
    shutil.rmtree(out, ignore_errors=True)
    top = os.path.join(out, "tree", "cleo_nexys")
    os.makedirs(top)
    run = os.path.join(prj, "cleo_nexys.runs", "impl_1")
    small = os.path.join(out, "tree", "cleo-nexys-remote")
    os.makedirs(small)
    for e in ("bit", "ltx"):
        shutil.copy(os.path.join(run, "cleo_nexys_wrapper." + e), os.path.join(small, "cleo." + e))
    for n in ("run.tcl", "README.txt"):
        shutil.copy(os.path.join(F, "vivado", n), small)
    sums(small, ["run.tcl", "cleo.bit", "cleo.ltx", "README.txt"])
    with open(os.path.join(out, "steps.md"), "w") as f:
        f.write(open(os.path.join(F, "steps.md")).read().replace("/blob/main/", "/blob/%s/" % ref))
    shutil.copy(os.path.join(F, "..", "LICENSE"), top)
    shutil.copytree(os.path.join(prj, "cleo_nexys.srcs"), os.path.join(top, "cleo_nexys.srcs"))
    shutil.copytree(os.path.join(prj, "reports"), os.path.join(top, "reports"))
    s = open(os.path.join(prj, "cleo_nexys.xpr")).read()
    s = re.sub(r'(<Project [^>]*Path=")[^"]*"', r'\1cleo_nexys.xpr"', s)
    open(os.path.join(top, "cleo_nexys.xpr"), "w").write(s)
    bad = 0
    for d in (top, small):
        with zipfile.ZipFile(os.path.join(out, ZIPS[os.path.basename(d)]), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            bad += pack(z, d)
    shutil.rmtree(os.path.join(out, "tree"))
    bad += bool(private(open(os.path.join(out, "steps.md"), "rb").read()))
    files = list(ZIPS.values()) + ["steps.md"]
    sums(out, files)
    for n in files:
        print("%-22s %6.1f MB" % (n, os.path.getsize(os.path.join(out, n)) / 1e6))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
