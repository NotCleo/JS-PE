# Hot-swap demo: design note

Result and commands: [11_demo_hotswap.md](../11_demo_hotswap.md).

1. **Goal.** One run in which programs are loaded, started, stopped and replaced while other engines work, and a proof that the others do not notice.
2. **Programs**, all unchanged: `uart_tx.s` (engine 0), `spi_tgt.s` (engine 1), `i2c_regs.s` (engine 2), `joybus_dev.s` (engine 1, in the words of the SPI program). The three slots of memory are fixed for the whole run: words 0 to 7, 8 to 98, 104 to 159, and 406 to 421 for the I2C registers. The slot map stays at its reset value.
3. **Host.** The real loader, `load(path, keep=True)`, on the real host link at 4 clocks per bit. It gets `run=False` (load now, start later) and the methods `start`, `stop` and `remove`, because the demo loads I2C before it stops the UART.
4. **Partners.** A UART receiver, an SPI controller, an I2C controller and a Joybus console, each busy from the start of its engine until just before its stop. A partner sees only its own pins and starts at a fixed time after its engine.
5. **Alone.** The same program on a freshly reset chip with the same loader and its own live partner. Bytes for this engine (data, `RUN`, `STOP`) are sent at the same clocks, counted from its start. The start is moved to the same memory slot phase (clock modulo 4), because an engine reads memory in one clock of four. Nothing is replayed on the pins.
6. **Comparison.** Value and direction of every pad of the engine, in every clock from its start to its stop or to the end, and every byte it sends to the host.
7. **RTL.** The bench compares all 24 pad bits with the simulator in every clock, in the hot-swap run and in the runs alone. So both sides of item 6 are RTL traces.
8. **Planted faults.** The host overwrites one instruction of the running I2C program, or disables one of its pads. The comparison must name that engine and a clock after the fault, and report no other engine.
9. **Same script twice.** `sw/tests/hotswap.py` holds the sequence and the partners. `sw/tests/test_hotswap.py` runs it on the simulator, `test/test_hotswap.py` on the RTL, and `scripts/diagrams/hotswap.py` draws the timeline from it.
