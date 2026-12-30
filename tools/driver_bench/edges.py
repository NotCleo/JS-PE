# Is the path between the driver and the simulated chip right? Compares two records of one run, made in different places:
#   guest: the kernel's trace events of i2c-gpio's two lines (each change it makes, each level it reads) and the bridge's pulls
#   host:  the edges that arrived, the answers that left, and the simulated chip's own record of its pins
import re

import cleo_i2c

# gpio-sim: a line driven low stays low when it is released, until the next pull is written (gpio_sim_apply_pull)

TRACE = re.compile(r"\s(\d+\.\d+): gpio_(direction|value): (\d+)\s+(in|out|get)\s+\(?(-?\d+)\)?")
REPLY = re.compile(r"^(\d+\.\d+) (\d+\.\d+) reply (\d) (\d), SCL pull (\d)")


def events(text):
    # -> (time, kind, values) in time order; a pull has the time after which it is certain, and the time it started
    out, base = [], None
    for ln in text.splitlines():
        m = REPLY.match(ln)
        if m:
            out.append((float(m[2]), "pull", (int(m[5]), int(m[4]), float(m[1]), (int(m[3]), int(m[4])))))
            continue
        m = TRACE.search(ln)
        if m:
            out.append((float(m[1]), "drive" if m[2] == "direction" else "read", (int(m[3]), int(m[4] == "in") if m[2] == "direction" else int(m[5]))))
    lines = sorted({e[2][0] for e in out if e[1] != "pull"})
    base = lines[0] if lines else 0
    return sorted(((t, k, v if k == "pull" else (("sda", "scl")[v[0] - base], v[1])) for t, k, v in out), key=lambda e: e[0])


def compare(text, sent, replies, wave, f):
    ev = events(text)
    drv, pull, lev, bad = {"scl": 1, "sda": 1}, {"scl": 1, "sda": 1}, {"scl": 1, "sda": 1}, []
    drives = [(round(t * 1e6), v[0], v[1]) for t, k, v in ev if k == "drive"]
    got = [(round(ns / 1000), line, v) for ns, line, v in sent]
    if drives != got:
        bad.append("the host got %d edges, the kernel made %d" % (len(got), len(drives)))
    pulls = [v[3] for t, k, v in ev if k == "pull"]
    if pulls != replies[:len(pulls)] or len(pulls) < len(replies) - 1:
        bad.append("%d answers of the chip, %d pulls" % (len(replies), len(pulls)))
    guest, reads, unsure, first = [(0, None, 1, 1, 0, 0)], 0, 0, ev[0][0] if ev else 0
    log = []
    end = max(r[1] or 0 for r in wave) / 1e9 + 0.05                    # the chip's record ends here; then the bench unbinds the part
    for t, k, v in ev:
        if t > end:
            break
        if k == "drive":
            drv[v[0]] = v[1]
            lev[v[0]] = lev[v[0]] and v[1]
            log.append((t, "i2c-gpio %s %s" % ("releases" if v[1] else "pulls", v[0].upper())))
        elif k == "pull":
            new = {"scl": v[0], "sda": v[1]}
            if new != pull:
                log.append((t, "bridge: pulls SCL %d SDA %d" % (v[0], v[1])))
            pull = new
            lev.update({x: new[x] for x in new if drv[x]})
        else:
            want = lev[v[0]]
            reads += 1
            if v[1] != want:
                near = [e for e in ev if e[1] == "pull" and e[2][2] - 2e-6 <= t <= e[0] + 2e-6]     # read while the pull was being set
                if near:
                    unsure += 1
                else:
                    bad.append("%.6f: %s read as %d, the line is %d" % (t - first, v[0], v[1], want))
            if v[0] == "sda" or not log[-1][1].startswith("i2c-gpio reads SCL"):
                log.append((t, "i2c-gpio reads %s %d" % (v[0].upper(), v[1])))
        row = (lev["scl"], lev["sda"])
        if row != guest[-1][2:4]:
            guest.append((round((t - first) * 5e7), None) + row + (0, 0))
        log[-1:] = [log[-1] + row] if log and len(log[-1]) == 2 else log[-1:]
    a = cleo_i2c.text(guest)
    b = re.sub(r"<SCL low \d+ clk> ?", "", cleo_i2c.text(wave)).strip()
    if a != b:
        bad.append("the wires as bytes differ:\n  guest %s\n  chip  %s" % (a, b))
    lost = text.count("LOST")
    f.write("edges made by i2c-gpio %d, received %d; answers %d; levels read by the driver %d, wrong %d, during a change %d; lost events %d\n"
            % (len(drives), len(got), len(replies), reads, sum(": " in x and " read as " in x for x in bad), unsure, lost))
    f.write("guest: %s\nchip:  %s\n%s\n" % (a, b, "\n".join(bad) or "both records agree"))
    f.writelines("%10.3f ms  scl %d sda %d  %s\n" % ((t - first) * 1000, scl, sda, what) for t, what, scl, sda in log)
    return "ok, %d edges, %d reads" % (len(got), reads) if not bad and not lost else "NOT ok: %s" % "; ".join(bad)[:300]
