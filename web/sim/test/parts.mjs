// The parts of the page against the Python models (parts_ref.py), clock for clock. usage: node parts.mjs <parts.json>
import fs from 'node:fs';
import { Uart } from '../app/parts/uart.js';
import { Lm75 } from '../app/parts/i2c.js';
import { Flash } from '../app/parts/flash.js';
import { Ps2Device } from '../app/parts/keyboard.js';
import { Parser } from '../app/host.js';
import { Recorder } from '../app/recorder.js';
import { I2cDecoder, Ps2Decoder, SpiDecoder, UartDecoder, WsDecoder } from '../app/decode.js';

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

tell('SPI flash', ref.flash, x => {
  const f = new Flash({ cs: 0, sck: 1, mosi: 2, miso: 3, size: 256, page: 16, sect: 32, jedec: [0x42, 0x20, 7], tpp: 1800, tse: 4100 }), got = [];
  f.clock(1);
  f.mem.set(x.mem);
  let was = 1, bits = [];
  for (const [t, l] of x.line) {
    if ((was & 3) !== (l & 3) && !(l & 1) && l & 2 && !(was & 2)) bits.push(f.drive ? f.high ? 1 : 0 : null);   // as the controller samples
    if (l & 1 && !(was & 1)) { got.push(bits); bits = []; }
    f.change(t, l);
    was = l;
  }
  const byte = b => b.includes(null) ? null : b.reduce((a, v) => a << 1 | v, 0);
  return x.frames.every((r, i) => r.reply.every((v, k) => byte(got[i].slice(8 * (r.skip + k), 8 * (r.skip + k + 1))) === v)) && same([...f.mem], x.after);
});
tell('PS/2 keyboard', ref.key, x => {
  const d = new Ps2Device({ clk: 0, data: 1, half: x.half, answer: () => [0xfa] }), low = [[0, 0]];
  d.clock(1); d.queue = x.queue;
  play(d, x.line, 500 * x.half - 1, t => { if (low.at(-1)[1] !== d.low) { if (low.at(-1)[0] === t) low.pop(); low.push([t, d.low]); } });
  return same(low, x.low) && same(d.got, x.got);
});

// ---- decoders: fed from a recording in random pieces, as on the page
const b = (bit, name = '') => ({ bit, name });
const decode = (D, o, line, end = line.at(-1)[0] + 1e5) => {
  const d = new D({ hz: 1e6, ...o }), rec = new Recorder(1 << 16);
  rec.clear(0, line[0][1]);
  for (const [t, l] of line) { rec.add(t, l); if (Math.random() < .1) d.follow(rec, t); }
  d.follow(rec, end);
  return d;
};
tell('UART decoder', ref.uart, x => {
  const want = x.decoded.map(([c, ok]) => ok ? '0x' + c.toString(16).toUpperCase().padStart(2, '0') : 'no stop bit');
  return same(decode(UartDecoder, { pin: b(0), hz: x.bit * 1000, baud: 1000 }, x.line).rows[0].map(i => i[2].split(/[ |]/).slice(0, i[2][0] === '0' ? 1 : 3).join(' ')), want);
});
tell('I2C decoder', ref.i2c, x => same(decode(I2cDecoder, { scl: b(0), sda: b(1) }, x.bus).found, x.seen));
tell('SPI decoder', ref.spi, x => same(decode(SpiDecoder, { cs: b(0), sck: b(1), mosi: b(2), miso: b(3), mode: x.mode }, x.line).found, x.sent));
tell('PS/2 decoder', ref.ps2, x => { const d = decode(Ps2Decoder, { clk: b(0), data: b(1), long: 2 * x.half }, x.line); return same(d.dev, x.dev) && same(d.cmd, x.cmd) && x.cmd.length > 0; });
tell('WS2812 decoder', ref.ws, x => same(decode(WsDecoder, { pin: b(0), limit: 30, hz: 50e6 }, x.line).found, x.bytes));

// ---- recorder: a picture of any part has the level of every column right; the VCD holds every change
{
  const rec = new Recorder(1 << 12), all = [];
  let t = 0, l = 0, bad = 0;
  rec.clear(0, 0);
  for (let i = 0; i < 9000; i++) { t += 1 + Math.floor(Math.random() ** 6 * 900); l = (l ^ 1 << Math.random() * 32) >>> 0; rec.add(t, l); all.push([t, l]); }
  const level = (x, k) => { let a = 0, z = all.length - 1; while (a < z) { const m = a + z + 1 >> 1; if (all[m][0] <= x) a = m; else z = m - 1; } return all[a][1] >>> k & 1; };
  for (let n = 0; n < 200; n++) {
    const from = rec.time(rec.first) + Math.random() * 1e4, to = from + 10 ** (1 + Math.random() * 4), px = 500, k = Math.floor(Math.random() * 32);
    const [p] = rec.view(from, to, px, [k]);
    for (let m = 0; m < 40; m++) {
      const x = from + Math.random() * (to - from);
      let i = 0;
      while (i + 2 < p.length && p[i + 2] <= x) i += 2;
      if (x <= t && p[i + 1] !== 2 && p[i + 1] !== level(x, k)) bad++;
    }
  }
  const text = rec.vcd(50e6), got = [], names = {};
  let now = 0, v = 0;
  for (const s of text.split('\n')) {
    const d = s.match(/^\$var wire 1 (\S) (\D+)(\d)/);
    if (d) names[d[1]] = { ui_in: 0, uio: 8, uo_out: 16, uio_oe: 24 }[d[2]] + +d[3];
    else if (s[0] === '#') { if (now) got.push([now / 20000, v]); now = +s.slice(1); } else if (/^[01]\S$/.test(s)) v = (v & ~(1 << names[s[1]]) | s[0] << names[s[1]]) >>> 0;
  }
  got.push([now / 20000, v]);
  const ok = !bad && same(got, all.slice(-4096));
  if (!ok) fail++;
  console.log(`${ok ? 'ok    ' : 'FAIL  '}recorder: 8000 points of 200 pictures, ${bad} wrong; VCD read back with ${got.length} of 4096 changes`);
}

const found = ref.i2c.filter(x => !sensor(x, 125)).length, slow = ref.uart.filter(x => !sender(x, 0.5)).length;   // planted
if (!found || !slow) fail++;
console.log(`${found && slow ? 'ok    ' : 'FAIL  '}planted: a temperature one step too high is found in ${found} cases, a bit half a clock too long in ${slow}`);
console.log(fail ? `${fail} FAILED` : 'PASS');
process.exit(fail ? 1 : 0);
