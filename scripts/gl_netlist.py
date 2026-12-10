#!/usr/bin/env python3
# usage: gl_netlist.py <gds run id> [out.v]
# Netlist of a GDS run by HTTP range requests into its tt_submission artifact: only the zip directory and three
# members are transferred. Prints commit and PDK version; writes `pdk=<version>` to $GITHUB_OUTPUT when set.
import io
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile

REPO = os.environ.get("GITHUB_REPOSITORY", "NotCleo/JS-PE")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


class RangeFile(io.RawIOBase):
    def __init__(self, url):
        self.url, self.pos, self.got = url, 0, 0
        self.size = int(self.fetch(0, 0)[1].rsplit("/", 1)[1])

    def fetch(self, a, b):
        req = urllib.request.Request(self.url, headers={"Range": "bytes=%d-%d" % (a, b)})
        with urllib.request.urlopen(req, timeout=120) as r:
            assert r.status == 206, "server ignored the range request"
            data = r.read()
            self.got += len(data)
            return data, r.headers["Content-Range"]

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = off + (0, self.pos, self.size)[whence]
        return self.pos

    def readinto(self, buf):
        n = min(len(buf), self.size - self.pos)
        if n <= 0:
            return 0
        data = self.fetch(self.pos, self.pos + n - 1)[0]
        buf[:len(data)] = data
        self.pos += len(data)
        return len(data)


def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout.strip()


def blob_url(artifact):
    # the API answers with a redirect to a signed URL; the token must not follow it there
    token = os.environ.get("GH_TOKEN") or gh("auth", "token")
    req = urllib.request.Request("https://api.github.com/repos/%s/actions/artifacts/%s/zip" % (REPO, artifact),
                                 headers={"Authorization": "Bearer " + token})
    try:
        urllib.request.build_opener(NoRedirect).open(req, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 302:
            return e.headers["Location"]
        raise
    sys.exit("artifact %s: no redirect" % artifact)


def main(run, out):
    ids = gh("api", "repos/%s/actions/runs/%s/artifacts" % (REPO, run),
             "--jq", '.artifacts[] | select(.name == "tt_submission") | .id').split()
    if not ids:
        sys.exit("run %s has no tt_submission artifact" % run)
    raw = RangeFile(blob_url(ids[0]))
    with zipfile.ZipFile(io.BufferedReader(raw, 1 << 18)) as z:
        netlists = [n for n in z.namelist() if n.startswith("tt_submission/") and n.endswith(".v")]
        assert len(netlists) == 1, netlists
        with open(out, "wb") as f:
            f.write(z.read(netlists[0]))
        commit = json.loads(z.read("tt_submission/commit_id.json"))["commit"]
        pdk = json.loads(z.read("tt_submission/pdk.json"))["PDK_VERSION"]
    print("commit %s" % commit)
    print("pdk %s" % pdk)
    print("%s: %d bytes; transferred %.1f of %.1f MB" % (out, os.path.getsize(out), raw.got / 1e6, raw.size / 1e6))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write("pdk=%s\n" % pdk)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "test/gate_level_netlist.v")
