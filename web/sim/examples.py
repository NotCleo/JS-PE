# The examples of the page: assembles each one and lets host/jspe.py load it into the simulator of sw/. What the host sent, and how
# many bytes had come back before, goes into examples.json; the page plays the same load on the real RTL. usage: examples.py <file>
import json, os, re, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("sw", "host")]
import jspe
from jspe_asm import assemble
from jspe_iss import Chip, HostLink

jspe.Link.timeout_ms = 2  # of 50 000 clocks: a reply that does not come ends the build
LIB = "docs/spec/programs/%s.s"
EXAMPLES = [
    dict(id="echo", title="UART echo", hz=50_000_000, files=[LIB % "uart_tx", LIB % "uart_rx"], defs={"BAUD": 115200},
         parts={"uart": {"baud": 115200}}, wires={"uo0": "terminal", "ui7": "terminal"}, waves=dict(lines=["ui7", "uo0"], decoders=[dict(kind="uart", pin="ui7", baud=115200), dict(kind="uart", pin="uo0", baud=115200)]), app={"name": "Echo", "rx": 1, "tx": 0},
         text="The terminal sends to ui7 and listens to uo0. Engine 1 receives, the host sends every byte back, engine 0 transmits it."),
    dict(id="swap", title="Swap a program while others run", hz=50_000_000, files=[LIB % "uart_tx", LIB % "pwm"],
         defs={"BAUD": 115200, "pwm.s:ENG": 1}, parts={"uart": {"baud": 115200}}, wires={"uo0": "terminal", "ui7": "terminal"},
         waves=dict(lines=["uo0", "uo6", "ui3", "uo4"], decoders=[dict(kind="uart", pin="uo0", baud=115200)]),
         app={"name": "Ticker", "tx": 0, "first": [[1, [0xF4, 1]]]},  # half of the 1 000 clocks high
         text="Engine 0 writes a line every 3 ms, engine 1 makes a PWM signal on uo6. Stop, remove or replace the program on engine 1, or add two more: the lines go on."),
    dict(id="thermometer", title="I2C temperature sensor", hz=50_000_000, files=[LIB % "uart_tx", LIB % "i2c_ctrl"],
         defs={"BAUD": 115200, "i2c_ctrl.s:ENG": 1}, parts={"uart": {"baud": 115200}, "lm75": {"addr": 0x48}},
         wires={"uo0": "terminal", "ui7": "terminal", "uio5": "SDA", "uio6": "SCL"},
         waves=dict(lines=["uio6", "uio5", "uo0"], decoders=[dict(kind="i2c", scl="uio6", sda="uio5"), dict(kind="uart", pin="uo0", baud=115200)]),
         app={"name": "Thermometer", "tx": 0, "i2c": 1, "addr": 0x48},
         text="Engine 1 reads the sensor over I2C every 4 ms, engine 0 writes each new temperature to the terminal. Move the slider."),
    dict(id="blink", title="Switch and lights", hz=100_000, files=["web/sim/examples/blink.s"], defs={}, parts={}, switches=1, wires={"ui0": "start"}, waves=dict(lines=["ui0", "uo0", "uo6"], decoders=[]),
         text="Switch ui0 lets two lights take turns. The chip's clock is 100 kHz, so this runs in real time."),
]


class Port:  # the port of host/jspe.py on the simulated wire; keeps what was sent
    def __init__(self, chip):
        self.c, self.hl, self.n, self.log = chip, HostLink(), 0, []
        jspe.time = types.SimpleNamespace(ticks_ms=lambda: chip.cycle // 50000, ticks_diff=lambda a, b: a - b)

    def step(self, n):
        for _ in range(n):
            self.c.step(self.hl.level(self.c) << 3, 0)
            self.hl.sample(self.c)

    def cmd(self, d):
        d, n = bytes(d).hex(), len(self.hl.got)
        if self.log and self.log[-1][1] == n:
            self.log[-1][0] += d
        else:
            self.log.append([d, n])
        self.hl.send(bytes.fromhex(d))

    cmd_noflow = cmd

    def flow(self, on):
        pass

    def txdone(self):
        self.step(8)
        return self.hl.idle()

    def read(self):
        self.step(8)
        n, self.n = self.n, len(self.hl.got)
        return bytes(self.hl.got[n:])


def steps(image, hz):
    with tempfile.NamedTemporaryFile(suffix=".bin") as f:
        f.write(image)
        f.flush()
        chip = Chip(direct=False)
        port = Port(chip)
        jspe.UartPort = lambda *a: port
        k = jspe.Link(None, hz)
        k.sync()
        k.load(f.name)
    return port.log, dict(pads=k.pads, idle=k.idle, loaded=k.loaded)


def build():
    out = []
    for x in EXAMPLES:
        x = dict(x)
        defs = {k: str(v) for k, v in dict(x.pop("defs"), **({} if "blink.s" in x["files"][0] else {"CLK_HZ": x["hz"]})).items()}
        files = x.pop("files")
        image = assemble([os.path.join(ROOT, f) for f in files], defs)
        x["engines"] = {str(e): {"program": n, "words": "%d-%d" % tuple(w), "pads": ["uo%d" % p if p < 8 else "uio%d" % (p - 8) for p in image.engines[e]["pads"]]}
                        for e, n, w in engines(image)}
        x["load"], link = steps(image.bin_bytes(), x["hz"])
        of = lambda f: sorted(e for e in image.engines if x["engines"][str(e)]["program"] == os.path.basename(f)[:-2])
        x["state"] = dict(link=link, slots=image.slots(), files=[dict(file=f, engines=of(f), defs=mine(f, defs)) for f in files])
        out.append(x)
    return out


def mine(path, defs):  # the options that reach this program, without the file name in front
    text, f = open(os.path.join(ROOT, path)).read(), os.path.basename(path)
    return {k.split(":")[-1]: v for k, v in defs.items() if k.startswith(f + ":") or ":" not in k and re.search(r"(?m)^\.equ +%s," % k, text)}


def engines(image):  # (engine, program, its words)
    for e in sorted(image.engines):
        mine = sorted(a for a in image.words if image.owner[a] == e)
        yield e, os.path.basename(image.file[mine[0]])[:-2], [mine[0], mine[-1]]


if __name__ == "__main__":
    json.dump(build(), open(sys.argv[1], "w"), separators=(",", ":"))
