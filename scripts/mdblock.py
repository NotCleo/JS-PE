# Text between <!-- name:begin --> and <!-- name:end --> of a Markdown file, for the generators. nb(): no line break between
# a number and its unit, nor inside a number (D598); put() applies it to every table row it writes.
# usage: mdblock.py --write [file.md ...]   (nb() on every table row of these files, default: all that doc_lint.py checks)
import re
import sys

UNIT = r"(?:[kMG]?B|[pnuµm]?s|min|h|[kMG]?Hz|clk|clocks?|[kM]?bit/s|[kMG]bit|[kM]?baud|[muµ]?V|[nuµm]?A|[nuµm]?W|[kM]?[Ωω]|[pnuµ]F|[nuµm]m²?|°C|%|bits?|bytes?|words?|cells|tiles)(?![\w/])"
BREAK = re.compile(r"(?<=\d) (?=%s)" % UNIT)
GROUPS = re.compile(r"(?<![\w.,\u00a0])\d{1,3}(?: \d{3})+(?!\d)")  # 33 473
KEEP = re.compile(r"(`[^`]*`|\]\([^)]*\)|<[^>]*>)")  # code, link targets and tags stay as they are


def nb(row):
    parts = KEEP.split(row)
    parts[::2] = [BREAK.sub("\u00a0", GROUPS.sub(lambda m: m.group().replace(" ", "\u00a0"), p)) for p in parts[::2]]
    return "".join(parts)


def nb_tables(text):  # nb() on every table row outside code blocks
    out, code = [], False
    for line in text.split("\n"):
        code ^= bool(re.match(r"\s*(```|~~~)", line))
        out.append(nb(line) if line.lstrip().startswith("|") and not code else line)
    return "\n".join(out)


def marks(name):
    return "<!-- %s:begin -->\n" % name, "<!-- %s:end -->" % name


def get(path, name):
    a, b = marks(name)
    t = open(path, encoding="utf-8").read()
    return t[t.index(a) + len(a):t.index(b)].strip("\n")


def put(path, name, text):
    a, b = marks(name)
    t = open(path, encoding="utf-8").read()
    i, j = t.index(a) + len(a), t.index(b)
    with open(path, "w", encoding="utf-8") as f:
        f.write(t[:i] + "\n" + nb_tables(text).strip("\n") + "\n\n" + t[j:])


if __name__ == "__main__" and sys.argv[1:2] == ["--write"]:
    if not sys.argv[2:]:
        import doc_lint
    for p in sys.argv[2:] or sorted(set(doc_lint.DOCS) - {doc_lint.PROMPTS + "prompts.md"}):
        with open(p, encoding="utf-8") as f:
            old = f.read()
        if nb_tables(old) != old:
            with open(p, "w", encoding="utf-8") as f:
                f.write(nb_tables(old))
            print("changed", p)
