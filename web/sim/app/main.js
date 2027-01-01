import { $, time, speed } from './view.js';
import { drawBoard } from './board.js';
import { PANELS } from './panels.js';

const CLOCKS = [50e6, 48e6, 40e6, 10e6, 1e6, 100e3, 10e3];
const mhz = h => h >= 1e6 ? `${h / 1e6} MHz` : `${h / 1e3} kHz`;
const NOTICE = { 0x80: 'overran: the host gave bytes too late or took them too late', 0x84: 'stopped itself with halt', 0x88: 'met an undefined instruction' };
const fail = text => { $('error').textContent = text; $('error').hidden = false; $('app').hidden = true; };

async function start() {
  const examples = await (await fetch('examples.json')).json();
  const w = new Worker(new URL('worker.js', import.meta.url), { type: 'module' });
  const send = m => w.postMessage(m);
  let x, last, pin = null;

  const board = drawBoard($('board'), {
    toggle: i => send({ switch: [i, last && !(last.switches >> i & 1)] }),
    tell: p => { pin = p; about(); },
  });

  function open(id) {
    x = examples.find(e => e.id === id) ?? examples[0];
    $('example').value = x.id;
    $('about').textContent = x.text;
    $('hz').value = x.hz;
    board.setWires(x.wires);
    $('parts').innerHTML = Object.entries(x.parts).map(([n, o]) => PANELS[n].html(o)).join('');
    for (const n in x.parts) {
      PANELS[n].wire(send);
      $(`${n}-on`).onchange = e => send({ connect: [n, e.target.checked] });
    }
    $('engines').tBodies[0].innerHTML = [0, 1, 2, 3].map(e => {
      const p = x.engines[e];
      return `<tr><th scope="row">E${e}</th><td>${p ? `<code>${p.program}</code>` : '<span class="quiet">empty</span>'}</td><td>${p ? `${p.words[0]} to ${p.words[1]}` : ''}</td><td></td></tr>`;
    }).join('');
    warn('');
  }

  const warn = t => { $('warn').textContent = t; $('warn').hidden = !t; };

  function about() {
    if (!pin || !last) return;
    const n = +pin.at(-1), b = (pin.startsWith('uio') ? 8 : pin.startsWith('uo') ? 16 : 0) + n, v = last.levels >>> b & 1;
    const on = { ui3: 'from the host', uo4: 'to the host', uo5: 'to the host, low when it may send' }[pin] ?? x.wires[pin];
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
    for (const n in x.parts) if (m.parts[n]) PANELS[n].show(m.parts[n], m.text);
    [...$('engines').tBodies[0].rows].forEach((r, e) => {
      const s = m.engines[e];
      r.cells[3].textContent = m.loading ? 'loading' : s.trap ? 'trapped' : s.halted ? 'halted' : s.run ? `${s.waiting ? 'waits' : 'runs'} at ${s.pc}` : x.engines[e] ? 'stopped' : '';
    });
    for (const c of m.notes) warn(c === 0x8c ? 'The host link lost a byte.' : `Engine ${c & 3} ${NOTICE[c & 0xfc] ?? `sent notice ${c}`}.`);
    if (m.fight) warn(`Two drivers on uio${[...Array(8).keys()].filter(i => m.fight >> i & 1).join(', uio')}: on a real board this can damage a part.`);
  }

  w.onerror = e => fail(`The simulator did not start: ${e.message || 'its worker could not be loaded'}`);
  w.onmessage = ({ data: m }) => {
    if (m.error) return fail(`The simulator stopped: ${m.error}`);
    if (m.ready) { send({ run: true }); return; }
    show(m);
  };

  for (const e of examples) $('example').add(new Option(e.title, e.id));
  for (const h of CLOCKS) $('hz').add(new Option(mhz(h), h));
  const pick = id => { open(id); history.replaceState(null, '', `#${x.id}`); send({ example: x, run: true }); };
  $('example').onchange = () => pick($('example').value);
  $('hz').onchange = () => {
    const h = +$('hz').value;
    send({ clock: h });
    warn(h === x.hz ? '' : `This program was assembled for ${mhz(x.hz)}: at ${mhz(h)} its times change with the clock.`);
  };
  $('run').onclick = () => send({ run: !last.run });
  $('step').onclick = $('tick').onclick = () => send({ step: 1 });
  $('step1000').onclick = () => send({ step: 1000 });
  $('change').onclick = () => send({ change: true });
  $('reset').onclick = () => { send({ reset: true }); warn('Reset: every engine has stopped, as on a real board. Load again starts the program.'); };
  $('load').onclick = () => { warn(''); $('term') && ($('term').textContent = ''); $('hz').value = x.hz; send({ clock: x.hz, load: true, run: true }); };
  document.addEventListener('visibilitychange', () => send({ hidden: document.hidden }));
  open(location.hash.slice(1));
  send({ begin: x });
}
if (!window.cleoOld) start().catch(e => fail(`The simulator did not start: ${e.message}`));
