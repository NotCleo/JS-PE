// I2C target with a 7-bit address, and the registers of an LM75 behind it: as I2cTargetModel in sw/tests/models.py and
// Lm75 in tools/driver_bench/cleo_i2c.py
import { Part } from '../world.js';

export class I2cTarget extends Part {
  constructor({ scl = 14, sda = 13, addr = 0x48 } = {}) {
    super();
    Object.assign(this, { scl, sda, addr });
    this.restart();
  }
  restart() { this.c = this.d = 1; this.state = 'idle'; this.phase = ''; this.n = this.sh = 0; this.mack = 1; this.release(1); }
  release(v) { this.low = v ? 0 : 1 << this.sda; }

  change(t, l) {
    const c = l >>> this.scl & 1, d = l >>> this.sda & 1, pc = this.c, pd = this.d;
    if (c === pc && d === pd) return;
    this.c = c; this.d = d;
    if (pc && c) {   // START or STOP
      this.release(1);
      this.n = this.sh = 0;
      if (d) { this.state = 'idle'; this.phase = ''; this.stop(); } else { this.state = 'addr'; this.phase = 'data'; }
      return;
    }
    if (this.state === 'idle') return;
    if (!pc && c) {
      if (this.phase === 'data' && this.state !== 'rd') { this.sh = this.sh << 1 | d; this.n++; } else if (this.phase === 'mack') this.mack = d;
    } else if (pc && !c) this.fell();
  }
  fell() {
    if (this.state !== 'rd') {
      if (this.phase === 'data' && this.n === 8) {
        if (this.state === 'addr') { this.ok = this.sh >> 1 === this.addr; this.rw = this.sh & 1; } else this.ok = this.received(this.sh);
        this.release(this.ok ? 0 : 1);
        this.phase = 'ack';
      } else if (this.phase === 'ack') {
        this.release(1);
        if (!this.ok) this.state = 'idle';
        else if (this.state === 'addr' && this.rw) { this.state = 'rd'; this.startRead(); this.load(); }
        else { this.state = 'wr'; this.phase = 'data'; this.n = this.sh = 0; }
      }
    } else if (this.phase === 'data' && this.n < 8) {
      this.release(this.cur >> 7 - this.n & 1);
      this.n++;
    } else if (this.phase === 'data') {
      this.release(1); this.phase = 'mack';
    } else if (!this.mack) this.load();
    else { this.state = 'idle'; this.release(1); }
  }
  load() { this.cur = this.byte(); this.phase = 'data'; this.n = 1; this.release(this.cur >> 7 & 1); }

  // for the device behind it
  received() { return true; }
  startRead() {}
  byte() { return 0xff; }
  stop() {}
}

export class Lm75 extends I2cTarget {
  constructor(o) {
    super(o);
    this.regs = { 1: [0], 2: [0x4b, 0], 3: [0x50, 0] };
    this.ptr = 0; this.k = 0; this.got = []; this.reads = this.writes = 0;
    this.setTemp(25500);
  }
  setTemp(mdeg) {   // 11 bits, 0.125 degrees per step
    const v = Math.floor(mdeg / 125) << 5 & 0xffff;
    this.regs[0] = [v >> 8, v & 255];
    this.mdeg = mdeg;
  }
  received(b) { this.got.push(b); return true; }
  take() {
    const d = this.got; this.got = [];
    if (!d.length) return;
    this.ptr = d[0] & 3;
    d.slice(1, 3).forEach((b, k) => { if (this.ptr && k < this.regs[this.ptr].length) this.regs[this.ptr][k] = b; });
    this.writes++;
  }
  startRead() { this.take(); this.k = 0; this.reads++; }
  stop() { this.take(); }
  byte() { const r = this.regs[this.ptr]; return r[this.k++ % r.length]; }
}
