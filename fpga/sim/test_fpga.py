# Arty wrapper: the four ROM images, PC mode with H_RDY flow control, the 40 MHz clock. Levels are read at the board pins.
import cocotb
from cocotb.triggers import Edge, FallingEdge, RisingEdge, Timer, with_timeout
from cocotb.utils import get_sim_time
import tempfile
import make_rom as M

BIT = 320                                   # H link, ns per bit at 50 MHz
P = "docs/spec/programs/"


async def board(dut, sw, i2c=0, spi=0):
    # power-up with the switches and jumpers set (tests share one simulation)
    dut.ck_rst.value = 0
    dut.i2c_wires.value, dut.spi_wire.value = i2c, spi
    dut.sw.value = sw
    await Timer(200, "ns")
    dut.ck_rst.value = 1
    await Timer(4, "ms")


async def press(dut):
    dut.btn.value = 1
    await Timer(1700, "us")
    dut.btn.value = 0


async def uart_rx(sig, bit, out):
    while True:
        await FallingEdge(sig)
        await Timer(bit * 3 // 2, "ns")
        v = 0
        for i in range(8):
            v |= int(sig.value) << i
            await Timer(bit, "ns")
        assert int(sig.value) == 1, "stop bit"
        out.append(v)


async def uart_tx(sig, bit, data):
    for x in data:
        for b in [0] + [x >> i & 1 for i in range(8)] + [1]:
            sig.value = b
            await Timer(bit, "ns")


async def until(cond, us, what):
    for _ in range(us // 20):
        if cond():
            return
        await Timer(20, "us")
    assert False, "timeout: " + what


@cocotb.test()
async def test_rom0_uart_echo(dut):
    got, htx = [], []
    await board(dut, 0)
    assert dut.led.value[1] == 1 and dut.led.value[2] == 0 and int(dut.uart_rxd_out.value) == 1
    cocotb.start_soon(uart_rx(dut.uart_rxd_out, 8680, got))
    cocotb.start_soon(uart_rx(dut.h_tx, BIT, htx))
    await press(dut)
    await until(lambda: len(got) >= 16, 20000, "greeting")
    assert bytes(got) == b"Cleo FPGA echo\r\n", bytes(got)
    assert dut.led.value[2] == 1
    msg = b"Hi\x1b\x00\xff!"
    await uart_tx(dut.uart_txd_in, 8680, msg)
    await until(lambda: len(got) >= 16 + len(msg), 3000, "echo")
    assert bytes(got[16:]) == msg
    # the read-back replies the player asked for equal the assembled image
    img = M.image(*M.IMAGES[0][1:3], M.move_tgt)
    raw = bytes(htx)
    words = {}
    i = raw.index(b"\x1b\xc1")
    for a, n in reads(M.stream(*M.IMAGES[0][1:4])[1]):
        assert raw[i:i + 2] == b"\x1b\xc1", raw[i:i + 8]
        for j in range(n):
            words[a + j] = raw[i + 2 + 2 * j] | raw[i + 3 + 2 * j] << 8
        i += 2 + 2 * n
    assert words == img.words


def reads(stream):
    # (address, words) of every RDMEM of a recorded stream
    s = [x for x in stream if x < 0x100]
    k, out = 0, []
    while k < len(s):
        if s[k] != 0x1B:
            k += 1
            continue
        op = s[k + 1]
        if op == 0x71:
            out.append((s[k + 2] | s[k + 3] << 8, s[k + 4] + 1))
        k += 2 + (3 + 2 * (s[k + 4] + 1) if op == 0x70 else {0x71: 3, 0x72: 3, 0x73: 1}.get(op, 2 if op >> 4 == 6 else 0))
    return out


async def spi_bytes(dut, n):
    out, t = [], []
    await FallingEdge(dut.cs)
    while len(out) < n:
        v = 0
        for _ in range(8):
            await RisingEdge(dut.sck)
            t.append(get_sim_time("ns"))
            v = v << 1 | int(dut.mosi.value)
        out.append(v)
    await RisingEdge(dut.cs)
    return bytes(out), t


@cocotb.test()
async def test_rom1_spi(dut):
    htx = []
    await board(dut, 1, spi=1)
    cocotb.start_soon(uart_rx(dut.h_tx, BIT, htx))
    await press(dut)
    for _ in range(2):
        b, t = await with_timeout(spi_bytes(dut, 4), 30, "ms")
        assert b == b"Cleo" and {y - x for x, y in zip(t[:8], t[1:8])} == {1000.0}, (b, t[:8])
    await Timer(200, "us")
    assert bytes(htx).endswith(b"CleoCleo")      # MOSI read back on MISO through the jumper


async def i2c_message(dut):
    # START .. STOP -> [(byte, ack)]
    bits, on, last = [], False, 3
    while True:
        await Edge(dut.i2c)
        await Timer(1, "ns")
        v = int(dut.i2c.value)
        if last == 3 and v == 2:             # SDA falls while SCL is high
            on, bits = True, []
        elif last == 2 and v == 3 and on:    # SDA rises while SCL is high: STOP (its SCL rise is the last "bit")
            bits.pop()
            assert len(bits) % 9 == 0, bits
            return [(int("".join(map(str, bits[k:k + 8])), 2), bits[k + 8]) for k in range(0, len(bits), 9)]
        elif v & 2 and not last & 2:
            bits.append(v & 1)
        last = v


@cocotb.test()
async def test_rom2_i2c(dut):
    for wires, ack in ((0, 1), (1, 0)):
        await board(dut, 2, i2c=wires)
        await press(dut)
        for _ in range(2 if wires else 1):
            m = await with_timeout(i2c_message(dut), 40, "ms")
            assert m == [(0x84, ack), (ord("H"), ack), (ord("i"), ack)], (wires, m)


@cocotb.test()
async def test_rom3_pwm(dut):
    await board(dut, 3)
    await press(dut)
    hi = []
    for _ in range(3):
        await with_timeout(RisingEdge(dut.pwm), 40, "ms")
        t0 = get_sim_time("ns")
        await Timer(1, "ns")
        assert int(dut.led0_g.value) == 1
        await FallingEdge(dut.pwm)
        t1 = get_sim_time("ns")
        await RisingEdge(dut.pwm)
        assert get_sim_time("ns") - t0 == 1_000_000.0
        hi.append((t1 - t0) / 20)
    assert hi[0] == 200, hi                      # first duty value 25 x 8 clk
    await Timer(100, "ns")                       # JD is one clock behind the pin
    assert int(dut.jd.value) >> 4 & 1 == int(dut.pwm.value) == 1


@cocotb.test()
async def test_pc_mode_load_and_flow_control(dut):
    # uart_tx.s at 115200 through the PC bridge; 40 bytes sent at once wait in the FIFO while H_RDY is high
    k = M.link()
    img = M.image([P + "uart_tx.s"], {"BAUD": 115200})
    out, htx = [], []
    await board(dut, 8)
    cocotb.start_soon(uart_rx(dut.txd, 8680, out))
    cocotb.start_soon(uart_rx(dut.uart_rxd_out, BIT, htx))
    await uart_tx(dut.uart_txd_in, BIT, b"\x1b\x74")
    await Timer(40, "us")
    assert bytes(htx) == b"\x1b\xc4\x10\x4a", bytes(htx)
    with tempfile.NamedTemporaryFile(suffix=".bin") as f:
        f.write(img.bin_bytes())
        f.flush()
        k.load(f.name)
    k.send(0, bytes(range(65, 105)))
    for x in k.port.out:
        if x >= 0x100:
            await Timer(500, "us")
        else:
            await uart_tx(dut.uart_txd_in, 323, [x])        # an FTDI's nearest rate: 3.097 Mbaud
    n = len(htx)
    await until(lambda: len(out) >= 40, 6000, "40 characters")
    assert bytes(out) == bytes(range(65, 105))
    assert len(htx) == n, "no error notice: " + bytes(htx[n:]).hex()


@cocotb.test()
async def test_pc_mode_40mhz(dut):
    htx = []
    await board(dut, 12)
    cocotb.start_soon(uart_rx(dut.uart_rxd_out, 400, htx))
    await uart_tx(dut.uart_txd_in, 400, b"\x1b\x74")
    await Timer(60, "us")
    assert bytes(htx) == b"\x1b\xc4\x10\x4a", bytes(htx)
