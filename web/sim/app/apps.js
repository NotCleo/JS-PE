// What the host does after the load: in the real world a script on the board's RP2350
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

export const APPS = { Echo, Thermometer, Ticker };
