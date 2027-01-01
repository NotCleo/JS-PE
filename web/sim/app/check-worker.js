// Replays one recording in the chip, in slices, so that pause and step act at once
import { load, Chip, Recording } from './chip.js';

let wasm, chip, rec, at = 0, bad = 0, run = false, plant = '', planted = false, queue = false;
const SLICE = 12;   // ms
const seen = { clocks: 0, ms: 0 };

function restart() {
  chip?.free();
  chip = new Chip(wasm);
  at = bad = 0; planted = false; seen.clocks = seen.ms = 0;
}

function go(to) {
  const t = performance.now(), from = at;
  while (at < to && performance.now() - t < SLICE) {
    const next = Math.min(at + 500, to);
    if (plant === 'bit' && !planted && at > 200) {
      if (at > rec.clocks / 2 || chip.engines.some(e => e.run)) { chip.mem.forEach((w, i, m) => { if (w) m[i] = w ^ 1; }); planted = true; }
    }
    bad += rec.replay(chip, at, next, plant === 'edge');
    at = next;
  }
  seen.clocks += at - from; seen.ms += performance.now() - t;
}

function tell() {
  const rate = run && seen.ms ? seen.clocks / seen.ms * 1000 : 0;
  postMessage({ at, clocks: rec.clocks, hz: rec.hz, bad, first: rec.firstBad(chip) >> 1, run, rate, pads: chip.pads });
}

const channel = new MessageChannel();
channel.port1.onmessage = () => {
  queue = false;
  if (!run) return;
  go(rec.clocks);
  if (at === rec.clocks) { const r = seen.clocks / seen.ms * 1000; run = false; tell(); postMessage({ done: true, rate: r, hz: rec.hz, clocks: rec.clocks, bad }); return; }
  tell(); again();
};
function again() { if (!queue) { queue = true; channel.port2.postMessage(0); } }

let turn = Promise.resolve();   // one command after the other: opening a recording takes a while
onmessage = ({ data: m }) => { turn = turn.then(() => act(m)); };

async function act(m) {
  try {
    if (m.open) {
      run = false;
      wasm ??= await load();
      const r = await fetch(m.open);
      if (!r.ok) throw new Error(`${m.open}: ${r.status}`);
      rec?.free();
      rec = new Recording(wasm, new Uint8Array(await r.arrayBuffer()));
      restart();
    }
    if ('plant' in m) { plant = m.plant; restart(); }
    if (m.restart) { run = false; restart(); }
    if (m.run !== undefined) { if (m.run && at === rec.clocks) restart(); run = m.run; if (run) again(); }
    if (m.step) { run = false; go(Math.min(at + m.step, rec.clocks)); }
    tell();
  } catch (e) { run = false; postMessage({ error: String(e.message || e) }); }
}
