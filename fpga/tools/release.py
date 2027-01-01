# SPDX-License-Identifier: Apache-2.0
# Puts the files of a release together from a built project (create_project.tcl ... build): cleo_nexys.bit, cleo_nexys.ltx,
# capture.tcl, cleo_nexys.xpr.zip, steps.md, SHA256SUMS. The project archive holds our sources, the block design, the settings of AMD's
# IPs, the reports and the script with its checker; AMD's licence does not allow passing on its generated HDL and netlists, and
# Vivado makes them again with "Generate Output Products".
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


def main(prj, out, ref="main"):
    shutil.rmtree(out, ignore_errors=True)
    top = os.path.join(out, "tree", "cleo_nexys")
    os.makedirs(top)
    run = os.path.join(prj, "cleo_nexys.runs", "impl_1")
    for e in ("bit", "ltx"):
        shutil.copy(os.path.join(run, "cleo_nexys_wrapper." + e), os.path.join(out, "cleo_nexys." + e))
        shutil.copy(os.path.join(out, "cleo_nexys." + e), top)
    shutil.copy(os.path.join(F, "vivado", "capture.tcl"), out)
    shutil.copy(os.path.join(F, "vivado", "capture.tcl"), top)
    with open(os.path.join(out, "steps.md"), "w") as f:
        f.write(open(os.path.join(F, "steps.md")).read().replace("/blob/main/", "/blob/%s/" % ref))
    shutil.copy(os.path.join(F, "..", "LICENSE"), top)
    for n in ("fpga/tools/check_ila.py", "sw/jspe_iss.py", "sw/jspe_asm.py", "sw/jspe_lint.py", "sw/isa_def.py"):
        os.makedirs(os.path.join(top, "check"), exist_ok=True)
        shutil.copy(os.path.join(F, "..", n), os.path.join(top, "check"))
    shutil.copytree(os.path.join(prj, "cleo_nexys.srcs"), os.path.join(top, "cleo_nexys.srcs"))
    shutil.copytree(os.path.join(prj, "reports"), os.path.join(top, "reports"))
    s = open(os.path.join(prj, "cleo_nexys.xpr")).read()
    s = re.sub(r'(<Project [^>]*Path=")[^"]*"', r'\1cleo_nexys.xpr"', s)
    open(os.path.join(top, "cleo_nexys.xpr"), "w").write(s)
    bad = 0
    z = zipfile.ZipFile(os.path.join(out, "cleo_nexys.xpr.zip"), "w", zipfile.ZIP_DEFLATED, compresslevel=9)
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
    z.close()
    shutil.rmtree(os.path.join(out, "tree"))
    files = ["cleo_nexys.xpr.zip", "cleo_nexys.bit", "cleo_nexys.ltx", "capture.tcl", "steps.md"]
    with open(os.path.join(out, "SHA256SUMS"), "w") as f:
        for n in files:
            b = open(os.path.join(out, n), "rb").read()
            if n != "cleo_nexys.xpr.zip" and private(b):
                print("PRIVATE %s: %s" % (n, private(b)))
                bad += 1
            f.write("%s  %s\n" % (hashlib.sha256(b).hexdigest(), n))
            print("%-20s %6.1f MB" % (n, len(b) / 1e6))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
