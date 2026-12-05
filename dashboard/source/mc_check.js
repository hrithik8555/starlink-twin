const M = require('./model.js'); const P = require('./params.json'); const prof = require('./profile.json');
const r = M.makeRng(1); const K = [];
for (let i = 0; i < 1000; i++) { const d = M.draw(r, prof); K.push(M.kpis(M.run(Object.assign({}, P, d, {T: 96.125})))); }
const med = a => { const s = a.slice().sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
const pct = (a, q) => { const s = a.slice().sort((x, y) => x - y); return s[Math.floor(q * (s.length - 1))]; };
console.log('JS 1000 draws: subs median', med(K.map(k => k.subs)).toFixed(2), 'p5', pct(K.map(k => k.subs), .05).toFixed(2), 'p95', pct(K.map(k => k.subs), .95).toFixed(2));
console.log('  opInc median', med(K.map(k => k.opInc)).toFixed(2), ' FCF median', med(K.map(k => k.fcf)).toFixed(2), ' P(congestion)', (K.filter(k => k.congestion).length / K.length).toFixed(3), ' P(collapse)', (K.filter(k => k.collapse).length / K.length).toFixed(3));
