#!/usr/bin/env python3
# One user-visible operation in the guest, as a program would do it. Prints JSON: error (errno name or null), value, seconds
import ctypes
import errno
import fcntl
import glob
import json
import os
import select
import socket
import struct
import subprocess
import sys
import time

I2C_PEC, I2C_SLAVE_FORCE, I2C_SMBUS = 0x0708, 0x0706, 0x0720
RTC_RD_TIME, RTC_SET_TIME = 0x80247009, 0x4024700A


def one(pattern):
    got = sorted(glob.glob(pattern))
    if not got:
        raise OSError(errno.ENOENT, pattern)
    return got[0]


def read(path, n=4096, off=0):
    fd = os.open(one(path), os.O_RDONLY)
    try:
        return os.pread(fd, int(n), int(off))
    finally:
        os.close(fd)


def write(path, data, off=0):
    fd = os.open(one(path), os.O_WRONLY)
    try:
        return os.pwrite(fd, data, int(off))
    finally:
        os.close(fd)


def text(path):
    return read(path).decode().strip()


def echo(path, v):
    write(path, v.encode())


def hexread(path, n, off=0):
    return read(path, n, off).hex()


def hexwrite(path, h, off=0):
    return write(path, bytes.fromhex(h), off)


def rtc(name):
    # /dev/rtcN of the driver, whose sysfs name attribute starts with `name`
    for d in glob.glob("/sys/class/rtc/rtc*"):
        if text(d + "/name").startswith(name):
            return os.open("/dev/" + os.path.basename(d), os.O_RDONLY)
    raise OSError(errno.ENOENT, "rtc")


def rtc_read(name):
    b = bytearray(36)
    fcntl.ioctl(rtc(name), RTC_RD_TIME, b)
    s, mi, h, d, mo, y = struct.unpack("6i", b[:24])
    return "%04d-%02d-%02d %02d:%02d:%02d" % (y + 1900, mo + 1, d, h, mi, s)


def rtc_set(name, y, mo, d, h, mi, s):
    fcntl.ioctl(rtc(name), RTC_SET_TIME, struct.pack("9i", int(s), int(mi), int(h), int(d), int(mo) - 1, int(y) - 1900, 0, 0, 0))


def gpio(label):
    for d in glob.glob("/sys/bus/i2c/devices/7-0020/gpio/gpiochip*") or glob.glob("/sys/class/gpio/gpiochip*"):
        if text(d + "/label") == label:
            return int(text(d + "/base"))
    raise OSError(errno.ENOENT, "gpiochip")


def gpio_line(label, k):
    n = gpio(label) + int(k)
    if not os.path.exists("/sys/class/gpio/gpio%d" % n):
        echo("/sys/class/gpio/export", str(n))
    return "/sys/class/gpio/gpio%d" % n


def gpio_in(label, k):
    return text(gpio_line(label, k) + "/value")


def gpio_out(label, k, v):
    echo(gpio_line(label, k) + "/direction", "high" if v == "1" else "low")


def smbus_read(bus, addr, reg, pec):
    # SMBus read byte data as i2c-tools does it; the kernel's I2C core computes and checks the PEC
    fd = os.open("/dev/i2c-" + bus, os.O_RDWR)
    try:
        fcntl.ioctl(fd, I2C_SLAVE_FORCE, int(addr, 0))
        fcntl.ioctl(fd, I2C_PEC, int(pec))
        data = ctypes.create_string_buffer(34)
        fcntl.ioctl(fd, I2C_SMBUS, struct.pack("BBIP", 1, int(reg, 0), 2, ctypes.addressof(data)))
        return data.raw[0]
    finally:
        os.close(fd)


def usb_attach(host, port):
    # what `usbip attach` does: import the device over TCP, hand the socket to the vhci driver (speed 1 = low)
    s = socket.create_connection((host, int(port)), 60)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    s.sendall(struct.pack(">HHI", 0x0111, 0x8003, 0) + b"1-1".ljust(32, b"\0"))
    b = b""
    while len(b) < 320:
        b += s.recv(320 - len(b))
    s.settimeout(None)
    echo("/sys/devices/platform/vhci_hcd.0/attach", "0 %d %d 1" % (s.fileno(), 1 << 16 | 2))


def usb_state():
    # how far the kernel got
    d = [os.path.dirname(x) for x in glob.glob("/sys/bus/usb/devices/*/idVendor") if text(x) == "1209"]
    hid = glob.glob("/sys/bus/hid/devices/*:1209:*")
    return {"device": bool(d), "configured": bool(d and text(d[0] + "/bConfigurationValue")),
            "usbhid": bool(d and glob.glob(d[0] + "/*:1.0/driver")),
            "nodes": sorted(os.path.basename(x) for h in hid for x in glob.glob(h + "/input/input*/event*") + glob.glob(h + "/hidraw/hidraw*"))}


def events(kind, wait, delay):
    # what a program gets from the input device (or from hidraw): opens it, sleeps `delay`, reads until it is quiet
    node = "hidraw" if kind == "generic" else "event"
    fd = os.open("/dev/" + ("" if node == "hidraw" else "input/") + [n for n in usb_state()["nodes"] if n.startswith(node)][0], os.O_RDONLY)
    print("open", flush=True)
    time.sleep(float(delay))
    out, end = [], time.monotonic() + float(wait)
    while select.select([fd], [], [], max(0, end - time.monotonic()))[0]:
        b = os.read(fd, 4096)
        end = min(end, time.monotonic() + 3)
        if node == "hidraw":
            out.append(b.hex())
            continue
        for k in range(0, len(b), 24):
            t, c, v = struct.unpack("HHi", b[k + 16:k + 24])
            if t == 0 and c == 0 and out and out[-1] != "|":        # end of one report
                out.append("|")
            if t == 0 and c == 3:
                out.append("SYN_DROPPED")
            if t in (1, 2) and not (t == 1 and v == 2):         # 2 = the kernel's own key repeat
                out.append("%s_%d=%d" % ({1: "KEY", 2: "REL"}[t], c, v))
    return out[:-1] if out[-1:] == ["|"] else out


def mark(m):
    echo("/dev/kmsg", "cleo-mark " + m)


def klog(m):
    # kernel log since the mark, times relative to it
    out, t0 = [], None
    for ln in subprocess.run(["dmesg"], capture_output=True, text=True).stdout.splitlines():
        if ln.endswith("cleo-mark " + m):
            out, t0 = [], float(ln[1:].split("]")[0])
        elif t0 is not None and "cleo-mark" not in ln:
            t, _, x = ln[1:].partition("] ")
            out.append("+%.2f %s" % (float(t) - t0, x))
    return out


if __name__ == "__main__":
    t = time.monotonic()
    r = {"error": None, "value": None}
    try:
        r["value"] = globals()[sys.argv[1]](*sys.argv[2:])
    except OSError as e:
        r["error"] = errno.errorcode.get(e.errno, str(e.errno))
    r["s"] = round(time.monotonic() - t, 2)
    print(json.dumps(r))
