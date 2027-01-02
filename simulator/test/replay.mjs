// The WebAssembly chip against Icarus: every recording, all 24 pads before every clock edge. Then three planted errors, which
// must each be found. usage: node replay.mjs <folder of cleo.mjs> <folder of the recordings>
import fs from 'node:fs';
import path from 'node:path';
import { load, Chip, Recording } from '../app/chip.js';

const [www, dir] = process.argv.slice(2).map(p => path.resolve(p));
const wasm = await load(www);
const names = fs.readdirSync(dir).filter(f => f.endsWith('.rec')).sort();
const need = fs.readFileSync(new URL('recordings.txt', import.meta.url), 'utf8').split('\n').filter(l => l && !l.startsWith('#')).map(l => l.split(/\s+/)[0].split('.')[1]);
let fail = 0, clocks = 0, unknown = 0, worst = 0;
const say = (ok, text) => { console.log((ok ? 'ok    ' : 'FAIL  ') + text); if (!ok) fail++; };
for (const n of need) if (!names.includes(n + '.rec')) say(false, `${n}: not recorded`);

const all = {};
for (const f of names) {
  const r = all[f.slice(0, -4)] = new Recording(wasm, new Uint8Array(fs.readFileSync(path.join(dir, f))));
  const chip = new Chip(wasm), t = performance.now(), bad = r.replay(chip, 0, r.clocks), s = (performance.now() - t) / 1000;
  let u = 0;
  for (let e = 40; e < 2 * r.clocks; e++) { const x = r.at(e); if ((x[6] & x[7] & x[8]) !== 255) u++; }
  clocks += r.clocks; unknown += u; worst += s;
  say(!bad, `${f.slice(0, -4)}: ${r.clocks} clocks, ${bad} edges with other pads${bad ? `, the first at clock ${r.firstBad(chip) >> 1}` : ''}${u ? `, ${u} edges with a bit unknown in Icarus` : ''}`);
  chip.free();
}
say(names.length > 0, `${names.length} recordings, ${clocks} clocks, all 24 pads before both edges; ${unknown} edges with an unknown bit; ${(clocks / worst / 1e6).toFixed(2)} million clocks per second`);

const planted = (what, name, run) => {
  const r = all[name];
  if (!r) return say(false, `${what}: no recording ${name}`);
  const chip = new Chip(wasm), bad = run(r, chip);
  say(bad > 0, `planted: ${what}: found at ${bad} edges, the first at clock ${r.firstBad(chip) >> 1}`);
  chip.free();
};
planted('the falling edge gets no inputs', 'test_eth_rx_frames', (r, c) => r.replay(c, 0, r.clocks, true));
planted('one bit of the program memory flips', 'test_scenario_rtl', (r, c) => {
  let bad = 0, at = 0, e;
  while (!(e = c.engines.find(x => x.run)) && at < r.clocks) bad += r.replay(c, at, at = Math.min(at + 100, r.clocks));
  if (bad || !e) return 0;
  c.mem[e.pc] ^= 1;
  return r.replay(c, at, r.clocks);
});
planted('one pad for one clock', 'test_sc1_ctrl_formats', (r, c) => { r.at(2 * (r.clocks >> 1))[3] ^= 1; return r.replay(c, 0, r.clocks); });
console.log(fail ? `${fail} FAILED` : 'PASS');
process.exit(fail ? 1 : 0);
