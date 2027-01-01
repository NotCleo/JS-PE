#!/usr/bin/env python3
# Renames pages of docs/ and rewrites every reference to them: links, paths, bare names, scripts, workflows, drawings, and a second
# repository that links here. A reference is resolved, not matched: docs/spec/isa.md is not docs/isa.md, and a link to a tag or commit stays.
# usage: rename_docs.py [--other DIR]... [--dry] old.md=new.md ...     (names inside docs/; run from the repository root, in a clean checkout)
# prints the bare names it cannot assign; they need a look. In docs/ai/prompt-list/ only the text around the
# prompts is changed: the prompts stay as they were typed.
import os
import re
import subprocess
import sys

PROMPTS = "docs/ai/prompt-list/"
FROZEN = ("src/", "info.yaml", "sw/jspe_asm.py", "sw/jspe_iss.py", "sw/gen_isa.py", "docs/spec/isa.yaml")


def tracked(root):
    return subprocess.run(["git", "-C", root, "ls-files", "-z"], capture_output=True, text=True, check=True).stdout.split("\0")[:-1]


def main():
    args, others, dry = sys.argv[1:], [], "--dry" in sys.argv
    while "--other" in args:
        i = args.index("--other")
        others.append(args[i + 1])
        del args[i:i + 2]
    new = dict(a.split("=") for a in args if a != "--dry")
    here = tracked(".")
    for o, n in new.items():
        if "docs/" + o not in here or "docs/" + n in here:
            sys.exit(f"rename_docs: docs/{o} is missing or docs/{n} exists")
    same = {o for o in new if sum(os.path.basename(p) == o for p in here) > 1}      # another folder has a page of this name
    names = "|".join(re.escape(o).replace(r"\.", r"\\?\.") for o in sorted(new, key=len, reverse=True))
    rx = re.compile(rf"(?P<dir>[\w./:%-]*/)?(?<![\w-])(?P<name>{names})(?![\w-])")
    unsure, count = [], 0

    def fix(root, path, text):
        nonlocal count

        def one(m):
            nonlocal count
            d, raw = m["dir"] or "", m["name"]
            old = raw.replace("\\", "")
            pinned = re.search(r"/(?:blob|tree|raw)/([^/]+)/", d) or re.search(r"raw\.githubusercontent\.com/[^/]+/[^/]+/([^/]+)/", d)
            folder = os.path.normpath(os.path.join(os.path.dirname(path), d)) if d else os.path.dirname(path)
            if pinned:
                hit = pinned[1] == "main" and d.endswith("/main/docs/")
            elif not path.endswith(".md") and re.fullmatch(r"(\.\./)*", d) and (d or text[max(0, m.start() - 2):m.start()] == "]("):
                hit = old not in same or root == "."                                  # text that a script writes into a page
                if old in same:
                    unsure.append(f"{path}: taken as docs/{old}: {text[max(0, m.start() - 60):m.end()]!r}")
            elif d:
                hit = d.endswith("docs/") or root == "." and folder == "docs"
            else:
                link = text[max(0, m.start() - 2):m.start()] == "](" or re.search(r'(?:href|src)="$', text[max(0, m.start() - 6):m.start()])
                label = re.match(r"\]\(([^)#]*)", text[m.end():])                      # [name](name): the label follows its link
                if label and not link:
                    hit = os.path.normpath(os.path.join(os.path.dirname(path), label[1])) == "docs/" + old
                    link = True
                elif re.search(r"""["']docs["'],\s*["']$""", text[max(0, m.start() - 12):m.start()]):
                    hit = link = True
                else:
                    hit = root == "." and folder == "docs" if link else old not in same
                if not link and old in same:
                    n = text.count("\n", 0, m.start()) + 1
                    unsure.append(f"{path}:{n}: {text.splitlines()[n - 1].strip()[:170]}")
            if not hit:
                return m[0]
            count += 1
            return d + (new[old].replace(".", "\\.") if "\\" in raw else new[old])
        return rx.sub(one, text)

    for root in [".", *others]:
        for p in tracked(root):
            f = os.path.join(root, p)
            if root == "." and os.path.islink(f) or not os.path.isfile(f):
                continue
            data = open(f, "rb").read()
            if b"\0" in data[:8000] or not re.search(names.encode(), data):
                continue
            try:
                text = data.decode()
            except UnicodeDecodeError:
                continue
            if root == "." and p.startswith(PROMPTS):                 # odd parts are the code blocks with the prompts
                parts = re.split(r"(?ms)^(`{3,}|~{3,})(.*?)^\1[ \t]*$", text)
                parts[::3] = [fix(root, p, x) for x in parts[::3]]
                out = "".join(x if k % 3 != 2 else x + parts[k - 1] for k, x in enumerate(parts))
            else:
                out = fix(root, p, text)
            if out != text:
                if root == "." and p.startswith(FROZEN):
                    sys.exit(f"rename_docs: {p} is frozen and names a page")
                if not dry:
                    open(f, "w", encoding="utf-8", newline="").write(out)
    if not dry:
        for o, n in new.items():
            subprocess.run(["git", "mv", "docs/" + o, "docs/" + n], check=True)
    print("\n".join(unsure))
    print(f"rename_docs: {len(new)} pages, {count} references{', nothing written' if dry else ''}; {len(unsure)} bare names to look at")


main()
