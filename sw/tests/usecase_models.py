# Three devices that stay wired to the chip while its controller program changes (test_usecases.py here and in test/):
# a UART device on uo_out[0] / ui_in[7], an SPI device on uio[3:0], an I2C device on uio[6:5]. Each records everything it
# sees, so traffic of one program that reaches another device shows.
from models import UartSender, SpiTargetOnline, I2cTargetModel, I2cMonitor

UART_ASK, UART_REPLY = [0x49, 0x44, 0x3F], [0x43, 0x6C, 0x65, 0x6F]      # "ID?" -> "Cleo"
SPI_OUT, SPI_IN = [0x9F, 0, 0, 0], [0x00, 0xEF, 0x40, 0x18]              # read ID: command, then three bytes
I2C_ADDR, I2C_REG, I2C_DATA = 0x48, 0x0F, [0x19, 0x80]
# i2c_ctrl.s steps (flags, data): START addr W, register, repeated START addr R, read + ACK, read + NACK + STOP
I2C_STEPS = [7, I2C_ADDR << 1, 6, I2C_REG, 7, I2C_ADDR << 1 | 1, 2, 0xFF, 14, 0xFF]
I2C_SEEN = ["S", (I2C_ADDR << 1, 0), (I2C_REG, 0), "S", (I2C_ADDR << 1 | 1, 0), (I2C_DATA[0], 0), (I2C_DATA[1], 1), "P"]
STOP_ALL = 0x2F
# host register writes (HOSTIF PAD_*) before the next image: outputs the other devices watch are parked high (pin 0 of the
# unused engine 3, inverted), every other pad is released
PARK = [(0x10, 0x5C), (0x18, 0x5C)] + [(0x18 + k, 0) for k in (1, 3, 5, 6)]


class UartDevice:
    # 8N1 receiver sampling at mid bit; answers each "ID?" once
    def __init__(self, bit):
        self.bit, self.rx, self.errs, self.tx, self.t0, self.prev, self.ready = bit, [], 0, [], None, 0, False

    def step(self, t, txd):
        if not self.ready:                              # the line is low from reset until the pad is first driven
            self.ready = bool(txd)
        elif self.t0 is None:
            if self.prev and not txd:
                self.t0, self.k, self.v = t, 0, 0
        elif t >= self.t0 + self.bit * (self.k + 1.5):
            if self.k < 8:
                self.v |= txd << self.k
                self.k += 1
            else:
                self.errs += not txd
                self.rx.append(self.v)
                self.t0 = None
                if self.rx[-3:] == UART_ASK:
                    self.tx.append(UartSender(self.bit, UART_REPLY, t0=t + 200))
        self.prev = txd

    def level(self, t):
        return min([s.level(t) for s in self.tx], default=1)


class Devices:
    def __init__(self, bit):
        self.uart, self.i2c, self.mon = UartDevice(bit), I2cTargetModel(I2C_ADDR, tx=I2C_DATA * 4), I2cMonitor()
        self.spi = SpiTargetOnline(0, SPI_IN * 4)
        self.sck, self.scl, self.sda, self.prev = 0, 0, 0, (1, 1, 1)

    def pins(self, c, ui, uio):
        # input levels for the next clock; released lines read high (pull-ups on SCL, SDA and CS)
        t = c.cycle
        self.uart.step(t, c.uo & 1)
        self.spi.update(c.pad_trace)
        scl, sda = uio >> 6 & self.i2c.scl_rel, uio >> 5 & self.i2c.sda_rel & 1
        self.i2c.step(t, scl, sda)
        self.mon.step(t, scl, sda)
        ui = ui & 0x7F | self.uart.level(t + 1 - 1e-6) << 7
        return ui, uio & ~0x64 | scl << 6 | sda << 5 | self.spi.level(t + 1 - 1e-6) << 2

    def seen(self):
        return list(self.uart.rx), self.uart.errs, len(self.spi.rx), self.spi.words(), self.mon.summary()


# program -> (files, defines, engine that answers the host, bytes to send, bytes the host gets back)
def i2c_words(d, ack):
    return [(d & 0x7F) << 1 | ack, d >> 7]


JOBS = {
    "uart": (["uart_tx", "uart_rx"], {"uart_rx.s:ENG": 1, "uart_rx.s:ORG": 64}, 1, UART_ASK, UART_REPLY),
    "spi": (["spi_ctrl"], {}, 0, [len(SPI_OUT)] + SPI_OUT, SPI_IN),
    "i2c": (["i2c_ctrl"], {}, 0, I2C_STEPS,
            [x for w in ((I2C_ADDR << 1, 0), (I2C_REG, 0), (I2C_ADDR << 1 | 1, 0), (I2C_DATA[0], 0), (I2C_DATA[1], 1))
             for x in i2c_words(*w)]),
}


def check_alone(name, before, after, first=True):
    # only the device of this program saw anything, and it saw exactly its own transaction. A UART image that is not the
    # first one also gives its device one break: uo_out[0] is low from PAD en = 0 to en = 1 of the load
    (u0, e0, b0, w0, i0), (u1, e1, b1, w1, i1) = before, after
    brk = int(name == "uart" and not first)
    assert u1[len(u0):] == [0] * brk + (UART_ASK if name == "uart" else []) and e1 == e0 + brk, (name, "UART device", u1, e1)
    assert w1[len(w0):] == (SPI_OUT if name == "spi" else []) and b1 == 8 * len(w1), (name, "SPI device", w1, b1)
    assert i1[len(i0):] == (I2C_SEEN if name == "i2c" else []), (name, "I2C device", i1)
