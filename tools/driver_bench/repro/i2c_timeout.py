#!/usr/bin/env python3
# Repro of finding 4, in the guest as root: does I2C_TIMEOUT of i2c-dev reach i2c-gpio? The part holds SCL for 150 ms.
import fcntl
import os
import subprocess

I2C_TIMEOUT = 0x0702                                            # in units of 10 ms
HERE = os.path.dirname(os.path.abspath(__file__))

subprocess.check_call(["modprobe", "-a", "i2c-gpio", "i2c-dev"])
for own, asked, hold in ((0, None, 150), (0, 1000, 150), (1000, None, 150), (0, 10, 50)):
    subprocess.check_call(["insmod", HERE + "/hold_part.ko", "timeout_ms=%d" % own])
    fd = os.open("/dev/i2c-8", os.O_RDWR)
    if asked:
        fcntl.ioctl(fd, I2C_TIMEOUT, asked // 10)
    with open("/sys/module/hold_part/parameters/hold", "w") as f:
        f.write(str(hold))
    r = subprocess.run(["i2ctransfer", "-y", "8", "w1@0x50", "0x10", "r4"], capture_output=True, text=True)
    print("timeout of i2c-gpio %s, I2C_TIMEOUT %s, SCL held %d ms: %s" % (
        "%d ms" % own if own else "default (100 ms)", "%d ms" % asked if asked else "not used", hold, (r.stdout + r.stderr).strip()))
    os.close(fd)
    subprocess.check_call(["rmmod", "hold_part"])
