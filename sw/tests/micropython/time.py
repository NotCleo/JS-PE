# stub: the simulator's clock instead of the PC's
from wire import call


def ticks_ms():
    return call("time", "ticks_ms")


def ticks_us():
    return call("time", "ticks_us")


def ticks_diff(a, b):
    return a - b


def sleep_us(n):
    call("time", "sleep_us", n)


def sleep_ms(n):
    call("time", "sleep_ms", n)
