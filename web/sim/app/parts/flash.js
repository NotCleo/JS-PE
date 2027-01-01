// SPI NOR flash, mode 0 and 3, MSB first: the command set rules of FlashRef in sw/tests/spi_models.py with 24-bit addresses
import { Part } from '../world.js';

export class Flash extends Part {
  constructor({ cs = 8, mosi = 9, miso = 10, sck = 11, size = 65536, page = 256, sect = 4096, jedec = [0xef, 0x30, 0x10], tpp = .0007, tse = .002 } = {}) {
    super();
    Object.assign(this, { cs, mosi, miso, sck, size, page, sect, jedec, tpp, tse });
    this.mem = new Uint8Array(size).fill(0xff);
    this.restart();
  }
  restart() { this.sel = this.c = 0; this.drive = this.high = 0; this.wel = false; this.until = -1; this.op = null; this.count = {}; this.last = null; }
  clock(hz) { this.hz = hz; }
  busy(t) { if (this.until >= 0 && t >= this.until) { this.until = -1; this.wel = false; } return this.until >= 0; }   // a write ends WEL
  out(v) { if (v === null) this.drive = 0; else { this.drive = 1 << this.miso; this.high = v ? this.drive : 0; } }

  change(t, l) {
    const sel = !(l >>> this.cs & 1), c = l >>> this.sck & 1, was = this.sel, pc = this.c;
    this.sel = sel; this.c = c;
    if (sel && !was) { this.n = 0; this.sh = 0; this.rx = []; this.op = null; this.reply = null; this.out(null); return; }
    if (!sel) { if (was) { this.out(null); this.done(t); } return; }
    if (c === pc) return;
    if (c) {
      this.sh = (this.sh << 1 | l >>> this.mosi & 1) & 255;
      if (++this.n % 8 === 0) this.byte(t, this.sh);
    } else if (this.reply) this.out(this.reply.v === null ? null : this.reply.v >> 7 - this.n % 8 & 1);
  }

  // after each whole byte: what the next eight clocks carry
  byte(t, v) {
    const k = this.rx.push(v), op = this.rx[0];
    if (k === 1) { this.op = op; this.held = op !== 0x05 && this.busy(t); this.count[op] = (this.count[op] ?? 0) + 1; }
    this.reply = null;
    if (this.held) return;
    const from = { 0x05: 1, 0x9f: 1, 0x03: 4, 0x0b: 5, 0x3b: 5 }[op];
    if (k < from || from === undefined) return;
    const i = k - from;
    if (op === 0x05) { if (!i) this.st = (this.busy(t) ? 1 : 0) | (this.wel ? 2 : 0); this.reply = { v: this.st }; }
    else if (op === 0x9f) this.reply = { v: this.jedec[i] ?? null };
    else this.reply = { v: this.mem[(this.addr + i) % this.size] };
  }
  get addr() { return (this.rx[1] << 16 | this.rx[2] << 8 | this.rx[3]) % this.size; }

  // CS rises: writes take effect, only after whole bytes
  done(t) {
    const { rx, op, n } = this, whole = n === 8 * rx.length;
    if (op === null || this.held || !whole) return;
    if (op === 0x06 || op === 0x04) { if (rx.length === 1) this.wel = op === 0x06; return; }
    if (!this.wel || rx.length < 4) return;
    if (op === 0x02 && rx.length > 4) {
      const base = this.addr - this.addr % this.page, buf = new Map();
      rx.slice(4).forEach((b, i) => buf.set((this.addr + i) % this.page, b));
      for (const [k, b] of buf) this.mem[base + k] &= b;
      this.last = base;
      this.until = t + this.tpp * this.hz;
    } else if (op === 0x20 && rx.length === 4) {
      const base = this.addr - this.addr % this.sect;
      this.mem.fill(0xff, base, base + this.sect);
      this.last = base;
      this.until = t + this.tse * this.hz;
    }
  }
}
