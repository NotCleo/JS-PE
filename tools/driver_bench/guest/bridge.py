#!/usr/bin/env python3
# Test harness in the guest: every change i2c-gpio makes on the two gpio-sim lines goes to the host with the kernel's
# timestamp (trace event gpio_direction), the bus levels that come back become the pulls of the lines.
#   guest -> host  "E <ns> <sda|scl> <1 released | 0 driven low>"      host -> guest  "L <scl> <sda>"
import glob
import os
import re
import select
import subprocess
import sys

PORT = "/dev/virtio-ports/org.cleo.bridge"
CFG = "/sys/kernel/config/gpio-sim/cleo"
TR = "/sys/kernel/tracing/instances/cleo"
LINES = ("sda", "scl")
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
    return base, pulls


def main():
    base, pulls = setup()

    def pull(k, v):
        os.pwrite(pulls[k], b"pull-up" if v else b"pull-down", 0)
    pull(0, 1)
    pull(1, 1)
    port = os.open(PORT, os.O_RDWR)
    pipe = os.open(TR + "/trace_pipe", os.O_RDONLY | os.O_NONBLOCK)
    p = select.poll()
    p.register(port, select.POLLIN)
    p.register(pipe, select.POLLIN)
    print("bridge ready, first line is GPIO %d" % base, flush=True)
    text = down = b""
    while True:
        for fd, _ in p.poll():
            if fd == pipe:
                try:
                    text += os.read(pipe, 65536)
                except BlockingIOError:
                    continue
                *full, text = text.split(b"\n")
                out = b""
                for ln in full:
                    m = EVENT.search(ln)
                    if m:
                        ns = int(m[1]) * 10**9 + int(m[2].ljust(9, b"0"))
                        out += b"E %d %s %d\n" % (ns, LINES[int(m[3]) - base].encode(), m[4] == b"in")
                    elif b"LOST" in ln:
                        out += b"X lost\n"
                if out:
                    os.write(port, out)
            else:
                got = os.read(port, 4096)
                if not got:
                    sys.exit("host closed the channel")
                down += got
                *full, down = down.split(b"\n")
                for ln in full:
                    _, scl, sda = ln.split()
                    pull(0, sda == b"1")                # SDA first: valid before the driver sees SCL high
                    pull(1, scl == b"1")


main()
