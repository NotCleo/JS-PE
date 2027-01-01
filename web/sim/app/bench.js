// The bench: world, host and parts of one example. Used by the worker of the page and by the tests in Node.
import { World } from './world.js';
import { Host } from './host.js';
import { Uart } from './parts/uart.js';
import { Lm75 } from './parts/i2c.js';
import { APPS } from './apps.js';

const bytes = s => [...new TextEncoder().encode(s)];

// what can be put on the pins: how it is made from its settings
const MAKE = {
  uart: (b, o) => {
    const u = new Uart({ tx: 7, rx: 16, baud: o.baud ?? 115200 });
    const utf = new TextDecoder();
    u.got = (c, ok) => { b.terminal += ok ? utf.decode(new Uint8Array([c]), { stream: true }) : '\ufffd'; };
    return u;
  },
  lm75: (b, o) => new Lm75({ addr: o.addr ?? 0x48 }),
};

export class Bench {
  constructor(wasm, example) {
    this.world = new World(wasm);
    this.terminal = '';
    this.notes = [];
    this.parts = {};
    this.open(example);
  }

  open(x) {
    this.x = x;
    const w = this.world;
    for (const n in this.parts) this.connect(n, false);
    this.parts = {};
    w.hz = x.hz;
    for (const [n, o] of Object.entries(x.parts)) { this.parts[n] = MAKE[n](this, o); this.connect(n, true); }
    w.switches = x.switches ?? 0;
    w.pull = (x.pull ?? []).reduce((m, b) => m | 1 << 8 + b, 0);
    w.setClock(x.hz);
    this.load();
  }

  // power on, reset, and the load over the host link
  load() {
    const w = this.world;
    this.fresh();
    w.power();
    w.attach(this.host);
    w.reset();
    this.loading = true;
    this.host.load(this.x.load, () => {
      this.loading = false;
      this.terminal = '';   // the line was low until its pad was switched on
      const a = this.x.app;
      if (a) { this.host.app = new APPS[a.name](this.host, a); this.host.app.start(); }
    });
  }
  fresh() {
    if (this.host) this.world.detach(this.host);
    this.host = new Host();
    this.host.note = c => this.notes.push(c);
    this.loading = false;
  }

  // the button on the board: the engines stop and the host has to load again
  reset() { this.fresh(); this.world.attach(this.host); this.world.reset(); }

  connect(n, on) { if (on) this.world.attach(this.parts[n]); else this.world.detach(this.parts[n]); }
  connected(n) { return this.world.parts.includes(this.parts[n]); }
  type(s) { this.parts.uart.send(bytes(s), this.world.t); }
}
