#!/usr/bin/env python3
# Repro of finding 2: a boot keyboard made of fixed descriptors, no Cleo and no USB/IP. It speaks the usbredir protocol
# to QEMU's usb-redir, so the guest sees it behind QEMU's xHCI or UHCI controller and the kernel's own host driver.
# usage: usb_zero.py <socket> <wMaxPacketSize> <seconds> <key: 0 | 1>      the device is plugged in for that long
import socket
import struct
import sys
import time

REPORT = bytes.fromhex("05010906a101050719e029e715002501750195088102950175088101950575010508190129059102950175039101"
                       "95067508150025650507190029658100c0")


def descriptors(maxp):
    dev = struct.pack("<BBHBBBBHHHBBBB", 18, 1, 0x0110, 0, 0, 0, 8, 0x1209, 0x0001, 0x0100, 0, 0, 0, 1)
    rest = struct.pack("<BBBBBBBBB", 9, 4, 0, 0, 1, 3, 1, 1, 0) + struct.pack("<BBHBBBH", 9, 0x21, 0x0111, 0, 1, 0x22, len(REPORT))
    rest += struct.pack("<BBBBHB", 7, 5, 0x81, 3, maxp, 10)
    return dev, struct.pack("<BBHBBBBB", 9, 2, 9 + len(rest), 1, 1, 0, 0xA0, 50) + rest


HELLO, CONNECT, DISCONNECT, RESET, IFACE, EPS, SET_CFG, CFG = 0, 1, 2, 3, 4, 5, 6, 8
SET_ALT, ALT, INT_ON, INT_OFF, INT_STATUS, CTRL, INT = 9, 11, 15, 16, 17, 100, 103
STALL = 2


def serve(path, maxp, seconds, key):
    dev, cfg = descriptors(maxp)
    s = socket.socket(socket.AF_UNIX)
    s.connect(path)
    s.settimeout(0.1)
    head = "<III"                                                # packet ids get 64 bits after the first packet (xHCI asks for it)
    t0, seen, buf, typed = time.monotonic(), {"resets": 0, "set_config": 0, "int_on": 0, "control": 0}, b"", False

    def send(typ, n, body):
        s.sendall(struct.pack(head, typ, len(body), n) + body)

    def plug():
        send(IFACE, 0, struct.pack("<I", 1) + bytes([0] * 32) + bytes([3] + [0] * 31) + bytes([1] + [0] * 31) + bytes([1] + [0] * 31))
        # endpoint table: 0 OUT and 0 IN control, 1 IN interrupt every 10 ms, the rest unused; packet sizes last
        types, inter, sizes = [255] * 32, [0] * 32, [0] * 32
        types[0] = types[16] = 0
        sizes[0] = sizes[16] = 8
        types[17], inter[17], sizes[17] = 3, 10, maxp
        send(EPS, 0, bytes(types) + bytes(inter) + bytes(32) + struct.pack("<32H", *sizes))
        send(CONNECT, 0, struct.pack("<BBBBHHH", 0, 0, 0, 0, 0x1209, 0x0001, 0x0100))
    send(HELLO, 0, b"cleo repro".ljust(64, b"\0") + struct.pack("<I", 1 << 1 | 1 << 4 | 1 << 5 | 1 << 6))
    up = False
    while time.monotonic() - t0 < seconds:
        try:
            got = s.recv(65536)
            if not got:
                break
            buf += got
        except TimeoutError:
            pass
        while len(buf) >= struct.calcsize(head) + (struct.unpack_from("<I", buf, 4)[0] if len(buf) > 8 else 0):
            typ, ln, n = struct.unpack_from(head, buf)
            k = struct.calcsize(head)
            body, buf = buf[k:k + ln], buf[k + ln:]
            if typ == HELLO:
                up, head = True, "<IIQ"
                plug()
            elif typ == RESET:
                seen["resets"] += 1
            elif typ == SET_CFG:
                seen["set_config"] += 1
                send(CFG, n, bytes([0, body[0]]))
            elif typ == SET_ALT:
                send(ALT, n, bytes([0, body[0], body[1]]))
            elif typ == INT_ON:
                seen["int_on"] += 1
                send(INT_STATUS, n, bytes([0, body[0]]))
                t_on = time.monotonic()
            elif typ == INT_OFF:
                send(INT_STATUS, n, bytes([0, body[0]]))
            elif typ == CTRL:
                seen["control"] += 1
                ep, req, rt, _, val, idx, want = struct.unpack_from("<BBBBHHH", body)
                data, st = b"", 0
                if rt & 0x80:
                    data = {(0x80, 6, 0x100): dev, (0x80, 6, 0x200): cfg, (0x81, 6, 0x2200): REPORT, (0x80, 8, 0): b"\1",
                            (0x80, 0, 0): b"\0\0", (0xA1, 1, 0x100): bytes(8)}.get((rt, req, val))
                    if data is None:
                        data, st = b"", STALL
                    data = data[:want]
                send(CTRL, n, struct.pack("<BBBBHHH", ep, req, rt, st, val, idx, len(data) if rt & 0x80 else want) + data)
        if key and seen["int_on"] and not typed and time.monotonic() - t_on > 3:
            typed = True                                       # key a down and up
            for k in (4, 0):
                send(INT, 0, struct.pack("<BBH", 0x81, 0, 8) + bytes([0, 0, k, 0, 0, 0, 0, 0]))
                time.sleep(0.05)
    if up:
        send(DISCONNECT, 0, b"")
        time.sleep(0.3)
    print(seen, flush=True)
    return seen


if __name__ == "__main__":
    serve(sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4] == "1")
