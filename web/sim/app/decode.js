// Decoders for the waveforms. Each hears the recorded changes in order and writes rows of [from, to, text]; "a|b": long and short text.
// They are tested against the Python decoders in sw/tests (test/parts_ref.py).
import { Uart } from './parts/uart.js';
import { NEVER } from './world.js';

const hx = (v, n = 8) => '0x' + v.toString(16).toUpperCase().padStart(Math.ceil(n / 4), '0');
const MOST = 20000;

class Decoder {
  constructor(o) { this.o = o; this.restart(); }
  restart() { this.at = -1; this.next = NEVER; this.rows = this.labels().map(() => []); this.begin(); }
  begin() {}
  timer() {}
  put(row, a, b, text) { const r = this.rows[row]; r.push([a, b, text]); if (r.length > 2 * MOST) r.splice(0, MOST); }
  bit(l, p) { return l >>> p & 1; }
  // the plain lists are for the tests; the page drops all but their ends
  forget() { for (const r of [this.found, ...[this.found?.[0], this.found?.[1]].filter(Array.isArray), this.dev, this.cmd]) if (r?.length > 64) r.splice(0, r.length - 64); }

  // everything recorded before `now`
  follow(rec, now) {
    if (this.at < rec.first) { this.restart(); this.at = rec.first; }
    for (; this.at < rec.n && rec.time(this.at) < now; this.at++) {
      const t = rec.time(this.at);
      while (this.next < t) this.timer(this.next);
      this.change(t, rec.levels(this.at));
    }
    while (this.next < now) this.timer(this.next);
  }
  view(from, to) {
    return this.rows.map(r => {
      let a = 0, b = r.length;
      while (a < b) { const m = a + b >> 1; if (r[m][1] < from) a = m + 1; else b = m; }
      const out = [];
      for (; a < r.length && r[a][0] <= to && out.length < 400; a++) out.push(r[a]);
      return out;
    });
  }
}

export class UartDecoder extends Decoder {
  labels() { return [`UART ${this.o.pin.name}`]; }
  begin() {
    const u = this.u = new Uart({ rx: this.o.pin.bit, baud: this.o.baud });
    u.clock(this.o.hz);
    u.got = (v, ok, t0) => this.put(0, t0, t0 + 10 * u.bit, ok ? (v > 32 && v < 127 ? `${hx(v)} ${String.fromCharCode(v)}|${String.fromCharCode(v)}` : hx(v)) : 'no stop bit|!');
  }
  change(t, l) { this.u.change(t, l); this.next = this.u.next; }
  timer(t) { this.u.timer(t); this.next = this.u.next; }
}

export class I2cDecoder extends Decoder {
  labels() { return ['I2C']; }
  begin() { this.c = this.d = 1; this.open = false; this.found = []; }
  change(t, l) {
    const c = this.bit(l, this.o.scl.bit), d = this.bit(l, this.o.sda.bit), pc = this.c, pd = this.d;
    this.c = c; this.d = d;
    if (pc && c && d !== pd) {
      if (!d) { this.mark = [t, this.open ? 'repeated START|Sr' : 'START|S']; this.open = true; this.first = true; this.found.push('S'); }
      else { if (this.open) { this.put(0, t, t + 40, 'STOP|P'); this.found.push('P'); } this.open = false; }
      this.bits = []; this.up = false;
    } else if (!this.open) return;
    else if (!pc && c) { this.bits.push(d); this.up = true; if (this.bits.length === 9) this.found.push([this.bits.slice(0, 8).reduce((a, x) => a << 1 | x, 0), d]); }
    else if (pc && !c) {
      if (this.mark) { this.put(0, this.mark[0], t, this.mark[1]); this.mark = null; this.from = t; this.up = false; return; }
      if (!this.up) return;
      this.up = false;
      if (this.bits.length === 8) this.mid = t;
      if (this.bits.length < 9) return;
      const v = this.bits.slice(0, 8).reduce((a, x) => a << 1 | x, 0);
      this.put(0, this.from, this.mid, this.first ? `address ${hx(v >> 1)} ${v & 1 ? 'read' : 'write'}|${hx(v >> 1)} ${v & 1 ? 'R' : 'W'}` : hx(v));
      this.put(0, this.mid, t, this.bits[8] ? 'NACK|N' : 'ACK|A');
      this.first = false; this.bits = []; this.from = t;
    }
  }
}

export class SpiDecoder extends Decoder {
  labels() { return ['MOSI', 'MISO']; }
  begin() { this.l = null; this.clear(); this.found = [[], []]; }
  clear() { this.a = [0, 0]; this.n = 0; }
  change(t, l) {
    const { cs, sck, mosi, miso, mode } = this.o, was = this.l;
    this.l = l;
    if (was === null) { this.half = t; return; }
    if (cs && this.bit(l, cs.bit)) { if (!this.bit(was, cs.bit)) { this.close(t); this.clear(); } return; }
    if (cs && this.bit(was, cs.bit)) { this.half = t; this.clear(); return; }
    const c = this.bit(l, sck.bit);
    if (c === this.bit(was, sck.bit)) return;
    if (c !== (mode === 0 || mode === 3 ? 1 : 0)) { this.close(t); this.half = t; return; }
    if (!this.n) this.from = this.half;
    [mosi, miso].forEach((p, k) => { this.a[k] = this.a[k] << 1 | this.bit(was, p.bit); });   // as it was just before the edge
    if (++this.n === 8) { this.full = true; this.a.forEach((v, k) => this.found[k].push(v)); }
  }
  close(t) {
    if (!this.full) return;
    this.full = false;
    this.a.forEach((v, k) => this.put(k, this.from, t, hx(v)));
    this.clear();
  }
}

const odd = b => b.reduce((a, x) => a ^ x, 0) === 1;
export class Ps2Decoder extends Decoder {
  labels() { return ['PS/2']; }
  begin() { this.c = this.d = 1; this.bits = []; this.fell = 0; this.host = false; this.dev = []; this.cmd = []; }
  change(t, l) {
    const c = this.bit(l, this.o.clk.bit), d = this.bit(l, this.o.data.bit), long = this.o.long ?? this.o.hz * 60e-6;
    const pc = this.c, pd = this.d;
    this.c = c; this.d = d;
    if (c === pc) return;
    if (!c) {
      if (this.bits.length && t - this.fell > 4 * long) { this.bits = []; this.host = false; }   // the clock stopped within a frame
      this.fell = t;
      if (!this.bits.length) this.from = t;
      if (!this.host) { this.bits.push(pd); if (this.bits.length === 11) this.ended = this.bits; }
      return;
    }
    if (this.ended) { const b = this.ended; this.frame(t, b.slice(1, 9), odd(b.slice(1, 10)), b[10] && !b[0], '', '', this.dev); this.bits = []; this.ended = null; }
    if (t - this.fell > long) { this.host = d === 0; this.bits = []; this.from = t; return; }   // the host held the clock
    if (this.host) {
      this.bits.push(d);
      if (this.bits.length < 11) return;
      const b = this.bits;
      this.frame(t, b.slice(0, 8), odd(b.slice(0, 9)), b[9], 'to the device ', b[10] ? ', no ACK' : '', this.cmd);
      this.host = false;
      this.bits = [];
    }
  }
  frame(t, b, parity, ok, who, ack, list) {
    const v = b.reduce((a, x, i) => a | x << i, 0);
    list.push([v, parity, ok === 1 || ok === true]);
    this.put(0, this.from, t, `${who}${hx(v)}${parity ? '' : ', parity error'}${ok ? '' : ', frame error'}${ack}|${hx(v)}`);
  }
}

export class WsDecoder extends Decoder {
  labels() { return [`WS2812 ${this.o.pin.name}`]; }
  begin() { this.v = null; this.v0 = []; this.found = []; this.led = 0; }
  change(t, l) {
    const v = this.bit(l, this.o.pin.bit), was = this.v;
    if (v === was) return;
    this.v = v;
    if (v) {
      if (this.fell !== undefined && t - this.fell > this.o.hz * 50e-6) { this.v0 = []; this.led = 0; }
      if (!this.v0.length) this.from = t;
      this.up = t;
    } else if (was === 1) {
      this.fell = t;
      this.v0.push(t - this.up > (this.o.limit ?? this.o.hz * 0.6e-6) ? 1 : 0);
      if (this.v0.length % 8 === 0) this.found.push(this.v0.slice(-8).reduce((a, x) => a << 1 | x, 0));
      if (this.v0.length < 24) return;
      const [g, r, b] = this.found.slice(-3);
      this.put(0, this.from, t, `LED ${this.led}: red ${r}, green ${g}, blue ${b}|${[r, g, b].map(x => x.toString(16).padStart(2, '0')).join('')}`);
      this.led++; this.v0 = [];
    }
  }
}

// for the page: which pins each one asks for, with the usual ones
export const DECODERS = {
  uart: { title: 'UART', make: UartDecoder, pins: { pin: 'uo0' }, more: { baud: 115200 } },
  i2c: { title: 'I2C', make: I2cDecoder, pins: { scl: 'uio6', sda: 'uio5' } },
  spi: { title: 'SPI', make: SpiDecoder, pins: { cs: 'uio0', sck: 'uio3', mosi: 'uio1', miso: 'uio2' }, more: { mode: 0 } },
  ps2: { title: 'PS/2', make: Ps2Decoder, pins: { clk: 'uio6', data: 'uio5' } },
  ws2812: { title: 'WS2812', make: WsDecoder, pins: { pin: 'uo2' } },
};
export const PINS = ['ui', 'uio', 'uo'].flatMap((g, k) => [...Array(8).keys()].map(i => ({ name: g + i, bit: 8 * k + i })));
export const pin = name => PINS.find(p => p.name === name);
