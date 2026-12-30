#!/usr/bin/env python3
# Repro of finding 1, in the guest as root: reads through the stock at24 and rtc-ds1307 while the part of hold_part.c
# holds SCL once. Nothing of the bench is used. usage:
#   i2c_hold.py <24c02 | 24c02-ack | ds1307> <read | write> <after byte> <next | ack> <hold ms ...>
import glob
import json
import os
import subprocess
import sys
import time

DBG = "/sys/kernel/debug/hold_part/"
NAME = {"24c02": ("24c02", 0x50), "ds1307": ("ds1307", 0x68)}


def put(path, v):
    with open(path, "w") as f:
        f.write(v)


def get(path):
    with open(path) as f:
        return f.read()


def mem():
    return bytes.fromhex(get(DBG + "mem"))


def user(part, op):
    # one operation as a user makes it -> (error, value)
    try:
        if part == "ds1307":
            rtc = next(d for d in glob.glob("/sys/class/rtc/rtc*") if "ds1307" in get(d + "/name"))
            return None, get(rtc + "/date").strip() + " " + get(rtc + "/time").strip()
        fd = os.open("/sys/bus/i2c/devices/8-0050/eeprom", os.O_RDWR)
        try:
            if op == "write":
                return None, os.pwrite(fd, bytes.fromhex("a1b2c3d4"), 16)
            return None, os.pread(fd, 4, 16).hex()
        finally:
            os.close(fd)
    except OSError as e:
        return os.strerror(e.errno), None


def main():
    kind, op, after, slot, holds = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], [int(x) for x in sys.argv[5:]]
    part = kind.split("-")[0]
    name, addr = NAME[part]
    subprocess.check_call(["modprobe", "-a", "i2c-gpio", "at24", "rtc-ds1307"])
    for ms in holds:
        subprocess.check_call(["insmod", os.path.dirname(os.path.abspath(__file__)) + "/hold_part.ko", "part=" + part,
                               "at_ack=%d" % kind.endswith("-ack"), "after=%d" % after, "in_ack=%d" % (slot == "ack")])
        put("/sys/bus/i2c/devices/i2c-8/new_device", "%s 0x%x" % (name, addr))
        time.sleep(0.05)
        before = mem()
        put("/sys/module/hold_part/parameters/hold", str(ms))
        t = time.monotonic()
        first = user(part, op)
        took = time.monotonic() - t
        time.sleep(max(0, ms / 1000 - took) if first[0] is None else 0)
        second = user(part, op) if op == "read" else None
        now = mem()
        diff = ["%02x: %02x -> %02x" % (k, a, b) for k, (a, b) in enumerate(zip(before, now)) if a != b]
        print(json.dumps({"part": kind, "op": op, "after": after, "slot": slot, "hold": ms, "first": first, "ms": round(took * 1000), "second": second, "changed": diff,
                          "edges": get(DBG + "edges").splitlines()}), flush=True)
        subprocess.check_call(["rmmod", "hold_part"])


main()
