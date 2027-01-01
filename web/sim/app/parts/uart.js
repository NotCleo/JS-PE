// UART on two wires, any number of clocks per bit, also fractions: as UartSender and uart_decode in sw/tests/models.py
import { Part, NEVER } from '../world.js';

export class Uart extends Part {
  // tx, rx: bits of the lines this side drives and listens to (-1: none)
  constructor({ tx = -1, rx = -1, baud = 115200 }) {
    super();
    Object.assign(this, { txBit: tx, rxBit: rx, baud });
    if (tx >= 0) this.drive = 1 << tx;
    this.restart();
  }
  restart() {
    this.queue = []; this.frame = null; this.sendAt = NEVER;
    this.line = null; this.start = null; this.takeAt = NEVER; this.next = NEVER;
    this.errors = 0;
    this.high = this.drive;
  }
  clock(hz) { this.hz = hz; this.bit = hz / this.baud; }
  setBaud(b) { this.baud = b; this.bit = this.hz / b; }
  got() {}
  ready() { return true; }   // flow control: may this byte go out now

  plan() { this.next = Math.min(this.sendAt, this.takeAt); }

  send(bytes, t, tag) {
    for (const b of bytes) this.queue.push([b, tag]);
    if (!this.frame && this.sendAt === NEVER) { this.sendAt = t; this.plan(); }
  }
  get idle() { return !this.frame && !this.queue.length; }

  timer(t) {
    if (t >= this.sendAt) this.sending(t);
    if (t >= this.takeAt) this.taking();
    this.plan();
  }
  sending(t) {
    if (!this.frame) {
      if (!this.queue.length) { this.sendAt = NEVER; return; }
      if (!this.ready(this.queue[0])) { this.sendAt = t + 1; return; }
      const [b] = this.queue.shift();
      this.frame = { bits: 0x200 | b << 1, k: 0, t0: this.sendAt };
    }
    const f = this.frame;
    if (f.k === 10) {
      this.frame = null;
      this.sendAt = f.t0 + 10 * this.bit;   // the next character begins exactly after the stop bit
      if (!this.queue.length) this.sendAt = NEVER; else if (this.sendAt <= t) this.sending(t);
      return;
    }
    this.set(this.txBit, f.bits >> f.k & 1);
    f.k++;
    this.sendAt = f.t0 + f.k * this.bit;
  }

  change(t, l) {
    if (this.rxBit < 0) return;
    const v = l >>> this.rxBit & 1;
    if (v === this.line) return;
    if (this.line === 1 && !v && !this.start) { this.start = { t0: t, k: 0, word: 0 }; this.takeAt = t + 1.5 * this.bit; this.plan(); }
    this.line = v;
  }
  taking() {
    const s = this.start;
    if (s.k < 8) {
      s.word |= this.line << s.k;
      s.k++;
      this.takeAt = s.t0 + (1.5 + s.k) * this.bit;
      return;
    }
    const ok = this.line === 1;
    if (!ok) this.errors++;
    this.start = null; this.takeAt = NEVER;
    this.got(s.word, ok, s.t0);
  }
}
