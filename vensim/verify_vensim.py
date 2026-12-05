"""Verify a Vensim model of the Starlink digital twin against the Python reference model.

Usage:  python verify_vensim.py path/to/your_model.mdl [--quick]

Runs the same scenarios through your .mdl (via pySD) and ../reference_model/model.py and prints
PASS/FAIL with the largest deviation per variable (% of that variable's range). --quick runs 4 scenarios
instead of 19. Each pySD run takes about 3 seconds.
"""
import os, sys, time, warnings, numpy as np, pandas as pd
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'reference_model'))
import pysd
from model import run as ref_run
from stress_tests import P7, arr, shock
from monte_carlo import draw

PARAM_MAP = {'m_ref': 'Market potential at reference footprint', 'p_innov': 'Innovation coefficient', 'q_imit': 'Imitation coefficient', 'price_elasticity': 'Price elasticity', 'extra_countries': 'Extra countries', 'falcon_factor': 'Falcon factor', 'starship_flights_per_year': 'Starship flights per year', 'starship_success': 'Starship success', 'ramp_start': 'Starship ramp start', 'v3_multiplier': 'V3 multiplier', 'leo_entry': 'Leo entry time', 'leo_max_diversion': 'Leo max diversion', 'cell_sigma': 'Demand concentration', 'reinvest_share': 'Reinvestment share', 'comp_churn': 'Competitor churn', 'comp_price_cut': 'Competitor price cut', 'comp_ramp': 'Competitor ramp months', 'price_change': 'Price change', 'mfg_multiplier': 'Launch capacity multiplier', 'starship_scale': 'Starship scale', 'policy_start': 'Policy start', 'external_funding': 'External funding', 'demand_mult': 'Demand mult', 'falcon_reliability': 'Falcon reliability', 'starship_sats': 'Starship input', 'churn_mult': 'Churn mult', 'arpu_mult': 'ARPU mult', 'reinvest_mult': 'Reinvest mult'}

def step_series(values):
    idx, v = [], []
    for k, x in enumerate(values):
        idx += [float(k), k + 1 - 1e-6]; v += [float(x), float(x)]
    return pd.Series(v, index=idx)

def to_vensim(kw):
    """Translate a reference-model scenario dict into Vensim parameter settings."""
    p = {}
    hr = kw.get('target_headroom', np.inf)
    p['Build at full rate'] = 1 if np.isinf(hr) else 0
    if not np.isinf(hr): p['Planning headroom'] = hr
    if kw.get('subscriber_cap') is not None: p['Gating on'] = 1; p['Subscriber cap'] = kw['subscriber_cap']
    if kw.get('reinvest_share', 0.55) is None: p['Funding on'] = 0
    if kw.get('fleet_loss'): p['Fleet loss time'], p['Fleet loss share'] = kw['fleet_loss'][0]
    if kw.get('launch_halt'): p['Halt start'], p['Halt end'] = kw['launch_halt'][0]
    for k, v in kw.items():
        if k in PARAM_MAP and v is not None:
            if isinstance(v, np.ndarray):
                if k == 'starship_sats': continue
                p[PARAM_MAP[k]] = step_series(v)
            else:
                p[PARAM_MAP[k]] = v
    if kw.get('starship_sats') is not None:
        p['Starship input'] = step_series(kw['starship_sats'])
    return p

COLS = {'S': 'Subscribers', 'A': 'Satellites in orbit', 'C': 'Constellation capacity', 'quality': 'Service quality',
        'revenue': 'Revenue', 'capex': 'Capex', 'fund_factor': 'Funding factor'}

def compare(model, kw, label, cols=COLS):
    ref = ref_run(**{**P7, **kw})
    model.reload()   # pySD keeps parameters between runs; reset so each scenario starts clean
    t0 = time.time(); out = model.run(params=to_vensim(kw), return_columns=list(cols.values())); secs = time.time() - t0
    t = ref['t']; mask = np.ones(len(t), bool)
    if kw.get('fleet_loss'):   # Python records stocks after a fleet loss within the event step, Vensim before it
        for te, _ in kw['fleet_loss']:
            mask &= t != t[np.argmax(t >= te)]
    worst = {}
    for k, vn in cols.items():
        r = ref[k]; v = out[vn].reindex(t, method='nearest').values
        scale = max(np.abs(r).max(), 1e-12)
        worst[k] = np.abs(v - r)[mask].max() / scale * 100
    ok = all(x < 0.5 for x in worst.values())
    print(f"{'PASS' if ok else 'FAIL'}  {label:46s} max deviation (% of range): " + "  ".join(f"{k} {v:.3f}" for k, v in worst.items()) + f"   [{secs:.0f}s]")
    return ok, worst


def scenarios(quick=False):
    S = shock(72)
    cases = [('Calm baseline', {})] + [(k[:44], v) for k, v in S.items()] + [
        ('Lean planning + gating 90%', dict(target_headroom=1.0, subscriber_cap=0.9)),
        ('Price -30% + launch capacity x1.25', dict(price_change=-0.3, mfg_multiplier=1.25)),
        ('Funding link off', dict(reinvest_share=None)),
        ('2022 rival counterfactual', dict(leo_entry=18, leo_max_diversion=0.3, comp_ramp=3, comp_churn=0.01, comp_price_cut=0.4,
                                           demand_mult=arr(2.0, 18, 6), policy_start=18))]
    rng = np.random.default_rng(4)
    cases += [(f'Random Monte Carlo draw {k + 1}', draw(rng)) for k in range(5)]
    if quick:
        keep = {'Calm baseline', 'Supply crunch (25% loss, no Starship, ground', 'Recession, 12 months', 'Random Monte Carlo draw 1'}
        cases = [c for c in cases if c[0] in keep]
    return cases

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    model = pysd.read_vensim(sys.argv[1])
    res = [compare(model, kw, lab) for lab, kw in scenarios('--quick' in sys.argv)]
    n = sum(r[0] for r in res)
    print(f"\n{n} of {len(res)} scenarios pass" + ("  ->  ALL PASS" if n == len(res) else "  ->  check the FAIL lines (see the guide's troubleshooting table)"))
