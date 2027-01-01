// The host's bytes to and from a program, in the engines card
import { $ } from './view.js';

const hex = b => b.toString(16).padStart(2, '0');

export class Talk {
  constructor(send) {
    this.got = {};
    $('talk').onsubmit = e => {
      e.preventDefault();
      const s = $('bytes').value, t = $('as').value;
      const b = t === 'text' ? [...new TextEncoder().encode(s)] : (s.replace(/0x|,/g, ' ').trim().split(/\s+/).filter(Boolean)).map(x => parseInt(x, 16));
      const bad = b.some(x => !(x >= 0 && x < 256));
      $('bytes').setCustomValidity(bad ? 'Write bytes as two hex digits with spaces, for example e8 03' : '');
      if (bad) { $('bytes').reportValidity(); return; }
      send({ send: [+$('to').value, b] });
    };
    $('bytes').oninput = () => $('bytes').setCustomValidity('');
  }
  clear() { this.got = {}; $('heard').textContent = ''; }
  add(list) {
    if (!list.length) return;
    for (const [e, b] of list) (this.got[e] ??= []).push(b);
    $('heard').textContent = Object.keys(this.got).sort().map(e => {
      const g = this.got[e] = this.got[e].slice(-48), text = g.map(b => b > 31 && b < 127 ? String.fromCharCode(b) : '.').join('');
      return `E${e}: ${g.map(hex).join(' ')}   ${text}`;
    }).join('\n');
  }
}
