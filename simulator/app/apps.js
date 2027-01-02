// What the host does after the load: in the real world a script on the board's RP2350
import { TEXT } from './parts/keyboard.js';

const hex = b => b.toString(16).padStart(2, '0');
const text = s => [...new TextEncoder().encode(s)];

// bytes from the receiver (engine rx) go back out through the transmitter (engine tx)
export class Echo {
  constructor(host, { rx = 1, tx = 0 } = {}) { Object.assign(this, { host, rx, tx }); }
  start() { this.host.sendTo(this.tx, text('Hello from Cleo. Type a line.\r\n')); }
  data(e, b) { if (e === this.rx) this.host.sendTo(this.tx, [b]); }
}

// a line every `period` seconds through the transmitter: shows whether engine tx notices what happens on the others
export class Ticker {
  constructor(host, { tx = 0, period = 0.003, first = [] } = {}) { Object.assign(this, { host, tx, period, first, n: 0 }); }
  start() { for (const [e, b] of this.first) this.host.sendTo(e, b); this.timer(); }
  timer() { this.host.sendTo(this.tx, text(`line ${++this.n}\r\n`)); this.host.wake(this.period); }
}

// reads register 0 of the LM75 through i2c_ctrl.s, writes the temperature through uart_tx.s when it has changed
export class Thermometer {
  constructor(host, { tx = 0, i2c = 1, addr = 0x48, period = 0.004 } = {}) { Object.assign(this, { host, tx, i2c, addr, period, said: '' }); }
  start() { this.timer(); }
  timer() {
    this.got = [];
    const w = this.addr << 1;   // flags, data: 1 START, 2 byte, 4 release the ninth bit, 8 STOP (i2c_ctrl.s)
    this.host.sendTo(this.i2c, [7, w, 6, 0, 7, w | 1, 2, 0xff, 14, 0xff]);
  }
  say(s) { if (s !== this.said) { this.said = s; this.host.sendTo(this.tx, text(s + '\r\n')); } this.host.wake(this.period); }
  data(e, b) {
    if (e !== this.i2c) return;
    this.got.push(b);
    if (this.got.length < 10) return;
    const word = k => this.got[2 * k] | this.got[2 * k + 1] << 8;
    if (word(0) & 1) return this.say(`no answer from address 0x${this.addr.toString(16)}`);
    const v = word(3) >> 1 << 8 | word(4) >> 1 & 255, t = (v << 16 >> 21) / 8;
    this.say(`${t.toFixed(3)} °C`);
  }
  event(e, c) { if (e === this.i2c && c === 3) this.say('SCL is held low'); }
}

// Reads the flash's ID, then every line from the terminal goes into the next page and is read back (spi_ctrl.s: [n], then n bytes)
export class FlashNotes {
  constructor(host, { tx = 0, rx = 1, spi = 2 } = {}) { Object.assign(this, { host, tx, rx, spi, page: 0, line: [], jobs: [], job: null }); }
  say(s) { this.host.sendTo(this.tx, text(s + '\r\n')); }
  ask(bytes, then) { this.jobs.push([bytes, then]); this.go(); }
  go() {
    if (this.job || !this.jobs.length) return;
    this.job = this.jobs.shift(); this.got = [];
    this.host.sendTo(this.spi, [this.job[0].length, ...this.job[0]]);
  }
  start() {
    this.ask([0x9f, 0, 0, 0], r => this.say(`flash ID ${r.slice(1).map(hex).join(' ')}. Type a line.`));
  }
  ready(then) { this.ask([0x05, 0], r => { if (r[1] & 1) { this.later = then; this.host.wake(1e-4); } else then(); }); }   // the busy bit of the status
  timer() { const f = this.later; this.later = null; if (f) this.ready(f); }
  save(b) {
    const at = [0, this.page >> 8 & 255, this.page & 255], shown = this.page.toString(16).padStart(4, '0');
    const empty = !(this.page & 0xfff);           // the first page of a sector: erase it
    this.page = this.page + 256 & 0xffff;
    const write = () => { this.ask([0x06], () => {}); this.ask([0x02, ...at, ...b], () => this.ready(() => this.ask([0x03, ...at, ...b.map(() => 0)], r => {
      this.say(`${shown}: ${new TextDecoder().decode(new Uint8Array(r.slice(4)))}`); this.busy = false; this.next();
    }))); };
    if (empty) { this.ask([0x06], () => {}); this.ask([0x20, ...at], () => this.ready(write)); } else write();
  }
  next() { if (!this.busy && this.lines?.length) { this.busy = true; this.save(this.lines.shift()); } }
  data(e, b) {
    if (e === this.rx) {
      if (b === 13) { if (this.line.length) (this.lines ??= []).push(this.line.slice(0, 200)); this.line = []; this.next(); } else if (b !== 10) this.line.push(b);
    } else if (e === this.spi && this.job) {
      this.got.push(b);
      if (this.got.length < this.job[0].length) return;
      const [, then] = this.job, r = this.got;
      this.job = null;
      then(r); this.go();
    }
  }
}

// Scan codes from ps2_host.s become text; Caps Lock also switches the keyboard's light, which takes bytes to the keyboard
export class Keys {
  constructor(host, { tx = 0, ps2 = 1 } = {}) { Object.assign(this, { host, tx, ps2, shift: new Set(), caps: false, up: false, ext: false, orders: [] }); }
  start() { this.host.sendTo(this.ps2, [0]); this.host.sendTo(this.tx, text('Type on the keyboard.\r\n')); }
  data(e, b) {
    if (e !== this.ps2) return;
    if (b === 0xfa) { if (this.orders.length) this.host.sendTo(this.ps2, [2, this.orders.shift()]); return; }   // the keyboard took a byte
    if (b === 0xe0) { this.ext = true; return; }
    if (b === 0xf0) { this.up = true; return; }
    const { up, ext } = this;
    this.up = this.ext = false;
    if (b === 0x12 || b === 0x59) { if (up) this.shift.delete(b); else this.shift.add(b); return; }
    if (up) return;
    if (b === 0x58) { this.caps = !this.caps; this.orders = [this.caps ? 4 : 0]; this.host.sendTo(this.ps2, [2, 0xed]); return; }
    const k = ext ? null : TEXT.get(b), s = this.shift.size > 0;
    const out = b === 0x5a ? '\r\n' : k ? k[+(/[a-z]/.test(k[0]) ? s !== this.caps : s)] : `<${ext ? 'e0 ' : ''}${hex(b)}>`;
    this.host.sendTo(this.tx, text(out));
  }
}

export const APPS = { FlashNotes, Keys,  Echo, Thermometer, Ticker };
