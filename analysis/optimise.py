"""If-What optimisation: the cheapest policy that keeps congestion risk within a chosen limit.

Bayesian optimisation (Optuna, Tree-structured Parzen Estimator, multi-objective) over three levers:
  Planning headroom 1.0-3.0 (3.0 is close to building at full rate), Launch capacity multiplier 1.0-1.6, Subscriber cap 0.8-1.3 (gating level)
Objectives: maximise median free cash flow 2026-28; minimise P(congestion episode). Every policy is scored on the same
100 Monte Carlo futures (common random numbers). The best trade-offs form the price-of-resilience frontier.

Commands (each part can be re-run; the study resumes from results/optimisation/*.db):
  python optimise.py search <Calm|Perfect storm> <trials>
  python optimise.py frontier      -> picks the best policy per risk limit, re-checks it on 300 fresh futures, plots
  python optimise.py envelope2022  -> 2022 rival: least gating that keeps collapse risk <= 5% for each price response
"""
import os, sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'reference_model'))
import optuna
from twin import Twin, SHOCKS, POLICIES, kpis, RESULTS, window
from monte_carlo import draw
optuna.logging.set_verbosity(optuna.logging.WARNING)
OUT = os.path.join(RESULTS, 'optimisation'); os.makedirs(OUT, exist_ok=True)
twin = Twin('fast')
TARGETS = [0.01, 0.05, 0.10, 0.20]
SEAS = ['Calm', 'Perfect storm']

def futures(n, seed):
    rng = np.random.default_rng(seed); return [draw(rng) for _ in range(n)]

def policy(h, m, g):
    return {'Build at full rate': 0, 'Planning headroom': h, 'Launch capacity multiplier': m, 'Gating on': 1, 'Subscriber cap': g}

def score(settings, sea, draws):
    K = pd.DataFrame([kpis(twin.run({**SHOCKS[sea], **settings}, d)) for d in draws])
    return dict(fcf=K['Free cash flow ($B)'].median(), p_cong=K['Congestion episode (quality < 0.9 for 3+ months)'].mean(),
                p_col=K['Service collapse (quality < 0.6 for 3+ months)'].mean(), subs=K['Subscribers end (M)'].median())

def study_for(sea):
    path = os.path.join(OUT, f"study_{sea.replace(' ', '_').lower()}.db")
    return optuna.create_study(study_name=sea, storage=f"sqlite:///{path}", load_if_exists=True, directions=['maximize', 'minimize'],
                               sampler=optuna.samplers.TPESampler(multivariate=True, seed=42))

def search(sea, n_trials):
    draws = futures(100, 11); st = study_for(sea)
    def objective(trial):
        h = trial.suggest_float('Planning headroom', 1.0, 3.0); m = trial.suggest_float('Launch capacity multiplier', 1.0, 1.6)
        g = trial.suggest_float('Subscriber cap', 0.8, 1.3)
        r = score(policy(h, m, g), sea, draws)
        trial.set_user_attr('p_col', r['p_col']); trial.set_user_attr('subs', r['subs'])
        return r['fcf'], r['p_cong']
    if len(st.trials) == 0:   # seed the search with the hand-tuned policies' nearest equivalents
        for h, m, g in [(3.0, 1.0, 1.3), (1.0, 1.0, 1.3), (1.3, 1.0, 1.3), (3.0, 1.25, 1.3), (3.0, 1.0, 0.9)]:
            st.enqueue_trial({'Planning headroom': h, 'Launch capacity multiplier': m, 'Subscriber cap': g})
    st.optimize(objective, n_trials=n_trials)
    print(f"{sea}: {len(st.trials)} policies evaluated so far", flush=True)

def frontier():
    rows, fresh = [], futures(300, 99)
    fig, ax = plt.subplots(1, 2, figsize=(15, 6))
    for a, sea in zip(ax, SEAS):
        st = study_for(sea)
        T = pd.DataFrame([{**t.params, 'fcf': t.values[0], 'p_cong': t.values[1], 'p_col': t.user_attrs['p_col'], 'subs': t.user_attrs['subs']}
                          for t in st.trials if t.values])
        T = T.sort_values('p_cong')
        pareto = T[[not ((T['fcf'] >= r.fcf) & (T['p_cong'] <= r.p_cong) & ((T['fcf'] > r.fcf) | (T['p_cong'] < r.p_cong))).any() for r in T.itertuples()]]
        a.scatter(T['p_cong'] * 100, T['fcf'], s=12, color='#9db7d5', label=f'Policies tried by the optimiser ({len(T)})')
        a.plot(pareto['p_cong'] * 100, pareto['fcf'], 'o-', color='#185FA5', ms=5, lw=1.8, label='Best trade-offs (frontier)')
        hand_draws = futures(100, 11)
        offsets = {'Build at full rate (baseline)': (6, 6), 'Lean planning': (-70, -12), 'Plan 30% spare capacity': (-120, -14),
                   'Gate sales at 90% of capacity': (6, -14), 'Extra launch capacity +25%': (6, -12)}
        for pn in offsets:
            r = score(POLICIES[pn], sea, hand_draws)
            a.scatter(r['p_cong'] * 100, r['fcf'], marker='s', s=55, color='#D85A30', zorder=4)
            a.annotate(pn.replace(' (baseline)', ''), (r['p_cong'] * 100, r['fcf']), fontsize=7.5, xytext=offsets[pn], textcoords='offset points', color='#993C1D')
        for tgt in TARGETS:
            feas = T[T['p_cong'] <= tgt]
            if feas.empty:   # limit cannot be met: report the lowest-risk policy found instead
                feas = T[T['p_cong'] <= T['p_cong'].min() + 1e-9]
            b = feas.loc[feas['fcf'].idxmax()]
            chk = score(policy(b['Planning headroom'], b['Launch capacity multiplier'], b['Subscriber cap']), sea, fresh)
            rows.append({'Sea state': sea, 'Risk limit': f'{tgt:.0%}', 'Feasible': bool(b['p_cong'] <= tgt),
                         'Planning headroom': round(b['Planning headroom'], 2), 'Launch capacity multiplier': round(b['Launch capacity multiplier'], 2),
                         'Subscriber cap': round(b['Subscriber cap'], 2), 'FCF median ($B), optimiser': round(b['fcf'], 1),
                         'P(congestion), optimiser': b['p_cong'], 'FCF median ($B), fresh check': round(chk['fcf'], 1),
                         'P(congestion), fresh check': chk['p_cong'], 'P(collapse), fresh check': chk['p_col'], 'Subscribers median (M)': round(chk['subs'], 1)})
            a.axvline(tgt * 100, color='gray', ls=':', lw=.8)
        a.scatter([], [], marker='s', color='#D85A30', label='Hand-picked policies')
        a.set_xlabel('Probability of a 3-month congestion episode (%)'); a.set_ylabel('Median free cash flow 2026-28 ($B)')
        a.set_title(sea); a.grid(alpha=.3); a.legend(fontsize=8, loc='lower right')
    fig.suptitle('Price of resilience: the most free cash flow achievable for each level of congestion risk (Bayesian optimisation)', fontweight='bold')
    plt.tight_layout(); plt.savefig(os.path.join(RESULTS, 'optimisation_frontier.png'), dpi=130); plt.close()
    pd.DataFrame(rows).to_csv(os.path.join(RESULTS, 'optimisation_best_policies.csv'), index=False)
    print(pd.DataFrame(rows).to_string(index=False))

def envelope2022():
    """For each price response to a 2022 rival, the most lenient gating that keeps P(collapse) <= 5% (bisection on Subscriber cap)."""
    draws = futures(100, 23); rows = []
    def rival(cut): return {'Policy start': 18, 'Leo entry time': 18, 'Leo max diversion': 0.3, 'Competitor ramp months': 3,
                            'Competitor churn': 0.01, 'Competitor price cut': cut, 'Demand mult': window(2.0, 18, 6)}
    def ev(cut, cap):
        s = rival(cut); s.update({'Gating on': 1, 'Subscriber cap': cap} if cap else {})
        K = pd.DataFrame([kpis(twin.run(s, d), 18, 60) for d in draws])
        return K['Service collapse (quality < 0.6 for 3+ months)'].mean(), K['Subscribers end (M)'].median(), K['Operating income ($B)'].median()
    for cut in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]:
        p0, s0, o0 = ev(cut, None)
        if p0 <= 0.05:
            rows.append({'Price response (cut)': cut, 'Collapse risk, no gating': p0, 'Gating needed': 'none', 'Subscribers end-2025 (M)': s0, 'Operating income 2022-25 ($B)': o0}); continue
        lo, hi = 0.6, 4.0
        for _ in range(7):
            mid = (lo + hi) / 2
            if ev(cut, mid)[0] <= 0.05: lo = mid
            else: hi = mid
        p, s, o = ev(cut, lo)
        rows.append({'Price response (cut)': cut, 'Collapse risk, no gating': p0, 'Gating needed': f'sell up to {lo:.0%} of capacity',
                     'Collapse risk with that gating': p, 'Subscribers end-2025 (M)': s, 'Operating income 2022-25 ($B)': o})
        print(f"cut {cut:.0%} done", flush=True)
    R = pd.DataFrame(rows); R.to_csv(os.path.join(RESULTS, 'optimisation_envelope2022.csv'), index=False, float_format='%.3f'); print(R.to_string(index=False))

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'search': search(a[1], int(a[2]))
    elif a[0] == 'frontier': frontier()
    elif a[0] == 'envelope2022': envelope2022()
