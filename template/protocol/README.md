# The template files, line by line

`python3 sw/trial/new_protocol.py --dry <name>` copies the files of [sw/trial/template](../../sw/trial/template) into place and puts your name into them.

- They work as they are: an 8N1 transmitter at 1 Mbit/s with a test on the simulator and one on the RTL.
- Change one file at a time, in the order below, and run its test after each change. The commands are in [section 6 of the guide](../README.md#6-write-your-own-protocol).

| Template | Becomes | Change |
|---|---|---|
| [design.md](../../sw/trial/template/design.md) | `docs/spec/programs/<name>_design.md` | first |
| [prog.s](../../sw/trial/template/prog.s) | `docs/spec/programs/<name>.s` | second |
| [iss.py.txt](../../sw/trial/template/iss.py.txt) | `sw/tests/test_trial_<name>.py` | third |
| [rtl.py.txt](../../sw/trial/template/rtl.py.txt) | `test/test_trial_<name>.py` | last |
| [ref.py.txt](../../sw/trial/template/ref.py.txt) | `sw/tests/trial_<name>_ref.py`, only with `--ref` | when sigrok has no decoder for your protocol |

## 1. Design note

Answer these before writing code; each answer becomes a line of the program or of the test.

| Heading | Write down |
|---|---|
| Wire format | levels, idle state, bit order, bit time and its tolerance, with the section of the specification |
| Pins and engines | which pad is p0, p1, ...; push-pull or open drain; one engine or two |
| Budget | memory words, FIFO use, clock; what it must run next to ([what the others use](../../docs/12_budgets.md)) |
| Program | clocks per bit at 50 MHz; what must happen between two edges, and how long it may take |
| Tests | what the partner sends and must receive, including one error case |

## 2. Program

```asm
; words: 8 | clk/bit: BIT (50) | rate: 1 Mbit/s | engines: 1   header: a test checks the word count
.equ BIT,  50                   ; constants; -D BIT=100 replaces one without editing
.equ ENG,  0                    ; engine and address stay options, so two programs fit into one image
.equ ORG,  0
.engine ENG                     ; what follows belongs to this engine
.pad uo0, p0                    ; p0 drives uo_out[0]; an open-drain pad would be: .pad uio5, p0, od
.init                           ; sent by the host once, takes no program memory
        li    R0, #BIT - 1
        mov   P, R0             ; timer period: a tick every BIT clocks
        li    R0, #0x17
        wcfg  SHCFG, R0         ; shifter: 8 bits, LSB first
        p0 <- 1                 ; idle level, set before the pad is switched on
.entry idle                     ; first instruction after RUN
.code
.org ORG
idle:   @hrx  : nop             ; wait until the host has sent a byte
        tsync                   ; start the timer: the first tick is one bit from now
tx:     pull  S                 ; byte into the shifter
        @tick : p0 <- 0         ; start bit, exactly on the tick
        loop { @tick : p0 <- out }   ; one bit per tick until the word is out
        @tick : p0 <- 1         ; stop bit
        .assume armed BIT - 5   ; the protocol waits here at least this long
        .deadline 10, tx        ; the instruction at tx must be ready 10 clocks later
        jrx   tx                ; another byte waits: go on without a gap
        jmp   idle
```

| To get | Change |
|---|---|
| another bit rate | `BIT`, or compute it from `CLK_HZ` and `BAUD` as [uart_tx.s](../../docs/spec/programs/uart_tx.s) does |
| MSB first, another word length | the SHCFG value ([fields](../../docs/04_isa.md#6-configuration-registers)) |
| a receiver | wait for `@fall p0`, then sample with `@tock : shin` in the middle of each bit; see [uart_rx.s](../../docs/spec/programs/uart_rx.s) |
| a clocked protocol | two pins in one instruction, `p0 <- 1, p1 <- out`; see [spi_ctrl.s](../../docs/spec/programs/spi_ctrl.s) |
| a bus that several devices pull low | `od` pads: `pK <- 0` pulls low, `pK <- 1` lets go; see [i2c_ctrl.s](../../docs/spec/programs/i2c_ctrl.s) |
| a CRC | the LFSR; see [uart_gap.s](../../docs/spec/programs/uart_gap.s). One program at a time |

The header has a `budget` line and a warning. Keep both, with your numbers: the next reader decides from them whether your program fits next to another one. Then run `./cleo.sh fit <name> <the other one>`.

## 3. Simulator test

| Part | Does | Change |
|---|---|---|
| `class Partner` | reads the pad and decodes it, without a look into the program | your partner; one that answers returns its pin levels |
| `run(data, n)` | starts the program, queues host bytes, runs n clocks | the queue `c.host_in[engine]`, the clock count |
| `inputs(t, ch)` | gives `ui_in` and `uio` for the next clock | your partner's outputs; keep bit 3 of `ui_in` high (host link) |
| `test_...` | compares what arrived | one test per rule of the protocol, and one wrong input |
| last two lines | no event to the host, no FIFO overrun | keep them |

## 4. RTL test

The bench drives the real chip through its host link and compares every output pad with the simulator in every clock, so a test that passes has also shown that both agree.

| Part | Does | Change |
|---|---|---|
| `nbench(dut, seed)` | clock, reset, link, random words in the memory | leave it |
| `b.load(img_of(["<name>"]))` | loads the image as the board would | options: `img_of(["<name>"], BIT=100)` |
| `b.send(0, data)`, `b.run(n)` | host bytes to engine 0; n clocks | your traffic, the same as in the simulator test |
| `sigrok_case(data, t0)` | records the pads for sigrok's decoder | the decoder and its options ([skeleton](../verification/README.md#3-sigrok-check)) |
| `if GL else` | shorter traffic at gate level, which is slow | keep the first cases there |

To make the partner drive inputs, override `pads()` of the bench: [skeleton](../verification/README.md#2-rtl-test).
