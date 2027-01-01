// The board, our own drawing: eight switches, the chip, eight lights with a 7-segment display, eight two-way pins
const NS = 'http://www.w3.org/2000/svg';
const make = (tag, at, parent, text) => {
  const e = document.createElementNS(NS, tag);
  for (const k in at) e.setAttribute(k, at[k]);
  if (text !== undefined) e.textContent = text;
  parent?.append(e);
  return e;
};
// places for a wide screen and for a phone
const WIDE = { w: 790, h: 440, sw: 24, name: 78, from: 176, to: 246, cx: 278, cw: 170, gap: 10, cy: 98, ry: 52, dy: 34, led: 560, seg: 700, sy: 72, segw: 48, io: 90, iod: 76, ioy: 376 };
const SMALL = { w: 332, h: 440, sw: 4, name: 52, from: 104, to: 108, cx: 134, cw: 76, gap: 5, cy: 46, ry: 46, dy: 36, led: 252, seg: 152, sy: 256, segw: 34, io: 24, iod: 40.5, ioy: 390 };
const SEGMENTS = [[0, 0, 1, 0], [1, 0, 1, 1], [1, 1, 1, 2], [0, 2, 1, 2], [0, 1, 0, 2], [0, 0, 0, 1], [0, 1, 1, 1]];

export function drawBoard(box, { toggle, tell }) {
  const small = matchMedia('(max-width: 640px)');
  let parts, wires = {}, last, busy = 0;

  function draw() {
    const L = small.matches ? SMALL : WIDE, chipH = 180, cy = L.cy;
    box.textContent = '';
    const s = make('svg', { viewBox: `0 0 ${L.w} ${L.h}`, class: 'board', role: 'group', 'aria-label': 'Board' }, box);
    parts = { sw: [], led: [], seg: [], io: [], dir: [], name: [] };
    const head = (x, y, t, a = 'start') => make('text', { x, y, class: 'head', 'text-anchor': a }, s, t);
    head(L.sw, 26, 'ui_in');
    head(L.led - 8, 26, 'uo_out');
    head(L.io - 8, L.ioy - 32, small.matches ? 'uio, arrow: the chip drives' : 'uio: level, and an arrow while the chip drives the pin');
    const label = (x, y, pin, a = 'start', below = small.matches) => {
      make('text', { x, y, class: 'pin', 'text-anchor': a }, s, pin);
      parts.name.push([pin, make('text', { x: below ? x : x + 34, y: below ? y + 13 : y, class: 'wire', 'text-anchor': a }, s, '')]);
    };
    for (let i = 0; i < 8; i++) {
      const y = L.ry + i * L.dy + 11, c = cy + 20 + i * 20, r = L.cx + L.cw;
      make('path', { d: `M${L.from} ${y}H${L.to}L${L.cx - L.gap} ${c}H${L.cx}`, class: 'trace' }, s);
      make('path', { d: `M${r} ${c}h${L.gap}L${L.led - (small.matches ? 18 : 30)} ${y}H${L.led - 12}`, class: 'trace' }, s);
      const g = make('g', { class: 'switch', role: 'switch', tabindex: 0, 'data-pin': `ui${i}`, 'aria-label': `ui${i}`, 'aria-checked': false }, s);
      make('rect', { x: L.sw, y: y - 11, width: 42, height: 22, rx: 11 }, g);
      parts.sw.push([g, make('circle', { cx: L.sw + 11, cy: y, r: 8 }, g)]);
      const flip = e => { e.preventDefault(); if (!(busy >> i & 1)) toggle(i); };
      g.addEventListener('click', flip);
      g.addEventListener('keydown', e => { if (e.key === ' ' || e.key === 'Enter') flip(e); });
      label(L.name, y + 4, `ui${i}`);
      parts.led.push(make('circle', { cx: L.led, cy: y, r: 8, class: 'led', 'data-pin': `uo${i}` }, s));
      label(L.led + 15, y + 4, `uo${i}`);
      const x = L.io + i * L.iod;
      parts.io.push(make('circle', { cx: x, cy: L.ioy - 12, r: 8, class: 'led io', 'data-pin': `uio${i}` }, s));
      parts.dir.push(make('path', { d: `M${x - 6} ${L.ioy + 2}h12l-6 9z`, class: 'dir' }, s));
      label(x, L.ioy + 29, `uio${i}`, 'middle', true);
    }
    make('rect', { x: L.cx, y: cy, width: L.cw, height: chipH, rx: 8, class: 'chip' }, s);
    make('text', { x: L.cx + L.cw / 2, y: cy + chipH / 2 + 2, class: 'chipname', 'text-anchor': 'middle' }, s, 'Cleo');
    if (!small.matches) make('text', { x: L.cx + L.cw / 2, y: cy + chipH / 2 + 24, class: 'chipsub', 'text-anchor': 'middle' }, s, 'its own Verilog');
    const h = L.segw * 0.95, sy = L.sy;
    make('rect', { x: L.seg - 16, y: sy - 16, width: L.segw + 32 + 6, height: 2 * h + 32, rx: 6, class: 'case' }, s);
    for (const [a, b, c, d] of SEGMENTS) {
      const e = 3, x = a === c, [x0, x1] = [L.seg + a * L.segw, L.seg + c * L.segw], [y0, y1] = [sy + b * h, sy + d * h];
      parts.seg.push(make('path', { d: x ? `M${x0} ${y0 + e}V${y1 - e}` : `M${x0 + e} ${y0}H${x1 - e}`, class: 'seg' }, s));
    }
    parts.seg.push(make('circle', { cx: L.seg + L.segw + 9, cy: sy + 2 * h, r: 3, class: 'seg dot' }, s));
    const point = e => { const p = e.target.closest?.('[data-pin]')?.dataset.pin; if (p) tell(p); };
    s.addEventListener('pointerover', point);
    s.addEventListener('focusin', point);
    setWires(wires);
    if (last) update(last);
  }

  function setWires(w) {
    wires = w;
    for (const [pin, e] of parts.name) e.textContent = { ui3: 'host', uo4: 'host', uo5: 'host' }[pin] ?? w[pin] ?? '';
  }

  const glow = (e, d) => e.style.setProperty('--d', d <= 0 ? 0 : Math.max(.18, Math.sqrt(d)).toFixed(2));
  function update(m) {
    last = m;
    const at = b => m.run ? m.duty[b] : b < 24 ? m.levels >>> b & 1 : m.oe >> b - 24 & 1;
    busy = m.driven | 8;
    parts.sw.forEach(([g, knob], i) => {
      const own = busy >> i & 1, v = own ? m.levels >>> i & 1 : m.switches >> i & 1;
      g.setAttribute('aria-checked', v === 1);
      g.setAttribute('aria-disabled', own === 1);
      knob.style.transform = v ? 'translateX(20px)' : '';
    });
    for (let i = 0; i < 8; i++) {
      glow(parts.led[i], at(16 + i)); glow(parts.seg[i], at(16 + i)); glow(parts.io[i], at(8 + i)); glow(parts.dir[i], at(24 + i));
      parts.io[i].classList.toggle('fight', (m.fight >> i & 1) === 1);
    }
  }
  small.addEventListener('change', draw);
  draw();
  return { update, setWires };
}
