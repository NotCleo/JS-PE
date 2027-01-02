# Terminal recording of README's "Get Started": docs/images/get_started.cast (asciinema v2) and the animated SVG drawn from it.
# usage: terminal.py record   a new ubuntu:24.04 container clones this commit and runs COMMANDS, needs docker; in CI: workflow setup with "recording", 8 min
#        terminal.py draw     the SVG from the cast, 1 s
import html, json, os, pty, re, subprocess, sys, tempfile, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
CAST, SVG = (os.path.join(ROOT, "docs/images/get_started." + e) for e in ("cast", "svg"))
COMMANDS = ["git clone https://github.com/NotCleo/JS-PE && cd JS-PE", "./cleo.sh setup --yes", "./cleo.sh check", "./cleo.sh list", "./cleo.sh -h", "./cleo.sh run-protocol PROTOCOL=spi_ctrl"]
COLS, ROWS, NAME = 130, 30, "cleo-recording"
SECONDS = [2, 7, 7, 6, 6, 9]  # how long each command's output lasts in the SVG
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[()][A-Z0-9]|\x1b\][^\x07]*\x07")


def run(cmd):  # output pieces with their time, as on a terminal
    parts, start = [], time.time()
    pid, fd = pty.fork()
    if pid == 0:
        os.execvp("docker", ["docker", "exec", "-it", "-e", "COLUMNS=%d" % COLS, "-e", "LINES=%d" % ROWS, "-e", "TERM=xterm", NAME, "bash", "-c", cmd])
    import fcntl, struct, termios
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
    while True:
        try:
            b = os.read(fd, 65536)
        except OSError:
            break
        if not b:
            break
        parts.append((time.time() - start, b.decode("utf-8", "replace")))
    return parts, time.time() - start, os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])


def record():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "clone", "-q", "--bare", "file://" + subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip(), d + "/src.git"], check=True)
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        subprocess.run(["git", "-C", d + "/src.git", "update-ref", "refs/heads/main", head], check=True)
        subprocess.run(["git", "-C", d + "/src.git", "symbolic-ref", "HEAD", "refs/heads/main"], check=True)
        os.chmod(d, 0o755)
        subprocess.run(["docker", "run", "-d", "--rm", "--network", "host", "--cpus=4", "--cpu-shares=256", "--name", NAME, "-v", d + ":/src:ro", "ubuntu:24.04", "sleep", "7200"], check=True, stdout=subprocess.DEVNULL)
        try:
            prep = "apt-get update -q && apt-get install -qy git ca-certificates && git config --global safe.directory '*' && git config --global url.file:///src/src.git.insteadOf https://github.com/NotCleo/JS-PE"
            subprocess.run(["docker", "exec", NAME, "bash", "-c", prep], check=True, stdout=subprocess.DEVNULL)
            out, t, bad = [], 0.0, 0
            for i, c in enumerate(COMMANDS):
                parts, took, code = run(("cd /root; " if i == 0 else "cd /root/JS-PE; ") + c)
                print("%-45s %5.0f s  exit %d" % (c[:45], took, code), flush=True)
                bad |= code
                out.append([round(t, 3), "o", "$ " + c + "\r\n"])
                out += [[round(t + a, 3), "o", s] for a, s in parts]
                t += took
                out.append([round(t, 3), "m", "%d" % round(took)])
        finally:
            subprocess.run(["docker", "stop", "-t", "1", NAME], stdout=subprocess.DEVNULL)
    path = os.path.join(ROOT, "build", "failed.cast") if bad else CAST
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(json.dumps({"version": 2, "width": COLS, "height": ROWS, "title": "Cleo: get started"}) + "\n" + "".join(json.dumps(e) + "\n" for e in out))
    if bad:
        sys.exit("a command failed: see build/failed.cast")


def lines_of(events):  # (time share, text) for each line; a line that is rewritten in place keeps its last text
    text, when = "", []
    for t, s in events:
        s = ANSI.sub("", s)
        text += s
        when += [t] * len(s)
    rows, a = [], 0
    for m in re.finditer(r"\n|$", text):
        line = text[a:m.start()].rstrip("\r").split("\r")[-1]
        rows.append((when[min(max(a, 0), len(when) - 1)] if when else 0, line.rstrip() if len(line) <= COLS else line[:COLS - 1] + "…"))
        a = m.end()
    while rows and not rows[-1][1]:
        rows.pop()
    return rows


def draw():
    ev = [json.loads(x) for x in open(CAST)][1:]
    groups = []
    for t, kind, s in ev:
        if kind == "o" and s.startswith("$ "):
            groups.append([t, s.strip(), [], 0])
        elif kind == "o":
            groups[-1][2].append((t - groups[-1][0], s))
        else:
            groups[-1][3] = int(s)
    clock, shown = 0.5, []  # (second, text, colour)
    for (t0, cmd, out, took), sec in zip(groups, SECONDS):
        shown.append((clock, cmd, "#7ee787"))
        rows = lines_of(out)
        for i, (_, r) in enumerate(rows):
            shown.append((clock + 0.8 + sec * i / max(1, len(rows)), r, "#ff7b72" if r.startswith("FAIL") else "#a5d6ff" if r.startswith("PASS") else "#e6edf3"))
        clock += 0.8 + sec
        shown.append((clock, "[%s]" % ("%d s" % took if took < 60 else "%d min %d s" % divmod(took, 60)), "#8b949e"))
        shown.append((clock, "", "#8b949e"))
        clock += 2
    total = clock + 2
    lh, top, w = 16, 44, 1040
    css, body, scroll = [], [], ["0%{transform:translateY(0)}"]
    for i, (t, r, col) in enumerate(shown):
        if r:
            body.append('<text x="16" y="%d" fill="%s" class="t%d">%s</text>' % (top + lh * (i + 1), col, i, html.escape(r)))
            css.append("@keyframes k%d{0%%,%.2f%%{opacity:0}%.2f%%,100%%{opacity:1}}.t%d{animation:k%d %.1fs step-end infinite}" % (i, max(0, 100 * t / total - 0.01), 100 * t / total, i, i, total))
        if i + 1 > ROWS:
            scroll.append("%.2f%%{transform:translateY(%dpx)}" % (100 * t / total, -lh * (i + 1 - ROWS)))
    h = top + lh * ROWS + 20
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,DejaVu Sans Mono,monospace" font-size="12.5">'
           '<title>Terminal recording: clone, setup, check, list, help, run-protocol</title><style>text{white-space:pre}%s@keyframes s{%s100%%{transform:translateY(%dpx)}}.s{animation:s %.1fs step-end infinite}</style>'
           '<rect width="%d" height="%d" rx="8" fill="#0d1117"/><circle cx="20" cy="18" r="5" fill="#ff5f56"/><circle cx="38" cy="18" r="5" fill="#ffbd2e"/><circle cx="56" cy="18" r="5" fill="#27c93f"/>'
           '<text x="%d" y="22" fill="#8b949e" text-anchor="middle">a new Ubuntu 24.04 container</text>'
           '<clipPath id="c"><rect x="0" y="%d" width="%d" height="%d"/></clipPath><g clip-path="url(#c)"><g class="s">%s</g></g></svg>\n') % (
        w, h, "".join(css), "".join(scroll), -lh * max(0, len(shown) - ROWS), total, w, h, w // 2, top, w, lh * ROWS + 8, "\n".join(body))
    open(SVG, "w").write(svg)
    print("%s: %d lines, %.0f s, %d KB" % (os.path.relpath(SVG, ROOT), len(shown), total, len(svg) // 1024))


if __name__ == "__main__":
    {"record": record, "draw": draw}[sys.argv[1]]()
