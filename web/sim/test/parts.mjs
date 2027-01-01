// The parts of the page against the Python models (parts_ref.py), clock for clock. usage: node parts.mjs <parts.json>
import fs from 'node:fs';
import { Uart } from '../app/parts/uart.js';
import { Lm75 } from '../app/parts/i2c.js';
import { Parser } from '../app/host.js';

const ref = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
let fail = 0;
const tell = (name, cases, run) => {
  const bad = cases.map((c, i) => run(c) ? -1 : i).filter(i => i >= 0);
  if (bad.length || !cases.length) fail++;
  console.log(`${bad.length || !cases.length ? 'FAIL  ' : 'ok    '}${name}: ${cases.length - bad.length} of ${cases.length} cases as in Python${bad.length ? `, not case ${bad.slice(0, 5)}` : ''}`);
};

// plays level changes [[clock, levels]] to a part; note(t) after every clock in which something happened
function play(p, line, end, note) {
  for (let t = 0, k = 0; t <= end;) {
    if (k < line.length && line[k][0] === t) p.change(t, line[k++][1]);
    while (p.next <= t) p.timer(t);
    note?.(t);
    t = Math.min(k < line.length ? line[k][0] : Infinity, Math.max(t + 1, Math.ceil(p.next)));
  }
}

const sender = (x, wrong = 0) => {
  const u = new Uart({ tx: 0 }), got = [];
  u.clock(1); u.bit = x.bit + wrong;
  u.send(x.chars, 10 - 1e-6);
  play(u, [], 1e6, t => { const v = u.high & 1; if (!got.length || got.at(-1)[1] !== v) got.push([t, v]); });
  return same(got, x.levels);
};
const receiver = x => {
  const u = new Uart({ rx: 0 }), got = [];
  u.clock(1); u.bit = x.bit;
  u.got = (c, ok) => got.push([c, ok]);
  play(u, x.line, x.line.at(-1)[0] + 20 * x.bit);
  return same(got, x.decoded);
};
const sensor = (x, plant) => {
  const s = new Lm75({ scl: 0, sda: 1, addr: 0x48 }), got = [];
  s.setTemp(x.temp + plant);
  play(s, x.bus, x.clocks, t => { const v = s.low ? 1 : 0; if (!got.length || got.at(-1)[1] !== v) got.push([t, v]); });
  return same(got, x.low) && same(s.regs, x.regs);
};
const link = x => {
  const p = new Parser(), rx = {}, events = [], notes = [];
  let replies = 0;
  Object.assign(p, { data: (e, b) => (rx[e] ??= []).push(b), event: (e, c) => events.push([e, c]), notice: c => notes.push(c), reply: () => replies++ });
  x.bytes.forEach(b => p.feed(b));
  return same(rx, x.rx) && same(events, x.events) && same(notes, x.notes) && replies === x.replies;
};

tell('UART sender', ref.uart, x => sender(x));
tell('UART receiver', ref.uart, receiver);
tell('I2C sensor', ref.i2c, x => sensor(x, 0));
tell('host link framing', ref.link, link);
const found = ref.i2c.filter(x => !sensor(x, 125)).length, slow = ref.uart.filter(x => !sender(x, 0.5)).length;   // planted
if (!found || !slow) fail++;
console.log(`${found && slow ? 'ok    ' : 'FAIL  '}planted: a temperature one step too high is found in ${found} cases, a bit half a clock too long in ${slow}`);
console.log(fail ? `${fail} FAILED` : 'PASS');
process.exit(fail ? 1 : 0);
