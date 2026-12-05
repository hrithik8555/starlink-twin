// Starlink digital twin: JavaScript port of reference_model/model.py
// t = 0 is Jan 2021, t = 96 is Dec 2028, months, time step 0.125. Verified against the Python reference.
const TwinModel = (() => {
  const N_REF = 150;
  const FOOT_T = [0, 6, 12, 17, 25, 57, 63], FOOT_N = [3, 12, 25, 32, 48, 150, 164];
  const ARPU_T = [0, 29.5, 41.5, 49, 52, 57, 61, 64], ARPU_V = [99, 99, 91, 86, 85, 76, 66, 66];
  const FALCON_T = [6, 18, 30, 42, 54, 64], FALCON_R = [80, 146, 160, 183, 250, 278];
  const T_STARSHIP_FIRST = 68.9;
  const Z5 = [-1.2815515655446004, -0.5244005127080407, 0, 0.5244005127080407, 1.2815515655446004];

  function interp(x, xs, ys) {
    if (x <= xs[0]) return ys[0];
    const n = xs.length;
    if (x >= xs[n - 1]) return ys[n - 1];
    let i = 1; while (xs[i] < x) i++;
    const f = (x - xs[i - 1]) / (xs[i] - xs[i - 1]);
    return ys[i - 1] + f * (ys[i] - ys[i - 1]);
  }
  const footprint = (t, extra) => t <= 63 ? interp(t, FOOT_T, FOOT_N) : 164 + extra * Math.min(1, (t - 63) / (96 - 63));
  const falconRate = (t, factor) => { const b = interp(t, FALCON_T, FALCON_R); return t >= 72 ? b * factor : b; };

  // p: full parameter object (central values merged with scenario). target_headroom null = build at full rate.
  function run(p) {
    const dt = p.dt, n = Math.round(p.T / dt);
    const out = {}; const keys = ['t', 'S', 'A', 'C', 'quality', 'speed', 'churn_frac', 'revenue', 'opex', 'capex', 'ocf', 'fund_factor', 'ratio'];
    keys.forEach(k => out[k] = new Float64Array(n));
    let S = p.S0, A = p.A0, M = p.M0, W = 0, C = A * p.cap_v1, churned = 0, book = A * p.capex_per_sat;
    const lag = Math.max(1, Math.round(p.launch_delay / dt)), life = Math.round(p.sat_lifetime / dt);
    const pipe = new Array(lag).fill(M / lag);
    let retS = new Array(life).fill(A / p.sat_lifetime * dt);
    let retC = new Array(life).fill(C / p.sat_lifetime * dt);
    let retB = new Array(life).fill(book / p.sat_lifetime * dt);
    let firstDone = false;
    const events = (p.fleet_loss || []).slice().sort((a, b) => a[0] - b[0]); let ev = 0;
    const halts = p.launch_halt || [];
    const sg = p.cell_sigma;
    const dens = sg ? Z5.map(z => Math.exp(sg * sg / 2 + sg * z)) : null;
    const finiteHr = p.target_headroom !== null && p.target_headroom !== undefined && isFinite(p.target_headroom);

    for (let i = 0; i < n; i++) {
      const ti = i * dt, mo = Math.min(Math.floor(ti), Math.floor(p.T) - 1), proj = ti >= p.policy_start;
      while (ev < events.length && ti >= events[ev][0]) {
        const f = events[ev][1]; ev++;
        A *= 1 - f; C *= 1 - f; book *= 1 - f;
        retS = retS.map(x => x * (1 - f)); retC = retC.map(x => x * (1 - f)); retB = retB.map(x => x * (1 - f));
      }
      const u = footprint(ti, p.extra_countries) / N_REF;
      const m = p.market_scales_with_footprint ? p.m_ref * u : p.m_ref;
      const P = Math.max(m - S - churned, 0);
      const Ceff = C * u, ratio = Ceff / Math.max(S, 1);
      let q = Math.min(1, ratio), qtermLocal = null;
      if (dens) {
        let qs = 0, ex = 0;
        for (const x of dens) { const qk = Math.min(1, ratio / x); qs += qk; ex += Math.max(0, (p.quality_threshold - qk) / p.quality_threshold); }
        q = qs / dens.length; qtermLocal = (p.max_churn - p.base_churn) * ex / dens.length;
      }
      let comp = 0;
      if (ti >= p.leo_entry) { const ramp = p.comp_ramp ? p.comp_ramp : Math.max(96 - p.leo_entry, 1e-9); comp = Math.min(1, (ti - p.leo_entry) / ramp); }
      const div = p.leo_max_diversion * comp;
      const cm = (p.churn_mult && proj) ? p.churn_mult[mo] : 1;
      let qterm = q > p.quality_threshold ? 0 : (p.max_churn - p.base_churn) * (p.quality_threshold - q) / p.quality_threshold;
      if (qtermLocal !== null) qterm = qtermLocal;
      const cf = p.base_churn * cm + qterm + p.comp_churn * comp;
      const pc = (proj ? p.price_change : 0) - p.comp_price_cut * comp;
      const priceEff = Math.pow(1 / (1 + pc), p.price_elasticity);
      const seasonal = 1 + p.seasonal_amplitude * Math.sin(2 * Math.PI * (ti - p.phase) / 12);
      const dm = (p.demand_mult && proj) ? p.demand_mult[mo] : 1;
      let gate = 1;
      if (p.subscriber_cap !== null && p.subscriber_cap !== undefined && proj) {
        const lim = p.subscriber_cap * Ceff; gate = Math.max(0, Math.min(1, (lim - S) / (p.gate_softness * lim)));
      }
      const adoption = P * (p.p_innov + p.q_imit * S / m) * priceEff * Math.max(0.2, q) * seasonal * dm * (1 - div) * gate;
      const churn = S * cf;
      const arpu = interp(ti, ARPU_T, ARPU_V) * (1 + pc) * ((p.arpu_mult && proj) ? p.arpu_mult[mo] : 1);
      const revenue = S * arpu * p.k_rev;
      const ocf = revenue - (p.fixed_opex + p.var_opex * S);

      const avgCap = C / Math.max(A, 1);
      let desired = Infinity;
      if (proj && finiteHr) {
        const req = S * p.target_headroom / Math.max(avgCap * u, 1e-9);
        desired = (req - A) * p.adjustment_fraction + A / p.sat_lifetime;
      }
      const fcap = falconRate(ti, p.falcon_factor) * (proj ? p.mfg_multiplier : 1);
      let production = Math.min(Math.max(desired, 0), fcap);
      let ls = 0, ssAtt = 0;
      if (ti >= p.ramp_start) {
        if (p.starship_sats) { ls = p.starship_sats[mo] * dt * p.starship_scale; ssAtt = p.starship_sats[mo] * dt / Math.max(p.starship_success, 1e-9) * p.starship_scale; }
        else { ls = p.starship_flights_per_year / 12 * p.starship_success * p.sats_per_starship * dt * p.starship_scale; ssAtt = p.starship_flights_per_year / 12 * p.sats_per_starship * dt * p.starship_scale; }
      }
      const halted = halts.some(([a, b]) => a <= ti && ti < b);
      let ff = 1;
      if (p.reinvest_share !== null && p.reinvest_share !== undefined && ti >= p.fund_start) {
        const need = production * p.capex_per_sat + ssAtt / dt * p.capex_per_sat * p.v3_capex_ratio;
        if (need > 0) { const rm = p.reinvest_mult ? p.reinvest_mult[mo] : 1; ff = Math.min(1, (p.reinvest_share * rm * Math.max(ocf, 0) + p.external_funding) / need); }
      }
      production *= ff; ls *= ff; ssAtt *= ff;
      if (halted) ssAtt = 0;
      pipe.push(production * dt); const attempted = pipe.shift();
      const rel = (p.falcon_reliability && proj) ? p.falcon_reliability[mo] : 1;
      let lf;
      if (halted) { W += attempted; lf = 0; ls = 0; }
      else { const extra = W > 0 ? Math.min(W, p.catchup * fcap * dt) : 0; W -= extra; lf = (attempted + extra) * rel; }
      if (!firstDone && ti >= T_STARSHIP_FIRST) { ls += p.first_starship_sats; firstDone = true; }
      let capF;
      if (p.v2_ramp_end) { const sh = Math.min(1, Math.max(0, (ti - p.t_v2) / (p.v2_ramp_end - p.t_v2))); capF = p.cap_v1 * (1 + (p.v2_multiplier - 1) * sh); }
      else capF = ti >= p.t_v2 ? p.cap_v1 * p.v2_multiplier : p.cap_v1;
      const capS = p.cap_v1 * p.v2_multiplier * p.v3_multiplier;
      const capex = production * dt * p.capex_per_sat + ssAtt * p.capex_per_sat * p.v3_capex_ratio;
      retS.push(lf + ls); retC.push(lf * capF + ls * capS); retB.push(capex);
      const rs = retS.shift(), rc = retC.shift(), rb = retB.shift();
      const dep = book / p.sat_lifetime, opex = dep + p.fixed_opex + p.var_opex * S;
      out.t[i] = ti; out.S[i] = S; out.A[i] = A; out.C[i] = C; out.quality[i] = q; out.speed[i] = p.speed_reference * ratio;
      out.churn_frac[i] = cf; out.revenue[i] = revenue; out.opex[i] = opex; out.capex[i] = capex / dt; out.ocf[i] = ocf;
      out.fund_factor[i] = ff; out.ratio[i] = ratio;
      S += (adoption - churn) * dt; churned += churn * dt;
      M += production * dt - attempted;
      A += lf + ls - rs; C += lf * capF + ls * capS - rc; book += capex - rb;
    }
    return out;
  }

  // KPIs over 2026-28 (t0..t1), matching analysis/twin.kpis on the reference time grid
  function kpis(o, t0 = 60, t1 = 96) {
    const dt = o.t[1] - o.t[0]; let minQ = Infinity, cong = 0, run = 0, best = 0, runC = 0, bestC = 0, oi = 0, fcf = 0, minF = Infinity, peakChurn = 0;
    for (let i = 0; i < o.t.length; i++) {
      const t = o.t[i];
      if (t >= t0 && t < t1) { oi += (o.revenue[i] - o.opex[i]) * dt; fcf += (o.ocf[i] - o.capex[i]) * dt; }
      if (t >= t0 && t <= t1) {
        const q = o.quality[i]; minQ = Math.min(minQ, q); minF = Math.min(minF, o.fund_factor[i]); peakChurn = Math.max(peakChurn, o.churn_frac[i]);
        if (q < 0.9) { cong += dt; runC++; bestC = Math.max(bestC, runC); } else runC = 0;
        if (q < 0.6) { run++; best = Math.max(best, run); } else run = 0;
      }
    }
    const last = o.S.length - 1;
    return { subs: o.S[last] / 1e6, minQ, congMonths: cong, congestion: bestC * dt >= 3, collapse: best * dt >= 3,
             opInc: oi / 1e9, fcf: fcf / 1e9, minFund: minF, peakChurn: peakChurn * 100 };
  }

  // Monte Carlo draw, same distributions as reference_model/monte_carlo.draw (different random stream)
  function makeRng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function normal(r) { let u = 0, v = 0; while (u === 0) u = r(); v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
  function poisson(r, lam) { const L = Math.exp(-lam); let k = 0, pp = 1; do { k++; pp *= r(); } while (pp > L); return k - 1; }
  function binom(r, n, p) { let k = 0; for (let i = 0; i < n; i++) if (r() < p) k++; return k; }
  function tri(r, a, c, b) { const u = r(), f = (c - a) / (b - a); return u < f ? a + Math.sqrt(u * (b - a) * (c - a)) : b - Math.sqrt((1 - u) * (b - a) * (b - c)); }
  function draw(r, profile) {
    const lm = profile.map(x => Math.log(x.m)), lp = profile.map(x => Math.log(x.p)), qq = profile.map(x => x.q);
    const m = Math.exp(Math.log(30e6) + r() * (Math.log(200e6) - Math.log(30e6)));
    const F = tri(r, 4, 20, 100), ps = 0.70 + 0.25 * r(), ramp = 72 + 24 * r();
    const sats = new Array(96).fill(0);
    for (let k = 0; k < 96; k++) { const fl = poisson(r, F / 12); sats[k] = k < Math.floor(ramp) ? 0 : binom(r, fl, ps) * 60; }
    const dmult = new Array(96); let z = 0;
    for (let k = 0; k < 96; k++) { z = 0.8 * z + 0.048 * normal(r); dmult[k] = Math.exp(z); }
    const rel = new Array(96); for (let k = 0; k < 96; k++) rel[k] = binom(r, 10, 0.997) / 10;
    return { m_ref: m, p_innov: Math.exp(interp(Math.log(m), lm, lp)), q_imit: interp(Math.log(m), lm, qq),
             price_elasticity: tri(r, 0.4, 0.6, 1.0), extra_countries: 20 * r(), falcon_factor: 0.4 + 0.6 * r(),
             starship_flights_per_year: F, starship_success: ps, starship_sats: sats, ramp_start: ramp,
             v3_multiplier: tri(r, 6, 10, 10), leo_entry: 66 + 12 * r(), leo_max_diversion: 0.05 + 0.16 * r(),
             cell_sigma: 0.3 + 0.4 * r(), reinvest_share: tri(r, 0.46, 0.55, 0.60), comp_churn: 0.006 * r(),
             demand_mult: dmult, falcon_reliability: rel };
  }
  return { run, kpis, draw, makeRng };
})();
if (typeof module !== 'undefined') module.exports = TwinModel;
