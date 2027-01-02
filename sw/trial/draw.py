#!/usr/bin/env python3
# Flexibility trial draw (docs/06_flexibility_trial.md). usage: draw.py <randomness hex> [signature hex]
import hashlib
import sys

CHAIN = "52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971"      # drand quicknet
GENESIS, PERIOD = 1692803367, 3
ROUND = 34901812                                                                # 2026-12-17T12:00:00Z
POOL = ["dcf77", "morse", "pt2262", "qi", "em4100", "t55xx", "oregon", "miller", "usbpd", "pdi", "sd1bit", "iec",
        "lpc", "maple", "tdm", "hdlc", "unio", "hdq", "dcc", "adb", "milstd1553", "arinc429", "i3c", "endat", "bdc"]


def draw(value, n=5):
    v = bytes.fromhex(value)
    if len(v) not in (32, 64):                                                  # drand 32, NIST fallback 64 bytes
        raise ValueError("randomness must be 64 or 128 hex digits")
    return sorted(POOL, key=lambda p: hashlib.sha256(v + p.encode()).digest())[:n]


def main(argv):
    if len(argv) not in (1, 2):
        sys.exit("usage: draw.py <randomness hex> [signature hex]")
    if len(argv) == 2 and hashlib.sha256(bytes.fromhex(argv[1])).hexdigest() != argv[0].lower():
        sys.exit("randomness is not SHA-256 of the signature")
    for k, p in enumerate(draw(argv[0])):
        print(k + 1, p)


if __name__ == "__main__":
    main(sys.argv[1:])
