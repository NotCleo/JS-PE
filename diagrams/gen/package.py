# PNG copies at 2x of every drawing in build/png/ (not committed), for the gallery; run.py first. RSVG = path of rsvg-convert
import glob
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
jobs = []
for f in sorted(glob.glob(f"{OUT}/[0-9][0-9]_*/**/*.svg", recursive=True)):
    png = f"{OUT}/build/png/{os.path.relpath(f, OUT)[:-4]}.png"
    os.makedirs(os.path.dirname(png), exist_ok=True)
    jobs.append([os.environ.get("RSVG", "rsvg-convert"), "-z", "2", f, "-o", png])
with ThreadPoolExecutor(8) as ex:
    list(ex.map(lambda c: subprocess.run(c, check=True), jobs))
for f in glob.glob(f"{OUT}/build/png/07_wiring/*.png"):
    Image.open(f).convert("RGBA").quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(f, optimize=True)  # flat colours: a third of the size
print(len(jobs), "PNG files")
