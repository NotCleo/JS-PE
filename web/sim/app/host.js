// The host's side of the three-wire link, docs/spec/hostif.md: a UART with flow control, the framing of host/jspe.py, and
// the player for a load that host/jspe.py made when the page was built (examples.py)
import { Uart } from './parts/uart.js';

const ESC = 0x1b, H_RX = 3, H_TX = 20, H_RDY = 21;

export class Parser {   // as class Parser in host/jspe.py, without the memory reads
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
      data: (e, b) => this.app?.data?.(e, b), event: (e, c) => this.app?.event?.(e, c), notice: c => this.note?.(c),
    });
    if (app) this.app = app;
  }
  clock(hz) { this.hz = hz; this.bit = 16; }
  ready([, data]) { return !data || !(this.levels >>> H_RDY & 1); }   // H_RDY high holds back data, not commands
  change(t, l) { this.levels = l; this.t = t; super.change(t, l); }
  plan() { super.plan(); if (this.appAt < this.next) this.next = this.appAt; }
  timer(t) {
    this.t = t;
    if (t >= this.appAt) { this.appAt = Infinity; this.app.timer(); }
    super.timer(t);
  }
  wake(seconds) { this.appAt = this.t + Math.max(1, Math.round(seconds * this.hz)); this.plan(); }

  got(b, ok) {
    this.count++;
    if (this.steps) { this.play(); return; }
    if (ok) this.parser.feed(b);
    this.heard?.(b);
  }
  // engine e gets these bytes: SEL twice, then the data with every ESC doubled
  sendTo(e, bytes) {
    super.send([ESC, e, ESC, e], this.t);
    for (const b of bytes) super.send(b === ESC ? [ESC, ESC] : [b], this.t, true);
  }

  // a recorded load: [hex, number of bytes that must have come back before it is sent]
  load(steps, done) { this.steps = steps.slice(); this.done = done; this.count = 0; this.play(); }
  play() {
    while (this.steps.length && this.count >= this.steps[0][1]) super.send(this.steps.shift()[0].match(/../g).map(h => parseInt(h, 16)), this.t);
    if (!this.steps.length) { this.steps = null; this.done(); }
  }
}
