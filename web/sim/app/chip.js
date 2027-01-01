// The chip as WebAssembly (model/chip.cc), and the format of the recordings (test/pack.py)
export async function load(base = '.') {
  const make = (await import(`${base}/cleo.mjs`)).default;
  return make();
}

export class Chip {
  constructor(wasm) {
    this.w = wasm;
    this.p = wasm._chip_new();
    this.eng = wasm._malloc(32);
  }
  free() { this.w._chip_free(this.p); this.w._free(this.eng); }
  tick(inputs) { return this.w._chip_tick(this.p, inputs); }
  run(inputs, clocks) { return this.w._chip_run(this.p, inputs, clocks); }
  pair(inputs, other, inputs2, clocks) { return this.w._chip_pair(this.p, inputs, other.p, inputs2, clocks); }
  get pads() { return this.w._chip_pads(this.p); }
  get mem() { const a = this.w._chip_mem(this.p); return this.w.HEAPU16.subarray(a >> 1, (a >> 1) + 512); }
  // per engine: program counter, running, waiting, overrun, trap, halted, instruction
  get engines() {
    this.w._chip_engines(this.p, this.eng);
    const s = this.w.HEAPU32.subarray(this.eng >> 2, (this.eng >> 2) + 8);
    return [0, 1, 2, 3].map(e => {
      const v = s[2 * e], b = k => (v >> k & 1) === 1;
      return { pc: v & 511, run: b(9), waiting: b(10), ovr: b(11), trap: b(12), halted: b(13), ir: s[2 * e + 1] };
    });
  }
}

// recording: the clock in Hz, then entries of a count and two edges, for the chip 9 bytes per edge in its memory
export class Recording {
  constructor(wasm, bytes) {
    this.w = wasm;
    const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    this.hz = v.getUint32(0, true);
    this.clocks = 0;
    for (let i = 4; i < bytes.length; i += 20) this.clocks += v.getUint16(i, true);
    this.p = wasm._malloc(this.clocks * 18);
    let o = this.p;
    for (let i = 4; i < bytes.length; i += 20) {
      const one = bytes.subarray(i + 2, i + 20);
      for (let n = v.getUint16(i, true); n; n--, o += 18) wasm.HEAPU8.set(one, o);
    }
  }
  free() { this.w._free(this.p); }
  at(edge) { return this.w.HEAPU8.subarray(this.p + 9 * edge, this.p + 9 * edge + 9); }
  // clocks from..to-1 -> number of edges where a pad differs
  replay(chip, from, to, hide = false) { return this.w._chip_replay(chip.p, this.p, 2 * from, 2 * to, hide ? 1 : 0); }
  firstBad(chip) { return this.w._chip_first(chip.p); }
}
