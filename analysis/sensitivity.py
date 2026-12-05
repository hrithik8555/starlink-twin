"""Sensitivity analysis: how much do the results depend on the uncertain and assumed numbers?

  oat     one parameter at a time to the low and high end of its range (Vensim model via pySD) -> tornado charts
  delay   launch delay sweep in calm and supply-crunch conditions (proposal key question 2)
  robust  do the main conclusions survive? baseline vs the optimised 5%-risk policy, 100 futures, at each parameter extreme
Run all: python sensitivity.py    or one part: python sensitivity.py oat|delay|robust
"""
import os, sys, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'reference_model'))
from twin import Twin, SHOCKS, POLICIES, kpis, market, RESULTS

# label, Vensim variable ('market' = size plus its matching adoption coefficients), central, low, high, basis of the range
PARAMS = [
    ('Demand concentration', 'Demand concentration', 0.5, 0.3, 0.7, 'Assumed'),
    ('Market size (M subscribers)', 'market', 77.5, 30, 200, 'Estimated range'),
    ('Starship ramp start (month)', 'Starship ramp start', 72, 72, 96, 'Assumed (programme delays)'),
    ('V3 capacity (x V2 Mini)', 'V3 multiplier', 10, 6, 10, 'Sourced claim as upper bound'),
    ('Falcon rate 2027-28 (x 2026)', 'Falcon factor', 1.0, 0.4, 1.0, 'Assumed'),
    ('Quality threshold for churn', 'Quality threshold', 0.6, 0.5, 0.7, 'Assumed'),
    ('Maximum churn (per month)', 'Max churn', 0.12, 0.06, 0.20, 'Assumed'),
    ('Base churn (per month)', 'Base churn', 0.01, 0.007, 0.015, 'Assumed'),
    ('Competitor churn (per month)', 'Competitor churn', 0.003, 0.0, 0.006, 'Assumed'),
    ('Price sensitivity', 'Price elasticity', 0.6, 0.4, 1.0, 'Sourced range'),
    ('Reinvestment share', 'Reinvestment share', 0.55, 0.46, 0.60, 'Derived range'),
    ('V3 capex ratio', 'V3 capex ratio', 2.5, 1.5, 4.0, 'Assumed'),
    ('Launch delay (months)', 'Launch delay', 3, 1, 6, 'Assumed'),
    ('Satellite lifetime (months)', 'Satellite lifetime', 60, 48, 72, 'Sourced ~5 yr, +/- 1 yr'),
    ('Seasonal amplitude', 'Seasonal amplitude', 0.12, 0.0, 0.2, 'Assumed'),
]
OUTS = ['Subscribers end (M)', 'Lowest service quality', 'Operating income ($B)']

def setting(var, value):
    return market(value * 1e6) if var == 'market' else {var: value}

def oat():
    tw = Twin('vensim'); base = kpis(tw.run({})); rows = []
    for lab, var, c, lo, hi, basis in PARAMS:
        r_lo, r_hi = kpis(tw.run(setting(var, lo))), kpis(tw.run(setting(var, hi)))
        for o in OUTS:
            rows.append({'Parameter': lab, 'Basis': basis, 'Low': lo, 'High': hi, 'Outcome': o, 'Baseline': base[o],
                         'At low': r_lo[o], 'At high': r_hi[o], 'Swing': abs(r_hi[o] - r_lo[o])})
        print('done:', lab, flush=True)
    R = pd.DataFrame(rows); R.to_csv(os.path.join(RESULTS, 'sensitivity_oat.csv'), index=False, float_format='%.4f')
    fig, ax = plt.subplots(1, 3, figsize=(19, 7))
    for a, o in zip(ax, OUTS):
        d = R[R['Outcome'] == o].sort_values('Swing'); b = d['Baseline'].iloc[0]; y = np.arange(len(d))
        a.barh(y, d['At low'] - b, left=b, color='#D85A30', alpha=.85, label='Parameter at low end')
        a.barh(y, d['At high'] - b, left=b, color='#185FA5', alpha=.85, label='Parameter at high end')
        a.axvline(b, color='k', lw=1); a.set_yticks(y, [f"{p} ({bs.split(' ')[0].lower()})" for p, bs in zip(d['Parameter'], d['Basis'])], fontsize=8)
        a.set_title(f"{o}\n(baseline {b:.2f})", fontsize=10); a.grid(alpha=.3, axis='x')
    ax[0].legend(fontsize=8, loc='lower right')
    fig.suptitle('One-at-a-time sensitivity (Vensim model): how far each parameter moves the 2026-28 results', fontweight='bold')
    plt.tight_layout(); plt.savefig(os.path.join(RESULTS, 'sensitivity_tornado.png'), dpi=130); plt.close()

def delay():
    tw = Twin('vensim'); rows = []
    for d in [1, 2, 3, 4, 6, 9]:
        for sea in ['Calm', 'Supply crunch']:
            k = kpis(tw.run({**SHOCKS[sea], 'Launch delay': d}))
            rows.append({'Launch delay (months)': d, 'Sea state': sea, **k})
    R = pd.DataFrame(rows); R.to_csv(os.path.join(RESULTS, 'sensitivity_launch_delay.csv'), index=False, float_format='%.4f')
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.3))
    for a, o in zip(ax, ['Lowest service quality', 'Months of congestion (quality < 0.9)', 'Subscribers end (M)']):
        for sea, c in [('Calm', '#3B6D11'), ('Supply crunch', '#D85A30')]:
            d = R[R['Sea state'] == sea]; a.plot(d['Launch delay (months)'], d[o], 'o-', color=c, label=sea)
        a.set_xlabel('Launch delay (months)'); a.set_title(o, fontsize=10); a.grid(alpha=.3)
    ax[0].axhline(0.6, color='r', ls='--', alpha=.5); ax[0].legend()
    fig.suptitle('Launch delay sensitivity (Vensim model)', fontweight='bold'); plt.tight_layout()
    plt.savefig(os.path.join(RESULTS, 'sensitivity_launch_delay.png'), dpi=130); plt.close(); print(R[['Launch delay (months)', 'Sea state', 'Lowest service quality', 'Months of congestion (quality < 0.9)', 'Subscribers end (M)']].to_string(index=False))

def robust():
    from monte_carlo import draw
    tw = Twin('fast'); rng = np.random.default_rng(31); D = [draw(rng) for _ in range(100)]
    best = pd.read_csv(os.path.join(RESULTS, 'optimisation_best_policies.csv'))
    b = best[(best['Sea state'] == 'Calm') & (best['Risk limit'] == '5%')].iloc[0]
    opt = {'Build at full rate': 0, 'Planning headroom': b['Planning headroom'], 'Launch capacity multiplier': b['Launch capacity multiplier'],
           'Gating on': 1, 'Subscriber cap': b['Subscriber cap']}
    def score(s):
        K = pd.DataFrame([kpis(tw.run(s, d)) for d in D])
        return K['Congestion episode (quality < 0.9 for 3+ months)'].mean(), K['Free cash flow ($B)'].median()
    rows = []
    for lab, var, c, lo, hi, basis in [p for p in PARAMS if p[0] in ('Demand concentration', 'Market size (M subscribers)', 'Starship ramp start (month)',
                                                                       'V3 capacity (x V2 Mini)', 'Falcon rate 2027-28 (x 2026)', 'Launch delay (months)', 'Satellite lifetime (months)')]:
        for lev, val in [('low', lo), ('high', hi)]:
            s = setting(var, val); pb, fb = score(s); po, fo = score({**s, **opt})
            rows.append({'Parameter': lab, 'Level': lev, 'Value': val, 'Baseline P(congestion)': pb, 'Baseline FCF ($B)': fb,
                         'Optimised P(congestion)': po, 'Optimised FCF ($B)': fo,
                         'Optimised still better': bool(po <= pb and fo >= fb - 1.0)})
        print('done:', lab, flush=True)
    R = pd.DataFrame(rows); R.to_csv(os.path.join(RESULTS, 'sensitivity_robustness.csv'), index=False, float_format='%.3f')
    print(R.to_string(index=False))

if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if part in ('oat', 'all'): oat()
    if part in ('delay', 'all'): delay()
    if part in ('robust', 'all'): robust()
