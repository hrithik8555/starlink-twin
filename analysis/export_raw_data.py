"""Export the raw model data as CSV files (the Excel workbook is built from these by make_workbook.py).

  python export_raw_data.py monthly        month-by-month model output for every shock and policy (central values)
  python export_raw_data.py compare        model against the observed data, with the error for every point
  python export_raw_data.py runs 0..4      one run per row for one sea state (8 policies x 300 futures each)
  python export_raw_data.py combine        join the five parts into results/montecarlo_all_runs.csv

Outputs: ../results/trajectories_central.csv, ../data/model_vs_observed.csv, ../results/montecarlo_all_runs.csv
The runs use the same draws as montecarlo.py (seed 7), so they add up to montecarlo_risk_table.csv.
"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'reference_model'))
from twin import Twin, SHOCKS, POLICIES, kpis, RESULTS
from monte_carlo import draw
from montecarlo import INPUTS, SEA, N_CELL

DATA = os.path.join(ROOT, 'data')
PARTS = os.path.join(RESULTS, 'montecarlo_all_runs_parts')
twin = Twin('fast')


def date_of(month):
    y, m = divmod(int(round(month)), 12)
    return f"{2021 + y}-{m + 1:02d}"


def monthly():
    rows = []
    for sn, sk in SHOCKS.items():
        for pn, pk in POLICIES.items():
            df = twin.run({**sk, **pk})
            df = df[np.isclose(df.index.values % 1, 0)]
            out = df.reset_index().rename(columns={'index': 'Month'})
            out.insert(0, 'Policy', pn); out.insert(0, 'Shock', sn)
            out.insert(3, 'Date', [date_of(t) for t in out['Month']])
            rows.append(out)
    allr = pd.concat(rows)
    allr.to_csv(os.path.join(RESULTS, 'trajectories_central.csv'), index=False, float_format='%.6g')
    print('trajectories_central.csv', allr.shape)


def compare():
    obs = pd.read_csv(os.path.join(DATA, 'observed_data.csv'))
    df = twin.run({}); t = df.index.values; dt = t[1] - t[0]
    at = lambda col, x: float(np.interp(x, t, df[col].values))
    win = lambda col, a, b: float(df[col].values[(t >= a) & (t < b)].sum() * dt)
    windows = {'2023 (full year)': (24, 36), '2024 (full year)': (36, 48), '2025 (full year)': (48, 60), '2026 Q1': (60, 63), '2026 Q2': (63, 66)}
    rows = []
    for _, r in obs.iterrows():
        s, m = r['series'], float(r['model_month'])
        if s == 'subscribers': model = at('Subscribers', m) / 1e6
        elif s == 'satellites_in_orbit': model = at('Satellites in orbit', m)
        elif s == 'median_download_speed_us': model = at('Modelled speed', m)
        elif s == 'connectivity_revenue': model = win('Revenue', *windows[r['date']]) / 1e9
        elif s == 'operating_income': model = (win('Revenue', *windows[r['date']]) - win('Operating cost', *windows[r['date']])) / 1e9
        else: continue
        rows.append({'Series': s, 'Date': r['date'], 'Model month': m, 'Use': r['use'], 'Unit': r['unit'], 'Observed': r['value'], 'Model': round(model, 4)})
    pd.DataFrame(rows).to_csv(os.path.join(DATA, 'model_vs_observed.csv'), index=False)
    print('model_vs_observed.csv', len(rows))


def runs(i):
    os.makedirs(PARTS, exist_ok=True); sn = SEA[i]
    rng = np.random.default_rng(7); draws = [draw(rng) for _ in range(N_CELL)]     # same draws in every cell
    rows = []
    for pn, pk in POLICIES.items():
        for j, d in enumerate(draws, 1):
            k = kpis(twin.run({**SHOCKS[sn], **pk}, d))
            rows.append({'Sea state': sn, 'Policy': pn, 'Run': j, **{lab: d[key] for key, lab in INPUTS.items()}, **k})
    pd.DataFrame(rows).to_csv(os.path.join(PARTS, f'{i}.csv'), index=False, float_format='%.5g')
    print('done:', sn, len(rows), flush=True)


def combine():
    allr = pd.concat([pd.read_csv(os.path.join(PARTS, f'{i}.csv')) for i in range(len(SEA))])
    allr.to_csv(os.path.join(RESULTS, 'montecarlo_all_runs.csv'), index=False)
    print('montecarlo_all_runs.csv', allr.shape)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'monthly': monthly()
    elif a and a[0] == 'compare': compare()
    elif a and a[0] == 'runs': runs(int(a[1]))
    elif a and a[0] == 'combine': combine()
    else: print(__doc__)
