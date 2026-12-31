# run by MicroPython: cases.py <case> [arguments]; a failed assert ends with a traceback and exit code 1
import os
import sys
import jspe
from machine import Pin, UART


def link(port, clk, ms=5):
    if port == "pio":
        k = jspe.Link(None, clk, 16, pio=dict(sm=0, ring_bits=10))
    else:
        k = jspe.Link(1, clk, baudrate=clk // 16, tx=Pin(20), rx=Pin(37), cts=Pin(38), flow=UART.CTS, rxbuf=8192)
    k.timeout_ms = ms
    return k


def refused(kind, f, *a, **k):
    try:
        f(*a, **k)
    except kind as e:
        return str(e)
    raise AssertionError("not refused")


def case_link(port, B, clk, path):
    # image: uart_tx on E0 looped to uart_rx on E1, 1 Mbaud
    k = link(port, int(clk))
    k.sync()
    B = int(B)
    if B != 16:
        k.set_rate(B)
    assert k.rdreg(0x01) == {16: 0, 8: 1, 4: 2}[B]
    k.load(path)
    assert k.rdreg(0x08) >> 9 & 1 and k.rdreg(0x09) >> 9 & 1 and k.loaded == 3
    data = bytes([0x1B, 0x00, 0xFF, 0x1B, 0x1B, 0xC3, 0x40] + [(37 * i + B) & 255 for i in range(60)])
    k.send(0, data)
    got = b""
    for _ in range(4000):
        got += k.recv(1)
        if len(got) >= len(data):
            break
    assert got == data, (B, got)
    k.op_noflow(0x2F, jspe.ESC, 0x5F)
    k.wrreg(0x02, 0x1B)                                           # SLOTMAP: taken while the engines are stopped
    assert k.rdreg(0x02) == 0x1B
    ws = [(i * 0x3B1D + 0x1B1B) & 0xFFFF for i in range(100)]
    k.wrmem(400, ws)
    assert k.rdmem(400, 100) == tuple(ws) and not k.notes, k.notes
    k.wrreg(0x02, 0xE4)
    with open(path, "rb") as f:
        good = f.read()
    bad = path + ".bad"
    for d, msg in ((b"JSPX" + good[4:], "version 1"), (good[:6] + b"\x01\x00\x09", "record type"), (good[:-1], "")):
        with open(bad, "wb") as f:
            f.write(d)
        assert msg in refused(ValueError, k.load, bad)
    k.clk_hz += 1
    assert "assembled for clk" in refused(ValueError, k.load, path)
    refused(ValueError, k.send, 4, b"x")
    refused(ValueError, k.rdmem, 500, 0)
    k.sync()


def case_cold(clk):
    import coldstart
    from wire import call
    clk = int(clk)
    tt = coldstart.cold_start(clk, (3, 5), (2,), {"ui_in5": 1})
    k = link("uart", clk)
    k.sync()
    call("board", "check_pins", 0x28, 0x04, 0x28)
    coldstart.release(tt, (3, 5), (2,))
    call("board", "check_pins", 0, 0, 0)
    call("board", "outside", "ui_in6")                                # a DIP switch holds this pin high
    assert "ui_in6 reads high" in refused(OSError, coldstart.cold_start, clk, (3, 6))
    refused(ValueError, coldstart.pin, tt, "ui_in9")


def case_scenario(path):
    import scenario_board
    from wire import call
    load = jspe.Link.load

    def load_and_start_clock(self, p):
        load(self, p)
        call("board", "loaded")
    jspe.Link.load = load_and_start_clock
    print("WORD", scenario_board.run(path))


def case_files(host):
    # every host file: does MicroPython compile it, and can it import it?
    names = sorted(n for n in os.listdir(host) if n.endswith(".py"))
    for n in names:
        try:
            __import__(n[:-3])
            print("FILE", n, "ok")
        except Exception as e:
            print("FILE", n, type(e).__name__, e)
    for d in ("/examples", "/examples/tt_demoboard"):
        for n in sorted(n for n in os.listdir(host + d) if n.endswith(".py")):
            try:
                with open(host + d + "/" + n) as f:
                    compile(f.read(), n, "exec")
                print("FILE", d[1:] + "/" + n, "ok")
            except Exception as e:
                print("FILE", d[1:] + "/" + n, type(e).__name__, e)


globals()["case_" + sys.argv[1]](*sys.argv[2:])
print("DONE", sys.argv[1])
