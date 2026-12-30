#!/usr/bin/env python3
# Repro of finding 3 without Cleo and without the RTL: a debug port of a few lines behind OpenOCD's remote_bitbang. It
# answers DP registers and gives WAIT to every AP access. usage: swd_wait.py <openocd> <seconds until SIGTERM> [WAITs, then OK]
import re
import signal
import socket
import subprocess
import sys
import threading
import time

DPIDR, OK, WAIT = 0x0BC11477, 1, 2


class Port:
    # SWD target, one call per rising SWCLK edge; LSB first
    def __init__(self, waits):
        self.clk = self.io = self.drive = 1
        self.ones, self.st, self.bits, self.out = 0, "idle", [], []
        self.ctrl, self.count, self.acks, self.waits = 0, {"clk": 0}, [], waits

    def level(self):
        return self.out[0] if self.out else 1

    def rise(self):
        self.count["clk"] += 1
        bit = self.io if self.drive else 1
        self.ones = self.ones + 1 if self.drive and bit else 0
        if self.ones >= 50:                                     # line reset
            self.st, self.bits, self.out = "idle", [], []
            return
        if self.st == "idle":
            if self.drive and bit:
                self.st, self.bits = "req", [1]
        elif self.st == "req":
            self.bits.append(bit)
            if len(self.bits) == 8:
                self.request(self.bits)
        elif self.st == "read":
            if self.out:
                self.out.pop(0)
            if not self.out:
                self.st = "idle"
        elif self.st == "write":
            if self.out:
                self.out.pop(0)
            elif self.drive:
                self.bits.append(bit)
                if len(self.bits) == 33:                        # data and parity
                    if self.ack == OK and self.target == (0, 4):
                        self.ctrl = sum(b << k for k, b in enumerate(self.bits[:32]))
                    self.st = "idle"

    def request(self, b):
        _, ap, rd, a2, a3, par, stop, park = b
        if par != (ap ^ rd ^ a2 ^ a3) or stop or not park:
            self.st = "idle"
            return
        self.target = (ap, a2 << 2 | a3 << 3)
        self.ack = WAIT if ap and (self.waits is None or self.acks.count(WAIT) < self.waits) else OK
        self.acks.append(self.ack)
        a = [self.ack >> k & 1 for k in range(3)]
        if rd:
            v = {(0, 0): DPIDR, (0, 4): self.ctrl | (self.ctrl & 0x50000000) << 1}.get(self.target, 0)
            data = [v >> k & 1 for k in range(32)] if self.ack == OK else [0] * 32
            self.out, self.st = [1] + a + data + [sum(data) & 1, 1], "read"      # turnaround, ACK, data, parity, turnaround
        else:
            self.out, self.st, self.bits = [1] + a, "write", []


def serve(srv, p):
    c = srv.accept()[0]
    c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    while True:
        try:
            got = c.recv(65536)
        except ConnectionResetError:                            # OpenOCD was killed
            return
        if not got:
            return
        out = b""
        for ch in got.decode():
            if ch in "defg":
                v = ord(ch) - ord("d")
                p.io = v & 1
                if v >> 1 and not p.clk:
                    p.rise()
                p.clk = v >> 1
            elif ch in "Oo":
                p.drive = ch == "O"
            elif ch == "c":
                out += b"1" if p.level() else b"0"
            elif ch == "Q":
                return
        if out:
            c.sendall(out)


def main():
    exe, limit, waits = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else None
    p, srv = Port(waits), socket.create_server(("127.0.0.1", 0))
    threading.Thread(target=serve, args=(srv, p), daemon=True).start()
    cmd = ["adapter driver remote_bitbang", "remote_bitbang host 127.0.0.1", "remote_bitbang port %d" % srv.getsockname()[1],
           "transport select swd", "swd newdap t cpu -expected-id 0x%08x" % DPIDR, "dap create t.dap -chain-position t.cpu",
           "gdb_port disabled", "tcl_port disabled", "telnet_port disabled", "init",
           'if {[catch {t.dap apreg 0 0xfc} r]} {echo "AP read: error: $r"} else {echo "AP read: value $r"}', "shutdown"]
    t0 = time.monotonic()
    o = subprocess.Popen([exe] + [x for c in cmd for x in ("-c", c)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    end = "by itself, exit code %d"
    try:
        o.wait(limit)
    except subprocess.TimeoutExpired:
        n = p.acks.count(WAIT)
        o.send_signal(signal.SIGTERM)
        try:
            o.wait(5)
            end = "after SIGTERM, exit code %d"
        except subprocess.TimeoutExpired:
            o.kill()
            end = "only by SIGKILL, SIGTERM did not end it in 5 s (%d)"
            print("WAITs in the 5 s after SIGTERM: %d" % (p.acks.count(WAIT) - n))
    log = o.communicate()[0]
    print("\n".join(x for x in log.splitlines() if re.match(r"Open On-Chip|Info : SWD|Error|AP read|Warn", x)))
    print("ended %s; %.1f s, %d WAIT, %d OK, %d SWCLK cycles" % (end % o.returncode, time.monotonic() - t0, p.acks.count(WAIT), p.acks.count(OK), p.count["clk"]))


main()
