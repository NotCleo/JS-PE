// The host's side of the three-wire link, docs/spec/hostif.md: a UART with flow control, the framing of host/jspe.py, and
// the player for a load that host/jspe.py made when the page was built (examples.py)
import { Uart } from './parts/uart.js';

const ESC = 0x1b, H_RX = 3, H_TX = 20, H_RDY = 21;

export class Parser {   // as class Parser in host/jspe.py
  constructor() { this.buf = []; this.cur = null; this.expect = 0; }
  data() {} event() {} notice() {} reply() {}
  feed(x) {
    const b = this.buf;
    b.push(x);
    if (b[0] !== ESC) { b.length = 0; if (this.cur !== null) this.data(this.cur, x); return; }
    if (b.length < 2) return;
    const c = b[1], n = c === 0xc1 ? this.expect : c === 0xc3 || c === 0xc4 ? 2 : 0;
    if (b.length < 2 + n) return;
    const p = b.slice(2);
    b.length = 0;
    if (c === ESC) { if (this.cur !== null) this.data(this.cur, ESC); } else if (c <= 3) this.cur = c;
    else if (c >= 0x40 && c < 0x80) this.event(this.cur, c & 63);
    else if (n) this.reply(c, p);
    else this.notice(c);
  }
}

export class Host extends Uart {
  constructor(app) {
    super({ tx: H_RX, rx: H_TX });
    this.parser = new Parser();
    this.app = null; this.steps = null; this.count = 0; this.appAt = Infinity;
    Object.assign(this.parser, {
      data: (e, b) => { this.hear?.(e, b); this.app?.data?.(e, b); }, event: (e, c) => this.app?.event?.(e, c), notice: c => this.note?.(c),
    });
    if (app) this.app = app;
  }
  clock(hz) { this.hz = hz; this.bit = 16; }
  get now() { return this.world.t; }
  restart() { super.restart(); this.urgent = []; this.rest = []; }

  // Waiting bytes: this.urgent holds commands, this.queue holds [bytes, engine, data]. Commands go first, but not between ESC and its
  // second byte; H_RDY high holds back data only
  take() {
    if (this.rest.length) return this.rest.shift();
    if (this.urgent.length) return this.urgent.shift();
    if (!this.queue.length) return undefined;
    if (this.queue[0][2] && this.levels >>> H_RDY & 1) return undefined;
    this.rest = [...this.queue.shift()[0]];
    return this.rest.shift();
  }
  get waiting() { return this.queue.length + this.urgent.length + this.rest.length > 0; }
  get sent() { return !this.urgent.length && !this.frame; }
  forget(engines) { this.queue = this.queue.filter(u => !engines.includes(u[1])); }   // data for programs that are gone
  change(t, l) {
    const held = this.levels >>> H_RDY & 1;
    this.levels = l;
    if (held && !(l >>> H_RDY & 1) && this.waiting) { this.begin(t); this.plan(); }
    super.change(t, l);
  }
  plan() { super.plan(); if (this.appAt < this.next) this.next = this.appAt; }
  timer(t) {
    if (t >= this.appAt) { this.appAt = Infinity; this.app.timer(); }
    super.timer(t);
  }
  wake(seconds) { this.appAt = this.now + Math.max(1, Math.round(seconds * this.hz)); this.plan(); }

  got(b, ok) {
    this.count++;
    if (this.raw) this.raw.push(b);
    if (this.steps) { this.play(); return; }
    if (ok) this.parser.feed(b);
    this.heard?.(b);
  }
  // for host/jspe.py: its bytes as they are; while the tap is open it also hears everything that the chip sends
  command(bytes) {
    if (bytes[0] === ESC && bytes[1] === 0x71) this.parser.expect = 2 * (bytes[4] + 1);   // the length of the RDMEM reply
    this.urgent.push(...bytes);
    this.begin(this.now);
  }
  tap(on) { this.raw = on ? [...this.parser.buf] : null; }   // it starts at the beginning of a sequence
  taken() { const r = this.raw; this.raw = []; return r.map(b => b.toString(16).padStart(2, '0')).join(''); }

  // engine e gets these bytes: SEL twice, then the data with every ESC doubled
  sendTo(e, bytes) {
    this.queue.push([[ESC, e], e, false], [[ESC, e], e, false], ...Array.from(bytes, b => [b === ESC ? [ESC, ESC] : [b], e, true]));
    this.begin(this.now);
  }

  // a recorded load: [hex, number of bytes that must have come back before it is sent]
  load(steps, done) { this.steps = steps.slice(); this.done = done; this.count = 0; this.play(); }
  play() {
    while (this.steps.length && this.count >= this.steps[0][1]) this.command(this.steps.shift()[0].match(/../g).map(h => parseInt(h, 16)));
    if (!this.steps.length) { this.steps = null; this.done(); }
  }
}
