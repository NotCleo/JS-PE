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
{   // text goes into the flash and comes back, a sector erase included
  const b = start('flash'), w = b.world, f = b.parts.flash;
  w.run(400000);
  const one = take(b);
  say(/^flash ID ef 30 10/.test(one), `flash: ${JSON.stringify(one)}`);
  b.type('Hello flash\r\nsecond line\r\n'); w.run(1200000);
  const two = take(b), mem = a => new TextDecoder().decode(f.mem.subarray(a, a + 11));
  say(two === '0000: Hello flash\r\n0100: second line\r\n' && mem(0) === 'Hello flash' && mem(256) === 'second line' && f.mem[11] === 255, `flash: ${JSON.stringify(two)}`);
}
{   // keys with Shift and Caps Lock; the light needs two bytes to the keyboard
  const b = start('keyboard'), w = b.world, k = b.parts.keyboard, hit = c => { k.key(c, true); k.key(c, false); };
  w.run(200000); take(b);
  k.key('ShiftLeft', true); hit('KeyC'); k.key('ShiftLeft', false);
  for (const c of ['KeyL', 'KeyE', 'KeyO', 'Space', 'Digit1', 'ArrowUp']) hit(c);
  w.run(4200000);
  const one = take(b);
  say(one === 'Cleo 1<e0 75>', `keyboard: ${JSON.stringify(one)}, ${k.sent} bytes`);
  hit('CapsLock'); w.run(1200000); hit('KeyA'); w.run(400000);
  const two = take(b);
  say(two === 'A' && k.leds === 4, `keyboard: ${JSON.stringify(two)} with Caps Lock, lights ${k.leds}, it got ${JSON.stringify(k.got)}`);
}
{   // the sensor is a second chip; then it is unplugged and plugged in again
  const b = start('pair'), w = b.world, t = performance.now(), from = w.t;
  w.run(700000);
  const one = take(b);
  say(/25\.500 °C\r\n$/.test(one), `two chips: ${JSON.stringify(one)}; ${((w.t - from) / (performance.now() - t) / 1000).toFixed(2)} million clocks per second`);
  b.parts.cleo2.setTemp(-10125); w.run(600000);
  const two = take(b);
  say(/-10\.125 °C\r\n$/.test(two), `two chips: ${JSON.stringify(two)}`);
  b.connect('cleo2', false); w.run(600000);
  const three = take(b);
  b.connect('cleo2', true); w.run(1000000);
  const four = take(b);
  say(/no answer/.test(three) && /-10\.125 °C\r\n$/.test(four), `two chips, unplugged: ${JSON.stringify(three)}, plugged in: ${JSON.stringify(four)}`);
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
{   // another example in the middle of a line, with text that the page has not had yet: nothing of it stays
  const b = start('swap'), w = b.world;
  let all = true;
  for (const e of examples.filter(e => e.parts.uart && e.id !== 'swap')) {
    b.open(examples.find(e => e.id === 'swap'));
    while (b.loading) w.run(1000);
    while (!/line \d/.test(b.terminal) || !b.parts.uart.start) w.run(100);
    b.open(e);
    let early = b.terminal + b.heard + b.notes + b.host.queue;
    while (b.loading) { w.run(1000); early += b.terminal; }
    w.run(600000);
    const text = take(b), ok = early === '' && /^(Hello|flash ID|Type on|25\.500)/.test(text);
    if (!ok) console.log(`      ${e.id}: ${JSON.stringify([early, text.slice(0, 40)])}`);
    all &&= ok;
  }
  say(all, 'swap, then each other example: its terminal begins with its own text');
}
{   // chip_run stops exactly where a clock by clock run sees a pad change
  const a = start('echo').world, b = start('echo').world;
  let same = a.t === b.t, k = 0;
  for (; k < 60000 && same; k++) { a.run(1); if (k % 7 === 6) { b.run(7); same = a.levels === b.levels && a.pads === b.pads && a.t === b.t; } }
  say(same, `the same pads after ${k} clocks, one by one or seven at a time`);
}
console.log(fail ? `${fail} FAILED` : 'PASS');
process.exit(fail ? 1 : 0);
