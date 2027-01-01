import { CODES } from './parts/keyboard.js';

// The cards of the parts on the pins. Each: html(settings), wire(card, send), show(card, state)
const card = (id, title, pins, body) => `<section class="box part" id="part-${id}" aria-label="${title}">
  <div class="bar low"><h2>${title}</h2><span class="quiet">${pins}</span><label class="on"><input type="checkbox" id="${id}-on" checked> connected</label></div>${body}</section>`;
const at = id => document.getElementById(id);
const many = (n, what) => `${n.toLocaleString('en')} ${what}${n === 1 ? '' : 's'}`;
const slider = n => `
      <div class="bar low"><input id="${n}-temp" type="range" min="-55" max="125" step="0.5" value="25.5" aria-label="Temperature in °C"><output id="${n}-deg" class="big" for="${n}-temp"></output></div>
      <p id="${n}-says" class="quiet"></p>`;
function slide(n, send) {
  const i = at(`${n}-temp`), say = () => { at(`${n}-deg`).textContent = `${(+i.value).toFixed(1)} °C`; };
  i.oninput = () => { say(); send({ temp: [n, Math.round(i.value * 1000)] }); };
  say();
}
const keys = (codes, text) => [...text].map((t, i) => [codes[i], t]);
const ROWS = [
  [...keys([...'1234567890'].map(d => `Digit${d}`).concat('Minus', 'Equal'), '1234567890-='), ['Backspace', '⌫', 2]],
  [...keys([...'QWERTYUIOP'].map(c => `Key${c}`).concat('BracketLeft', 'BracketRight', 'Backslash'), 'QWERTYUIOP[]\\')],
  [['CapsLock', 'Caps', 1.6], ...keys([...'ASDFGHJKL'].map(c => `Key${c}`).concat('Semicolon', 'Quote'), "ASDFGHJKL;'"), ['Enter', 'Enter', 2]],
  [['ShiftLeft', 'Shift', 2.2], ...keys([...'ZXCVBNM'].map(c => `Key${c}`).concat('Comma', 'Period', 'Slash'), 'ZXCVBNM,./'), ['ArrowLeft', '←'], ['ArrowRight', '→']],
  [['Space', 'Space']],
];
const BAUDS = [9600, 115200, 500000, 1000000];

export const PANELS = {
  uart: {
    html: o => card('uart', 'UART terminal', 'sends to ui7, listens to uo0', `
      <pre id="term" class="term" tabindex="0" role="log" aria-live="off" aria-label="Received text"></pre>
      <form id="say" class="bar low"><input id="line" type="text" aria-label="Text to send" placeholder="type, then Enter" autocomplete="off" spellcheck="false" maxlength="400"><button type="submit">Send</button>
      <label>Baud <select id="baud">${BAUDS.map(b => `<option${b === o.baud ? ' selected' : ''}>${b}</option>`).join('')}</select></label></form>
      <p id="uart-err" class="wrong" hidden></p>`),
    wire(send) {
      say.onsubmit = e => { e.preventDefault(); send({ type: line.value + '\r\n' }); line.value = ''; };
      baud.onchange = () => send({ baud: +baud.value });
    },
    show(s, text) {
      if (text) {
        const end = term.scrollTop + term.clientHeight > term.scrollHeight - 30;
        term.textContent = (term.textContent + text.replace(/\r\n?|\n/g, m => m === '\r' ? '' : '\n')).slice(-6000);
        if (end) term.scrollTop = term.scrollHeight;
      }
      const e = document.getElementById('uart-err');
      e.hidden = !s.errors;
      e.textContent = `${many(s.errors, 'character')} without a stop bit: baud rate or clock do not match the program.`;
    },
  },
  lm75: {
    html: o => card('lm75', 'I2C temperature sensor', `LM75 at 0x${o.addr.toString(16)}: SDA uio5, SCL uio6`, slider('lm75')),
    wire: send => slide('lm75', send),
    show(s) { at('lm75-says').textContent = `read ${many(s.reads, 'time')}, register pointer ${s.pointer}`; },
  },
  flash: {
    html: () => card('flash', 'SPI flash', '64 KB: CS uio0, MOSI uio1, MISO uio2, SCK uio3', `
      <pre id="flash-mem" class="term small" tabindex="0" aria-label="The page written last"></pre><p id="flash-says" class="quiet"></p>`),
    wire() {},
    show(s) {
      const hex = (v, n) => v.toString(16).padStart(n, '0'), rows = [];
      if (s.at !== null) for (let k = 0; k < 64; k += 8) {
        const r = s.page.slice(k, k + 8);
        rows.push(`${hex(s.at + k, 4)}  ${r.map(b => hex(b, 2)).join(' ')}  ${r.map(b => b > 31 && b < 127 ? String.fromCharCode(b) : '.').join('')}`);
      }
      const t = rows.join('\n') || 'nothing written yet', n = c => s.count[c] ?? 0;
      if (at('flash-mem').textContent !== t) at('flash-mem').textContent = t;
      at('flash-says').textContent = `${s.busy ? 'busy' : 'ready'}; reads: ${n(3)}, pages written: ${n(2)}, sectors erased: ${n(0x20)} (2 ms each, longer on a real part)`;
    },
  },
  keyboard: {
    html: () => card('keyboard', 'PS/2 keyboard', 'DATA uio5, CLK uio6', `
      <div id="keys" class="keys" tabindex="0" role="application" aria-label="Keyboard. Type while this has the focus; Tab leaves it.">${ROWS.map(r => `<div>${r.map(([c, t, w]) => `<button type="button" tabindex="-1" data-key="${c}" style="flex-grow:${w ?? 1}">${t}</button>`).join('')}</div>`).join('')}</div>
      <p class="quiet"><span id="caps" class="lamp"></span> <span id="keyboard-says"></span></p>`),
    wire(send) {
      const k = at('keys'), held = new Set(), press = (c, down) => {
        if (!(c in CODES) || held.has(c) === down) return;
        if (down) held.add(c); else held.delete(c);
        k.querySelector(`[data-key="${c}"]`)?.classList.toggle('down', down);
        send({ key: [c, down] });
      };
      k.onkeydown = e => { if (e.code === 'Tab' || e.ctrlKey && e.code !== 'ControlLeft' || e.metaKey || !(e.code in CODES)) return; e.preventDefault(); press(e.code, true); };
      k.onkeyup = e => press(e.code, false);
      k.onblur = () => [...held].forEach(c => press(c, false));
      k.onpointerdown = e => {
        const c = e.target.dataset.key;
        if (!c) return;
        e.preventDefault(); k.focus({ preventScroll: true });
        if (c.startsWith('Shift')) return press(c, !held.has(c));          // stays down until the next key or press
        press(c, true);
        addEventListener('pointerup', () => { press(c, false); press('ShiftLeft', false); }, { once: true });
      };
    },
    show(s) { at('caps').classList.toggle('lit', (s.leds & 4) > 0); at('keyboard-says').textContent = `Caps Lock; ${many(s.sent, 'byte')} sent, ${s.got} received`; },
  },
  cleo2: {
    html: () => card('cleo2', 'Second Cleo', 'SDA uio5, SCL uio6, its own host', `${slider('cleo2')}`),
    wire: send => slide('cleo2', send),
    show(s) { const e = s.engine; at('cleo2-says').textContent = `plays the sensor at 0x48 with i2c_regs on its E0: ${s.loading ? 'loading' : e.run ? `${e.waiting ? 'waits' : 'runs'} at ${e.pc}` : 'stopped'}`; },
  },
};
export const TITLES = { uart: 'UART terminal', lm75: 'I2C temperature sensor', flash: 'SPI flash', keyboard: 'PS/2 keyboard', cleo2: 'Second Cleo as I2C sensor' };
