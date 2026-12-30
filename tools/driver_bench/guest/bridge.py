#!/usr/bin/env python3
# Test harness in the guest: every change i2c-gpio makes on the two gpio-sim lines goes to the host with the kernel's
# timestamp (trace event gpio_direction), the bus levels that come back become the pulls of the lines.
#   guest -> host  "E <ns> <sda|scl> <1 released | 0 driven low>"      host -> guest  "L <n> <scl> <sda>"
#                  "E <ns> <sck|mosi|cs> <level>" (from cleo_spi.ko)                   "M <n> <miso>"
# n = edges the host has worked through. The driver waits for SCL to read high after each release, nowhere else; so SCL
# goes up only on a reply that covers the latest release: a late reply to an earlier edge (START) must not raise it.
import glob
import os
import re
import select
import subprocess
import sys
import time

PORT = "/dev/virtio-ports/org.cleo.bridge"
SPI = "/dev/cleo-spi"
CFG = "/sys/kernel/config/gpio-sim/cleo"
TR = "/sys/kernel/tracing/instances/cleo"
LINES = ("sda", "scl")
DEBUG = "--debug" in sys.argv
EVENT = re.compile(rb"\s(\d+)\.(\d+): gpio_direction: (\d+)\s+(in|out) \((-?\d+)\)")


def put(path, v):
    with open(path, "w") as f:
        f.write(v)


def get(path):
    with open(path) as f:
        return f.read()


def setup():
    subprocess.check_call(["modprobe", "gpio-sim"])
    if not os.path.ismount("/sys/kernel/config"):
        subprocess.check_call(["mount", "-t", "configfs", "none", "/sys/kernel/config"])
    os.makedirs(CFG + "/bank0")
    put(CFG + "/bank0/num_lines", str(len(LINES)))
    put(CFG + "/bank0/label", "cleo-i2c")
    put(CFG + "/live", "1")
    chip = get(CFG + "/bank0/chip_name").strip()
    root = "/sys/devices/platform/%s/%s" % (get(CFG + "/dev_name").strip(), chip)
    base = next(int(get(d + "/base")) for d in glob.glob("/sys/class/gpio/gpiochip*")
                if get(d + "/label").strip() == "cleo-i2c")
    pulls = [os.open("%s/sim_gpio%d/pull" % (root, k), os.O_WRONLY) for k in range(len(LINES))]
    os.makedirs(TR, exist_ok=True)
    put(TR + "/trace_clock", "mono")
    put(TR + "/buffer_percent", "0")
    put(TR + "/events/gpio/gpio_direction/filter", "gpio >= %d && gpio < %d" % (base, base + len(LINES)))
    put(TR + "/events/gpio/gpio_direction/enable", "1")
    if DEBUG:                                           # what the driver reads: SDA, and SCL when it is high (/tmp/bridge.trace)
        put(TR + "/events/gpio/gpio_value/filter", "get == 1 && (gpio == %d || (gpio == %d && value == 1))" % (base, base + 1))
        put(TR + "/events/gpio/gpio_value/enable", "1")
    return base, pulls


def main():
    base, pulls = setup()

    def pull(k, v):
        os.pwrite(pulls[k], b"pull-up" if v else b"pull-down", 0)
    trace = open("/tmp/bridge.trace", "ab", buffering=0) if DEBUG else None

    def note(b):
        trace.write(b + b"\n")
    pull(0, 1)
    pull(1, 1)
    port = os.open(PORT, os.O_RDWR)
    pipe = os.open(TR + "/trace_pipe", os.O_RDONLY | os.O_NONBLOCK)
    p = select.poll()
    p.register(port, select.POLLIN)
    p.register(pipe, select.POLLIN)
    spi = os.open(SPI, os.O_RDWR) if os.path.exists(SPI) else -1
    if spi >= 0:
        p.register(spi, select.POLLIN)
    print("bridge ready, first line is GPIO %d" % base, flush=True)
    text = down = b""
    sent, released, high = 0, 0, True                   # edges sent, number of the last SCL release (None: driven low)
    while True:
        for fd, _ in p.poll():
            if fd == pipe:
                try:
                    text += os.read(pipe, 65536)
                except BlockingIOError:
                    continue
                *full, text = text.split(b"\n")
                if DEBUG:
                    note(b"\n".join(full))
                out = b""
                for ln in full:
                    m = EVENT.search(ln)
                    if m:
                        ns = int(m[1]) * 10**9 + int(m[2].ljust(9, b"0"))
                        line, v = LINES[int(m[3]) - base], m[4] == b"in"
                        out += b"E %d %s %d\n" % (ns, line.encode(), v)
                        sent += 1
                        if line == "scl":
                            released, high = sent if v else None, False
                    elif b"LOST" in ln:
                        out += b"X lost\n"
                if out:
                    os.write(port, out)
            elif fd == spi:
                os.write(port, os.read(spi, 64))
            else:
                got = os.read(port, 4096)
                if not got:
                    sys.exit("host closed the channel")
                down += got
                *full, down = down.split(b"\n")
                for ln in full:
                    if ln[:1] == b"M":
                        os.write(spi, ln[2:])
                        continue
                    _, n, scl, sda = ln.split()
                    t0 = time.monotonic()
                    pull(0, sda == b"1")                # SDA first: valid before the driver sees SCL high
                    if released is not None and int(n) >= released and high != (scl == b"1"):
                        high = scl == b"1"
                        pull(1, high)
                    if DEBUG:
                        note(b"%.6f %.6f reply %s %s, SCL pull %d" % (t0, time.monotonic(), scl, sda, high))


main()
