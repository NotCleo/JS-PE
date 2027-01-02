# Text between <!-- name:begin --> and <!-- name:end --> of a Markdown file, for the generators. nb(): no line break between
# a number and its unit, nor inside a number (D598); put() applies it to every table row it writes.
# fit(): <br> into long cells, so that no table row is wider than the page of GitHub (D602).
# usage: mdblock.py --write [file.md ...]   (nb() on every table row of these files, default: all that doc_lint.py checks)
#        mdblock.py --fit file.md ...       (nb() and fit() on these files)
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


def shown(s):  # the text a reader sees
    return re.sub(r"<[^>]+>|`|\*\*", "", re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)).replace("\\|", "|").strip()


def width(cell):
    return max(len(shown(x)) for x in cell.split("<br>"))


def wrap(cell, w):  # <br> at spaces, never inside a link; a code span is split into two
    out = []
    for part in cell.strip().split("<br>"):
        words = []
        for k, t in enumerate(re.split(r"((?<!\S)\S*`[^`]*`\S*|\S*\[[^\]]*\]\([^)]*\)\S*)", part)):
            words += t.split(" ") if k % 2 == 0 else [t]
        line = ""
        for t in filter(None, words):
            m = re.fullmatch(r"([^`]*)`([^`]*)`([^`]*)", t)
            if m and len(shown(line + " " + t)) > w and len(shown(t)) > w * 0.6 and " " in m[2] and "](" not in t:
                bits = m[2].split(" ")
                bits = [m[1] + "`" + bits[0]] + bits[1:]
                cur = (line + " " if line else "") + bits[0]
                for b in bits[1:]:
                    if len(shown(cur + " " + b)) > w:
                        out.append(cur + "`")
                        cur = "`" + b
                    else:
                        cur += " " + b
                line = cur + "`" + m[3]
            elif line and len(shown(line + " " + t)) > w:
                out.append(line)
                line = t
            else:
                line = line + " " + t if line else t
        out.append(line)
    return "<br>".join(out)


def fit(rows, limit=110):  # rows of one table as text lines, the second one is the |---| line; padding costs room from column 4 on
    cells = [[c.strip() for c in re.split(r"(?<!\\)\|", r.strip())[1:-1]] for r in rows]
    body = cells[:1] + cells[2:]
    n = len(cells[0])
    if any(len(r) != n for r in body):
        return rows
    limit -= 3 * max(0, n - 3)
    need = [max(width(r[k]) for r in body) for k in range(n)]
    if sum(need) <= limit:
        return rows
    word = [max(len(shown(x)) for r in body for t in r[k].split("<br>") for x in (re.findall(r"\[[^\]]*\]\([^)]*\)\S*|[^\s`]+", t) or [""])) for k in range(n)]
    word = [a if a <= 19 else b for a, b in zip(need, word)]  # short columns (numbers, ranges) stay on one line
    left, room, w = set(range(n)), limit, [0] * n
    while left:  # columns narrower than their share keep their width
        small = [k for k in left if need[k] <= max(19, room / len(left))]
        if not small:
            total = sum(need[k] ** 0.6 for k in left)
            for k in left:
                w[k] = max(word[k], int(room * need[k] ** 0.6 / total))
            break
        for k in small:
            w[k] = need[k]
            room -= need[k]
            left.remove(k)
    size = [[width(c) for c in r] for r in body]
    cost = lambda v: sum(max(-(-r[k] // v[k]) for k in range(n) if v[k]) for r in size)
    moved = True
    while moved:  # move room between columns as long as that saves lines
        moved = False
        for a in range(n):
            for b in range(n):
                for d in (3, 9, 21):
                    v = [x + d * (k == b) - d * (k == a) for k, x in enumerate(w)]
                    if a != b and v[a] >= max(1, word[a]) and cost(v) < cost(w):
                        w, moved = v, True
    return [rows[1] if i == 1 else "| " + " | ".join(wrap(c, w[k]) if width(c) > w[k] else c for k, c in enumerate(r)) + " |"
            for i, r in enumerate(cells)]


def fit_tables(text, limit=110):
    out, tab, code = [], [], False
    for line in text.split("\n") + [""]:
        code ^= bool(re.match(r"\s*(```|~~~)", line))
        if line.startswith("|") and not code:
            tab.append(nb(line))
            continue
        out += fit(tab, limit) if len(tab) > 2 else tab
        tab = []
        out.append(line)
    return "\n".join(out[:-1])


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
    for p in sys.argv[2:] or sorted(set(doc_lint.DOCS) - doc_lint.SKIP | {"docs/22_decisions.md"}):
        with open(p, encoding="utf-8") as f:
            old = f.read()
        if nb_tables(old) != old:
            with open(p, "w", encoding="utf-8") as f:
                f.write(nb_tables(old))
            print("changed", p)

if __name__ == "__main__" and sys.argv[1:2] == ["--fit"]:
    for p in sys.argv[2:]:
        with open(p, encoding="utf-8") as f:
            old = f.read()
        if fit_tables(old) != old:
            with open(p, "w", encoding="utf-8") as f:
                f.write(fit_tables(old))
            print("changed", p)
