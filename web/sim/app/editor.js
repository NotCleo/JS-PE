// The editor: a program from the library, the template or a file; fit.py checks it against those on the chip, host/jspe.py loads it
import { $ } from './view.js';

async function get(url) {
  const r = await fetch(url).catch(() => null);
  if (!r?.ok) throw new Error(`${url} could not be loaded; choose the program again`);
  return r;
}

export class Editor {
  // ask(name, ...args) -> answer of py/editor.py; changed(answer): other programs are on the chip now
  constructor({ ask, changed, programs }) {
    Object.assign(this, { ask, changed, programs, turn: 0, picked: 0 });
    $('prog').onchange = () => this.pick($('prog').value);
    $('file').onchange = async e => { const f = e.target.files[0]; if (f) this.show(f.name.replace(/\.s$/, ''), await f.text()); e.target.value = ''; };
    $('save').onclick = () => {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([$('source').value], { type: 'text/plain' }));
      a.download = `${this.name}.s`; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    };
    for (const i of ['source', 'options']) $(i).oninput = () => this.later();
    $('where').onchange = () => this.check();
    $('start').onclick = () => this.load(true);
    $('put').onclick = () => this.load(false);
    $('close').onclick = () => { $('editor').hidden = true; $('add').focus(); };
  }

  lost(e) { this.turn++; this.ready(false); this.tell({ ok: false, problems: [{ kind: 'network', text: e.message }] }); }
  async open(engine) {
    $('editor').hidden = false;
    this.targets(engine);
    $('prog').focus();
    try { await this.fill(); } catch (e) { this.lost(e); }
  }
  async fill() {
    if (!this.library) {
      $('fit').textContent = 'The editor starts: it loads Python, once (about 7 MB).';
      const library = await (await get('library.json')).json();
      if (this.library) return;                       // opened twice while it was on its way
      this.library = library;
      $('prog').append(new Option('template: a working UART sender', ''));
      const g = document.createElement('optgroup');
      g.label = 'Programs of Cleo';
      for (const p of this.library.programs) g.append(new Option(`${p.name}: ${p.what}`, p.name));
      $('prog').append(g);
      const there = Object.values(this.programs()).map(p => p.program);
      await this.pick($('prog').value = ['pwm', 'meter', 'freq'].find(n => !there.includes(n)) ?? 'quad');
    } else await this.check();
  }
  targets(engine) {
    const p = this.programs(), w = $('where');
    w.textContent = '';
    w.add(new Option('beside the others, on a free engine', 'free'));
    for (const e in p) w.add(new Option(`in place of ${p[e].program} on E${e}`, e));
    w.add(new Option('alone: take all others off the chip', 'alone'));
    w.value = engine ?? 'free';
  }

  async pick(name) {
    const turn = ++this.picked;
    this.turn++; this.ready(false);
    try {
      const text = name ? await (await get(`programs/${name}.s`)).text() : this.library.template;
      if (turn !== this.picked) return false;         // another one was chosen while this one was on its way
      $('options').value = '';
      return this.show(name || 'mine', text);
    } catch (e) { if (turn === this.picked) this.lost(e); return false; }
  }
  show(name, text) { this.picked++; this.name = name; $('source').value = text; $('source').scrollTop = 0; return this.check(); }

  later() { clearTimeout(this.wait); this.turn++; this.ready(false); this.wait = setTimeout(() => this.check(), 400); }
  ready(on) { $('start').disabled = $('put').disabled = !on; }

  async check() {
    clearTimeout(this.wait);
    const turn = ++this.turn, w = $('where').value;
    this.ready(false);
    const q = { name: this.name, text: $('source').value, defs: $('options').value, engine: /\d/.test(w) ? +w : null, alone: w === 'alone' };
    let r;
    try { r = await this.ask('check', JSON.stringify(q)); } catch (e) { r = { ok: false, problems: [{ kind: 'error', text: e.message }] }; }
    if (turn !== this.turn) return false;
    this.tell(r);
    this.ready(r.ok);
    return r.ok;
  }

  tell(r) {
    const box = $('fit'), put = (tag, text, parent = box, cls) => { const e = document.createElement(tag); e.textContent = text; if (cls) e.className = cls; parent.append(e); return e; };
    box.textContent = '';
    $('listing').textContent = r.listing ?? '';
    $('listbox').hidden = !r.ok;
    if (!r.ok) {
      put('p', 'Does not fit', box, 'verdict bad');
      const ul = put('ul', '');
      for (const p of r.problems) {
        const li = put('li', `${p.kind}: ${p.text}`, ul);
        if (p.line) { const b = put('button', `Go to line ${p.line}`, li); b.type = 'button'; b.onclick = () => this.line(p.line); }
      }
      return;
    }
    put('p', r.keeps.length ? `Fits beside ${r.keeps.join(', ')}` : 'Fits', box, 'verdict good');
    const dl = put('dl', '');
    const row = (a, b) => { if (b) { put('dt', a, dl); put('dd', b, dl); } };
    row('Engine', r.engines.map(e => `E${e}`).join(', '));
    row('Words', `${r.words}${r.data ? `, data ${r.data}` : ''}`);
    row('Pins', r.pads.join(', '));
    row('Options', r.moved.join(' '));
    row('Notes', r.notes.join(' '));
    if (!r.deadlines.length) { row('.deadline', 'none in this program'); return; }
    const t = put('table', ''), head = put('tr', '', put('thead', '', t));
    for (const h of ['.deadline in line', 'allowed', 'worst case', 'left']) put('th', h, head).scope = 'col';
    const body = put('tbody', '', t);
    for (const d of r.deadlines) { const tr = put('tr', '', body); for (const v of [d.line, `${d.limit} clocks`, d.worst, d.limit - d.worst]) put('td', v, tr); }
  }

  line(n) {
    const t = $('source'), rows = t.value.split('\n'), from = rows.slice(0, n - 1).join('\n').length + (n > 1 ? 1 : 0);
    t.focus();
    t.setSelectionRange(from, from + rows[n - 1].length);
    t.scrollTop = (n - 4) * parseFloat(getComputedStyle(t).lineHeight);
  }

  async load(run) {
    if (!await this.check()) return;
    this.ready(false);
    try {
      const r = await this.ask('load', run);
      this.changed(r, `${this.name} is loaded${run ? ' and runs' : '; Start lets it run'}.`);
      const e = Object.keys(r.engines).find(e => r.touched.includes(+e));
      this.targets(e);
      this.check();
    } catch (e) { this.tell({ ok: false, problems: [{ kind: 'load', text: e.message }] }); }
  }
}
