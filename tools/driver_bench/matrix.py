# Runs rows of the fault matrix in one guest session: healthy bind and read, the fault, the same again, the kernel's log.
import copy
import json
import os
import re
import socket
import threading
import time

import cleo_i2c as ci
import cleo_spi as cs
import cleo_usb as cu
import edges
import rows
import wires

HERE = os.path.dirname(os.path.abspath(__file__))
GOOD_TIMEOUT = 1000
AT24_MS = 1000          # at24 gives up after 25 ms on a real bus; here the bus is about 300 times slower
MODULES = "i2c-dev i2c-gpio spi-gpio lm75 rtc-ds1307 gpio-pca953x at25 mcp320x vhci-hcd usbhid hid-generic"
GAVE_UP = re.compile(r"unable to enumerate USB device|can't set config|probe with driver \S+ failed|can't read configurations|USB disconnect")


class Session:
    def __init__(self, vm, out, log):
        self.vm, self.out, self.log = vm, out, log
        self.i2c, self.spi, self.spi_n = ci.Target(ci.Lm75()), None, 0
        self.stop, self.n = threading.Event(), 0
        self.edges, self.replies = [], []               # what the bridge sent, what the simulated chip answered
        self.trace = os.environ.get("EDGES") == "1"     # the guest's own record too, compared by edges.py
        os.makedirs(out + "/waves", exist_ok=True)
        vm.copy(HERE + "/guest", "guest")
        vm.ssh("make -s -C guest", 180)
        vm.ssh("for m in %s; do sudo modprobe $m || exit 1; done; sudo modprobe at24 write_timeout=%d; "
               "sudo insmod guest/cleo_spi.ko" % (MODULES, AT24_MS))
        s = socket.socket(socket.AF_UNIX)
        s.connect(vm.bridge)
        threading.Thread(target=wires.serve, args=(s, self, self.stop, log), daemon=True).start()
        vm.ssh("sudo sh -c 'nohup python3 guest/bridge.py" + (" --debug" if self.trace else "") + " > /tmp/bridge.log 2>&1 &'; for i in $(seq 100); do "
               "grep -q ready /tmp/bridge.log && exit 0; sleep 0.1; done; cat /tmp/bridge.log; exit 1")
        self.adapter(GOOD_TIMEOUT)
        log("bridge is ready")

    def adapter(self, ms):
        # the timeout of i2c-gpio is fixed when it binds (I2C_TIMEOUT of i2c-dev does not reach it)
        self.vm.ssh("sudo rmmod cleo_glue 2>/dev/null; sudo insmod guest/cleo_glue.ko udelay=100 timeout_ms=%d" % ms)

    def op(self, *args, limit=90):
        out = self.vm.ssh("sudo python3 guest/op.py " + " ".join("'%s'" % a for a in args), limit)
        return json.loads(out.split("\n")[-1])

    def must(self, *args):
        # a step of the bench itself
        r = self.op(*args)
        assert r["error"] is None, "%s: %s" % (args, r)
        return r["value"]

    # ---------------- the parts of one run
    def i2c_bind(self, drv):
        name, addr = rows.I2C[drv][:2]
        r = self.op("echo", "/sys/bus/i2c/devices/i2c-7/new_device", "%s 0x%x" % (name, addr))
        return self.bound(r, "/sys/bus/i2c/devices/7-%04x" % addr)

    def spi_bind(self, dev):
        return self.bound(self.op("echo", "/sys/module/cleo_spi/parameters/dev", dev), "/sys/bus/spi/devices/spi*")

    def bound(self, r, path):
        r["value"] = "bound" if self.vm.ssh("ls -d %s/driver" % path, check=False) else "not bound"
        return r

    def again(self, bus, drv, dev):
        # second try of a bind, as a user would do it
        name = self.vm.ssh("basename /sys/bus/%s/devices/%s" % (bus, dev))
        return self.bound(self.op("echo", "/sys/bus/%s/drivers/%s/bind" % (bus, drv), name), "/sys/bus/%s/devices/%s" % (bus, name))

    def cut(self):
        # the waveform of a run starts here
        for t in (self.i2c, self.spi):
            if t:
                del t.wave[:-1]
        if self.trace:
            self.vm.ssh("sudo truncate -s 0 /tmp/bridge.trace")
        del self.edges[:], self.replies[:]

    def run(self, row, k):
        self.log("%s run %d" % (row["id"], k))
        self.n += 1
        mark = "%s.%d.%d" % (row["id"], k, self.n)
        res = getattr(self, "run_" + row["bus"])(row, mark)
        res.setdefault("log", self.must("klog", mark))
        name = "%s_%d" % (row["id"].replace("/", "_").replace(" ", "_"), k)
        wave, first = res.pop("wave"), res.pop("cut", None)
        names = {"i2c": ("scl", "sda", "scl_held", "sda_held"), "spi": ("cs", "sck", "mosi", "miso"),
                 "usb": ("dplus", "dminus", "chip_drives")}[row["bus"]]
        wires.vcd("%s/waves/%s.vcd" % (self.out, name), names, wave)
        if self.trace and row["bus"] == "i2c":
            with open("%s/edges_%s.txt" % (self.out, name), "w") as f:
                ok = edges.compare(self.vm.ssh("cat /tmp/bridge.trace"), self.edges, self.replies, wave, f)
            self.log("   edges: %s" % ok)
        if row["bus"] == "i2c":
            res["bit_s"] = round(ci.bit_rate(wave)[1])
        if row["bus"] != "usb":
            text = (ci if row["bus"] == "i2c" else cs).text
            res["wire"], res["wire2"] = text(wave[:first]), text(wave[first - 1:]) if first else ""
        res.update(id=row["id"], run=k)
        self.log("   %s" % (json.dumps({x: res[x] for x in ("first", "second", "part") if x in res}, ensure_ascii=False)))
        self.log("   " + res["wire"][:300])
        return res

    def run_i2c(self, row, mark):
        if row["op"] == "pec":
            return self.run_pec(row, mark)
        name, addr, model, rd, good, wr, part, part_good = rows.I2C[row["driver"]]
        drv, dev = row["driver"], model()
        path = "7-%04x" % addr
        self.i2c = t = ci.Target(dev, addr, FAULTS=1)
        res = {}
        try:
            if row["op"] == "bind":
                self.must("mark", mark)
                t.arm(*row["arm"])
                self.cut()
                res["first"] = self.i2c_bind(drv)
                res["cut"] = len(t.wave)
                t.disarm()
                res["second"] = self.again("i2c", drv, path)
                res["wave"] = list(t.wave)
                return res
            if "timeout" in row:
                self.adapter(row["timeout"])
            if "at24_ms" in row:
                self.vm.ssh("sudo rmmod at24; sudo modprobe at24 write_timeout=%d" % row["at24_ms"])
            b = self.i2c_bind(drv)
            assert b["value"] == "bound", "healthy bind: %s" % b
            user = rd if row["op"] == "read" else wr
            res["healthy"] = self.op(*rd)
            assert res["healthy"]["value"] == good, "healthy read: %s" % res["healthy"]
            self.must("mark", mark)
            if "data" in row:
                right = copy.deepcopy(vars(dev))
                row["data"](dev)
            if "arm" in row:
                t.arm(*row["arm"])
            t.short, t.other_ctl = int(row.get("short", False)), row.get("other_ctl")
            t.pace = row.get("pace", t.pace)
            time.sleep(0.05)
            t.nstart = 0
            self.cut()
            before = self.memory(dev)
            res["first"] = self.op(*user)
            if row["op"] == "write":
                res["part"] = "%s, meant %s" % (part(dev), part_good)
            res["cut"] = len(t.wave)
            # the fault is over; is the driver?
            t.short, t.other_ctl = 0, None
            t.disarm()
            if "data" in row:
                vars(dev).update(right)
            time.sleep(0.1)
            res["second"] = self.op(*user)
            res["wave"] = list(t.wave)
            if row["op"] == "write":
                res["part2"] = part(dev)
            elif "data" not in row:
                res["changed"] = ["%02x: %02x -> %02x" % (k, a, b) for k, (a, b) in enumerate(zip(before, self.memory(dev)))
                                  if a != b]            # a read must leave the part as it was
            res["good"] = good if row["op"] == "read" else part_good
            return res
        finally:
            t.short, t.other_ctl = 0, None
            t.disarm()
            self.op("echo", "/sys/bus/i2c/devices/i2c-7/delete_device", "0x%x" % addr)
            if "timeout" in row:
                self.adapter(GOOD_TIMEOUT)
            if "at24_ms" in row:
                self.vm.ssh("sudo rmmod at24; sudo modprobe at24 write_timeout=%d" % AT24_MS)

    @staticmethod
    def memory(dev):
        return list(dev.mem) if hasattr(dev, "mem") else [b for r in sorted(dev.regs) for b in dev.regs[r]]

    def run_pec(self, row, mark):
        dev = ci.PecReg(0x5A, row["bad"])
        self.i2c = t = ci.Target(dev, 0x48, PEC=1)
        self.must("mark", mark)
        self.cut()
        res = {"first": self.op("smbus_read", "7", "0x48", "0x00", "1"), "wave": list(t.wave)}
        dev.bad = False
        res["second"] = self.op("smbus_read", "7", "0x48", "0x00", "1")
        res["good"] = 0x5A
        return res

    def usb_try(self, srv, row, mark, t0):
        # attach, wait until the kernel is ready or has given up, then let the device report
        self.must("usb_attach", "10.0.2.2", str(cu.PORT))
        while True:
            st = self.must("usb_state")
            quiet = time.monotonic() - srv.last
            stopped = [x for x in self.must("klog", mark) if GAVE_UP.search(x)]
            if st["nodes"] and quiet > 1 or stopped and quiet > 1 or quiet > 8 or time.monotonic() - t0 > row.get("limit", 200):
                break
            time.sleep(0.3)
        r = {"error": None, "value": "not bound", "s": round(srv.last - t0, 1), "state": st}
        if not st["nodes"]:
            return r
        fast = row.get("fast")
        reports = [[0, 1, 0]] * fast if fast else row.get("reports") or cu.HID[row["kind"]][3]
        got = {}
        th = threading.Thread(target=lambda: got.update(self.op("events", row["kind"], "10", "30" if fast else "0")))
        th.start()
        time.sleep(1.5)
        srv.type(reports)
        th.join()
        v = got["value"]
        if fast and v:
            v = ["%d of %d movements" % (sum(x == "REL_0=1" for x in v), fast)] + ["SYN_DROPPED"] * ("SYN_DROPPED" in v)
        r.update(error=got["error"], value=" ".join(v or []))
        return r

    def run_usb(self, row, mark):
        srv = cu.Server(row["kind"], self.log)
        res = {}
        try:
            self.must("mark", mark)
            row.get("fault_fn", lambda s: None)(srv)
            del srv.bus.wave[:-1], srv.reqs[:]
            res["first"] = self.usb_try(srv, row, mark, time.monotonic())
            res.update(wire=cu.text(srv.reqs), wave=srv.bus.wave[:40000], log=self.must("klog", mark))
        finally:
            srv.close()
        self.gone()
        srv = cu.Server(row["kind"], self.log)
        try:
            self.must("mark", mark + "b")
            healthy = {k: v for k, v in row.items() if k not in ("fast", "reports", "limit")}
            res["second"] = self.usb_try(srv, healthy, mark + "b", time.monotonic())
            res["good"] = cu.HID[row["kind"]][4]
        finally:
            srv.close()
        self.gone()
        return res

    def gone(self):
        # the closed connection is the unplugging; the port has to be free again
        for _ in range(60):
            port = self.vm.ssh("awk '$2 == \"0000\" {print $3}' /sys/devices/platform/vhci_hcd.0/status | head -1")
            if port == "004" and not self.must("usb_state")["device"]:
                return
            time.sleep(0.5)
        raise AssertionError("the USB port stays busy")

    def run_spi(self, row, mark):
        healthy, rd, good = rows.SPI_DEV[row["dev"]]
        user = rd if row["op"] == "read" else rows.WRITE8
        res = {}

        def fault(c):
            c.stuck = row.get("stuck")
            c.at_frame = {c.frames + k: w for k, w in row.get("frame", {}).items()}
            if c.frames in c.at_frame:
                c.c.mem[cs.fault.FAULT_W] = c.at_frame.pop(c.frames)
        try:
            if row["op"] == "bind":
                self.spi = c = healthy()
                if row.get("busy"):
                    c = self.spi = cs.flash(rows.DATA, 335000)
                    c.write_enable_and_program()
                self.must("mark", mark)
                self.cut()
                fault(c)
                res["first"] = self.spi_bind(row["dev"])
                res["wave"] = list(c.wave)
                self.spi = healthy()
                res["second"] = self.again("spi", row["driver"], "spi*")
                return res
            self.spi = healthy()
            b = self.spi_bind(row["dev"])
            assert b["value"] == "bound", "healthy bind: %s" % b
            res["healthy"] = self.op(*rd)
            assert res["healthy"]["value"] == good, "healthy read: %s, want %s" % (res["healthy"], good)
            if "chip" in row:
                self.spi = row["chip"]()
            c = self.spi
            self.must("mark", mark)
            self.cut()
            fault(c)
            res["first"] = self.op(*user)
            if row["op"] == "write":
                res["part"] = "%s, meant a1b2c3d4" % rows.held(c)
            res["wave"] = list(c.wave)
            c.stuck = None
            if "chip" in row:
                res["while"] = self.op(*rd)
                self.spi = healthy()
            res["second"] = self.op(*user)
            res["good"] = good
            return res
        finally:
            self.spi.stuck = None
            self.op("echo", "/sys/module/cleo_spi/parameters/dev", "none")
