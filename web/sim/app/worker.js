// Runs the bench in slices and tells the page about 30 times a second what it sees
import { load } from './chip.js';
import { Bench } from './bench.js';
import { Python } from './py.js';
import { Recorder } from './recorder.js';
import { DECODERS, pin } from './decode.js';

let bench, run = false, hidden = false, queued = false, told = 0;
const SLICE = 10, FRAME = 33, SELDOM = 200;         // ms; SELDOM: between two pictures of the board in the faster mode
const recorder = new Recorder();
let view = null, decoders = [], fast = false, edge;
let nr = 0;                                      // number of the load, from the page: it drops what an earlier load still sends
let mark = { wall: 0, sim: 0 }, speed = 0;          // simulated seconds per second, over about half a second

const channel = new MessageChannel();
channel.port1.onmessage = () => { queued = false; if (run && !hidden) slice(); };
const again = ms => { if (!queued) { queued = true; if (ms > 0) setTimeout(() => channel.port2.postMessage(0), ms); else channel.port2.postMessage(0); } };
const fresh = () => { mark = { wall: performance.now(), sim: bench.world.seconds }; speed = 0; start = { ...mark }; };
let start = mark;

function slice() {
  const w = bench.world, t0 = performance.now();
  let now = t0, ahead = 0;
  while (now - t0 < SLICE) {
    ahead = (w.seconds - start.sim) * 1000 - (now - start.wall);    // never faster than the real chip
    if (ahead > 0) break;
    if (ahead < -200) start = { wall: now, sim: w.seconds };         // it cannot keep up: no catching up later
    w.run(Math.max(1, Math.min(2000, Math.ceil(w.hz / 1000))));
    now = performance.now();
  }
  if (now - mark.wall > 500) { speed = (w.seconds - mark.sim) / (now - mark.wall) * 1000; mark = { wall: now, sim: w.seconds }; }
  if (now - told > (fast ? SELDOM : FRAME)) tell();
  again(Math.min(ahead, FRAME));
}

function tell() {
  const w = bench.world, { lm75, uart, flash, keyboard, cleo2 } = bench.parts;
  told = performance.now();
  postMessage({
    nr, wave: picture(), edge,
    t: w.t, seconds: w.seconds, hz: w.hz, run, speed: run ? speed : 0, loading: bench.loading,
    levels: w.levels, oe: w.pads >> 16 & 255, duty: w.duty(), fight: w.fight, driven: w.parts.reduce((m, p) => m | p.drive, 0) & 255, switches: w.switches,
    engines: w.chip.engines, text: bench.terminal, notes: bench.notes, heard: bench.heard,
    parts: { uart: uart && { errors: uart.errors, baud: uart.baud, on: bench.connected('uart') },
      lm75: lm75 && { mdeg: lm75.mdeg, reads: lm75.reads, pointer: lm75.ptr, on: bench.connected('lm75') },
      flash: flash && { page: [...flash.mem.subarray(flash.last ?? 0, (flash.last ?? 0) + 64)], at: flash.last, busy: flash.busy(w.t), count: flash.count },
      keyboard: keyboard && { leds: keyboard.leds, sent: keyboard.sent, got: keyboard.got.length },
      cleo2: cleo2 && { engine: cleo2.peer.chip.engines[0], loading: cleo2.loading } },
    pull: w.pull >> 8,
  });
  bench.terminal = ''; bench.notes = []; bench.heard = []; edge = undefined;
}

function picture() {
  if (!view) return null;
  const now = bench.world.t, to = view.live ? now : view.to, from = to - view.span;
  for (const d of decoders) { d.follow(recorder, now); d.forget(); }
  return { to, now, lines: recorder.view(from, Math.min(to, now), view.px, view.bits), rows: decoders.flatMap(d => d.view(from, to).map((items, k) => ({ label: d.labels()[k], items }))) };
}

function decode(list) {
  recorder.decoders = decoders = list.map(o => {
    const d = DECODERS[o.kind], q = { ...o, hz: bench.world.hz };
    for (const n in d.pins) q[n] = pin(o[n]);
    return new d.make(q);
  });
}

const act = {
  nr: n => { nr = n; },
  example: x => { bench.open(x); },
  run: v => { run = v; },
  step: n => { run = false; bench.world.run(n); },
  change: () => { run = false; bench.world.toNextChange(2e6); },
  clock: hz => { bench.world.setClock(hz); for (const d of decoders) { d.o.hz = hz; d.restart(); } },
  view: v => { view = v; },
  decoders: decode,
  edge: ([t, bit, step]) => { edge = recorder.edge(t, bit, step); },
  fast: v => {
    fast = v;
    bench.world.recorder = v ? null : recorder;
    if (!v) recorder.clear(bench.world.t, bench.world.seen);
  },
  switch: ([i, v]) => bench.world.setSwitch(i, v),
  reset: () => bench.reset(),
  load: () => bench.load(),
  send: ([e, b]) => bench.host.sendTo(e, b),
  add: ([n, o]) => bench.add(n, o),
  type: s => bench.type(s),
  baud: b => bench.parts.uart?.setBaud(b),
  temp: ([n, m]) => bench.parts[n].setTemp(m),
  key: ([c, down]) => bench.parts.keyboard.key(c, down),
  pull: v => { bench.world.pull = v << 8; bench.world.both(); },
  connect: ([n, v]) => bench.connect(n, v),
  hidden: v => { hidden = v; },
};

async function begin(x) {
  bench = new Bench(await load(), x, recorder);
  fresh();
  postMessage({ ready: true });
  tell();
}

let turn = Promise.resolve();
// a question to py/editor.py; the chip runs on while Python loads
let python;
async function ask({ id, ask: [name, ...args] }) {
  let m;
  try {
    python ??= new Python(bench).start().catch(e => { python = null; throw e; });
    const p = await python;
    await (turn = turn.then(() => {
      const r = p.call(name, ...args);
      if (r.touched) r.ended = bench.touched(r.touched);
      m = { id, answer: r };
      fresh(); tell();
      if (run && !hidden) again(0);
    }));
  } catch (e) {
    m = { id, error: String(e.message ?? e).trim().split('\n').pop() };
    turn = Promise.resolve();
  }
  postMessage(m);
}

onmessage = ({ data }) => {
  if (data.vcd) { const { from, to } = data.vcd; postMessage({ vcd: recorder.vcd(bench.world.hz, from ?? undefined, to ?? undefined) }); return; }
  if (data.ask) return ask(data);
  turn = turn.then(async () => {
    if (data.begin) return begin(data.begin);
    for (const [k, v] of Object.entries(data)) act[k](v);
    if (!('view' in data || 'edge' in data || 'decoders' in data)) fresh();
    tell();
    if (run && !hidden) again(0);
  }).catch(e => { run = false; postMessage({ error: String(e.stack || e) }); });
};
