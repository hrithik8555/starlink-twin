"""Monte Carlo wrapper: draws the uncertain inputs (docs/model_equations.md section 6.2)."""
import json, os, numpy as np
from model import run, window_sum
from stress_tests import kpi, shock, POLICY, P7
HERE = os.path.dirname(os.path.abspath(__file__))
prof = json.load(open(os.path.join(HERE, 'market_potential_profile.json')))
lm = np.log([r['m'] for r in prof]); lp = np.log([r['p'] for r in prof]); qq = [r['q'] for r in prof]

def draw(rng):
    m = float(np.exp(rng.uniform(np.log(30e6), np.log(200e6))))
    F = rng.triangular(4, 20, 100); ps = rng.uniform(0.70, 0.95)
    flights = rng.poisson(F / 12, 96); succ = rng.binomial(flights, ps); ramp = rng.uniform(72, 96); succ[:int(ramp)] = 0
    x = np.zeros(96); z = 0.0
    for k in range(96):
        z = 0.8 * z + rng.normal(0, 0.048); x[k] = np.exp(z)
    return dict(m_ref=m, p_innov=float(np.exp(np.interp(np.log(m), lm, lp))), q_imit=float(np.interp(np.log(m), lm, qq)),
                price_elasticity=rng.triangular(0.4, 0.6, 1.0), extra_countries=rng.uniform(0, 20), falcon_factor=rng.uniform(0.4, 1.0),
                starship_flights_per_year=F, starship_success=ps, starship_sats=(succ * 60).astype(float), ramp_start=ramp,
                v3_multiplier=rng.triangular(6, 10, 10), leo_entry=rng.uniform(66, 78), leo_max_diversion=rng.uniform(0.05, 0.21),
                cell_sigma=rng.uniform(0.3, 0.7), reinvest_share=rng.triangular(0.46, 0.55, 0.60), comp_churn=rng.uniform(0, 0.006),
                demand_mult=x, falcon_reliability=rng.binomial(10, 0.997, 96) / 10)

def mc(n, seed, shock_kw=None, policy_kw=None):
    rng = np.random.default_rng(seed); out = []
    for _ in range(n):
        d = draw(rng); s = dict(shock_kw or {})
        if 'demand_mult' in s: s['demand_mult'] = s['demand_mult'] * d['demand_mult']     # shock on top of noise
        if s.get('starship_scale') == 0.0: d['starship_sats'] = d['starship_sats'] * 0
        o = run(**{**P7, **d, **s, **(policy_kw or {})})
        k = kpi(o); k['cong'] = bool(np.convolve(o['quality'][o['t'] >= 60] < 0.9, np.ones(24), 'valid').max() >= 24)
        out.append(k)
    return out
