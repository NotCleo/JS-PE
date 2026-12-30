# Joybus console model, written from the bus description (joybus_dev_design.md), not from the program. It drives the
# open-drain line, reads the replies by sampling 2 us after each fall, and records the line for the reference decoder.
import random


class Console:
    # clk: clocks per us; cell: length of its bit cells in us (4 nominal); jitter: +- us on every edge
    def __init__(self, clk=50, cell=4.0, jitter=0.0, seed=1):
        self.clk, self.cell, self.jitter, self.r = clk, cell, jitter, random.Random(seed)
        self.plan = []                       # times (clk) between which the console will pull low: [(fall, rise)]
        self.lv, self.changes = 1, []        # the line as the wire shows it: (clk, level)
        self.contention = 0                  # clocks with both ends pulling low
        self.falls = []

    def low(self, t, us):
        j = (lambda: self.r.uniform(-self.jitter, self.jitter)) if self.jitter else (lambda: 0.0)
        self.plan.append((t + j() * self.clk, t + (us + j()) * self.clk))

    def send(self, t, data, bits=None, stop=True):
        # data: command bytes from clock t on; bits: send only the first ones; returns the time of the last rise
        b = [v >> (7 - i) & 1 for v in data for i in range(8)][:bits]
        for v in b:
            self.low(t, self.cell / 4 if v else self.cell * 3 / 4)
            t += self.cell * self.clk
        if stop:
            self.low(t, self.cell / 4)
            t += self.cell / 4 * self.clk
        return t

    def hold(self, t, us):
        self.low(t, us)
        return t + us * self.clk

    def step(self, t, device_low):
        # line level at clock t; device_low: the other end pulls low now
        while self.plan and self.plan[0][1] <= t:
            self.plan.pop(0)
        mine = bool(self.plan) and self.plan[0][0] <= t
        self.contention += int(mine and bool(device_low))
        v = int(not (mine or device_low))
        if v != self.lv:
            self.lv = v
            self.changes.append((t, v))
            if v == 0:
                self.falls.append((t, device_low and not mine))
        return v

    def level(self, t):
        v = 1
        for a, x in self.changes:
            if a > t:
                break
            v = x
        return v

    def reply(self, t0, t1=float("inf")):
        # bytes the device sent from t0 to t1, read as a console does: the level 2 us after each of its falls. The last
        # pulse is the stop bit. None: no reply, []: a number of pulses that is no whole reply
        f = [t for t, dev in self.falls if dev and t0 <= t < t1]
        if not f:
            return None
        if len(f) % 8 != 1:
            return []
        b = [self.level(t + 2 * self.clk - 1) for t in f[:-1]]
        return [sum(x << (7 - i) for i, x in enumerate(b[k:k + 8])) for k in range(0, len(b), 8)]

    def us(self):
        return [(t / self.clk, v) for t, v in self.changes]
