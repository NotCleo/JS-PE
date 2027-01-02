import { $, time, speed, rate, padTable } from './view.js';

const fail = text => { $('error').textContent = text; $('error').hidden = false; $('app').hidden = true; };

async function start() {
  const info = await (await fetch('build.json')).json();
  if (!info.recordings.length) return fail('This build has no recordings. Make them with: ./cleo.sh sim-check');
  const w = new Worker(new URL('check-worker.js', import.meta.url), { type: 'module' }), pads = padTable($('pads'));
  let run = false;
  w.onerror = e => fail(`The simulator did not start: ${e.message || 'its worker could not be loaded'}`);
  w.onmessage = ({ data: m }) => {
    if (m.error) return fail(`The simulator stopped: ${m.error}`);
    if (m.done) {
      $('result').textContent = `${m.clocks.toLocaleString('en')} clocks replayed, ${m.bad ? `${m.bad.toLocaleString('en')} clock edges with other pads` : 'every pad equal'}; ${rate(m.rate)}, ${speed(m.rate, m.hz)}.`;
      $('speed').textContent = speed(m.rate, m.hz);
      return;
    }
    run = m.run;
    $('run').textContent = run ? 'Pause' : 'Run';
    $('bar').value = m.at / m.clocks;
    $('time').textContent = time(m.at / m.hz);
    $('speed').textContent = speed(m.rate, m.hz);
    $('clock').textContent = `${m.at.toLocaleString('en')} of ${m.clocks.toLocaleString('en')}`;
    $('bad').textContent = m.bad ? `${m.bad.toLocaleString('en')} edges, from clock ${m.first.toLocaleString('en')}` : 'none';
    $('bad').className = m.bad ? 'wrong' : 'ok';
    pads(m.pads);
  };
  for (const r of info.recordings) $('rec').add(new Option(r.what, r.name));
  const send = m => { $('result').textContent = ''; w.postMessage(m); }, open = () => send({ open: new URL(`rec/${$('rec').value}.rec`, location.href).href });
  $('rec').onchange = open;
  $('plant').onchange = () => send({ plant: $('plant').value });
  $('run').onclick = () => send({ run: !run });
  $('step').onclick = () => send({ step: 1 });
  $('step100').onclick = () => send({ step: 100 });
  $('restart').onclick = () => send({ restart: true });
  open();
}
if (!window.cleoOld) start().catch(e => fail(`The simulator did not start: ${e.message}`));
