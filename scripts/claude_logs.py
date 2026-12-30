# The local Claude Code logs of this project: where they are and which sessions belong to it (prompt_list.py, ai_tokens.py).
# Log folders: --logs DIR [DIR ...], or CLEO_CLAUDE_LOGS (several joined by ":"), or ~/.claude.
import glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def roots(argv):
    if "--logs" in argv:
        got = []
        for a in argv[argv.index("--logs") + 1:]:
            if a.startswith("--"):
                break
            got.append(a)
    else:
        got = [d for d in os.environ.get("CLEO_CLAUDE_LOGS", "").split(os.pathsep) if d] or ["~/.claude"]
    got = [os.path.abspath(os.path.expanduser(d)) for d in got]
    bad = [d for d in got if not os.path.isdir(d)]
    if bad or not got:
        sys.exit("no such log folder: %s (--logs DIR [DIR ...] or CLEO_CLAUDE_LOGS)" % (", ".join(bad) or "none given"))
    return list(dict.fromkeys(got))


def origin(folder):
    # owner/name of the remote of a checkout, however it is written; None: no remote or no repository of its own
    g = subprocess.run(["git", "-C", folder, "config", "--local", "remote.origin.url"], capture_output=True, text=True)
    return re.sub(r"\.git$", "", g.stdout.strip().rstrip("/")).replace(":", "/").split("/")[-2:] if g.stdout.strip() else None


class Project:
    # the main checkout, its worktrees, other clones beside it, and removed worktrees that stood beside it as <main>-<name>
    def __init__(self, root=ROOT):
        g = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=root, capture_output=True, text=True)
        self.trees = re.findall(r"(?m)^worktree (.+)$", g.stdout) or [root]
        self.main = self.trees[0]
        other = [p for p in glob.glob(glob.escape(self.main) + "-*") if os.path.isdir(p) and p not in self.trees
                 and (origin(self.main) is None or origin(p) != origin(self.main))]                # another project
        alt = lambda ps: "|".join(map(re.escape, ps))
        self.rx = re.compile((r"(?!(?:%s)(?:/|$))" % alt(other) if other else "") +
                             r"(?:%s(?:-\w+)?|%s)(?:/|$)" % (re.escape(self.main), alt(self.trees)))

    def has(self, folder):
        return bool(self.rx.match(folder or ""))

    def sessions(self, root):
        # log files that can hold sessions of this project: Claude Code names a folder after the path, other signs as "-"
        pre = tuple(re.sub(r"[^A-Za-z0-9]", "-", p) for p in self.trees)
        return sorted(f for d in glob.glob(glob.escape(root) + "/projects/*") if os.path.basename(d).startswith(pre)
                      for f in glob.glob(glob.escape(d) + "/**/*.jsonl", recursive=True))
