// The cards of the parts on the pins. Each: html(settings), wire(card, send), show(card, state)
const card = (id, title, pins, body) => `<section class="box part" id="part-${id}" aria-label="${title}">
  <div class="bar low"><h2>${title}</h2><span class="quiet">${pins}</span><label class="on"><input type="checkbox" id="${id}-on" checked> connected</label></div>${body}</section>`;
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
      e.textContent = `${s.errors} characters without a stop bit: baud rate or clock do not match the program.`;
    },
  },
  lm75: {
    html: o => card('lm75', 'I2C temperature sensor', `LM75 at 0x${o.addr.toString(16)}: SDA uio5, SCL uio6`, `
      <div class="bar low"><input id="temp" type="range" min="-55" max="125" step="0.5" value="25.5" aria-label="Temperature in °C"><output id="deg" class="big" for="temp"></output></div>
      <p id="lm75-says" class="quiet"></p>`),
    wire(send) { temp.oninput = () => { deg.textContent = `${(+temp.value).toFixed(1)} °C`; send({ temp: Math.round(temp.value * 1000) }); }; deg.textContent = `${(+temp.value).toFixed(1)} °C`; },
    show(s) { document.getElementById('lm75-says').textContent = `read ${s.reads.toLocaleString('en')} times, register pointer ${s.pointer}`; },
  },
};
