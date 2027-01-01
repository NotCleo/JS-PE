// The last changes of all lines: time in clocks, and levels (ui | uio << 8 | uo << 16 | uio_oe << 24). The oldest ones are overwritten.
export class Recorder {
  constructor(size = 1 << 19) {
    this.size = size; this.mask = size - 1;
    this.T = new Float64Array(size); this.L = new Uint32Array(size);
    this.clear(0, 0);
  }
  clear(t, l) { this.n = 0; this.add(t, l); this.decoders?.forEach(d => d.restart()); }
  add(t, l) {
    const k = this.n - 1 & this.mask;
    if (this.n && this.T[k] === t) { this.L[k] = l; return; }
    this.T[this.n & this.mask] = t; this.L[this.n & this.mask] = l;
    this.n++;
  }
  get first() { return Math.max(0, this.n - this.size); }
  time(i) { return this.T[i & this.mask]; }
  levels(i) { return this.L[i & this.mask]; }
  find(t) {   // the last change at or before t, or the first one there is
    let a = this.first, b = this.n - 1;
    while (a < b) { const m = a + b + 1 >> 1; if (this.time(m) <= t) a = m; else b = m - 1; }
    return a;
  }

  // what a picture of from..to with `px` columns needs: per bit [t, level, t, level, ...]; level 2: more than one change in a column
  view(from, to, px, bits) {
    const w = (to - from) / px, i0 = this.find(from), i1 = this.find(to);
    return bits.map(b => {
      const out = [Math.max(from, this.time(i0)), this.levels(i0) >>> b & 1];
      let v = out[1], last = -1;
      for (let i = i0 + 1; i <= i1; i++) {
        const x = this.levels(i) >>> b & 1;
        if (x === v) continue;
        v = x;
        const t = this.time(i), c = Math.floor((t - from) / w);
        if (c > last) out.push(t, v);                  // the first change in this column
        else {
          if (out.at(-1) !== 2) out[out.length - 1] = 2;
          out.push(from + (c + 1) * w, v);             // and how it goes on after the column
        }
        last = out.at(-2) > t ? c + 1 : c;
      }
      return out;
    });
  }
  // the next change of one bit before or after t
  edge(t, bit, step) {
    let i = this.find(t), v = this.levels(i) >>> bit & 1;
    if (step > 0) { while (++i < this.n) if ((this.levels(i) >>> bit & 1) !== v) return this.time(i); return null; }
    if (this.time(i) >= t) i--;
    for (; i > this.first; i--) if ((this.levels(i) >>> bit & 1) !== (this.levels(i - 1) >>> bit & 1)) return this.time(i);
    return null;
  }

  vcd(hz, from = -Infinity, to = Infinity, from0 = 0) {
    const names = [...Array(32).keys()].map(b => ['ui_in', 'uio', 'uo_out', 'uio_oe'][b >> 3] + (b & 7)), id = b => String.fromCharCode(33 + b);
    const ps = 1e12 / hz, i0 = this.find(from), out = ['$comment Cleo in the browser: levels of the pins, one change list per clock $end', '$timescale 1 ps $end', '$scope module cleo $end'];
    names.forEach((n, b) => out.push(`$var wire 1 ${id(b)} ${n} $end`));
    out.push('$upscope $end', '$enddefinitions $end');
    const at = t => `#${Math.round((t - from0) * ps)}`, begin = Math.max(from, this.time(i0));
    let was = this.levels(i0);
    out.push(at(begin), '$dumpvars', ...names.map((_, b) => (was >>> b & 1) + id(b)), '$end');
    for (let i = i0 + 1; i < this.n && this.time(i) <= to; i++) {
      const l = this.levels(i);
      if (l === was) continue;
      out.push(at(this.time(i)));
      for (let d = (l ^ was) >>> 0; d; d &= d - 1) { const b = 31 - Math.clz32(d & -d); out.push((l >>> b & 1) + id(b)); }
      was = l;
    }
    return out.join('\n') + '\n';
  }
}
