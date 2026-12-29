#!/usr/bin/env python3
# Driver bench, inside the container: starts the guest, the simulated chip and one job. Jobs: provision, spike
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CACHE, OUT, WORK = "/cache", "/cache/out", "/tmp/vm"
LOCK = dict(x.split("=", 1) for x in open(HERE + "/image.lock").read().split())
GUEST = CACHE + "/guest.qcow2"
KEY = CACHE + "/ssh_key"


def log(m):
    print("[%7.1f] %s" % (time.monotonic() - T0, m), flush=True)


T0 = time.monotonic()


class Vm:
    def __init__(self, disk, seed=None, snapshot=True):
        os.makedirs(WORK, exist_ok=True)
        self.kvm = os.access("/dev/kvm", os.R_OK | os.W_OK)
        self.bridge = WORK + "/bridge.sock"
        cmd = ["qemu-system-x86_64", "-accel", "kvm" if self.kvm else "tcg", "-cpu", "host" if self.kvm else "max",
               "-smp", "2", "-m", "2048", "-display", "none", "-serial", "file:%s/console.log" % OUT,
               "-drive", "file=%s,if=virtio,format=qcow2,snapshot=%s" % (disk, "on" if snapshot else "off"),
               "-nic", "user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:2222-:22",
               "-device", "virtio-serial-pci", "-chardev", "socket,id=br,path=%s,server=on,wait=off" % self.bridge,
               "-device", "virtserialport,chardev=br,name=org.cleo.bridge", "-monitor", "none"]
        if seed:
            cmd += ["-drive", "file=%s,if=virtio,format=raw,readonly=on" % seed]
        log("guest starts, %s" % ("KVM" if self.kvm else "TCG (no /dev/kvm)"))
        self.p = subprocess.Popen(cmd)

    def ssh(self, cmd, timeout=120, check=True):
        r = subprocess.run(["ssh", "-q", "-i", KEY, "-p", "2222", "-o", "StrictHostKeyChecking=no", "-o",
                            "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=5", "bench@127.0.0.1", cmd],
                           capture_output=True, text=True, timeout=timeout)
        if check and r.returncode:
            raise RuntimeError("guest: %s -> %d\n%s%s" % (cmd, r.returncode, r.stdout[-2000:], r.stderr[-2000:]))
        return r.stdout.strip()

    def wait(self, limit=600):
        end = time.monotonic() + limit
        while time.monotonic() < end:
            if self.p.poll() is not None:
                raise RuntimeError("QEMU ended with %d" % self.p.returncode)
            try:
                if self.ssh("echo up", 15, check=False) == "up":
                    log("guest is up")
                    return
            except subprocess.TimeoutExpired:
                pass
            time.sleep(1)
        raise RuntimeError("guest did not answer in %d s" % limit)

    def copy(self, src, dst):
        subprocess.run(["scp", "-q", "-r", "-i", KEY, "-P", "2222", "-o", "StrictHostKeyChecking=no", "-o",
                        "UserKnownHostsFile=/dev/null", src, "bench@127.0.0.1:" + dst], check=True, timeout=120)

    def off(self):
        if self.p.poll() is None:
            self.ssh("sudo poweroff", 20, check=False)
            try:
                self.p.wait(60)
            except subprocess.TimeoutExpired:
                self.p.kill()
                self.p.wait()
        log("guest is off")

    def peak_mb(self):
        with open("/proc/%d/status" % self.p.pid) as f:
            return int(re.search(r"VmHWM:\s+(\d+)", f.read())[1]) // 1024


def provision():
    for f in (KEY, KEY + ".pub", GUEST, GUEST + ".tmp"):
        if os.path.exists(f):
            os.remove(f)
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "bench", "-f", KEY], check=True)
    os.makedirs(WORK, exist_ok=True)
    text = open(HERE + "/user-data").read().replace("@KEY@", open(KEY + ".pub").read().strip())
    open(WORK + "/user-data", "w").write(text)
    open(WORK + "/meta-data", "w").write("instance-id: cleo-bench\n")
    subprocess.run(["cloud-localds", WORK + "/seed.img", WORK + "/user-data", WORK + "/meta-data"], check=True)
    subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", "-F", "qcow2", "-b", "dl/" + LOCK["name"],
                    GUEST + ".tmp", "8G"], check=True)
    vm = Vm(GUEST + ".tmp", WORK + "/seed.img", snapshot=False)
    try:
        vm.wait()
        log(vm.ssh("cloud-init status --wait --long; ls /var/lib/cleo-provisioned", 1500, check=False))
        assert vm.ssh("uname -r") == LOCK["kernel"], "not the locked kernel"
        vm.ssh("test -f /var/lib/cleo-provisioned && command -v gcc make i2cget")
        mods = ("gpio-sim i2c-gpio spi-gpio i2c-dev lm75 tmp102 at24 rtc-ds1307 gpio-pca953x at25 mcp320x vhci-hcd "
                "usbhid hid-generic")
        log("modules:\n" + vm.ssh("for m in %s; do echo \"$m $(modinfo -F filename $m)\"; done" % mods))
        vm.ssh("sync")
    finally:
        vm.off()
    os.rename(GUEST + ".tmp", GUEST)
    log("provisioned: %s" % GUEST)


def spike(udelay=100, timeout_ms=1000):
    import cleo_i2c as ci
    dev = ci.Lm75()
    tgt = ci.Target(dev)
    vm = Vm(GUEST)
    stop = threading.Event()
    res = {}
    try:
        vm.wait()
        vm.copy(HERE + "/guest", "guest")
        vm.ssh("make -s -C guest", 180)
        s = socket.socket(socket.AF_UNIX)
        s.connect(vm.bridge)
        th = threading.Thread(target=ci.serve, args=(s, tgt, stop, log), daemon=True)
        th.start()
        vm.ssh("sudo sh -c 'nohup python3 guest/bridge.py > /tmp/bridge.log 2>&1 &'; for i in $(seq 50); do "
               "grep -q ready /tmp/bridge.log && break; sleep 0.1; done; cat /tmp/bridge.log; grep -q ready /tmp/bridge.log")
        log("bridge is ready, glue module next")
        vm.ssh("sudo insmod guest/cleo_glue.ko udelay=%d timeout_ms=%d" % (udelay, timeout_ms))
        log(vm.ssh("ls -l /sys/bus/platform/devices/i2c-gpio.7/driver; cat /sys/bus/i2c/devices/i2c-7/name"))
        t = time.monotonic()
        vm.ssh("echo lm75 0x48 | sudo tee /sys/bus/i2c/devices/i2c-7/new_device", 120)
        res["probe_s"] = round(time.monotonic() - t, 2)
        reads = []
        for k, raw in enumerate((0x1980, 0x7D00, 0xE700, 0x1980)):          # 25.5, 125, -25 degrees
            dev.regs[0] = [raw >> 8, raw & 255]
            time.sleep(1.6)                                                 # the driver caches a sample
            t = time.monotonic()
            v = vm.ssh("cat /sys/bus/i2c/devices/7-0048/hwmon/hwmon*/temp1_input", 60, check=False)
            reads.append((hex(raw), v, round(time.monotonic() - t, 2)))
        res["reads"] = reads
        log("dmesg:\n" + vm.ssh("sudo dmesg | grep -iE 'lm75|i2c|gpio|cleo' | tail -20"))
        log("bridge log: " + vm.ssh("cat /tmp/bridge.log"))
        res["qemu_peak_mb"] = vm.peak_mb()
    finally:
        stop.set()
        vm.off()
    res["scl_rises"], res["bit_per_s"], res["clk_per_bit"] = ci.bit_rate(tgt.wave)
    res["device_log"] = dev.log
    res["kvm"] = vm.kvm
    json.dump(tgt.wave, open(OUT + "/spike_wave.json", "w"))
    log(json.dumps(res, indent=1))


if __name__ == "__main__":
    shutil.rmtree(WORK, ignore_errors=True)
    {"provision": provision, "spike": spike}[sys.argv[1]]()
