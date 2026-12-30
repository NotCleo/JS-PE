"""Can the comparison fail? Plants faults in cleo_ref.py and looks whether the recorded chip differs.

The ISS runs once per seed; its pads are kept and every faulty model is replayed against them.
Usage: plant.py [--n N] [--single N] [--seed S] [--jobs J] [--clocks C] [parts of names, by commas]
"""
import argparse
import os
import random
import sys
import time
import types
from multiprocessing import Pool

import diff_test as d

SRC = open(d.cleo_ref.__file__).read()
FAULTS = [x.split(' ==> ') for x in open(os.path.join(d.HERE, 'faults.txt')).read().splitlines() if ' ==> ' in x]
REC = []


def record(a):
    level, seed = a
    cs = d.Case(level, seed)
    pins = d.pin_source(random.Random(seed), cs.level0, cs.rates, cs.loopback)
    iss, o = d.new_iss(), (0x10, 0, 0)
    iss.mem[:] = cs.mem
    x_in, out = [], []
    for c, h in enumerate(cs.wave.t):
        x = pins(c, *o) & 0xFFF7 | h << 3
        iss.step(x & 255, x >> 8)
        o = (iss.uo, iss.uio_out, iss.uio_oe)
        x_in.append(x)
        out.append(o)
    return level, seed, cs.mem, x_in, out


def replay(module, rec):
    """Clock of the first difference, or None."""
    level, seed, mem, x_in, out = rec
    ref = module.Cleo(d.KNOWN)
    ref.mem[:] = mem
    for c, (x, o) in enumerate(zip(x_in, out)):
        ref.step(x & 255, x >> 8)
        if (ref.uo, ref.uio_out, ref.uio_oe) != o:
            return c
    return None


def try_fault(a):
    k, limit, order = a
    name, old, new = (x.replace('\\n', '\n') for x in FAULTS[k])
    if SRC.count(old) != 1:
        return name, f'pattern found {SRC.count(old)} times', False
    m = types.ModuleType('faulty')
    exec(compile(SRC.replace(old, new), 'faulty', 'exec'), m.__dict__)
    clocks = 0
    for i in order:
        try:
            c = replay(m, REC[i])
        except Exception as ex:
            return name, f'{type(ex).__name__} in {REC[i][:2]}', True
        if c is not None:
            return name, f'{REC[i][0]} seed {REC[i][1]} clock {c}', True
        clocks += len(REC[i][3])
        if clocks > limit:
            break
    return name, f'not noticed in {clocks} clocks', False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name', nargs='?', default='')
    ap.add_argument('--n', type=int, default=12)
    ap.add_argument('--single', type=int, default=134, help='cases of the level single, 67 instructions')
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--clocks', type=int, default=10 ** 9)
    ap.add_argument('--jobs', type=int, default=min(12, os.cpu_count() or 1))
    a = ap.parse_args()
    t0 = time.time()
    cases = [('directed', k) for k in range(len(d.directed()))]
    cases += [('single', a.seed + i) for i in range(a.single)]
    cases += [(lv, a.seed + i) for i in range(a.n) for lv in ('short', 'long', 'chip', 'link')]
    with Pool(a.jobs) as p:
        REC.extend(p.imap(record, cases))
    print(f'{len(REC)} recordings, {sum(len(r[3]) for r in REC)} clocks, {time.time() - t0:.0f} s', flush=True)
    REC.sort(key=lambda r: len(r[3]))                             # short ones first: most faults show there
    todo = [(k, a.clocks, range(len(REC))) for k in range(len(FAULTS)) if any(x in FAULTS[k][0] for x in a.name.split(','))]
    found = 0
    with Pool(a.jobs) as p:
        for name, text, ok in p.imap_unordered(try_fault, todo):
            found += ok
            if not ok or a.name:
                print(f'  {name}: {text}', flush=True)
    print(f'{found} of {len(todo)} planted faults noticed, {time.time() - t0:.0f} s')
    return 0


if __name__ == '__main__':
    sys.exit(main())
