import { $, time, speed } from './view.js';
import { drawBoard } from './board.js';
import { PANELS, TITLES } from './panels.js';
import { Editor } from './editor.js';
import { Talk } from './wire.js';
import { Waves } from './waves.js';
import { PINS } from './decode.js';

const CLOCKS = [50e6, 48e6, 40e6, 10e6, 1e6, 100e3, 10e3];
const mhz = h => h >= 1e6 ? `${h / 1e6} MHz` : `${h / 1e3} kHz`;
const NOTICE = { 0x80: 'overran: the host gave bytes too late or took them too late', 0x84: 'stopped itself with halt', 0x88: 'met an undefined instruction' };
const fail = text => { $('error').textContent = text; $('error').hidden = false; $('app').hidden = true; };

async function start() {
  const examples = await (await fetch('examples.json')).json();
  const w = new Worker(new URL('worker.js', import.meta.url), { type: 'module' });
  const send = m => w.postMessage(m);
  let parts = {}, x, last, pin = null, programs = {}, number = 0, nr = 0;   // nr: number of the load
  const asked = new Map(), talk = new Talk(send);
  const ask = (...a) => new Promise((ok, no) => { asked.set(++number, [ok, no]); send({ id: number, ask: a }); });
  const waves = new Waves(send);
  const editor = new Editor({ ask, programs: () => programs, changed });

  const board = drawBoard($('board'), {
    toggle: i => send({ switch: [i, last && !(last.switches >> i & 1)] }),
    tell: p => { pin = p; about(); },
  });

  function open(id) {
    x = examples.find(e => e.id === id) ?? examples[0];
    $('example').value = x.id;
    $('about').textContent = x.text;
    $('hz').value = x.hz;
    talk.clear();
    parts = {};
    $('cards').textContent = '';
    for (const [n, o] of Object.entries(x.parts)) card(n, o);
    table(x.engines);
    said('');
    warn('');
  }

  // a part on the pins; its settings come from the example that has it
  function card(n, o) {
    parts[n] = o;
    $('cards').insertAdjacentHTML('beforeend', PANELS[n].html(o));
    PANELS[n].wire(send);
    $(`${n}-on`).onchange = e => send({ connect: [n, e.target.checked] });
    $('more').innerHTML = '<option value="">a part</option>' + Object.keys(TITLES).filter(k => !(k in parts)).map(k => `<option value="${k}">${TITLES[k]}</option>`).join('');
  }
  $('more').onchange = () => {
    const n = $('more').value, o = n && examples.find(e => n in e.parts).parts[n];
    if (!n) return;
    card(n, o);
    send({ add: [n, o] });
  };
  $('pulls').innerHTML = [...Array(8).keys()].map(i => `<label><input type="checkbox" value="${i}"> uio${i}</label>`).join('');
  $('pulls').onchange = () => send({ pull: [...$('pulls').querySelectorAll(':checked')].reduce((m, i) => m | 1 << i.value, 0) });

  // the programs on the chip, and the names of their pins on the board
  function table(list) {
    programs = list;
    $('engines').tBodies[0].innerHTML = [0, 1, 2, 3].map(e => {
      const p = programs[e], b = (i, t) => `<button type="button" id="${i}${e}" aria-label="${t} the program on E${e}">${t}</button>`;
      return `<tr><th scope="row">E${e}</th><td>${p ? `<code>${p.program}</code>` : '<span class="quiet">empty</span>'}</td><td>${p?.words ?? ''}</td><td></td><td>${p ? b('go', 'Stop') + b('swap', 'Replace') + b('off', 'Remove') : ''}</td></tr>`;
    }).join('');
    for (const e in programs) {
      $(`go${e}`).onclick = () => act(last.engines[e].run ? 'stop' : 'start', +e);
      $(`off${e}`).onclick = () => act('remove', +e);
      $(`swap${e}`).onclick = () => editor.open(e);
    }
    const pins = {};
    for (const e in programs) for (const p of programs[e].pads) pins[p.split(' ')[0]] = `E${e}`;
    board.setWires({ ...pins, ...x.wires });
    wires = { ...pins, ...x.wires };
    waves.names = { ui3: 'host', uo4: 'host', uo5: 'host', ...wires };
  }
  let wires = {};
  const said = t => { $('said').textContent = t; };
  async function act(name, e) {
    const was = programs[e].program;
    said('');
    try { changed(await ask(name, e), { stop: `${was} stands still; its pins keep their level.`, start: `${was} runs.`, remove: `${was} is off the chip, its pins are released.` }[name]); } catch (x) { warn(`${name} ${was}: ${x.message}`); }
  }
  function changed(r, text) {
    const had = document.activeElement?.id;
    table(r.engines);
    said(text + (r.ended ? ' The host script of the example has ended, because its program is gone.' : ''));
    if (last) show({ ...last, text: '', notes: [], heard: [], wave: null, edge: undefined });
    if (had && document.activeElement?.id !== had) ($(had) ?? $('add')).focus({ preventScroll: true });
    if (!$('editor').hidden) { editor.targets(); editor.check(); }
  }

  const warn = t => { $('warn').textContent = t; $('warn').hidden = !t; };

  function about() {
    if (!pin || !last) return;
    const n = +pin.at(-1), b = (pin.startsWith('uio') ? 8 : pin.startsWith('uo') ? 16 : 0) + n, v = last.levels >>> b & 1;
    const on = { ui3: 'from the host', uo4: 'to the host', uo5: 'to the host, low when it may send' }[pin] ?? wires[pin];
    $('pin').textContent = `${pin}${on ? `, ${on}` : ''}: ${v ? 'high' : 'low'}` + (b > 7 && b < 16 ? `, ${last.oe >> n & 1 ? 'driven by the chip' : 'not driven by the chip'}` : '')
      + (last.run ? `; high for ${Math.round(100 * last.duty[b])} % of the last moment` : '');
  }

  function show(m) {
    last = m;
    board.update(m);
    about();
    $('run').textContent = m.run ? 'Pause' : 'Run';
    $('time').textContent = time(m.seconds);
    $('speed').textContent = !m.run ? 'paused' : m.speed ? speed(m.speed * m.hz, m.hz) : 'measuring';
    $('clock').textContent = `${m.t.toLocaleString('en')} at ${mhz(m.hz)}`;
    for (const i of $('pulls').querySelectorAll('input')) i.checked = m.pull >> i.value & 1;
    for (const n in parts) if (m.parts[n]) PANELS[n].show(m.parts[n], m.text);
    [...$('engines').tBodies[0].rows].forEach((r, e) => {
      const s = m.engines[e];
      r.cells[3].textContent = m.loading ? 'loading' : s.trap ? 'trapped' : s.halted ? 'halted' : s.run ? `${s.waiting ? 'waits' : 'runs'} at ${s.pc}` : programs[e] ? 'stopped' : '';
      const go = $(`go${e}`), t = s.run ? 'Stop' : 'Start';
      if (go && go.textContent !== t) { go.textContent = t; go.setAttribute('aria-label', `${t} the program on E${e}`); }
    });
    talk.add(m.heard);
    waves.take(m);
    for (const c of m.notes) warn(c === 0x8c ? 'The host link lost a byte.' : `Engine ${c & 3} ${NOTICE[c & 0xfc] ?? `sent notice ${c}`}.`);
    if (m.fight) warn(`Two drivers on uio${[...Array(8).keys()].filter(i => m.fight >> i & 1).join(', uio')}: on a real board this can damage a part.`);
  }

  const look = () => waves.show(x.waves.lines.map(n => PINS.find(p => p.name === n).bit), x.waves.decoders);
  function save(text) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], { type: 'text/plain' }));
    a.download = 'cleo.vcd'; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  $('vcd').onclick = () => { const { a, b } = waves, both = a !== null && b !== null && a !== b; send({ vcd: both ? { from: Math.min(a, b), to: Math.max(a, b) } : {} }); };

  w.onerror = e => fail(`The simulator did not start: ${e.message || 'its worker could not be loaded'}`);
  w.onmessage = ({ data: m }) => {
    if (m.id) { const [ok, no] = asked.get(m.id); asked.delete(m.id); return m.error ? no(new Error(m.error)) : ok(m.answer); }
    if (m.error) return fail(`The simulator stopped: ${m.error}`);
    if (m.ready) { look(); send({ run: true }); return; }
    if (m.vcd) return save(m.vcd);
    if (m.nr === nr) show(m);      // else from before the last load: its text belongs to another example
  };

  for (const e of examples) $('example').add(new Option(e.title, e.id));
  for (const h of CLOCKS) $('hz').add(new Option(mhz(h), h));
  const pick = id => { open(id); history.replaceState(null, '', `#${x.id}`); send({ nr: ++nr, example: x, run: true }); look(); };
  $('example').onchange = () => pick($('example').value);
  addEventListener('hashchange', () => { if (location.hash.slice(1) !== x.id) pick(location.hash.slice(1)); });
  $('hz').onchange = () => {
    const h = +$('hz').value;
    send({ clock: h });
    warn(h === x.hz ? '' : `This program was assembled for ${mhz(x.hz)}: at ${mhz(h)} its times change with the clock.`);
  };
  $('run').onclick = () => send({ run: !last.run });
  $('step').onclick = $('tick').onclick = () => send({ step: 1 });
  $('step1000').onclick = () => send({ step: 1000 });
  $('change').onclick = () => send({ change: true });
  $('reset').onclick = () => { send({ reset: true }); table({}); said(''); warn('Reset: the chip has lost its programs, as on a real board. Load the example again, or add a program.'); };
  $('add').onclick = () => editor.open();
  $('load').onclick = () => { warn(''); said(''); table(x.engines); talk.clear(); $('term') && ($('term').textContent = ''); $('hz').value = x.hz; send({ nr: ++nr, clock: x.hz, load: true, run: true }); };
  document.addEventListener('visibilitychange', () => send({ hidden: document.hidden }));
  open(location.hash.slice(1));
  send({ begin: x });
}
if (!window.cleoOld) start().catch(e => fail(`The simulator did not start: ${e.message}`));
