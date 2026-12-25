# Text between <!-- name:begin --> and <!-- name:end --> of a Markdown file, for the generators.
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
        f.write(t[:i] + "\n" + text.strip("\n") + "\n\n" + t[j:])
