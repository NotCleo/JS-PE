// host/jspe.py, the assembler and scripts/fit.py in the page: loads Pyodide from this site when it is first needed
export class Python {
  constructor(bench, base = import.meta.url, read = async u => new Uint8Array(await (await fetch(u)).arrayBuffer())) { Object.assign(this, { bench, base, read }); }

  async start() {
    const { loadPyodide } = await import(new URL('pyodide/pyodide.mjs', this.base));
    const where = new URL('pyodide/', this.base);
    const py = await loadPyodide({ indexURL: where.protocol === 'file:' ? where.pathname : where.href });
    py.unpackArchive(await this.read(new URL('sources.zip', this.base)), 'zip', { extractDir: '/cleo' });
    py.runPython("import sys; sys.path.insert(0, '/cleo/simulator/py'); import editor");
    const Desk = py.globals.get('editor') ?? py.pyimport('editor');
    this.desk = Desk.Desk(this.bridge());
    return this;
  }

  bridge() {
    const b = this.bench, hex = s => (s.match(/../g) ?? []).map(h => parseInt(h, 16));
    return {
      cmd: s => b.host.command(hex(s)),
      idle: () => { if (!b.host.sent) b.world.run(160); return b.host.sent; },
      read: () => { b.world.run(320); return b.host.taken(); },
      ticks: () => b.world.t / 5000,       // its time limits are in clocks here: 200 "ms" = one million
    };
  }

  // one command of the page -> its answer as an object; host/jspe.py gets every byte from the chip meanwhile
  call(name, ...args) {
    const b = this.bench;
    while (b.loading) b.world.run(1000);
    if (this.known !== b.known) { this.known = b.known; this.desk.reset(JSON.stringify(b.known)); }   // another example, or a reset
    this.desk.clock(b.world.hz);
    const { host } = b;
    host.tap(true);
    try { return JSON.parse(this.desk[name](...args)); } finally { host.tap(false); }
  }
}
