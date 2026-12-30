# What both buses share on the host: the message loop with the guest, and the record of the wires (VCD, short text).
import select


def serve(sock, bench, stop, log):
    # bench.i2c / bench.spi: the chips on the two buses. One reply per guest edge, with its number
    #   guest "E <ns> <line> <level>"  ->  "L <n> <scl> <sda>" for the I2C lines, "M <n> <miso>" for the SPI lines
    # and one more "L" whenever the chip (or the bench) changes the I2C bus by itself
    text, sent, n = b"", (1, 1), 0
    while not stop.is_set():
        tgt = bench.i2c
        wait = tgt.holding()
        if not select.select([sock], [], [], 0.02 if wait is None else wait)[0]:
            if wait is not None:
                tgt.run(tgt.EDGE)
            if tgt.levels() != sent:
                sent = tgt.settle()
                bench.replies.append(sent)
                sock.sendall(b"L %d %d %d\n" % ((n,) + sent))
            continue
        got = sock.recv(65536)
        if not got:
            return
        text += got
        *full, text = text.split(b"\n")
        for ln in full:
            f = ln.split()
            if f[0] != b"E":
                log("bridge: %s" % ln.decode())
                continue
            ns, line, v = int(f[1]), f[2].decode(), int(f[3])
            if line in ("scl", "sda"):
                tgt.edge(line, v, ns)
                n += 1
                sent = tgt.levels()
                bench.edges.append((ns, line, v))
                bench.replies.append(sent)
                sock.sendall(b"L %d %d %d\n" % ((n,) + sent))
            else:
                bench.spi_n += 1
                sock.sendall(b"M %d %d\n" % (bench.spi_n, bench.spi.edge(line, v, ns)))


def vcd(path, names, rows, clk_ns=20):
    # rows: (clk, guest ns, levels...); time = the simulated chip's clock, 20 ns each
    ids = [chr(33 + k) for k in range(len(names))]
    with open(path, "w") as f:
        f.write("$timescale 1ns $end\n$scope module cleo $end\n")
        f.writelines("$var wire 1 %s %s $end\n" % x for x in zip(ids, names))
        f.write("$upscope $end\n$enddefinitions $end\n")
        prev = [None] * len(names)
        for r in rows:
            f.write("#%d\n" % ((r[0] - rows[0][0]) * clk_ns))
            f.writelines("%d%s\n" % (v, i) for v, p, i in zip(r[2:], prev, ids) if v != p)
            prev = r[2:]
