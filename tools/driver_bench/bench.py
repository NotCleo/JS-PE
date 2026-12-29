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
               "-smp", "2", "-m", "2048", "-display", "none", "-vga", "none", "-serial", "file:%s/console.log" % OUT,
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


def hold(vm, limit=240):
    # a failed job keeps the guest for a look inside (docker exec), then gives the machine back
    for c in ("cat /tmp/bridge.log", "sudo dmesg | tail -30", "sudo head -c 3000 /sys/kernel/tracing/instances/cleo/trace"):
        try:
            log("%s:\n%s" % (c, vm.ssh(c, 20, check=False)))
        except subprocess.TimeoutExpired:
            log("%s: no answer" % c)
    log("HOLD %d s, ends when /cache/out/release exists" % limit)
    end = time.monotonic() + limit
    while time.monotonic() < end and not os.path.exists(OUT + "/release"):
        time.sleep(1)


def link(vm, tgt, stop, debug=False):
    # the harness in the guest: glue module built, bridge connected to the simulated chip
    import cleo_i2c as ci
    vm.copy(HERE + "/guest", "guest")
    vm.ssh("make -s -C guest", 180)
    s = socket.socket(socket.AF_UNIX)
    s.connect(vm.bridge)
    threading.Thread(target=ci.serve, args=(s, tgt, stop, log), daemon=True).start()
    vm.ssh("sudo sh -c 'nohup python3 guest/bridge.py %s > /tmp/bridge.log 2>&1 &'; for i in $(seq 100); do "
           "grep -q ready /tmp/bridge.log && exit 0; sleep 0.1; done; cat /tmp/bridge.log; exit 1"
           % ("--debug" if debug else ""))
    log("bridge is ready")


def probe():
    # three raw reads with everything logged on both sides
    import cleo_i2c as ci
    tgt, vm, stop = ci.Target(ci.Lm75()), Vm(GUEST), threading.Event()
    try:
        vm.wait()
        link(vm, tgt, stop, debug=True)
        vm.ssh("sudo insmod guest/cleo_glue.ko udelay=100 timeout_ms=1000")
        log(vm.ssh("for i in 1 2 3; do sudo i2ctransfer -y 7 w1@0x48 0 r2 2>&1; done", 60, check=False))
        open(OUT + "/probe_guest.txt", "w").write(vm.ssh("cat /tmp/bridge.log /tmp/bridge.trace"))
        json.dump(tgt.wave, open(OUT + "/probe_wave.json", "w"))
        log(vm.ssh("cat /sys/kernel/debug/sched/preempt 2>/dev/null; sudo dmesg | grep -A3 'cut here' | head", check=False))
    finally:
        stop.set()
        vm.off()
        log("RESULT")


def spike():
    import cleo_i2c as ci
    if os.path.exists(OUT + "/release"):
        os.remove(OUT + "/release")
    tgt = ci.Target(ci.Lm75())
    vm = Vm(GUEST)
    stop = threading.Event()
    res = {"kvm": vm.kvm}
    glue = "sudo rmmod cleo_glue 2>/dev/null; sudo insmod guest/cleo_glue.ko udelay=%d timeout_ms=%d"
    bus = "/sys/bus/i2c/devices/i2c-7/"
    try:
        vm.wait()
        link(vm, tgt, stop)
        # raw transfers through i2c-dev: rate and errors at three half-bit times
        for ud in (10, 100, 1000):
            vm.ssh(glue % (ud, 1000))
            tgt.wave.clear()
            t = time.monotonic()
            got = vm.ssh("for i in $(seq 8); do sudo i2ctransfer -y 7 w1@0x48 0 r2 2>&1; done", 60, check=False).split("\n")
            n, rate, clk = ci.bit_rate(tgt.wave)
            res["udelay_%d" % ud] = {"good": got.count("0x19 0x80"), "of": 8, "bit_per_s": round(rate, 1),
                                     "clk_per_bit": clk, "s": round(time.monotonic() - t, 2)}
            log("udelay %d: %s %s" % (ud, res["udelay_%d" % ud], sorted(set(got))))
        # the stock drivers
        vm.ssh(glue % (100, 1000))
        for name, dev in (("lm75", ci.Lm75()), ("tmp102", ci.Tmp102())):
            tgt.dev = dev
            tgt.wave.clear()
            t = time.monotonic()
            vm.ssh("echo %s 0x48 | sudo tee %snew_device" % (name, bus), 60)
            r = {"probe_s": round(time.monotonic() - t, 2), "reads": []}
            for want in (25500, 125000, -25000):
                dev.set(want)
                time.sleep(1.6)                                             # a driver may cache a sample
                t = time.monotonic()
                v = vm.ssh("cat /sys/bus/i2c/devices/7-0048/hwmon/hwmon*/temp1_input 2>&1", 30, check=False)
                r["reads"].append((want, v, round(time.monotonic() - t, 2)))
            r["driver"] = vm.ssh("basename $(readlink /sys/bus/i2c/devices/7-0048/driver)", check=False)
            r["log"] = dev.log
            res[name] = r
            json.dump(tgt.wave, open(OUT + "/spike_%s.json" % name, "w"))
            log("%s: %s" % (name, json.dumps(r)))
            vm.ssh("echo 0x48 | sudo tee %sdelete_device" % bus, 30, check=False)
        log("dmesg:\n" + vm.ssh("sudo dmesg | grep -iE 'lm75|tmp102|i2c|gpio|cleo' | tail -20"))
        log("lost trace events: " + vm.ssh("sudo sh -c \"grep -h -E 'overrun|dropped' /sys/kernel/tracing/instances/cleo/per_cpu/cpu*/stats\" || true"))
        res["qemu_peak_mb"] = vm.peak_mb()
        res["ok"] = all(int(v) == w for n in ("lm75", "tmp102") for w, v, _ in res[n]["reads"])
    except Exception as e:
        log("FAILED %r" % e)
        hold(vm)
    finally:
        stop.set()
        vm.off()
        log("RESULT " + json.dumps(res))
        json.dump(res, open(OUT + "/spike.json", "w"), indent=1)


if __name__ == "__main__":
    shutil.rmtree(WORK, ignore_errors=True)
    {"provision": provision, "spike": spike, "probe": probe}[sys.argv[1]]()
