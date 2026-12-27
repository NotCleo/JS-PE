# USB/IP export of the Cleo USB low-speed device (scripts/usbip_cleo.py) on the ISS: Linux's own `usbip list`
# reads it, and a client sends the requests the kernel sends when it attaches one. `make interop-usbip`.
# `python test/interop_usbip.py attach` is the real thing (vhci-hcd loaded, sudo): the interop workflow runs it.
import os
import shutil
import socket
import struct
import subprocess
import sys
import threading

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import usbip_cleo as U                                                         # noqa: E402 (sets sys.path)
from usb_host import DEV_DESC, CFG_DESC, REPORT_DESC, REPORTS, req             # noqa: E402


class Client:
    def __init__(self, port, busid=U.BUSID):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=600)
        self.s.sendall(struct.pack(">HHI", U.VERSION, 0x8003, 0) + busid.ljust(32, b"\0"))
        assert struct.unpack(">HHI", U.recv(self.s, 8)) == (U.VERSION, 0x0003, 0)
        self.record = U.recv(self.s, 312)
        self.seq = 0

    def submit(self, ep, direction, length, setup=bytes(8)):
        self.seq += 1
        self.s.sendall(struct.pack(">5IIiiiI8s", 1, self.seq, 0x10002, direction, ep, 0, length, 0, 0, 0, setup))
        return self.seq

    def reply(self, seq):
        h = U.recv(self.s, 48)
        cmd, got, _, _, _, status, n = struct.unpack(">5Iii", h[:28])
        assert cmd == 3 and got == seq, (cmd, got, seq)
        return status, n

    def control(self, setup):
        direction = setup[0] >> 7
        status, n = self.reply(self.submit(0, direction, setup[6] | setup[7] << 8, bytes(setup)))
        return status, list(U.recv(self.s, n)) if direction else []

    def interrupt(self, ep, length=8):
        status, n = self.reply(self.submit(ep, 1, length))
        return status, list(U.recv(self.s, n))

    def unlink(self, victim):
        self.seq += 1
        self.s.sendall(struct.pack(">5II24x", 2, self.seq, 0x10002, 0, 0, victim))
        cmd, got, _, _, _, status = struct.unpack(">5Ii", U.recv(self.s, 48)[:24])
        assert cmd == 4 and got == self.seq
        return status


@pytest.fixture(scope="module")
def server():
    dev = U.Device(U.IssBus())
    srv = U.listen(0)
    threading.Thread(target=U.run, args=(srv, dev, print), daemon=True).start()
    return dev, srv.getsockname()[1]


def usbip_list(port):
    out = subprocess.run(["usbip", "--tcp-port", str(port), "list", "-r", "127.0.0.1"],
                         capture_output=True, text=True, timeout=600)
    text = out.stdout + out.stderr
    assert out.returncode == 0 and "1-1:" in text and "(1209:0001)" in text and "(03/01/01)" in text, text
    return text


def enumerate_device(port):
    # the requests Linux sends from attach to a bound HID keyboard
    c = Client(port)
    assert struct.unpack(">HH", c.record[300:304]) == (0x1209, 0x0001)
    assert c.control(req(0x80, 6, 0x0100, 0, 64)) == (0, DEV_DESC)
    assert c.control(req(0x00, 5, 2, 0, 0)) == (0, [])                     # SET_ADDRESS is not passed on
    assert c.control(req(0x80, 6, 0x0100, 0, 18)) == (0, DEV_DESC)
    assert c.control(req(0x80, 6, 0x0200, 0, 9)) == (0, CFG_DESC[:9])
    assert c.control(req(0x80, 6, 0x0200, 0, 34)) == (0, CFG_DESC)
    assert c.control(req(0x80, 6, 0x0300, 0, 255))[0] == U.EPIPE           # no string descriptors: STALL
    assert c.control(req(0x00, 9, 1, 0, 0)) == (0, [])                     # SET_CONFIGURATION
    assert c.control(req(0x21, 0x0A, 0, 0, 0)) == (0, [])                  # HID SET_IDLE
    assert c.control(req(0x81, 6, 0x2200, 0, len(REPORT_DESC))) == (0, REPORT_DESC)
    held = c.submit(1, 1, 8)                                               # no key pressed: the device NAKs
    assert c.control(req(0x80, 6, 0x0100, 0, 8)) == (0, DEV_DESC[:8])
    assert c.unlink(held) == U.ECONNRESET
    c.s.close()


@pytest.mark.skipif(not shutil.which("usbip"), reason="no usbip tool")
def test_linux_usbip_lists_it(server):
    usbip_list(server[1])


def test_enumerate_as_the_kernel_does(server):
    enumerate_device(server[1])


def test_key_reports(server):
    # --keys: the interrupt endpoint delivers the presses and releases in order, data toggle kept
    server[0].bus.rp.reports = [list(x) for x in REPORTS[:4]]
    c = Client(server[1])
    assert c.control(req(0x00, 9, 1, 0, 0)) == (0, [])
    assert [c.interrupt(1) for _ in range(4)] == [(0, r) for r in REPORTS[:4]]
    c.s.close()


def attach(port=int(os.environ.get("CLEO_USBIP_PORT", 0)), wait=180):
    # the Linux kernel attaches the device, enumerates it, and lsusb lists what it read; port 0: a free one
    dev = U.Device(U.IssBus())
    configured = threading.Event()

    def log(m):
        print(m, flush=True)
        if m.startswith("control 00090100") and "status 0," in m:
            configured.set()
    srv = U.listen(port)
    port = srv.getsockname()[1]
    threading.Thread(target=U.run, args=(srv, dev, log), daemon=True).start()
    usbip = shutil.which("usbip")

    def sh(*cmd):
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=wait)
        print("$ %s\n%s%s" % (" ".join(cmd), r.stdout, r.stderr), flush=True)
        assert r.returncode == 0, "exit %d" % r.returncode
        return r.stdout
    sh("usbip", "--tcp-port", str(port), "list", "-r", "127.0.0.1")
    sh("sudo", usbip, "--tcp-port", str(port), "attach", "-r", "127.0.0.1", "-b", "1-1")
    try:
        assert configured.wait(wait), "the kernel never configured the device"
        out = sh("sudo", "lsusb", "-v", "-d", "1209:0001")
        for field, value in (("idVendor", "0x1209"), ("idProduct", "0x0001"), ("bInterfaceClass", "3 Human"),
                             ("bInterfaceProtocol", "1 Keyboard"), ("bEndpointAddress", "0x81")):
            assert any(x.split()[:1] == [field] and value in " ".join(x.split()) for x in out.splitlines()), field
        sh("sudo", usbip, "port")
    finally:
        sh("sudo", usbip, "detach", "-p", "0")
    print("PASS: attached, enumerated, descriptors listed")


if __name__ == "__main__":
    assert sys.argv[1:] == ["attach"], "usage: interop_usbip.py attach"
    attach()
