# Text of record.v -> binary: the clock in Hz (4 bytes), then per clock a count (2 bytes) and its rising and falling edge (9 bytes each, see chip_replay in
# ../model/chip.cc); equal clocks in a row are one entry. usage: pack.py <in.txt> <out.rec>
import sys

VALUE, KNOWN = str.maketrans("xzXZ", "0000"), str.maketrans("01xzXZ", "110000")


def edge(line):
    e, rst, ena, ui, uio, *pads = line.split()
    v = lambda s: int(s.translate(VALUE), 2)
    return bytes([v(e) | v(rst) << 1 | v(ena) << 2, v(ui), v(uio), *map(v, pads), *(int(p.translate(KNOWN), 2) for p in pads)])


def pack(lines):
    lines = list(lines)
    hz = next(int(x.split()[1]) for x in lines if x.startswith("hz"))
    edges = [edge(x) for x in lines if len(x.split()) == 8]
    while edges and not edges[0][0] & 1:  # the clock's first fall from unknown
        edges.pop(0)
    edges = edges[:len(edges) & ~1]
    assert all((e[0] & 1) == 1 - i % 2 for i, e in enumerate(edges)), "edges do not alternate"
    out, last, n = bytearray(), None, 0
    for i in range(0, len(edges), 2):
        c = edges[i] + edges[i + 1]
        if c == last and n < 65535:
            n += 1
            continue
        if last:
            out += n.to_bytes(2, "little") + last
        last, n = c, 1
    return hz.to_bytes(4, "little") + bytes(out + n.to_bytes(2, "little") + last), len(edges) // 2


if __name__ == "__main__":
    data, clocks = pack(open(sys.argv[1]))
    open(sys.argv[2], "wb").write(data)
    print("%d clocks, %d bytes" % (clocks, len(data)))
