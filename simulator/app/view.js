// What every page of the simulator writes the same way: simulated time, speed, pads
export const $ = id => document.getElementById(id);

export function time(seconds) {
  const [u, k] = seconds >= 1 ? ['s', 1] : seconds >= 1e-3 ? ['ms', 1e3] : ['µs', 1e6];
  return `${(seconds * k).toFixed(3)}\u00a0${u}`;
}

// clocks per second against the chip's clock: "1/60 of real time"
export function speed(rate, hz) {
  if (!rate) return 'stopped';
  const r = hz / rate;
  return r <= 1.05 ? 'real time' : `1/${r < 10 ? r.toFixed(1) : Math.round(r)} of real time`;
}
export const rate = r => r ? `${(r / 1e6).toFixed(2)} million clocks a second` : '';

export const PADS = ['uo_out', 'uio_out', 'uio_oe'];
export function padTable(table) {
  table.innerHTML = `<thead><tr><th></th>${[7, 6, 5, 4, 3, 2, 1, 0].map(b => `<th scope="col">${b}</th>`).join('')}</tr></thead><tbody>`
    + PADS.map(n => `<tr><th scope="row">${n}</th>${'<td>0</td>'.repeat(8)}</tr>`).join('') + '</tbody>';
  const cells = [...table.querySelectorAll('td')];
  let last = 0;
  return pads => {
    for (let d = pads ^ last, i = 0; d; d >>>= 1, i++) if (d & 1) {
      const c = cells[(i >> 3) * 8 + 7 - (i & 7)], v = pads >>> i & 1;
      c.textContent = v; c.className = v ? 'hi' : '';
    }
    last = pads;
  };
}
