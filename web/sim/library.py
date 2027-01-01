# The sources that the editor of the page runs (sources.zip) and the list of its programs (library.json). usage: library.py <folder>
import glob, json, os, re, shutil, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CODE = ["sw/jspe_asm.py", "sw/isa_def.py", "sw/jspe_iss.py", "sw/jspe_lint.py", "host/jspe.py", "host/image_rules.py", "scripts/fit.py", "scripts/scn_load.py",
        "web/sim/py/editor.py", "web/sim/examples/blink.s"]
TEMPLATE = "sw/trial/template/prog.s"


def first(path):  # what the first line says after the name, without the link to a design note
    return re.sub(r" *\([^()]*(?:_design\.md|D\d+)[^()]*\)|\.$", "", open(path, encoding="utf-8").readline().split(" - ", 1)[-1].strip())


os.chdir(ROOT)
programs = sorted(glob.glob("docs/spec/programs/*.s"))
with zipfile.ZipFile(os.path.join(sys.argv[1], "sources.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in CODE + programs + sorted(glob.glob("docs/spec/programs/*.inc")):
        z.writestr(zipfile.ZipInfo(f), open(f, "rb").read(), zipfile.ZIP_DEFLATED)
os.makedirs(os.path.join(sys.argv[1], "programs"), exist_ok=True)
for f in programs:
    shutil.copy(f, os.path.join(sys.argv[1], "programs"))
json.dump(dict(template=open(TEMPLATE, encoding="utf-8").read().replace("@ID@", "mine"), programs=[dict(file=f, name=os.path.basename(f)[:-2], what=first(f)) for f in programs]),
          open(os.path.join(sys.argv[1], "library.json"), "w"), separators=(",", ":"))
