// The chip with everything on its pins. Time is counted in clocks. Levels: ui | uio << 8 | uo << 16.
// A part has: drive (bits it drives), high (their levels), low (open-drain bits it pulls down),
// next (clock of its next timer), timer(t), change(t, levels). Both see the lines as they are after clock t.
import { Chip } from './chip.js';

export const NEVER = Infinity;

export class Part {
  constructor() { this.drive = this.high = this.low = 0; this.next = NEVER; }
  set(bit, v) { this.high = v ? this.high | 1 << bit : this.high & ~(1 << bit); }
  timer() {}
  change() {}
  clock() {}   // the clock rate changed
  restart() {} // clock 0 again: nothing on its way, nothing planned
}

// A second Cleo whose uio pins are on the same wires: its own world, clocked together with the first one
export class Second extends Part {
  constructor(wasm) {
    super();
    this.peer = new World(wasm);
    this.ear = new Part();          // in the second world: the wires as the first world has them
    this.ear.drive = 0xff00;
    this.peer.attach(this.ear);
  }
  clock(hz) { this.peer.setClock(hz); }
  listen() { const p = this.peer.pads; this.drive = p >> 8 & 0xff00; this.high = p & 0xff00; }
  tell(levels) { this.ear.high = levels & 0xff00; this.peer.settle(); }
}

export class World {
  constructor(wasm) {
    this.wasm = wasm;
    this.parts = [];
    this.switches = 0;
    this.pull = 0;       // pull-ups on the board's wires
    this.hz = 50e6;
    this.power();
  }

  power() {   // a chip that was never on: registers 0, memory random as after power-up
    this.chip?.free();
    this.chip = new Chip(this.wasm);
    const m = this.chip.mem;
    for (let i = 0; i < 512; i++) m[i] = Math.random() * 65536;
    this.t = 0; this.seconds = 0; this.rst = 0;
    this.pads = this.chip.pads;
    this.levels = 0; this.inputs = 0; this.fight = 0;
    this.since = new Float64Array(32); this.on = new Float64Array(32);
    this.seen = 0; this.asked = 0;
    this.recorder?.clear(0, 0);
    for (const p of this.parts) p.restart();
    this.peer?.power();
    this.both();
  }

  get peer() { return this.second?.peer; }
  // both chips have new pads, or a part moved: the wires are worked out once for both
  both() {
    this.second?.listen();
    this.settle();
    this.second?.tell(this.levels);
  }

  attach(p) {
    if (p instanceof Second) { this.second = p; p.peer.t = this.t; p.peer.rst = this.rst; }
    if (!this.parts.includes(p)) this.parts.push(p);
    p.world = this;
    p.clock(this.hz, this.t);
    this.both();
  }
  detach(p) { this.parts = this.parts.filter(x => x !== p); if (p === this.second) this.second = null; this.both(); }
  setSwitch(i, v) { this.switches = v ? this.switches | 1 << i : this.switches & ~(1 << i); this.both(); }
  setClock(hz) {   // the recording counts clocks, so it starts again
    this.hz = hz;
    this.recorder?.clear(this.t, this.seen);
    for (const p of this.parts) p.clock(hz, this.t);
  }

  resolve() {
    const out = this.pads >> 8 & 255, oe = this.pads >> 16 & 255;
    let drive = 0, high = 0, low = 0, pull = this.pull;
    for (const p of this.parts) { drive |= p.drive; high |= p.high & p.drive; low |= p.low; }
    const dio = drive >> 8 & 255, hio = high >> 8 & 255, lio = low >> 8 & 255;
    let uio = oe & out | ~oe & (dio & hio | ~dio & pull >> 8) & 255;
    this.fight = (oe & out & (lio | dio & ~hio) | oe & ~out & dio & hio) & 255;
    uio &= ~(lio | oe & dio & ~hio);
    const ui = this.switches & ~drive | high & 255;
    return (ui & 255 | uio << 8 | (this.pads & 255) << 16) >>> 0;
  }

  // lines after something changed: parts hear of it, and may answer in the same clock
  settle() {
    for (let k = 0; k < 8; k++) {
      const l = this.resolve();
      const both = l | (this.pads >> 16 & 255) << 24;   // the lines, and which uio pads the chip drives
      for (let d = (both ^ this.seen) >>> 0; d; d &= d - 1) {
        const b = 31 - Math.clz32(d & -d);
        if (this.seen >>> b & 1) this.on[b] += this.t - this.since[b];
        this.since[b] = this.t;
      }
      if (this.recorder && both !== this.seen) this.recorder.add(this.t, both >>> 0);
      this.seen = both >>> 0;
      if (l === this.levels) break;
      this.levels = l;
      for (const p of this.parts) p.change(this.t, l);
    }
    this.inputs = this.levels & 0xffff | this.rst << 16;
  }

  // share of the time since the last call in which each line was high, bits 24 to 31: in which the chip drove uio
  duty() {
    const n = this.t - this.asked, out = new Float32Array(32);
    for (let b = 0; b < 32; b++) {
      if (this.seen >>> b & 1) this.on[b] += this.t - this.since[b];
      this.since[b] = this.t;
      out[b] = n > 0 ? this.on[b] / n : this.seen >>> b & 1;
      this.on[b] = 0;
    }
    this.asked = this.t;
    return out;
  }

  run(clocks) {
    const end = this.t + clocks, from = this.t;
    const { peer } = this, due = w => { let m = false; for (const p of w.parts) if (p.next <= this.t) { p.timer(this.t); m = true; } return m; };
    while (this.t < end) {
      let stop = end;
      for (const p of this.parts) if (p.next < stop) stop = p.next;
      if (peer) for (const p of peer.parts) if (p.next < stop) stop = p.next;
      if (stop > this.t) {
        const n = Math.ceil(stop - this.t);
        this.t += peer ? this.chip.pair(this.inputs, peer.chip, peer.inputs, n) : this.chip.run(this.inputs, n);
      }
      const pads = this.chip.pads;
      let moved = pads !== this.pads;
      this.pads = pads;
      if (peer) { peer.t = this.t; const q = peer.chip.pads; if (q !== peer.pads) { peer.pads = q; moved = true; } }
      if (moved) this.both();
      moved = due(this);
      if (peer && due(peer)) moved = true;
      if (moved) this.both();
    }
    this.seconds += (this.t - from) / this.hz;
  }

  toNextChange(most) {   // until a line changes
    const l = this.levels, from = this.t;
    while (this.t - from < most && this.levels === l) this.run(1);
    return this.levels !== l;
  }

  reset(clocks = 32) {
    for (const on of [0, 1]) {
      this.rst = on;
      if (this.peer) this.peer.rst = on;
      this.both();
      this.run(clocks);
    }
  }
}
