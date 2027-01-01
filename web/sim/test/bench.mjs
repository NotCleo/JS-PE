// The examples of the page on the chip, with their parts and the host, in Node. usage: node bench.mjs <folder of the page>
import fs from 'node:fs';
import path from 'node:path';
import { load } from '../app/chip.js';
import { Bench } from '../app/bench.js';

const www = path.resolve(process.argv[2]), examples = JSON.parse(fs.readFileSync(www + '/examples.json', 'utf8')), wasm = await load(www);
let fail = 0;
const say = (ok, text) => { console.log((ok ? 'ok    ' : 'FAIL  ') + text); if (!ok) fail++; };

function start(id) {
  const b = new Bench(wasm, examples.find(e => e.id === id));
  while (b.loading && b.world.t < 2e6) b.world.run(1000);
  say(!b.loading, `${id}: loaded in ${b.world.t} clocks`);
  return b;
}
const take = b => { const t = b.terminal; b.terminal = ''; return t; };

{
  const b = start('echo'), w = b.world;
  w.run(200000);
  const hello = take(b);
  say(hello === 'Hello from Cleo. Type a line.\r\n', `echo: greeting ${JSON.stringify(hello)}`);
  const line = 'The quick brown fox \x1b 0123456789\r\n', t = performance.now(), from = w.t;
  b.type(line);
  w.run(400000);
  const back = take(b);
  say(back === line && !b.parts.uart.errors, `echo: ${JSON.stringify(back)}; ${((w.t - from) / (performance.now() - t) / 1000).toFixed(2)} million clocks per second`);
  w.reset();
  say(w.chip.engines.every(e => !e.run), 'echo: reset stops the engines');
  b.load();
  while (b.loading && w.t < 2e6) w.run(1000);
  w.run(200000);
  const again = take(b);
  say(again === hello, `echo: loaded again ${JSON.stringify(again)}`);
}
{
  const b = start('thermometer'), w = b.world;
  w.run(600000);
  const one = take(b);
  say(/25\.500/.test(one) && one.trim().split('\n').length === 1, `thermometer: ${JSON.stringify(one)}, ${b.parts.lm75.reads} reads`);
  b.parts.lm75.setTemp(-10125); w.run(600000);
  const two = take(b);
  say(/^-10\.125/.test(two), `thermometer: ${JSON.stringify(two)}`);
  b.connect('lm75', false); w.run(600000);
  const three = take(b);
  say(/no answer/.test(three), `thermometer without the sensor: ${JSON.stringify(three)}`);
}
{
  const b = start('blink'), w = b.world;
  w.setSwitch(0, 0); w.run(50000);
  const two = w.levels >>> 16 & 0x41, was = w.t;
  say((two === 1 || two === 0x40) && !w.toNextChange(100000), `blink: one light on and no change in ${w.t - was} clocks while the switch is off`);
  w.setSwitch(0, 1);
  const at = [];
  while (at.length < 5) { const l = w.levels >>> 16 & 1; w.toNextChange(1e6); if ((w.levels >>> 16 & 1) !== l) at.push(w.t); }
  const d = at.slice(1).map((t, i) => t - at[i]);
  say(d.slice(1).every(x => x === 25000), `blink: clocks between changes ${d}`);
}
{   // chip_run stops exactly where a clock by clock run sees a pad change
  const a = start('echo').world, b = start('echo').world;
  let same = a.t === b.t, k = 0;
  for (; k < 60000 && same; k++) { a.run(1); if (k % 7 === 6) { b.run(7); same = a.levels === b.levels && a.pads === b.pads && a.t === b.t; } }
  say(same, `the same pads after ${k} clocks, one by one or seven at a time`);
}
console.log(fail ? `${fail} FAILED` : 'PASS');
process.exit(fail ? 1 : 0);
