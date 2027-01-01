// The bench: world, host and parts of one example. Used by the worker of the page and by the tests in Node.
import { Second, World } from './world.js';
import { Host } from './host.js';
import { Uart } from './parts/uart.js';
import { Lm75 } from './parts/i2c.js';
import { Flash } from './parts/flash.js';
import { Keyboard } from './parts/keyboard.js';
import { APPS } from './apps.js';

const bytes = s => [...new TextEncoder().encode(s)];

// what can be put on the pins: how it is made from its settings
const MAKE = {
  uart: (b, o) => {
    const u = new Uart({ tx: 7, rx: 16, baud: o.baud ?? 115200 });
    const utf = new TextDecoder();
    u.got = (c, ok) => { if (!b.loading) b.terminal += ok ? utf.decode(new Uint8Array([c]), { stream: true }) : '\ufffd'; };
    return u;
  },
  lm75: (b, o) => new Lm75({ addr: o.addr ?? 0x48 }),
  flash: () => new Flash(),
  keyboard: () => new Keyboard(),
  cleo2: (b, o) => new Sensor(b.world.wasm, o),
};

const PULL = { lm75: 0x6000, keyboard: 0x6000, cleo2: 0x6000 };   // pull-ups that come with a part: uio5, uio6

// a second chip that plays the temperature sensor: i2c_regs.s, and a host of its own that loads it and writes the temperature
class Sensor extends Second {
  constructor(wasm, x) { super(wasm); this.x = x; this.mdeg = 25500; }
  boot() {
    const { peer } = this;
    if (this.host) peer.detach(this.host);
    this.host = new Host();
    this.loading = true;
    peer.attach(this.host);
    this.host.load(this.x.load, () => { this.loading = false; this.setTemp(this.mdeg); });
  }
  setTemp(mdeg) {
    this.mdeg = mdeg;
    if (this.loading) return;
    const v = Math.round(mdeg / 125) << 5 & 0xffff, a = this.x.at;
    this.host.command([0x1b, 0x70, a & 255, a >> 8, 1, v >> 8, 0, v & 255, 0]);   // WRMEM: registers 0 and 1, one in each word
  }
}

export class Bench {
  constructor(wasm, example, recorder) {
    this.world = new World(wasm);
    this.world.recorder = recorder;
    this.terminal = '';
    this.notes = [];
    this.heard = [];         // [engine, byte] from the chip
    this.parts = {};
    this.open(example);
  }

  open(x) {
    this.x = x;
    const w = this.world;
    for (const n in this.parts) this.connect(n, false);
    this.parts = {};
    w.hz = x.hz;
    w.pull = 0;
    for (const [n, o] of Object.entries(x.parts)) this.add(n, o);
    w.switches = x.switches ?? 0;
    w.setClock(x.hz);
    this.load();
  }

  add(n, o) { this.parts[n] = MAKE[n](this, o); this.world.pull |= PULL[n] ?? 0; this.connect(n, true); }

  // power on, reset, and the load over the host link
  load() {
    const w = this.world;
    this.fresh();
    this.terminal = ''; this.notes = []; this.heard = [];   // what the programs before this load sent
    w.power();
    w.attach(this.host);
    w.reset();
    if (w.second) w.second.boot();
    this.loading = true;      // the terminal stays empty: the line is low until its pad is switched on
    this.host.load(this.x.load, () => {
      this.loading = false;
      this.known = { ...this.x.state, hz: this.world.hz };
      const a = this.x.app;
      if (a) { this.host.app = new APPS[a.name](this.host, a); this.host.app.start(); }
    });
  }
  fresh() {
    if (this.host) this.world.detach(this.host);
    this.host = new Host();
    this.known = {};         // what is on the chip, for host/jspe.py (py.js); nothing after a reset
    this.host.note = c => this.notes.push(c);
    this.host.hear = (e, b) => { if (this.heard.length < 4000) this.heard.push([e, b]); };
    this.loading = false;
  }

  // the button on the board: the engines stop and the host has to load again
  reset() { this.fresh(); this.world.attach(this.host); this.world.reset(); this.world.second?.boot(); }

  // these engines have another program now: the example's host script ends if it used one of them
  touched(engines) {
    this.host.forget(engines);
    const a = this.host.app;
    if (!a || ![a.tx, a.rx, a.i2c].some(e => engines.includes(e))) return false;
    this.host.app = null; this.host.appAt = Infinity; this.host.plan();
    return true;
  }

  connect(n, on) {
    const w = this.world, p = this.parts[n];
    if (!on) return w.detach(p);
    const late = p instanceof Second && w.rst && !w.parts.includes(p);   // plugged in while the board is on: it starts empty
    if (late) p.peer.power();
    w.attach(p);
    if (!late) return;
    p.peer.rst = 0; w.both(); w.run(32);
    p.peer.rst = 1; w.both(); w.run(32);
    p.boot();
  }
  connected(n) { return this.world.parts.includes(this.parts[n]); }
  type(s) { this.parts.uart.send(bytes(s), this.world.t); }
}
