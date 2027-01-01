// The waveforms: levels of the chosen lines, decoded rows, two cursors. The worker keeps the recording and sends what the picture needs.
import { $, time } from './view.js';
import { DECODERS, PINS } from './decode.js';

const ROW = 30, TOP = 22, NAMES = 92;
const css = n => getComputedStyle($('waves')).getPropertyValue(n).trim();

export class Waves {
  constructor(send) {
    this.send = send;
    Object.assign(this, { on: true, live: true, span: 50000, to: 0, now: 0, hz: 50e6, a: null, b: null, bits: [], decoders: [], data: null, row: 0 });
    const c = $('waves'), at = e => this.clock(e.offsetX);
    c.addEventListener('wheel', e => { if (!e.ctrlKey && Math.abs(e.deltaY) < Math.abs(e.deltaX)) return; e.preventDefault(); this.zoom(e.deltaY > 0 ? 1.25 : .8, at(e)); }, { passive: false });
    let down = null;
    c.addEventListener('pointerdown', e => { down = { x: e.offsetX, to: this.to, moved: false }; c.setPointerCapture(e.pointerId); });
    c.addEventListener('pointermove', e => {
      if (!down) return;
      if (Math.abs(e.offsetX - down.x) > 4) down.moved = true;
      if (down.moved) this.move(down.to - (e.offsetX - down.x) * this.span / this.width);
    });
    c.addEventListener('pointerup', e => {
      if (down && !down.moved) { this.row = Math.max(0, Math.min(this.bits.length - 1, Math.floor((e.offsetY - TOP) / ROW))); this.cursor(e.shiftKey ? 'b' : 'a', at(e)); }
      down = null;
    });
    c.addEventListener('keydown', e => {
      const k = { ArrowLeft: () => this.move(this.to - this.span / 8), ArrowRight: () => this.move(this.to + this.span / 8), '+': () => this.zoom(.5), '=': () => this.zoom(.5), '-': () => this.zoom(2),
        a: () => this.cursor('a', this.middle), b: () => this.cursor('b', this.middle), Home: () => this.follow(),
        ArrowUp: () => this.pick(-1), ArrowDown: () => this.pick(1), n: () => this.edge(1), p: () => this.edge(-1) }[e.key];
      if (k && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); k(); }
    });
    $('zoomin').onclick = () => this.zoom(.5);
    $('zoomout').onclick = () => this.zoom(2);
    $('live').onclick = () => this.follow();
    $('seta').onclick = () => this.cursor('a', this.middle);
    $('setb').onclick = () => this.cursor('b', this.middle);
    $('next').onclick = () => this.edge(1);
    $('prev').onclick = () => this.edge(-1);
    $('fast').onchange = () => { this.on = !$('fast').checked; $('wavebox').hidden = !this.on; this.send({ fast: !this.on }); this.ask(); };
    new MutationObserver(() => this.draw()).observe(document.documentElement, { attributes: true });   // light or dark
    new ResizeObserver(() => { this.ask(); this.draw(); }).observe(c.parentElement);

    $('lines').innerHTML = PINS.map(p => `<label><input type="checkbox" value="${p.bit}"> ${p.name}</label>`).join('');
    $('lines').onchange = () => { this.bits = [...$('lines').querySelectorAll(':checked')].map(i => +i.value); this.ask(); };
    $('kind').innerHTML = Object.entries(DECODERS).map(([k, d]) => `<option value="${k}">${d.title}</option>`).join('');
    $('kind').onchange = () => this.form();
    $('decode').onsubmit = e => {
      e.preventDefault();
      const k = $('kind').value, o = { kind: k };
      for (const i of $('decopts').querySelectorAll('select, input')) o[i.name] = i.tagName === 'INPUT' ? +i.value : i.value;
      this.decoders = this.decoders.filter(d => JSON.stringify(d) !== JSON.stringify(o)).concat(o);
      this.changed();
    };
    this.form();
  }

  form() {
    const d = DECODERS[$('kind').value], list = s => PINS.map(p => `<option${p.name === s ? ' selected' : ''}>${p.name}</option>`).join('');
    $('decopts').innerHTML = Object.entries(d.pins).map(([n, s]) => `<label>${n === 'pin' ? 'pin' : n.toUpperCase()} <select name="${n}">${list(s)}</select></label>`).join('')
      + Object.entries(d.more ?? {}).map(([n, v]) => `<label>${n} <input name="${n}" type="number" value="${v}" min="0" step="any"></label>`).join('');
  }

  // what an example shows at first
  show(bits, decoders) {
    Object.assign(this, { bits, decoders, a: null, b: null, live: true, span: 50000, data: null, row: 0 });
    this.changed();
  }
  changed() {
    for (const i of $('lines').querySelectorAll('input')) i.checked = this.bits.includes(+i.value);
    $('decoders').innerHTML = this.decoders.map((d, k) => `<button type="button" data-k="${k}" aria-label="Remove the decoder ${DECODERS[d.kind].title}">${DECODERS[d.kind].title} ${Object.keys(DECODERS[d.kind].pins).map(n => d[n]).join(' ')} ×</button>`).join('');
    for (const b of $('decoders').children) b.onclick = () => { this.decoders.splice(+b.dataset.k, 1); this.changed(); };
    this.send({ decoders: this.decoders });
    this.ask();
  }

  get width() { return Math.max(50, $('waves').clientWidth - NAMES); }
  get from() { return this.to - this.span; }
  get middle() { return Math.round((Math.max(0, this.from) + Math.min(this.to, this.now)) / 2); }   // of the recorded part
  clock(x) { return Math.max(0, Math.round(this.from + Math.max(0, x - NAMES) / this.width * this.span)); }
  ask() { this.send({ view: this.on ? { live: this.live, to: this.to, span: this.span, px: Math.ceil(this.width), bits: this.bits } : null }); }
  zoom(f, at) {
    const span = Math.max(20, Math.min(2e8, this.span * f));
    if (at === undefined) at = this.live ? this.to : this.middle;
    if (!this.live) this.to = at + (this.to - at) * span / this.span;
    this.span = span;
    this.ask(); this.draw();
  }
  move(to) { this.live = false; this.to = Math.max(this.span / 2, Math.min(to, this.now + this.span / 2)); this.ask(); this.draw(); }
  follow() { this.live = true; this.to = this.now; this.ask(); this.draw(); }
  cursor(n, t) { this[n] = t; this.live = this.live && t > this.from; this.draw(); }
  pick(d) { this.row = Math.max(0, Math.min(this.bits.length - 1, this.row + d)); this.draw(); }
  edge(step) { if (this.bits.length) this.send({ edge: [this.a ?? this.middle, this.bits[this.row], step] }); }
  found(t) {   // the edge that was asked for
    if (t === null) return;
    this.a = t;
    if (t < this.from || t > this.to) this.move(t + this.span / 2); else this.draw();
  }

  take(m) {
    this.now = m.t; this.hz = m.hz;
    if (m.edge !== undefined) this.found(m.edge);
    if (!m.wave) return;
    this.data = m.wave;
    if (this.live) this.to = m.wave.to;
    this.draw();
  }

  draw() {
    const c = $('waves'), d = this.data;
    if (!this.on || !d || !c.clientWidth) return;
    const rows = this.bits.length + d.rows.length, h = TOP + ROW * rows + 6, w = c.clientWidth, r = devicePixelRatio || 1;
    c.style.height = `${h}px`;
    if (c.width !== Math.round(w * r) || c.height !== Math.round(h * r)) { c.width = Math.round(w * r); c.height = Math.round(h * r); }
    const g = c.getContext('2d'), col = { text: css('--text'), muted: css('--muted'), line: css('--line'), accent: css('--accent'), on: css('--on'), good: css('--good'), tint: css('--tint'), bg: css('--bg') };
    const x = t => NAMES + (t - this.from) / this.span * this.width, clip = t => Math.max(NAMES, Math.min(w, x(t)));
    g.setTransform(r, 0, 0, r, 0, 0);
    g.clearRect(0, 0, w, h);
    g.font = '12px "Plex Sans", system-ui, sans-serif'; g.textBaseline = 'middle'; g.lineWidth = 1;
    // time scale
    const raw = this.span / this.hz / (this.width / 110), e = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 5, 10].find(k => k * e >= raw) * e;
    g.fillStyle = col.muted; g.strokeStyle = col.line;
    for (let k = Math.ceil(Math.max(0, this.from) / this.hz / step); k * step * this.hz <= this.to; k++) {
      const p = Math.round(x(k * step * this.hz)) + .5;
      g.beginPath(); g.moveTo(p, TOP - 6); g.lineTo(p, h); g.stroke();
      if (p < w - 60) g.fillText(tick(k * step, step), p + 4, 9);
    }
    // levels
    this.bits.forEach((b, i) => {
      const y = TOP + i * ROW, hi = y + 6, lo = y + ROW - 7, p = d.lines[i] ?? [];
      if (i === this.row) { g.fillStyle = col.tint; g.fillRect(0, y + 2, NAMES - 8, ROW - 4); }
      g.fillStyle = col.text; g.fillText(PINS[b].name, 6, y + ROW / 2);
      if (this.names?.[PINS[b].name]) { g.fillStyle = col.muted; g.fillText(this.names[PINS[b].name], 40, y + ROW / 2, NAMES - 50); }
      g.strokeStyle = g.fillStyle = b > 15 ? col.on : b > 7 ? col.good : col.accent;
      g.lineWidth = 1.4; g.beginPath();
      let last = null;
      for (let k = 0; k < p.length; k += 2) {
        const x0 = clip(p[k]), x1 = clip(k + 2 < p.length ? p[k + 2] : Math.min(d.now, this.to)), v = p[k + 1];
        if (x1 < NAMES || x0 > w) continue;
        if (v === 2) { g.fillRect(x0, hi, Math.max(1, x1 - x0), lo - hi); last = null; continue; }
        const q = v ? hi : lo;
        if (last === null) g.moveTo(x0, q); else { g.lineTo(x0, last); g.lineTo(x0, q); }
        g.lineTo(x1, q); last = q;
      }
      g.stroke();
    });
    // decoded rows
    g.lineWidth = 1;
    d.rows.forEach((row, i) => {
      const y = TOP + (this.bits.length + i) * ROW;
      g.fillStyle = col.text; g.fillText(row.label, 6, y + ROW / 2, NAMES - 12);
      for (const [a, b, s] of row.items) {
        const x0 = clip(a), x1 = clip(b);
        if (x1 <= NAMES || x0 >= w) continue;
        g.fillStyle = col.tint; g.strokeStyle = col.accent;
        g.fillRect(x0, y + 5, Math.max(1, x1 - x0), ROW - 10); g.strokeRect(x0 + .5, y + 5.5, Math.max(1, x1 - x0 - 1), ROW - 11);
        const [long, short] = s.split('|'), t = [long, short ?? long].find(q => g.measureText(q).width < x1 - x0 - 2);
        if (t) { g.fillStyle = col.text; g.fillText(t, x0 + Math.min(4, (x1 - x0 - g.measureText(t).width) / 2), y + ROW / 2); }
      }
    });
    for (const n of ['a', 'b']) {
      const t = this[n];
      if (t === null || t < this.from || t > this.to) continue;
      const p = Math.round(x(t)) + .5;
      g.strokeStyle = g.fillStyle = col.text; g.setLineDash(n === 'a' ? [] : [5, 4]); g.beginPath(); g.moveTo(p, 14); g.lineTo(p, h); g.stroke(); g.setLineDash([]);
      g.fillRect(p - 7, 2, 14, 14); g.fillStyle = col.bg; g.fillText(n.toUpperCase(), p - 4, 9.5);
    }
    this.say();
  }
  say() {
    const { a, b, hz } = this, t = v => time(v / hz);
    const s = [`${t(this.span)} wide`];
    if (a !== null) s.push(`A ${t(a)}`);
    if (b !== null) s.push(`B ${t(b)}`);
    if (a !== null && b !== null && a !== b) { const n = Math.abs(b - a), f = hz / n; s.push(`B − A ${t(n)}, ${n.toLocaleString('en')} clocks, ${f >= 1e6 ? `${(f / 1e6).toFixed(3)} MHz` : f >= 1e3 ? `${(f / 1e3).toFixed(3)} kHz` : `${f.toFixed(3)} Hz`}`); }
    const text = s.join('   ');
    if ($('cursors').textContent !== text) $('cursors').textContent = text;
  }
}

function tick(s, step) {
  const [u, k] = s === 0 ? ['', 1] : step >= .1 ? ['s', 1] : step >= 1e-4 ? ['ms', 1e3] : step >= 1e-7 ? ['µs', 1e6] : ['ns', 1e9];
  return `${+(s * k).toFixed(Math.max(0, Math.ceil(-Math.log10(step * k))))}\u00a0${u}`;
}
