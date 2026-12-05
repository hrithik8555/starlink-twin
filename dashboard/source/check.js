const M = require('./model.js'); const P = require('./params.json'); const tests = require('./tests.json');
let worst = 0, worstName = '';
for (const t of tests) {
  const p = Object.assign({}, P, t.kw);
  const o = M.run(p);
  for (const k of ['S', 'A', 'quality', 'revenue', 'capex']) {
    const ref = t[k]; let mx = 0; for (const v of ref) mx = Math.max(mx, Math.abs(v));
    for (let i = 0; i < ref.length; i++) { const d = Math.abs(o[k][i] - ref[i]) / Math.max(mx, 1e-12); if (d > worst) { worst = d; worstName = `${t.name} / ${k} / step ${i}`; } }
    if (o[k].length !== ref.length) console.log('LENGTH MISMATCH', t.name, k, o[k].length, ref.length);
  }
}
console.log(`${tests.length} cases, largest deviation ${(worst * 100).toExponential(2)}% of range at ${worstName}`);
const t0 = Date.now(); for (let i = 0; i < 200; i++) M.run(Object.assign({}, P, {T: 96.125})); console.log(`speed: ${((Date.now() - t0) / 200).toFixed(2)} ms per run`);
