#!/usr/bin/env python3
# The Python packages of requirements.lock that belong on this platform are installed in those versions.
# usage: check_packages.py   exit 0 = all, 1 = another version, 2 = one is missing. Called by cleo.sh and workspace_check.sh
import os
import re
import sys
from importlib.metadata import PackageNotFoundError, version

LOCK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "requirements.lock")


def main():
    try:
        from packaging.markers import Marker
    except ImportError:
        print("no packages installed")
        return 2
    n, bad, rc = 0, [], 0
    for line in open(LOCK):
        m = re.match(r"([\w.-]+)==([\w.]+)(?: ; (.*?))? *\\?$", line)
        if not m or m[3] and not Marker(m[3]).evaluate():
            continue
        n += 1
        try:
            have = version(m[1])
        except PackageNotFoundError:
            have = "nothing"
        if have != m[2]:
            bad.append("%s: %s expected, %s installed" % (m[1], m[2], have))
            rc = 2 if have == "nothing" else rc or 1
    print("\n".join(bad) or "%d packages as in requirements.lock" % n)
    return rc


sys.exit(main())
