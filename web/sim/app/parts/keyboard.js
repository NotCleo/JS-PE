// PS/2 keyboard: the device side of the bus as Ps2DeviceModel in sw/tests/models.py, and the codes of set 2
import { Part, NEVER } from '../world.js';

const frame = v => { const b = [...Array(8).keys()].map(i => v >> i & 1); return [0, ...b, b.reduce((a, x) => a ^ x, 1), 1]; };

export class Ps2Device extends Part {
  constructor({ clk = 14, data = 13, half = 40e-6, answer } = {}) {
    super();
    Object.assign(this, { clkBit: clk, dataBit: data, time: half, answer });
    this.restart();
  }
  restart() { this.queue = []; this.sent = 0; this.got = []; this.low = 0; this.c = this.d = 1; this.now = 0; this.cond = null; this.next = 0; this.go = this.run(); this.step(-1); }
  clock(hz) { this.half = Math.round(this.time * hz); }
  pull(bit, on) { this.low = on ? this.low | 1 << bit : this.low & ~(1 << bit); }
  send(bytes) { this.queue.push(...bytes); if (this.idle) { this.next = this.world.t; } }

  // the process below yields {at: clock} or {when: condition, at: time limit}
  step(t) {
    this.now = t;
    const { value: w } = this.go.next();
    this.cond = w.when ?? null;
    this.next = w.at ?? NEVER;
    this.idle = w.idle;
  }
  change(t, l) {
    this.c = l >>> this.clkBit & 1; this.d = l >>> this.dataBit & 1;
    if (this.cond?.()) this.step(t);
  }
  timer(t) { this.step(t); }

  *until(cond, limit) { if (cond()) return true; yield { when: cond, at: limit === undefined ? NEVER : this.now + limit }; return cond(); }
  *wait(n) { yield { at: this.now + n }; }
  *run() {
    for (;;) {
      yield { at: this.now + 1 };
      if (!this.c) yield* this.until(() => this.c);
      else if (!this.d) yield* this.receive();
      else if (this.queue.length) { if (!(yield* this.until(() => !this.c || !this.d, this.half * 3))) yield* this.transmit(); }
      else yield { when: () => !this.c || !this.d, idle: true };
    }
  }
  *transmit() {
    const q = this.half >> 1;
    for (const [i, b] of frame(this.queue[0]).entries()) {
      if (i && !this.c) { this.pull(this.dataBit, false); return; }   // the host holds the clock: the byte is sent again later
      this.pull(this.dataBit, !b);
      yield* this.wait(q);
      this.pull(this.clkBit, true);
      yield* this.wait(this.half);
      this.pull(this.clkBit, false);
      yield* this.wait(this.half - q);
    }
    this.pull(this.dataBit, false);
    this.queue.shift(); this.sent++;
  }
  *receive() {
    yield* this.wait(this.half);
    const q = this.half >> 1, b = [];
    for (let k = 0; k < 11; k++) {
      this.pull(this.clkBit, true);
      yield* this.wait(this.half);
      this.pull(this.clkBit, false);
      yield* this.wait(q);
      if (k < 10) b.push(this.d);
      if (k === 9 && b[9]) this.pull(this.dataBit, true);
      if (k === 10) this.pull(this.dataBit, false);
      yield* this.wait(this.half - q);
    }
    const v = b.slice(0, 8).reduce((a, x, i) => a | x << i, 0), ok = b.slice(0, 9).reduce((a, x) => a ^ x, 0) === 1;
    this.got.push([v, ok, b[9] === 1]);
    this.queue.unshift(...this.answer?.(v, ok) ?? []);
  }
}

// key (KeyboardEvent.code) -> its code in set 2; a list: with the prefix 0xE0
const rows = { KeyA: 0x1c, KeyB: 0x32, KeyC: 0x21, KeyD: 0x23, KeyE: 0x24, KeyF: 0x2b, KeyG: 0x34, KeyH: 0x33, KeyI: 0x43, KeyJ: 0x3b, KeyK: 0x42, KeyL: 0x4b, KeyM: 0x3a, KeyN: 0x31, KeyO: 0x44,
  KeyP: 0x4d, KeyQ: 0x15, KeyR: 0x2d, KeyS: 0x1b, KeyT: 0x2c, KeyU: 0x3c, KeyV: 0x2a, KeyW: 0x1d, KeyX: 0x22, KeyY: 0x35, KeyZ: 0x1a, Digit1: 0x16, Digit2: 0x1e, Digit3: 0x26, Digit4: 0x25,
  Digit5: 0x2e, Digit6: 0x36, Digit7: 0x3d, Digit8: 0x3e, Digit9: 0x46, Digit0: 0x45, Space: 0x29, Enter: 0x5a, Backspace: 0x66, ShiftLeft: 0x12, ShiftRight: 0x59, Comma: 0x41, Period: 0x49,
  Slash: 0x4a, Semicolon: 0x4c, Quote: 0x52, Minus: 0x4e, Equal: 0x55, BracketLeft: 0x54, BracketRight: 0x5b, Backslash: 0x5d, Backquote: 0x0e, CapsLock: 0x58, Escape: 0x76,
  ControlLeft: 0x14, AltLeft: 0x11, ArrowUp: [0x75], ArrowDown: [0x72], ArrowLeft: [0x6b], ArrowRight: [0x74], Delete: [0x71], Home: [0x6c], End: [0x69] };
export const CODES = rows;
// on a US keyboard: code -> without and with Shift
export const TEXT = new Map(Object.entries(rows).filter(([k]) => /^Key/.test(k)).map(([k, c]) => [c, [k[3].toLowerCase(), k[3]]]).concat(
  [...'1!2@3#4$5%6^7&8*9(0)'].join('').match(/../g).map((p, i) => [rows[`Digit${(i + 1) % 10}`], [...p]]),
  Object.entries({ Comma: ',<', Period: '.>', Slash: '/?', Semicolon: ';:', Quote: '\'"', Minus: '-_', Equal: '=+', BracketLeft: '[{', BracketRight: ']}', Backslash: '\\|', Backquote: '`~', Space: '  ' }).map(([k, s]) => [rows[k], [...s]])));

export class Keyboard extends Ps2Device {
  constructor(o) {
    super(o);
    this.answer = (v, ok) => {
      if (!ok) return [0xfe];
      if (this.leds === null) { this.leds = v & 7; return [0xfa]; }   // the byte after 0xED
      if (v === 0xed) { this.leds = null; return [0xfa]; }
      return v === 0xff ? [0xfa, 0xaa] : v === 0xee ? [0xee] : v === 0xf2 ? [0xfa, 0xab, 0x83] : [0xfa];
    };
    this.leds = 0;
  }
  key(code, down) {
    const c = rows[code];
    if (c === undefined) return;
    const v = [c].flat()[0];
    this.send([...(Array.isArray(c) ? [0xe0] : []), ...(down ? [] : [0xf0]), v]);
  }
}
