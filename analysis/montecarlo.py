"""Monte Carlo: turn the What-If results into probabilities.

1. 500 runs of the baseline with all uncertain inputs drawn at random -> fan charts and KPI distributions
2. 5 sea states x 8 policies x 300 runs (common random numbers) -> risk table
3. Rank correlation of each uncertain input with the outcomes -> what drives the uncertainty
Uses the fast engine (verified identical to the Vensim model on random draws). Runtime about 8 minutes.
Run everything:  python montecarlo.py
Or in parts:     python montecarlo.py baseline | risk 0..4 | riskplot
Outputs in ../results: montecarlo_*.(csv|png)
"""
import os, sys, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.stats import spearmanr
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'reference_model'))
from twin import Twin, SHOCKS, POLICIES, kpis, RESULTS
from monte_carlo import draw
from data import SUBS_T, SUBS_V, HOLD_SUBS_T, HOLD_SUBS_V, SATS_T, SATS_V, HOLD_SATS_T, HOLD_SATS_V

twin = Twin('fast')
N_BASE, N_CELL = 500, 300
INPUTS = {'m_ref': 'Market size', 'price_elasticity': 'Price sensitivity', 'starship_flights_per_year': 'Starship flights per year',
          'ramp_start': 'Starship ramp start', 'starship_success': 'Starship success rate', 'v3_multiplier': 'V3 capacity',
          'falcon_factor': 'Falcon rate 2027-28', 'leo_entry': 'Amazon Leo entry', 'leo_max_diversion': 'Amazon Leo strength',
          'cell_sigma': 'Demand concentration', 'reinvest_share': 'Reinvestment share', 'comp_churn': 'Competitor churn',
          'extra_countries': 'Extra countries'}

def part_baseline():
    # ---------- 1. baseline ----------
    rng = np.random.default_rng(1)
    draws = [draw(rng) for _ in range(N_BASE)]
    traj = {c: [] for c in ['Subscribers', 'Satellites in orbit', 'Service quality', 'Cumulative operating income']}
    rows = []
    for d in draws:
        df = twin.run({}, d)
        for c in traj: traj[c].append(df[c].values)
        rows.append({**{lab: d[k] for k, lab in INPUTS.items()}, **kpis(df)})
    t = df.index.values; base = pd.DataFrame(rows)
    base.to_csv(os.path.join(RESULTS, 'montecarlo_baseline_runs.csv'), index=False, float_format='%.5g')

    yr = 2021 + t / 12
    fig, ax = plt.subplots(2, 2, figsize=(14, 9))
    for a, (c, sc, title) in zip(ax.flat, [('Subscribers', 1e6, 'Subscribers (millions)'), ('Satellites in orbit', 1e3, 'Satellites in orbit (thousands)'),
                                           ('Service quality', 1, 'Service quality'), ('Cumulative operating income', 1e9, 'Cumulative operating income ($B)')]):
        X = np.array(traj[c]) / sc; p5, p25, p50, p75, p95 = np.percentile(X, [5, 25, 50, 75, 95], axis=0)
        a.fill_between(yr, p5, p95, color='C0', alpha=.18, label='5-95% of runs'); a.fill_between(yr, p25, p75, color='C0', alpha=.35, label='25-75%')
        a.plot(yr, p50, color='C0', lw=2, label='Median'); a.axvline(2026, color='gray', ls=':'); a.set_title(title); a.grid(alpha=.3)
        if c == 'Subscribers':
            a.scatter(2021 + SUBS_T / 12, SUBS_V, c='k', s=18, zorder=3, label='Reported (calibration)')
            a.scatter(2021 + HOLD_SUBS_T / 12, HOLD_SUBS_V, marker='D', facecolors='none', edgecolors='r', s=40, zorder=4, label='Reported 2026')
        if c == 'Satellites in orbit':
            a.scatter(2021 + SATS_T / 12, SATS_V / 1e3, c='k', s=18, zorder=3); a.scatter(2021 + HOLD_SATS_T / 12, HOLD_SATS_V / 1e3, marker='D', facecolors='none', edgecolors='r', s=40, zorder=4)
        if c == 'Service quality': a.axhline(0.9, color='orange', ls='--', alpha=.6, label='Congestion line'); a.axhline(0.6, color='r', ls='--', alpha=.6, label='Collapse line'); a.set_ylim(0.5, 1.02)
        a.legend(fontsize=7, loc='upper left' if c != 'Service quality' else 'lower right')
    fig.suptitle(f'Monte Carlo, baseline policy, {N_BASE} runs: calibrated history (2021-25) and uncertain projection (2026-28)', fontweight='bold')
    plt.tight_layout(); plt.savefig(os.path.join(RESULTS, 'montecarlo_fans.png'), dpi=130); plt.close()

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
    for a, (k, title, fmt) in zip(ax, [('Subscribers end (M)', 'Subscribers end 2028 (millions)', '{:.1f}M'), ('Operating income ($B)', 'Operating income 2026-28 ($B)', '${:.0f}B'),
                                       ('Lowest service quality', 'Lowest service quality 2026-28', '{:.2f}')]):
        x = base[k].values; a.hist(x, bins=30, color='C0', alpha=.75)
        p5, p50, p95 = np.percentile(x, [5, 50, 95])
        for v, ls in [(p5, ':'), (p50, '-'), (p95, ':')]: a.axvline(v, color='k', ls=ls, lw=1)
        a.set_title(f"{title}\nmedian {fmt.format(p50)}, 90% range {fmt.format(p5)} to {fmt.format(p95)}", fontsize=10); a.grid(alpha=.3)
    pc = base['Congestion episode (quality < 0.9 for 3+ months)'].mean(); pk = base['Service collapse (quality < 0.6 for 3+ months)'].mean()
    ax[2].text(0.03, 0.95, f"P(congestion episode) = {pc:.0%}\nP(service collapse) = {pk:.0%}", transform=ax[2].transAxes, va='top', fontsize=10, bbox=dict(fc='white', ec='#ccc'))
    plt.tight_layout(); plt.savefig(os.path.join(RESULTS, 'montecarlo_distributions.png'), dpi=130); plt.close()

    # ---------- 3. drivers ----------
    outs = ['Subscribers end (M)', 'Lowest service quality', 'Operating income ($B)']
    drv = pd.DataFrame({o: {lab: spearmanr(base[lab], base[o])[0] for lab in INPUTS.values()} for o in outs})
    drv.to_csv(os.path.join(RESULTS, 'montecarlo_drivers.csv'), float_format='%.3f')
    fig, ax = plt.subplots(1, 3, figsize=(16, 5))
    for a, o in zip(ax, outs):
        s = drv[o].reindex(drv[o].abs().sort_values().index)
        a.barh(s.index, s.values, color=['#D85A30' if v < 0 else '#185FA5' for v in s.values]); a.axvline(0, color='k', lw=.8)
        a.set_title(f"What drives: {o}", fontsize=10); a.set_xlim(-1, 1); a.grid(alpha=.3, axis='x'); a.tick_params(axis='y', labelsize=8)
    fig.suptitle('Rank correlation of each uncertain input with the outcome (blue: raises it, red: lowers it)', fontweight='bold')
    plt.tight_layout(); plt.savefig(os.path.join(RESULTS, 'montecarlo_drivers.png'), dpi=130); plt.close()



SEA = ['Calm', 'Disruptor price war', 'Recession, 12 months', 'Supply crunch', 'Perfect storm']
PARTS = os.path.join(RESULTS, 'montecarlo_risk_parts'); os.makedirs(PARTS, exist_ok=True)

def part_risk(i):
    sn = SEA[i]
    rng = np.random.default_rng(7); cell_draws = [draw(rng) for _ in range(N_CELL)]   # same draws in every cell
    rows = []
    for pn, pk in POLICIES.items():
        K = pd.DataFrame([kpis(twin.run({**SHOCKS[sn], **pk}, d)) for d in cell_draws])
        rows.append({'Sea state': sn, 'Policy': pn, 'Runs': N_CELL,
                     'P(congestion episode)': K['Congestion episode (quality < 0.9 for 3+ months)'].mean(),
                     'P(service collapse)': K['Service collapse (quality < 0.6 for 3+ months)'].mean(),
                     'Subscribers end median (M)': K['Subscribers end (M)'].median(),
                     'Free cash flow median ($B)': K['Free cash flow ($B)'].median(),
                     'Free cash flow worst 5% ($B)': K['Free cash flow ($B)'].quantile(0.05),
                     'Operating income median ($B)': K['Operating income ($B)'].median()})
    pd.DataFrame(rows).to_csv(os.path.join(PARTS, f'{i}.csv'), index=False)
    print('done:', sn, flush=True)

def part_riskplot():
    risk = pd.concat([pd.read_csv(os.path.join(PARTS, f'{i}.csv')) for i in range(len(SEA))])
    risk.to_csv(os.path.join(RESULTS, 'montecarlo_risk_table.csv'), index=False, float_format='%.3f')
    pols = list(POLICIES)
    fig, ax = plt.subplots(1, 3, figsize=(20, 5.8))
    for a, (k, cm, fmt, title, vr) in zip(ax, [('P(congestion episode)', 'RdYlGn_r', '{:.0%}', 'Probability of a 3-month congestion episode', (0, 1)),
                                               ('P(service collapse)', 'RdYlGn_r', '{:.0%}', 'Probability of service collapse', (0, 0.3)),
                                               ('Free cash flow median ($B)', 'RdYlGn', '{:.0f}', 'Median free cash flow 2026-28 ($B)', (None, None))]):
        M = risk.pivot(index='Sea state', columns='Policy', values=k).loc[SEA, pols].values
        a.imshow(M, cmap=cm, aspect='auto', vmin=vr[0], vmax=vr[1])
        for i in range(len(SEA)):
            for j in range(len(pols)): a.text(j, i, fmt.format(M[i, j]), ha='center', va='center', fontsize=8.5)
        a.set_xticks(range(len(pols)), [p.replace(' (baseline)', '\n(baseline)') for p in pols], rotation=35, ha='right', fontsize=8)
        a.set_yticks(range(len(SEA)), SEA if a is ax[0] else [''] * len(SEA)); a.set_title(title, fontsize=10)
    fig.suptitle(f'Risk table: each policy under each sea state, {N_CELL} uncertain futures per cell', fontweight='bold')
    plt.tight_layout(); plt.savefig(os.path.join(RESULTS, 'montecarlo_risk_matrix.png'), dpi=130); plt.close()
    print('saved results')


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        part_baseline(); [part_risk(i) for i in range(len(SEA))]; part_riskplot()
    elif args[0] == 'baseline': part_baseline()
    elif args[0] == 'risk': part_risk(int(args[1]))
    elif args[0] == 'riskplot': part_riskplot()
