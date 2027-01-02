// The editor's Python on the chip, in Node. usage: node editor.mjs <folder of the page> [k/n]
// Programs are added, stopped, swapped and removed while the UART writes; with k/n: every n-th program of the library is checked and loaded alone
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { load } from '../app/chip.js';
import { Bench } from '../app/bench.js';
import { Python } from '../app/py.js';

const www = path.resolve(process.argv[2]), json = f => JSON.parse(fs.readFileSync(`${www}/${f}`, 'utf8'));
const examples = json('examples.json'), library = json('library.json');
let fail = 0;
const say = (ok, text) => { console.log((ok ? 'ok    ' : 'FAIL  ') + text); if (!ok) fail++; };
const text = n => fs.readFileSync(`${www}/../../../docs/spec/programs/${n}.s`, 'utf8');

const b = new Bench(await load(www), examples.find(e => e.id === 'swap')), w = b.world;
const ready = () => { while (b.loading && w.t < 2e6) w.run(1000); };
ready();
const t0 = performance.now();
const py = await new Python(b, pathToFileURL(www + '/py.js'), async u => new Uint8Array(fs.readFileSync(u))).start();
console.log(`      Python is ready after ${((performance.now() - t0) / 1000).toFixed(1)} s`);
const check = (name, o = {}) => py.call('check', JSON.stringify({ name, text: o.text ?? text(name), defs: o.defs ?? '', engine: o.engine ?? null, alone: o.alone ?? false }));
const state = () => w.chip.engines.map(e => e.run ? 'run' : '-').join(' ');
const mem = (a, n) => [...w.chip.mem.slice(a, a + n)];

// ---- while the UART writes its lines
function swap() {
  let lines = '';
  const more = n => { w.run(n); lines += b.terminal; b.terminal = ''; };
  more(400000);
  let r = check('meter');
  say(r.ok && r.keeps.length === 2, `meter fits beside ${r.keeps}: engine ${r.engines}, words ${r.words}, pads ${r.pads}, ${r.deadlines.length} deadlines`);
  let s = py.call('load', true);
  say(state().split('run').length === 4 && Object.keys(s.engines).length === 3, `loaded and started: ${state()}`);
  more(300000);
  const kept = mem(0, 8);
  s = py.call('stop', 1); w.run(100);
  say(!w.chip.engines[1].run && w.chip.engines[0].run, `engine 1 stopped: ${state()}`);
  more(200000);
  py.call('start', 1); w.run(100);
  say(w.chip.engines[1].run, `and started: ${state()}`);
  r = check('freq', { engine: 1 });
  say(!r.ok && r.problems[0].kind === 'wiring', `freq beside meter: ${r.problems[0].text}`);
  r = check('freq', { engine: 1, defs: 'wired=ui0' });
  say(r.ok, 'freq and meter may share ui0 if the options say so');
  r = check('freq', { engine: 1, defs: 'FPIN=2' });
  say(r.ok && r.engines[0] === 1 && !r.keeps.includes('pwm'), `freq fits in place of pwm: words ${r.words ?? r.problems[0].text}`);
  s = py.call('load', true);
  say(s.engines[1].program === 'freq' && s.touched.join() === '1' && w.chip.engines[1].run, `swapped: engine 1 has ${s.engines[1].program}`);
  more(300000);
  s = py.call('remove', 2); w.run(100);
  say(!s.engines[2] && !w.chip.engines[2].run && w.chip.engines[0].run, `engine 2 removed: ${state()}`);
  more(300000);
  const n = lines.split('\r\n').slice(0, -1);
  say(n.length > 8 && n.every((l, k) => l === `line ${k + 1}`) && b.parts.uart.errors === 0, `engine 0 wrote ${n.length} lines meanwhile, none missing or damaged`);
  say(JSON.stringify(kept) === JSON.stringify(mem(0, 8)), 'its program words are as before');

  // ---- programs that do not fit, and mistakes
  r = check('uart_tx');
  say(!r.ok && r.problems[0].kind === 'pads', `a second uart_tx: ${r.problems[0].text}`);
  r = check('mine', { text: library.template.replace('tsync', 'tsink') });
  say(!r.ok && r.problems[0].line > 0, `a typing error: ${r.problems[0].text}`);
  r = check('mine', { text: library.template.replace('.deadline 10', '.deadline 9').replace('.pad uo0', '.pad uo3') });
  say(!r.ok && r.problems.some(p => p.kind === 'deadline'), `a deadline that is too short: ${r.problems.map(p => p.text)}`);
  r = check('mine', { text: library.template, defs: 'NOPE=1' });
  say(!r.ok && r.problems[0].kind === 'options', `an option that is not there: ${r.problems[0].text}`);
  r = check('pwm', { defs: 'OPIN=7 PERIOD=500', engine: 3 });
  say(r.ok && r.engines[0] === 3 && r.pads.includes('uo7'), `pwm with options: ${r.moved}`);

}

// ---- every program alone: builds at the clock it was written for, is written, read back and started
function all(k, n) {
  const bad = [], mine = library.programs.filter((_, i) => i % n === k);
  let loads = 0;
  const t1 = performance.now();
  for (const p of mine) {
    let r;
    for (const hz of [50e6, 48e6, 40e6]) {
      w.setClock(hz); py.desk.clock(hz);
      r = check(p.name, { alone: true });
      if (r.ok) break;
    }
    if (!r.ok) { bad.push(`${p.name}: ${r.problems[0].text}`); continue; }
    try { b.touched(py.call('load', true).touched); loads++; } catch (e) { bad.push(`${p.name}: ${String(e).trim().split('\n').pop()}`); }
}
say(!bad.length, `${loads} of ${mine.length} library programs checked, loaded and started, ${((performance.now() - t1) / 1000).toFixed(0)} s`);
bad.forEach(x => console.log('      ' + x));
}

if (process.argv[3]) all(...process.argv[3].split('/').map(Number)); else swap();
console.log(fail ? `${fail} FAILED` : 'PASS');
process.exit(fail ? 1 : 0);
