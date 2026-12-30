// AudioWorklet: laesst das Klangwerk (klang.wasm, Quellen in klang/) im Tonfaden laufen. Tabellen zu art, nr und sender: klang/klang.blood
class KlangWerk extends AudioWorkletProcessor {
  constructor(o) {
    super(); this.n = 0; this.kaputt = false; const { modul, mobil } = o.processorOptions;
    this.sicher(() => { const e = this.e = new WebAssembly.Instance(modul, { env: {} }).exports; e.__wasm_call_ctors?.(); this.h = e.k_init(sampleRate, mobil ? 1 : 0); if (!this.h) throw new Error('kein Speicher'); this.platz(128); });
    this.port.onmessage = ({ data: d }) => this.sicher(() => { const { e, h } = this; if (d[0] === 's') e.k_spiele(h, d[1], d[2] ?? 1, d[3] ?? 0); else if (d[0] === 'p') e.k_param(h, d[1], d[2]); else if (d[0] === 'P') { const w = d[1]; for (let i = 0; i < w.length; i++) e.k_param(h, i, w[i]); } else if (d[0] === 'r') e.k_radio(h, d[1]); });
  }
  /** Nach einem Fehler ist der Zustand im Modul unbrauchbar: einmal melden, danach Stille */
  sicher(f) { if (this.kaputt) return; try { f(); } catch (x) { this.kaputt = true; this.port.postMessage(['fehler', String(x?.message || x)]); } }
  platz(n) { const { e } = this; if (this.n) { e.blood_free(this.pl, this.n*4); e.blood_free(this.pr, this.n*4); } this.pl = e.blood_alloc(n*4, 16)>>>0; this.pr = e.blood_alloc(n*4, 16)>>>0; if (!this.pl || !this.pr) throw new Error('kein Speicher'); this.n = n; this.sicht(); }
  sicht() { const b = this.b = this.e.memory.buffer; this.l = new Float32Array(b, this.pl, this.n); this.r = new Float32Array(b, this.pr, this.n); }
  process(_, [aus]) {
    if (this.kaputt || !aus?.length) return true;
    this.sicher(() => { const n = aus[0].length; if (n !== this.n) this.platz(n); this.e.k_bild(this.h, this.pl, n, this.pr, n); if (this.b !== this.e.memory.buffer) this.sicht(); if (aus[1]) { aus[0].set(this.l); aus[1].set(this.r); } else for (let i = 0; i < n; i++) aus[0][i] = (this.l[i]+this.r[i])*.5; });
    return true;
  }
}
registerProcessor('cruiser-klang', KlangWerk);
