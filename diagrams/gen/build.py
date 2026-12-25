import json
import os
import sys

import dg
from dg import D

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "diagrams")
REG = []


def write(d, base):
    os.makedirs(os.path.dirname(base), exist_ok=True)
    for th in ("light", "dark"):
        with open(f"{base}.{th}.svg", "w") as f:
            f.write(d.render(th))


def save(d, folder, name, steps_md=True, bullets=None, sources=None):
    write(d, os.path.join(OUT, folder, name))
    REG.append(dict(folder=folder, name=name, title=d.title, steps=getattr(d, "step_groups", None),
                    bullets=bullets, sources=sources))


def example(d, name):
    # a drawing of diagrams/template/: build/diagram_template/ or the folder given on the command line; exit 1 if a text does not fit
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "diagram_template")
    write(d, os.path.join(out, name))
    print("\n".join(dg.WARN + [os.path.join(out, f"{name}.{th}.svg") for th in ("light", "dark")]))
    sys.exit(1 if dg.WARN else 0)


def finish():
    with open(os.path.join(OUT, "_registry.json"), "w") as f:
        json.dump(REG, f, indent=1)
