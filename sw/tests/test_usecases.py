# The two use cases of the competition organisers on the ISS (the RTL twins are in test/test_usecases.py):
# 1) the chip is an I2C sensor and stretches SCL on one chosen read only; 2) the chip is the UART, SPI, then I2C controller
# of a system, one program loaded after the other by host/jspe.py without a reset or power cycle.
import os
import pytest
from harness import PROG, assemble, assemble_text, boot, prog, record
from models import I2cControllerModel
from test_i2c import i2c_run
from test_uart_link import world, write_bin
import usecase_models as U
import scenario as S                                       # noqa: E402 (host/ is on the path through test_uart_link)

ADDR, REG, FW = 0x48, 0x00, 475
THIGH, TLOW = 60, 160
READ = [("S",), ("W", ADDR << 1), ("W", REG), ("S",), ("W", ADDR << 1 | 1), ("R", 1), ("P",)]
SCN = os.path.join(S.ROOT, "scenarios", "i2c_sensor_stretch.yaml")


# ---------------- 1) sensor emulation
def sensor(n, word=0, slot=0, host=None):
    # n reads of register REG; returns (chip, SCL low times of each read); host(chip) runs every clock
    c = boot(prog("i2c_tgt", FAULTS=1, ADDR=ADDR), slot)
    c.mem[FW] = word
    vals = list(range(0x20, 0x20 + n))
    c.host_in[0] += vals if host is None else []           # a host function supplies the values itself
    m = I2cControllerModel(READ * n, THIGH, TLOW)

    def tick():
        if host:
            host(c)
        return m.done()
    mon, hist, _ = i2c_run(c, m, 400000, done=tick)
    assert m.read == vals and not any(m.acks) and not m.errs
    assert c.host_bytes(0) == [ADDR << 1, REG, ADDR << 1 | 1] * n and not c.eng[0].ovr
    lows, fall, psda = [[]], None, 1
    for t, scl, sda in hist:
        if not scl and fall is None:
            fall = t
        elif scl and fall is not None:
            lows[-1].append(t - fall)
            fall = None
        elif scl and sda and not psda:                     # STOP: the next read follows
            lows.append([])
        psda = sda
    return c, lows[:n]


@pytest.fixture(scope="module")
def plain():
    c, lows = sensor(5)
    assert all(x == lows[0] for x in lows) and max(lows[0]) == TLOW      # no stretch at all without a fault
    return lows[0]


def only(lows, plain, k):
    # every SCL low of every read equals the plain ones except one, in read k (from 1): (its index, its length)
    diff = [(r + 1, i, x) for r, read in enumerate(lows) for i, (x, y) in enumerate(zip(read, plain)) if x != y]
    assert [len(x) for x in lows] == [len(plain)] * len(lows) and len(diff) == 1 and diff[0][0] == k, diff
    return diff[0][1:]


@pytest.mark.parametrize("k,arg,slot", [(1, 100, 0), (2, 20, 1), (3, 250, 2), (4, 255, 3), (5, 63, 0)])
def test_sensor_stretches_only_read_k(plain, k, arg, slot):
    # POS counts ACKs, three per read: the ACK of read k's second address byte, before the data byte
    c, lows = sensor(5, 0xA000 | (3 * k - 1) << 8 | arg, slot)
    i, low = only(lows, plain, k)
    record("sensor stretch, read %d of 5, ARG %d" % (k, arg), True, "SCL low %d clk" % low)
    assert 16 * arg + 100 <= low <= 16 * arg + 180 and c.mem[FW] == 0


def test_sensor_stretch_armed_by_the_host_for_a_late_read(plain):
    # past ACK 15 the host arms the word once it has seen the read before (host/fault.py arm)
    sent = []

    def host(c):
        n = len(c.host_out[0])
        if not sent:
            c.host_in[0] += list(range(0x20, 0x28))
            sent.append(0)
        if n == 18 and len(sent) == 1:                     # read 6 is under way: 7 is the next one
            c.mem[FW] = 0xA200 | 125
            sent.append(1)
    c, lows = sensor(8, host=host)
    i, low = only(lows, plain, 7)
    assert 2100 <= low <= 2180 and c.mem[FW] == 0


def test_sensor_stretch_of_any_length_by_a_late_host(plain):
    # without a fault word: SCL stays low until the host supplies the byte, here 0.5 ms late on read 2
    due = {}

    def host(c):
        n = len(c.host_out[0])
        for r in range(4):
            if n >= 3 * r + (3 if r == 1 else 1) and r not in due:
                due[r] = c.cycle + (25000 if r == 1 else 0)
        for r in sorted(due):
            if due[r] is not None and c.cycle >= due[r]:
                c.host_in[0].append(0x20 + r)
                due[r] = None
    c, lows = sensor(4, host=host)
    i, low = only(lows, plain, 2)
    assert 24800 <= low <= 25000                           # counted from the address push, an ACK clock before the hold


@pytest.mark.parametrize("old,new,why", [
    ("word: 0xA8FA", "word: 0xA5FA", "read 2 stretched"),            # the wrong read
    ("word: 0xA8FA", "word: 0xA864", "want 3850..3950"),             # the wrong length
    ("  - {at: 0, fault: {e: 0, word: 0xA8FA}}\n", "", "read 3 stretched 0 clk")])
def test_sensor_scenario_catches_a_wrong_stretch(tmp_path, old, new, why):
    t = open(SCN).read()
    assert t.count(old) == 1
    p = tmp_path / "s.yaml"
    p.write_text(t.replace(old, new).replace("thigh: 250", "thigh: 60").replace("timeout: 100000", "timeout: 56000"))
    ok, text = S.run(str(p))
    assert not ok and why in text, text


# ---------------- 2) controller in a system
def image(name):
    files, defs = U.JOBS[name][:2]
    clk = {f + ".s:CLK_HZ": 48000000 for f in files if f != "i2c_ctrl"}
    return assemble([os.path.join(PROG, f + ".s") for f in files], {a: str(v) for a, v in {**defs, **clk}.items()})


def talk(w, k, dev, name, tmp_path):
    # plain host/jspe.py load(), then one transaction
    eng, out, back = U.JOBS[name][2:]
    before = dev.seen()
    k.load(write_bin(tmp_path, image(name).bin_bytes(), name + ".bin"))
    k.send(eng if name != "uart" else 0, bytes(out))
    got = b""
    for _ in range(400):
        w.run(200)
        got += k.recv(eng)
        if len(got) >= len(back):
            break
    w.run(3000)
    got += k.recv(eng)
    assert list(got) == back and not k.notes and not k.events, (name, got, k.notes, k.events)
    return before, dev.seen()


def system():
    c, w, k = world()
    dev = U.Devices(48)
    w.pins = dev.pins
    k.sync()
    k.set_rate(4)
    return c, w, k, dev


def enabled(c):
    return {j for j in range(16) if c.pad[j] >> 6 & 1}


PADS = {"uart": {0}, "spi": {8, 11, 9}, "i2c": {14, 13}}    # uo_out[0]; uio[0], [3], [1]; uio[6], [5]


@pytest.mark.parametrize("order", [("uart", "spi", "i2c"), ("i2c", "uart", "spi"), ("spi", "i2c", "uart"),
                                   ("uart", "uart", "spi", "uart"), ("spi", "spi", "i2c", "spi")])
def test_controller_reload_without_reset(tmp_path, order):
    c, w, k, dev = system()
    uart = False
    for name in order:
        before, after = talk(w, k, dev, name, tmp_path)
        U.check_alone(name, before, after)
        uart |= name == "uart"
        # the old pads are off; a uo_out pad cannot be released: the UART line stays at its idle level
        assert enabled(c) == PADS[name] | ({0} if uart else set()) and (c.uo & 1 or not uart), (name, enabled(c))


def test_reload_puts_no_break_on_the_uart_line(tmp_path):
    # from the first enable on, uo_out[0] is only low inside the bytes sent, through four more loads
    c, w, k, dev = system()
    talk(w, k, dev, "uart", tmp_path)
    low, pins = [], w.pins

    def watch(c, ui, uio):
        if not c.uo & 1:
            low.append(c.cycle)
        return pins(c, ui, uio)
    w.pins = watch
    for name in ("spi", "i2c", "uart", "uart"):
        n = len(low)
        k.load(write_bin(tmp_path, image(name).bin_bytes(), name + ".bin"))
        w.run(2000)
        assert len(low) == n, name


def test_without_the_retire_step_old_pads_reach_the_old_device(tmp_path):
    # the control case: an image alone does not touch pads it does not name, so the I2C program moves CS and SCK too
    c, w, k, dev = system()
    talk(w, k, dev, "spi", tmp_path)
    k._retire = lambda *a: None
    before, after = talk(w, k, dev, "i2c", tmp_path)
    with pytest.raises(AssertionError, match="SPI device"):
        U.check_alone("i2c", before, after)


def test_keep_leaves_other_engines_running(tmp_path):
    # keep=True: ws2812 on E2 replaces i2c_ctrl there while the UART (E0, E1) runs on; then plain load() stops all
    c, w, k, dev = system()
    talk(w, k, dev, "uart", tmp_path)
    i2c = assemble([os.path.join(PROG, "i2c_ctrl.s")], {"ENG": "2"})
    k.load(write_bin(tmp_path, i2c.bin_bytes()), keep=True)
    w.run(100)
    assert enabled(c) == {0, 13, 14} and [e.run for e in c.eng] == [True, True, True, False]
    ws = assemble([os.path.join(PROG, "ws2812.s")], {"ENG": "2"})
    k.load(write_bin(tmp_path, ws.bin_bytes()), keep=True)
    w.run(100)
    assert enabled(c) == {0, 2} and c.eng[0].run and c.eng[1].run
    k.send(0, bytes(U.UART_ASK))
    w.run(12000)
    assert k.recv(1) == bytes(U.UART_REPLY) and dev.uart.rx == U.UART_ASK * 2 and dev.uart.errs == 0
    k.load(write_bin(tmp_path, image("i2c").bin_bytes()))
    w.run(100)
    assert enabled(c) == {0, 13, 14} and c.uo & 1 and [e.run for e in c.eng] == [True, False, False, False]
    # the held line moves on when its holder is loaded, and nothing is left for it once all four engines are used
    for n in (3, 1, 2):
        one = assemble([os.path.join(PROG, "ws2812.s")], {"ENG": str(n), "ORG": str(64 * n)})
        k.load(write_bin(tmp_path, one.bin_bytes()), keep=True)
        w.run(100)
        assert c.uo & 1 == (n != 2) and all(c.eng[e].run for e in (0, n)), n
    assert not k.notes


def test_new_link_on_a_running_chip_takes_its_pads(tmp_path):
    # a script started again without a reset does not know the old program: every pad it does not name is released
    c, w, k, dev = system()
    talk(w, k, dev, "spi", tmp_path)
    k2 = type(k)(1, k.clk_hz, B=4, baudrate=k.clk_hz // 4, tx=k.port.kw["tx"], rx=k.port.kw["rx"], cts=k.port.kw["cts"],
                 flow=k.port.kw["flow"], rxbuf=8192)
    before, after = talk(w, k2, dev, "uart", tmp_path)
    U.check_alone("uart", before, after)
    assert enabled(c) == PADS["uart"]


def test_slotmap_of_the_old_image_does_not_stay(tmp_path):
    c, w, k, dev = system()
    src = ".engine 0\n.slots 0, 0, 0, 0\n.entry l\n.code\nl:      jmp   l\n"
    k.load(write_bin(tmp_path, assemble_text(src).bin_bytes()))
    assert k.rdreg(0x02) == 0
    k.load(write_bin(tmp_path, image("spi").bin_bytes()))
    assert k.rdreg(0x02) == 0xE4 and not k.notes


def test_idle_levels_read_from_an_image_match_the_chip():
    # host/jspe.py pin_levels() on the .init of every program that builds with its defaults, against the ISS
    import jspe
    n = 0
    for f in sorted(os.listdir(PROG)):
        if not f.endswith(".s"):
            continue
        try:
            img = assemble([os.path.join(PROG, f)], {})
        except Exception:                                  # needs other options or a partner file
            continue
        c = boot(img, trace=False)
        for e in img.engines:
            v = [0] * 4
            for w in img.exec_words(e):
                jspe.pin_levels(w, v)
            assert v == list(c.eng[e].val), (f, e)
            n += 1
    assert n > 100, n
