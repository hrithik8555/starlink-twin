"""What-If suite: every shock in the library under every operator policy, run through the Vensim model (pySD).

Outputs (in ../results): whatif_matrix.csv, whatif_trajectories.png, whatif_policy_matrix.png
Runtime about 4 minutes (80 runs x ~3 s). Use --fast to run on the Python reference engine instead (seconds).
"""
import os, sys, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from twin import Twin, SHOCKS, POLICIES, kpis, RESULTS

twin = Twin('fast' if '--fast' in sys.argv else 'vensim')
rows, runs = [], {}
for sn, sk in SHOCKS.items():
    for pn, pk in POLICIES.items():
        df = twin.run({**sk, **pk})
        if pn == 'Build at full rate (baseline)': runs[sn] = df
        rows.append({'Shock': sn, 'Policy': pn, **kpis(df)})
    print(f"done: {sn}")
res = pd.DataFrame(rows)
res.to_csv(os.path.join(RESULTS, 'whatif_matrix.csv'), index=False, float_format='%.4f')

# figure 1: what each shock does under the baseline policy
fig, ax = plt.subplots(2, 2, figsize=(14, 9)); cmap = plt.get_cmap('tab10')
panels = [('Subscribers', 1e6, 'Subscribers (millions)'), ('Service quality', 1, 'Service quality'),
          ('Satellites in orbit', 1e3, 'Satellites in orbit (thousands)'), ('Cumulative operating income', 1e9, 'Cumulative operating income ($B)')]
for a, (col, sc, title) in zip(ax.flat, panels):
    for i, (sn, df) in enumerate(runs.items()):
        m = df.index >= 48
        a.plot(2021 + df.index[m] / 12, df[col].values[m] / sc, lw=2.4 if sn == 'Calm' else 1.4, color='k' if sn == 'Calm' else cmap(i % 10), label=sn)
    a.axvline(2027, color='gray', ls=':', lw=1); a.set_title(title); a.grid(alpha=.3)
    if col == 'Service quality': a.axhline(0.6, color='r', ls='--', alpha=.5)
ax[0, 0].legend(fontsize=7.5, loc='upper left'); fig.suptitle('What-If: shocks hitting in 2027, operator keeps the baseline policy (run in the Vensim model)', fontweight='bold')
plt.tight_layout(); plt.savefig(os.path.join(RESULTS, 'whatif_trajectories.png'), dpi=130); plt.close()

# figure 2: shock x policy matrix
pols, shocks = list(POLICIES), list(SHOCKS)
fig, ax = plt.subplots(1, 3, figsize=(20, 7.5))
for a, (k, cm, fmt, title) in zip(ax, [('Lowest service quality', 'RdYlGn', '{:.2f}', 'Lowest service quality 2026-28'),
                                       ('Subscribers end (M)', 'Blues', '{:.1f}', 'Subscribers end 2028 (millions)'),
                                       ('Free cash flow ($B)', 'RdYlGn', '{:.0f}', 'Free cash flow 2026-28 ($B)')]):
    M = res.pivot(index='Shock', columns='Policy', values=k).loc[shocks, pols].values
    im = a.imshow(M, cmap=cm, aspect='auto', vmin=(0.5 if k == 'Lowest service quality' else None), vmax=(1.0 if k == 'Lowest service quality' else None))
    for i in range(len(shocks)):
        for j in range(len(pols)):
            a.text(j, i, fmt.format(M[i, j]), ha='center', va='center', fontsize=8)
    a.set_xticks(range(len(pols)), [p.replace(' (baseline)', '\n(baseline)') for p in pols], rotation=35, ha='right', fontsize=8)
    a.set_yticks(range(len(shocks)), shocks if a is ax[0] else [''] * len(shocks), fontsize=8.5); a.set_title(title)
fig.suptitle('What-If matrix: each shock (rows) under each operator policy (columns)', fontweight='bold')
plt.tight_layout(); plt.savefig(os.path.join(RESULTS, 'whatif_policy_matrix.png'), dpi=130); plt.close()
print("saved results")
