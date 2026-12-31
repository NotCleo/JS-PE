# stub: Pin, UART, PWM, mem32 and freq of the RP2350, served by the simulator (wire.py)
from wire import call


class Pin:
    IN, OUT, OPEN_DRAIN, PULL_UP = 0, 1, 2, 1

    def __init__(self, n, *a, **k):
        self._id = call("board", "Pin", n, *a, **k)._id


class UART:
    CTS, RTS = 2, 1

    def __init__(self, n, **k):
        self._id = call("board", "UART", n, **k)._id

    def init(self, **k):
        call(self._id, "init", **k)

    def write(self, b):
        return call(self._id, "write", bytes(b))

    def read(self, n=-1):
        return call(self._id, "read", n) or None

    def any(self):
        return call(self._id, "any")

    def flush(self):
        call(self._id, "flush")

    def txdone(self):
        return call(self._id, "txdone")


class PWM:
    def __init__(self, pin, freq, duty_u16):
        self._id = call("board", "PWM", pin, freq, duty_u16)._id

    def deinit(self):
        call(self._id, "deinit")


class _Mem32:
    def __getitem__(self, a):
        return call("mem32", "__getitem__", a)

    def __setitem__(self, a, v):
        call("mem32", "__setitem__", a, v)


mem32 = _Mem32()


def freq(*a):
    return call("world", "freq", *a)
