# lpc (pool row 13): reference decoder of the bus lines, written from the Intel LPC Interface Specification rev. 1.1,
# in its own file, separate from the peripheral model. sigrok's `lpc` cannot decode these cycles (lpc_design.md); this
# is the second, independent reading of the RTL pads. Input: [(t, lclk, lframe, lad)] level changes.


def clocks(log):
    # (lframe, lad) as any device sees them on each rising LCLK edge: the levels before the edge
    out = []
    for (_, c0, f0, l0), (_, c1, _, _) in zip(log, log[1:]):
        if c1 and not c0:
            out.append((f0, l0))
    return out


def decode(log):
    # -> text lines in the manner of a protocol analyser; anything outside the specification raises
    ck, out, i = clocks(log), [], 0
    while i < len(ck):
        if ck[i][0]:
            i += 1
            continue
        while i + 1 < len(ck) and not ck[i + 1][0]:
            i += 1                                                    # the last clock with LFRAME# low counts
        start, i = ck[i][1], i + 1
        if start == 15:
            out.append("abort")
            continue
        assert start == 0, "START %d" % start

        def take(n):
            nonlocal i
            f = ck[i:i + n]
            assert len(f) == n, "cut off"
            i += n
            return None if any(not x[0] for x in f) else [x[1] for x in f]
        ct = take(1)[0]
        assert ct in (0, 2), "cycle type %d" % ct
        a = take(4)
        addr = a[0] << 12 | a[1] << 8 | a[2] << 4 | a[3]
        text = "I/O %s 0x%04x" % ("write" if ct else "read", addr)
        if ct:
            d = take(2)
            text += " data 0x%02x" % (d[0] | d[1] << 4)
        assert take(2) == [15, 15], "turn-around 1"
        sync = []
        while True:
            s = take(1)
            if s is None:                                             # LFRAME# low again: the host gives up
                i -= 1
                sync = None
                break
            sync.append(s[0])
            if s[0] in (0, 10):
                break
            assert s[0] in (5, 6, 15), "SYNC %d" % s[0]
        if sync is None:
            out.append(text + " no end")
            continue
        text += " sync " + "".join("%x" % s for s in sync)
        if not ct:
            d = take(2)
            text += " data 0x%02x" % (d[0] | d[1] << 4)
        assert take(2) == [15, 15], "turn-around 2"
        out.append(text)
    return out
