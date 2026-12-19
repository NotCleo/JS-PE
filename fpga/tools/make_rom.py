#!/usr/bin/env python3
# Host byte streams of the four FPGA demo images -> fpga/rom/images.mem (format: fpga/README.md).
# The load part is recorded from host/jspe.py Link.load(), the code the RP2350 runs.
import os, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "sw"), os.path.join(ROOT, "host")]
import jspe                                                     # noqa: E402
from jspe_asm import Assembler                                  # noqa: E402

PROG = os.path.join(ROOT, "docs", "spec", "programs")
CLK, B, WORDS = 50_000_000, 16, 1024
CTL, END, LOOP, AGAIN = 0x100, 253, 254, 255


class Ticks:
    def __getattr__(self, k):
        return {"ticks_ms": lambda: int(time.monotonic() * 1000), "ticks_diff": lambda a, b: a - b}[k]


class Recorder:
    # link port: records every byte sent; answers reads as the chip does, so the loader's own checks run
    def __init__(self):
        self.out, self.rx, self.mem, self.seen = [], b"", [0] * 512, 0

    def cmd(self, b):
        self.out += list(b)

    cmd_noflow = cmd

    def flow(self, on):
        pass

    def data(self, b):
        self.cmd(bytes(b).replace(b"\x1b", b"\x1b\x1b"))

    def txdone(self):
        return True

    def wait(self, ms):
        while ms > 0:
            self.out.append(CTL | min(ms, 252))
            ms -= 252

    def read(self):
        # the host waits for a reply here: answer the operation just sent and give the chip time to send it
        ops = [x for x in self.out[self.seen:] if x < CTL]
        self.seen = len(self.out)
        r, k = b"", 0
        while k < len(ops):
            assert ops[k] == 0x1B, "load stream holds only operations"
            op, a = ops[k + 1], ops[k + 2:]
            n = 0
            if op == 0x70:
                n = 3 + 2 * (a[2] + 1)
                for i in range(a[2] + 1):
                    self.mem[(a[0] | a[1] << 8) + i & 511] = a[3 + 2 * i] | a[4 + 2 * i] << 8
            elif op == 0x71:
                n = 3
                r += b"\x1b\xc1" + b"".join(self.mem[(a[0] | a[1] << 8) + i & 511].to_bytes(2, "little") for i in range(a[2] + 1))
            elif op == 0x72:
                n = 3
            elif op == 0x73:
                n = 1
                r += b"\x1b\xc3\0\0"
            elif op == 0x74:
                r += b"\x1b\xc4" + jspe.ID.to_bytes(2, "little")
            elif op >> 4 == 6:
                n = 2
            k += 2 + n
        self.wait(1 + len(r) * 10 * B * 1000 // CLK)
        return r


def link():
    jspe.time = Ticks()
    k = jspe.Link.__new__(jspe.Link)
    jspe.Parser.__init__(k)
    k.clk_hz, k.B, k.port = CLK, B, Recorder()
    return k


def image(files, defs, edit=lambda t: t):
    srcs = [(f, edit(open(os.path.join(ROOT, f)).read()) if f.endswith("i2c_tgt.s") else open(os.path.join(ROOT, f)).read())
            for f in files]
    return Assembler(srcs, {k: str(v) for k, v in defs.items()}).run()


def move_tgt(t):
    # second I2C engine on its own pads: SCL uio[2], SDA uio[1] (as test/test_i2c.py)
    for a, b in ((".pad uio6, p0, od", ".pad uio2, p0, od"), (".pad uio5, p1, od", ".pad uio1, p1, od"),
                 ("#14 | (13 << 8)", "#10 | (9 << 8)")):
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    return t


P = "docs/spec/programs/"
IMAGES = [
    ("UART echo, 115200 8N1", ["fpga/programs/uart_echo.s"], {}, None),
    ("SPI controller, 1 MHz mode 0, 'Cleo' every 10 ms", [P + "spi_ctrl.s"], {"BIT": 50, "SMP": 25, "CSDLY": 50},
     lambda k: (k.send(0, b"\x04Cleo"), k.port.wait(10))),
    ("I2C controller 100 kHz (E0) + target 0x42 (E1), write 'Hi' every 20 ms", [P + "i2c_ctrl.s", P + "i2c_tgt.s"],
     {"TLOW": 242, "THIGH": 240, "i2c_tgt.s:ENG": 1, "TSU": 60},
     lambda k: (k.send(0, bytes([0x07, 0x84, 0x06, ord("H"), 0x0E, ord("i")])), k.port.wait(20))),
    ("PWM 1 kHz, brightness up and down", [P + "pwm.s"], {"PERIOD": 50000},
     lambda k: [(k.send(0, (d * d * 8).to_bytes(2, "little")), k.port.wait(25)) for d in list(range(5, 50)) + list(range(50, 5, -1))]),
]


def stream(files, defs, loop):
    img = image(files, defs, move_tgt)
    k = link()
    with tempfile.NamedTemporaryFile(suffix=".bin") as f:
        f.write(img.bin_bytes())
        f.flush()
        k.load(f.name)
    k.port.wait(1)
    if loop:
        k.port.out.append(CTL | LOOP)
        loop(k)
        k.port.out.append(CTL | AGAIN)
    else:
        k.port.out.append(CTL | END)
    return img, k.port.out


def main():
    rom = []
    for n, (name, files, defs, loop) in enumerate(IMAGES):
        img, s = stream(files, defs, loop)
        assert len(s) <= WORDS, "image %d: %d stream words" % (n, len(s))
        print("image %d: %-70s %3d program words, %4d stream words" % (n, name, len(img.words), len(s)))
        rom += s + [CTL | END] * (WORDS - len(s))
    with open(os.path.join(ROOT, "fpga", "rom", "images.mem"), "w") as f:
        f.write("".join("%03x\n" % w for w in rom))


if __name__ == "__main__":
    main()
