# Skeletons for your own checks

Copy a block, put it where the line above it says, and replace the marked parts.
All of them run as they are with the program `demo` of [section 6 of the guide](../README.md#6-write-your-own-protocol): an 8N1 transmitter on `uo_out[0]`, 50 clocks per bit.
Tests in files named `test_trial_<name>.py` do not disturb the test counts that `make check` compares with the documents.

- [1. Bus model](#1-bus-model)
- [2. RTL test](#2-rtl-test)
- [3. sigrok check](#3-sigrok-check)
- [4. Formal property](#4-formal-property)

## 1. Bus model

New file `sw/tests/demo_model.py`. Write it from the specification, not from the program: a model that copies the program repeats its mistakes.

```python
# Partner for demo.s, written from the protocol's specification, not from the program.
class DemoPartner:
    def __init__(self, pin=0, bit=50):
        self.pin, self.bit = pin, bit
        self.last, self.edges = 0, []              # (clock, level) of every change of uo_out[pin]; low after reset

    def step(self, chip):                          # once per clock
        lv = chip.uo >> self.pin & 1
        if lv != self.last:
            self.last = lv
            self.edges.append((chip.cycle, lv))

    def level(self, t):
        return [lv for c, lv in self.edges if c <= t][-1]

    def received(self):                            # replace this: here 8N1, LSB first
        out, end = [], 0
        for t, lv in self.edges:
            if lv == 0 and t >= end:               # start bit: sample the middle of each data bit
                out.append(sum(self.level(t + self.bit * (k + 1) + self.bit // 2) << k for k in range(8)))
                end = t + self.bit * 9 + self.bit // 2
        return out
```

Append to `sw/tests/test_trial_demo.py`:

```python
from demo_model import DemoPartner                 # noqa: E402


def test_demo_own_partner():
    c = boot(prog("demo"))
    c.host_in[0] += [0x12, 0x34]                   # bytes the host sends to engine 0
    p = DemoPartner()

    def inputs(t, chip):                           # returns the levels of ui_in and uio for the next clock
        p.step(chip)
        return 0x08, 0xFF                          # idle: ui_in[3] is the host link and rests high
    simulate(c, 1500, inputs)
    assert p.received() == [0x12, 0x34]
```

| | |
|---|---|
| Run | `JSPE_LINT=error python3 -m pytest -q sw/tests/test_trial_demo.py` |
| Expected | `2 passed`, 1 s |
| If it fails | print `p.edges`: the clocks of all changes. Two edges 50 apart are one bit |
| Ready-made models | UART, SPI, I2C, CAN, USB, JTAG, SWD, PS/2 and more in [models.py](../../sw/tests/models.py) |

## 2. RTL test

Append to `test/test_trial_demo.py`, which the template has already added to `test/Makefile`. A new file must be added there to `COCOTB_TEST_MODULES`.

```python
from test_uart import Bench                                          # noqa: E402
from models import uart_decode                                       # noqa: E402


class DemoBench(Bench):
    def pads(self, t):                             # levels the partner puts on the chip's inputs, once per clock
        ui, uio = super().pads(t)
        return ui | 1 << 5, uio                    # example: hold ui_in[5] high; bit 3 is the host link, leave it


@cocotb.test()
async def test_demo_two_bytes(dut):
    b = await nbench(dut, 7, cls=DemoBench)        # reset, link up, memory filled with random words
    await b.load(img_of(["demo"]))
    await b.run(50)
    t0 = sg.now()
    b.send(0, [0x12, 0x34])                        # host to engine 0
    await b.run(1500)                              # every clock: all output pads == simulator
    assert [v for _, v, _, stop in uart_decode(b.tx_ch, BIT) if stop][-2:] == [0x12, 0x34]     # b.tx_ch: changes of uo_out[0]
    sg.case("Demo", "uart:rx=@uo0:baudrate=1000000:format=hex", "uart=rx-data:rx-warnings", [0x12, 0x34], t0)
```

| | |
|---|---|
| Run | `make test-par M=test_trial_demo J=2` |
| Expected | `PASS: PASS 2, FAIL 0, SKIP 0 of 2`, 15 s |
| If it fails | a message with a clock and two pad values means that RTL and simulator differ: usually the bench gave them different inputs |
| Partner that answers | keep its state in the bench and return its levels from `pads()`; example: `SystemBench` in [test_usecases.py](../../test/test_usecases.py) |

## 3. sigrok check

The last line of the test above. sigrok decodes the pads recorded during the RTL run, and its result must equal your list.

```python
    sg.case("Demo",                                                  # name in the report
            "uart:rx=@uo0:baudrate=1000000:format=hex",              # decoder and options; pads: @uo0, @ui7, @uio4
            "uart=rx-data:rx-warnings",                              # annotations to read; include the warnings
            [0x12, 0x34],                                            # what the decoder must return
            t0)                                                      # start of the recording, from sg.now()
```

| | |
|---|---|
| Run | `make sigrok M=test_trial_demo` |
| Expected | every case PASS, 20 s; needs sigrok-cli |
| Find a decoder | `sigrok-cli -L`; its options: `sigrok-cli -P uart --show` |
| If it fails | an unknown annotation name is a wrong third argument; other data is a wrong option or a real difference |
| Short forms | `sg.uart`, `sg.spi`, `sg.i2c`, `sg.can`, `sg.usb` in [sigrok_hook.py](../../test/sigrok_hook.py) |

## 4. Formal property

For RTL blocks. Each block has a file with its properties and a job file; the example adds one property to the FIFO.

In [formal/fv_fifo.v](../../formal/fv_fifo.v), next to the other `assert` and `cover` lines:

```verilog
    a_mine:   assert (!(full && empty));           // must hold in every reachable state
    c_mine:   cover (full);                        // the state it talks about can be reached
```

| | |
|---|---|
| Run | `make formal B=fifo T="w8 w8_cover"` |
| Expected | `a_mine  PASS` and `c_mine@` with the clock it was reached, 1 s; needs the OSS CAD Suite |
| If it fails | the solver writes the shortest counterexample as a waveform below `build/formal` |
| New block | copy `fv_fifo.v` and [fifo.sby](../../formal/fifo.sby), rename the module and the files in both |
| Undo | `git checkout formal/fv_fifo.v`: a new property changes the count the documents state |
