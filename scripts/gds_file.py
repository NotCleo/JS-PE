#!/usr/bin/env python3
# usage: gds_file.py <gds run id> <artifact> <member>=<out> ...   (* in a member: the number of a flow step, which differs between runs)
# Single members of a GDS run's artifact by HTTP range requests (gl_netlist.py), never the whole zip
import fnmatch
import io
import sys
import zipfile

import gl_netlist as g

run, art = sys.argv[1:3]
ids = g.gh("api", "repos/%s/actions/runs/%s/artifacts" % (g.REPO, run),
           "--jq", '.artifacts[] | select(.name == "%s") | .id' % art).split()
if not ids:
    sys.exit("run %s has no artifact %s" % (run, art))
raw = g.RangeFile(g.blob_url(ids[0]))
with zipfile.ZipFile(io.BufferedReader(raw, 1 << 18)) as z:
    for pair in sys.argv[3:]:
        member, out = pair.rsplit("=", 1)
        found = fnmatch.filter(z.namelist(), member)
        if len(found) != 1:
            sys.exit("%s of run %s: %d files match %s, expected 1" % (art, run, len(found), member))
        data = z.read(found[0])
        with open(out, "wb") as f:
            f.write(data)
        print("%s: %d bytes" % (out, len(data)))
print("transferred %.1f of %.1f MB" % (raw.got / 1e6, raw.size / 1e6))
