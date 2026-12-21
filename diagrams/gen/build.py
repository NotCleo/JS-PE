import os
import sys
import json
import subprocess
from dg import D

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REG = []


def save(d, folder, name, steps_md=True, bullets=None, sources=None):
    os.makedirs(os.path.join(OUT, folder), exist_ok=True)
    base = os.path.join(OUT, folder, name)
    for th in ("light", "dark"):
        with open(f"{base}.{th}.svg", "w") as f:
            f.write(d.render(th))
    REG.append(dict(folder=folder, name=name, title=d.title, steps=getattr(d, "step_groups", None),
                    bullets=bullets, sources=sources))


def finish():
    with open(os.path.join(OUT, "_registry.json"), "w") as f:
        json.dump(REG, f, indent=1)
