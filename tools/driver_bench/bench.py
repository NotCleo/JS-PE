#!/usr/bin/env python3
# Driver bench, inside the container: starts the guest, the simulated chip and one job. Jobs: provision, matrix
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CACHE, OUT, WORK = "/cache", "/cache/out", "/tmp/vm"
import fastiss                                                                 # noqa: E402,F401 (before the simulator)
LOCK = dict(x.split("=", 1) for x in open(HERE + "/image.lock").read().split())
GUEST = CACHE + "/guest.qcow2"
KEY = CACHE + "/ssh_key"
RUNS = int(os.environ.get("RUNS", 2))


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
                            "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=5", "-o", "ControlMaster=auto", "-o",
                            "ControlPath=" + WORK + "/ssh", "-o", "ControlPersist=60", "bench@127.0.0.1", cmd],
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


def hold(vm, limit=int(os.environ.get("HOLD", 0))):
    # a failed job shows what the guest knows; HOLD=<seconds> keeps it for a look inside (docker exec)
    for c in ("cat /tmp/bridge.log", "sudo dmesg | tail -30", "sudo head -c 3000 /sys/kernel/tracing/instances/cleo/trace"):
        try:
            log("%s:\n%s" % (c, vm.ssh(c, 20, check=False)))
        except subprocess.TimeoutExpired:
            log("%s: no answer" % c)
    log("HOLD %d s, ends when /cache/out/release exists" % limit)
    end = time.monotonic() + limit
    while time.monotonic() < end and not os.path.exists(OUT + "/release"):
        time.sleep(1)


def matrix(*pick):
    # pick: row ids, driver names or i2c / spi; none = every row. Each row runs twice
    import matrix as mx
    import cleo_usb as cu
    import rows as rw
    every = rw.i2c_rows() + rw.spi_rows() + cu.rows()
    todo = [r for r in every if not pick or {r["id"], r["driver"], r["bus"]} & set(pick)]
    if os.path.exists(OUT + "/release"):
        os.remove(OUT + "/release")
    vm, done, s, ok = Vm(GUEST), [], None, False
    try:
        vm.wait()
        s = mx.Session(vm, OUT, log)
        for k in range(1, RUNS + 1):
            for r in todo:
                try:
                    done.append(s.run(r, k))
                except (AssertionError, RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
                    log("%s run %d: BENCH ERROR %s" % (r["id"], k, e))
                    done.append({"id": r["id"], "run": k, "bench_error": str(e)})
                json.dump(done, open(OUT + "/results_vm.json", "w"), indent=1, ensure_ascii=False)
        ok = not any("bench_error" in d for d in done)
        log("lost trace events: " + vm.ssh("sudo sh -c \"grep -h -E 'overrun|dropped' /sys/kernel/tracing/instances/cleo/per_cpu/cpu*/stats\" | sort | uniq -c || true"))
    except Exception as e:
        log("FAILED %r" % e)
        hold(vm)
    finally:
        if s:
            s.stop.set()
        log("QEMU peak %d MB" % vm.peak_mb())
        vm.off()
        json.dump(done, open(OUT + "/results_vm.json", "w"), indent=1, ensure_ascii=False)
        log("RESULT %d runs of %d rows, bench %s" % (len(done), len(todo), "ok" if ok else "NOT ok"))
    return ok


if __name__ == "__main__":
    shutil.rmtree(WORK, ignore_errors=True)
    if {"provision": provision, "matrix": matrix}[sys.argv[1]](*sys.argv[2:]) is False:
        sys.exit(1)
