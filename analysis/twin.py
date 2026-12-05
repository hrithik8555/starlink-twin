"""Shared toolkit: run the Starlink digital twin and compute KPIs.

Two engines give identical results (verified on 19 scenarios):
  Twin('vensim')  runs the Vensim model file through pySD (about 3 s per run)
  Twin('fast')    runs the Python reference model (about 0.03 s per run), for Monte Carlo and optimisation
Scenarios are written with the same variable names you see in Vensim.
Known difference: at a fleet-loss step the fast engine records stocks after the loss and Vensim before it;
under demand-based planning this one step can move KPIs by up to ~0.6%. Everything else matches exactly.
"""
import os, sys, warnings, numpy as np, pandas as pd
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MODEL_FILE = os.path.join(ROOT, 'vensim', 'starlink_dt_model_single_view.mdl')
RESULTS = os.path.join(ROOT, 'results'); os.makedirs(RESULTS, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, 'reference_model'))

COLUMNS = ['Subscribers', 'Satellites in orbit', 'Constellation capacity', 'Service quality', 'Capacity ratio', 'Modelled speed',
           'Churn fraction', 'Revenue', 'Operating cost', 'Capex', 'Operating cash flow', 'Funding factor',
           'Cumulative operating income', 'Cumulative free cash flow']
SERIES_INPUTS = {'Demand mult', 'Churn mult', 'ARPU mult', 'Reinvest mult', 'Falcon reliability', 'Starship input'}

def window(value, start, months, base=1.0):
    """Monthly input that equals `value` from month `start` for `months` months (like (STEP(1,a) - STEP(1,b)) in Vensim)."""
    x = np.full(96, base, float); x[start:start + months] = value; return x

def step_series(values):
    idx, v = [], []
    for k, x in enumerate(values):
        idx += [float(k), k + 1 - 1e-6]; v += [float(x), float(x)]
    return pd.Series(v, index=idx)

# Vensim name -> reference-model parameter, for the plain constants
CONST = {'Market potential at reference footprint': 'm_ref', 'Innovation coefficient': 'p_innov', 'Imitation coefficient': 'q_imit',
         'Price elasticity': 'price_elasticity', 'Extra countries': 'extra_countries', 'Falcon factor': 'falcon_factor',
         'Starship flights per year': 'starship_flights_per_year', 'Starship success': 'starship_success', 'Starship ramp start': 'ramp_start',
         'V3 multiplier': 'v3_multiplier', 'Leo entry time': 'leo_entry', 'Leo max diversion': 'leo_max_diversion',
         'Demand concentration': 'cell_sigma', 'Reinvestment share': 'reinvest_share', 'Competitor churn': 'comp_churn',
         'Competitor price cut': 'comp_price_cut', 'Price change': 'price_change', 'Launch capacity multiplier': 'mfg_multiplier',
         'Starship scale': 'starship_scale', 'Policy start': 'policy_start', 'External funding': 'external_funding', 'Catch up share': 'catchup',
         'Quality threshold': 'quality_threshold', 'Max churn': 'max_churn', 'Base churn': 'base_churn', 'Satellite lifetime': 'sat_lifetime',
         'Launch delay': 'launch_delay', 'V3 capex ratio': 'v3_capex_ratio', 'Seasonal amplitude': 'seasonal_amplitude',
         'Adjustment fraction': 'adjustment_fraction'}
SERIES = {'Demand mult': 'demand_mult', 'Churn mult': 'churn_mult', 'ARPU mult': 'arpu_mult', 'Reinvest mult': 'reinvest_mult',
          'Falcon reliability': 'falcon_reliability', 'Starship input': 'starship_sats'}

def to_reference(settings):
    s = dict(settings); kw = {}
    if 'Fleet loss time' in s or 'Fleet loss share' in s:
        kw['fleet_loss'] = ((s.pop('Fleet loss time', 999), s.pop('Fleet loss share', 0.0)),)
    if 'Halt start' in s or 'Halt end' in s:
        kw['launch_halt'] = ((s.pop('Halt start', 999), s.pop('Halt end', 999)),)
    full = s.pop('Build at full rate', 1); head = s.pop('Planning headroom', 1.3)
    kw['target_headroom'] = np.inf if full == 1 else head
    gate = s.pop('Gating on', 0); cap = s.pop('Subscriber cap', 0.9)
    if gate == 1: kw['subscriber_cap'] = cap
    if s.pop('Funding on', 1) == 0: kw['reinvest_share'] = None
    if s.get('Competitor ramp months', 0): kw['comp_ramp'] = s.pop('Competitor ramp months')
    else: s.pop('Competitor ramp months', None)
    for k, v in s.items():
        if k in SERIES: kw[SERIES[k]] = np.asarray(v, float)
        elif k in CONST: kw[CONST[k]] = v
        else: raise KeyError(f"No reference mapping for '{k}'")
    return kw

INV_CONST = {v: k for k, v in CONST.items()}
INV_SERIES = {v: k for k, v in SERIES.items()}

def draw_to_vensim(draw):
    """Convert a Monte Carlo draw (reference-model names) into Vensim settings."""
    p = {}
    for k, v in (draw or {}).items():
        if k in INV_SERIES: p[INV_SERIES[k]] = np.asarray(v, float)
        elif k in INV_CONST: p[INV_CONST[k]] = v
        else: raise KeyError(f"No Vensim mapping for '{k}'")
    return p

def market(m):
    """Market size with its matching (re-estimated) adoption coefficients, as Vensim settings."""
    import json
    prof = json.load(open(os.path.join(ROOT, 'reference_model', 'market_potential_profile.json')))
    lm = np.log([r['m'] for r in prof]); lp = np.log([r['p'] for r in prof]); qq = [r['q'] for r in prof]
    return {'Market potential at reference footprint': m, 'Innovation coefficient': float(np.exp(np.interp(np.log(m), lm, lp))),
            'Imitation coefficient': float(np.interp(np.log(m), lm, qq))}

class Twin:
    def __init__(self, engine='vensim'):
        self.engine = engine
        if engine == 'vensim':
            import pysd
            self.model = pysd.read_vensim(MODEL_FILE)
        else:
            from model import run
            from stress_tests import P7
            self._run, self._P = run, P7

    def run(self, settings=None, draw=None, columns=COLUMNS):
        """settings: Vensim names (scenario and policy). draw: one Monte Carlo draw (see monte_carlo.draw).
        Settings override the draw, except Demand mult, which multiplies the draw's demand noise."""
        settings = settings or {}
        if self.engine == 'vensim':
            merged = draw_to_vensim(draw)
            for k, v in settings.items():
                merged[k] = (np.asarray(v) * merged[k]) if (k == 'Demand mult' and k in merged) else v
            params = {k: (step_series(v) if k in SERIES_INPUTS else v) for k, v in merged.items()}
            self.model.reload()          # pySD keeps parameters between runs
            return self.model.run(params=params, return_columns=columns)
        ref = to_reference(settings); d = dict(draw or {})
        if 'demand_mult' in ref and 'demand_mult' in d: ref['demand_mult'] = ref['demand_mult'] * d['demand_mult']
        o = self._run(**{**self._P, **d, **ref, 'T': 96.125}); t = o['t']; dt = o['params']['dt']   # include month 96, like Vensim
        df = pd.DataFrame({'Subscribers': o['S'], 'Satellites in orbit': o['A'], 'Constellation capacity': o['C'],
                           'Service quality': o['quality'], 'Capacity ratio': o['ratio'], 'Modelled speed': o['speed'],
                           'Churn fraction': o['churn_frac'], 'Revenue': o['revenue'], 'Operating cost': o['opex'], 'Capex': o['capex'],
                           'Operating cash flow': o['ocf'], 'Funding factor': o['fund_factor']}, index=t)
        df['Cumulative operating income'] = np.concatenate([[0], np.cumsum((o['revenue'] - o['opex'])[:-1] * dt)])
        df['Cumulative free cash flow'] = np.concatenate([[0], np.cumsum((o['ocf'] - o['capex'])[:-1] * dt)])
        return df[[c for c in columns if c in df]]

def longest_run(mask, dt):
    best = cur = 0
    for v in mask:
        cur = cur + 1 if v else 0; best = max(best, cur)
    return best * dt

def kpis(df, t0=60, t1=96):
    """Headline indicators over a window (default 2026-28)."""
    t = df.index.values; dt = t[1] - t[0]; w = (t >= t0) & (t <= t1); q = df['Service quality'].values[w]
    at = lambda col, x: float(np.interp(x, t, df[col].values))
    return {'Subscribers end (M)': at('Subscribers', min(t1, t[-1])) / 1e6,
            'Lowest service quality': q.min(),
            'Months of congestion (quality < 0.9)': float((q < 0.9).sum() * dt),
            'Congestion episode (quality < 0.9 for 3+ months)': longest_run(q < 0.9, dt) >= 3,
            'Service collapse (quality < 0.6 for 3+ months)': longest_run(q < 0.6, dt) >= 3,
            'Peak churn (%/month)': df['Churn fraction'].values[w].max() * 100,
            'Operating income ($B)': (at('Cumulative operating income', min(t1, t[-1])) - at('Cumulative operating income', t0)) / 1e9,
            'Free cash flow ($B)': (at('Cumulative free cash flow', min(t1, t[-1])) - at('Cumulative free cash flow', t0)) / 1e9,
            'Lowest funding factor': df['Funding factor'].values[w].min()}

# ---- scenario library (same settings you would type into Vensim) ----
SHOCKS = {
    'Calm': {},
    'Falcon grounded 3 months': {'Halt start': 72, 'Halt end': 75},
    'Starship never reaches cadence': {'Starship scale': 0},
    'Solar storm, 10% of fleet lost': {'Fleet loss time': 74, 'Fleet loss share': 0.10},
    'Solar storm, 25% of fleet lost': {'Fleet loss time': 74, 'Fleet loss share': 0.25},
    'Demand surge, sign-ups x3 for 6 months': {'Demand mult': window(3.0, 72, 6)},
    'Recession, 12 months': {'Demand mult': window(0.6, 72, 12), 'ARPU mult': window(0.85, 72, 12),
                             'Churn mult': window(1.5, 72, 12), 'Reinvest mult': window(0.5, 72, 12)},
    'Disruptor price war': {'Leo entry time': 72, 'Leo max diversion': 0.4, 'Competitor ramp months': 6,
                            'Competitor churn': 0.01, 'Competitor price cut': 0.3},
    'Supply crunch': {'Fleet loss time': 74, 'Fleet loss share': 0.25, 'Starship scale': 0, 'Halt start': 72, 'Halt end': 75,
                      'Demand mult': window(3.0, 74, 6)},
    'Perfect storm': {'Fleet loss time': 74, 'Fleet loss share': 0.25, 'Starship scale': 0, 'Halt start': 72, 'Halt end': 75,
                      'Demand mult': window(0.6, 72, 12), 'ARPU mult': window(0.85, 72, 12), 'Churn mult': window(1.5, 72, 12),
                      'Reinvest mult': window(0.5, 72, 12), 'Leo entry time': 72, 'Leo max diversion': 0.4,
                      'Competitor ramp months': 6, 'Competitor churn': 0.01, 'Competitor price cut': 0.3},
}
POLICIES = {
    'Build at full rate (baseline)': {},
    'Lean planning': {'Build at full rate': 0, 'Planning headroom': 1.0},
    'Plan 30% spare capacity': {'Build at full rate': 0, 'Planning headroom': 1.3},
    'Gate sales at 90% of capacity': {'Gating on': 1, 'Subscriber cap': 0.9},
    'Extra launch capacity +25%': {'Launch capacity multiplier': 1.25},
    'Reinvest 80% of cash flow': {'Reinvestment share': 0.8},
    'Price +20%': {'Price change': 0.2},
    'Price -30%': {'Price change': -0.3},
}
