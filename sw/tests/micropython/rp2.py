# stub: asm_pio records the program's calls, the simulator assembles and runs them (wire.py)
from wire import call

NAMES = "label jmp wait push pull wrap_target wrap nop in_ out mov set".split()


class PIO:
    OUT_LOW, OUT_HIGH, IN_LOW, IN_HIGH, SHIFT_LEFT, SHIFT_RIGHT = 2, 3, 0, 1, 0, 1

    def __init__(self, n):
        self.n = n

    def gpio_base(self, *a):
        return call("board", "gpio_base", self.n, *a)


class _Ins:
    def __init__(self, rec):
        self.rec = rec

    def __getitem__(self, delay):
        self.rec[2] = delay
        return self

    def side(self, v):
        self.rec[3] = v
        return self


def asm_pio(**kw):
    def dec(f):
        rec, g = [], f.__globals__
        old = g.copy()

        def ins(name):
            def add(*a):
                rec.append([name, a, None, None])
                return _Ins(rec[-1])
            return add
        try:
            for n, v in call("board", "pio_names"):
                g[n] = v
            for n in NAMES:
                g[n] = ins(n)
            f()
        finally:
            g.clear()
            g.update(old)
        return call("board", "assemble", rec, **kw)
    return dec


class StateMachine:
    def __init__(self, sid, prog, **k):
        self._id = call("board", "StateMachine", sid, prog, **k)._id

    def active(self, *a):
        return call(self._id, "active", *a)

    def put(self, v, shift=0):
        call(self._id, "put", v, shift)

    def tx_fifo(self):
        return call(self._id, "tx_fifo")

    def rx_fifo(self):
        return call(self._id, "rx_fifo")

    def exec(self, text):
        call(self._id, "exec", text)


class DMA:
    def __init__(self):
        self._id = call("board", "DMA")._id
        self.channel = call(self._id, "get channel")

    def pack_ctrl(self, **k):
        return k

    def config(self, **k):
        call(self._id, "config", **k)

    @property
    def count(self):
        return call(self._id, "get count")
