"""Build data/starlink_twin_data.xlsx: the observed data, parameters and every result table in one workbook.

Run after the analysis scripts and export_raw_data.py. Run from this folder: python make_workbook.py
Everything is read from the CSV files in ../data and ../results, and the parameter tables from ../docs/model_equations.md.
Two sheets use formulas: Model_vs_observed (errors) and Risk_check (risk table rebuilt from the run-level data).
"""
import os, re
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA, RES, DOCS = (os.path.join(ROOT, d) for d in ('data', 'results', 'docs'))
FONT = 'Arial'
HEAD_FILL = PatternFill('solid', start_color='1F3864'); HEAD_FONT = Font(name=FONT, size=10, bold=True, color='FFFFFF')
BODY = Font(name=FONT, size=10); BOLD = Font(name=FONT, size=10, bold=True); TITLE = Font(name=FONT, size=14, bold=True)
NOTE = Font(name=FONT, size=9, italic=False, color='595959')


def tables_in(md_text, heading):
    """Rows of the first markdown table after a heading line that contains `heading`."""
    lines = md_text.split('\n'); start = next(i for i, l in enumerate(lines) if heading in l and l.lstrip().startswith(('#', 'Countries', 'Starlink', 'Falcon')))
    rows = []
    for l in lines[start + 1:]:
        if l.startswith('|'):
            cells = [c.strip().replace('`', '') for c in l.strip().strip('|').split('|')]
            if set(''.join(cells)) <= set('-: '): continue
            rows.append(cells)
        elif rows: break
    return pd.DataFrame(rows[1:], columns=rows[0])


def write_sheet(wb, name, df, widths=None, formats=None):
    ws = wb.create_sheet(name)
    ws.append(list(df.columns))
    for row in df.itertuples(index=False):
        ws.append([None if (isinstance(v, float) and pd.isna(v)) else (v.item() if hasattr(v, 'item') else v) for v in row])
    for c in ws[1]: c.font, c.fill, c.alignment = HEAD_FONT, HEAD_FILL, Alignment(wrap_text=True, vertical='center')
    for row in ws.iter_rows(min_row=2):
        for c in row: c.font = BODY
    for j, col in enumerate(df.columns, 1):
        w = max([len(str(col)) * 0.9] + [len(str(v)) for v in df[col].head(300)]) + 2
        ws.column_dimensions[get_column_letter(j)].width = min(max(w, 9), 48 if not widths else widths.get(col, 48))
        fmt = (formats or {}).get(col)
        if fmt is None and pd.api.types.is_float_dtype(df[col]):
            fmt = '0.0%' if col.startswith('P(') else '#,##0.000'
        if fmt:
            for r in range(2, len(df) + 2): ws.cell(r, j).number_format = fmt
    ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions; ws.row_dimensions[1].height = 32
    return ws


wb = Workbook(); wb.remove(wb.active)
readme = wb.create_sheet('README')

# ---------- observed data ----------
obs = pd.read_csv(os.path.join(DATA, 'observed_data.csv'))
write_sheet(wb, 'Observed_data', obs, widths={'source': 60})

# ---------- model against observed, with formulas ----------
cmp_ = pd.read_csv(os.path.join(DATA, 'model_vs_observed.csv'))
ws = write_sheet(wb, 'Model_vs_observed', cmp_, formats={'Observed': '#,##0.000', 'Model': '#,##0.000'})
n = len(cmp_) + 1
ws['H1'], ws['I1'] = 'Error (model - observed) / observed', 'Absolute error'
for c in (ws['H1'], ws['I1']): c.font, c.fill, c.alignment = HEAD_FONT, HEAD_FILL, Alignment(wrap_text=True, vertical='center')
for r in range(2, n + 1):
    ws[f'H{r}'] = f'=(G{r}-F{r})/F{r}'; ws[f'I{r}'] = f'=ABS(H{r})'
    for col in 'HI': ws[f'{col}{r}'].number_format = '0.0%'; ws[f'{col}{r}'].font = BODY
ws.column_dimensions['H'].width = 18; ws.column_dimensions['I'].width = 12
ws['K1'], ws['L1'], ws['M1'], ws['N1'] = 'Series', 'Use', 'Points', 'Mean absolute error'
for c in (ws['K1'], ws['L1'], ws['M1'], ws['N1']): c.font, c.fill = HEAD_FONT, HEAD_FILL
summary = [('subscribers', 'calibration'), ('satellites_in_orbit', 'calibration'), ('median_download_speed_us', 'calibration'),
           ('subscribers', 'holdout'), ('satellites_in_orbit', 'holdout'), ('connectivity_revenue', 'holdout'), ('operating_income', 'holdout')]
for i, (s, u) in enumerate(summary, 2):
    ws[f'K{i}'], ws[f'L{i}'] = s, u
    ws[f'M{i}'] = f'=COUNTIFS($A$2:$A${n},K{i},$D$2:$D${n},L{i})'
    ws[f'N{i}'] = f'=AVERAGEIFS($I$2:$I${n},$A$2:$A${n},K{i},$D$2:$D${n},L{i})'
    ws[f'N{i}'].number_format = '0.0%'
    for col in 'KLMN': ws[f'{col}{i}'].font = BODY
for col, w in zip('KLMN', (26, 13, 8, 20)): ws.column_dimensions[col].width = w
ws['K10'] = ('The starting subscriber point (Jan 2021) is the initial value, so its error is zero by construction and the headline 16% leaves it out. '
             'Revenue and operating income are summed over the matching year or quarter.')
ws['K10'].font = NOTE

# ---------- parameters ----------
eq = open(os.path.join(DOCS, 'model_equations.md')).read()
write_sheet(wb, 'Parameters_fixed', tables_in(eq, '6.1 Fixed values'), widths={'Basis': 90})
write_sheet(wb, 'Parameters_uncertain', tables_in(eq, '6.2 Uncertain values'), widths={'Basis': 90, 'Distribution': 40})
for sheet, head in (('Lookup_countries', 'Countries served'), ('Lookup_ARPU', 'Starlink ARPU'), ('Lookup_Falcon_rate', 'Falcon Starlink launch rate')):
    write_sheet(wb, sheet, tables_in(eq, head), widths={'Basis': 80})

# ---------- model output and results ----------
write_sheet(wb, 'Monthly_output', pd.read_csv(os.path.join(RES, 'trajectories_central.csv')),
            formats={'Subscribers': '#,##0', 'Satellites in orbit': '#,##0', 'Constellation capacity': '#,##0', 'Revenue': '#,##0', 'Operating cost': '#,##0',
                     'Capex': '#,##0', 'Operating cash flow': '#,##0', 'Cumulative operating income': '#,##0', 'Cumulative free cash flow': '#,##0', 'Month': '0'})
write_sheet(wb, 'WhatIf', pd.read_csv(os.path.join(RES, 'whatif_matrix.csv')))
write_sheet(wb, 'MC_baseline_500', pd.read_csv(os.path.join(RES, 'montecarlo_baseline_runs.csv')), formats={'Market size': '#,##0'})
risk = pd.read_csv(os.path.join(RES, 'montecarlo_risk_table.csv'))
write_sheet(wb, 'MC_risk_table', risk)
runs = pd.read_csv(os.path.join(RES, 'montecarlo_all_runs.csv'))
wr = write_sheet(wb, 'MC_all_runs', runs, formats={'Market size': '#,##0', 'Run': '0'})
write_sheet(wb, 'MC_drivers', pd.read_csv(os.path.join(RES, 'montecarlo_drivers.csv')))
write_sheet(wb, 'Optim_policies', pd.read_csv(os.path.join(RES, 'optimisation_best_policies.csv')))
write_sheet(wb, 'Optim_2022_rival', pd.read_csv(os.path.join(RES, 'optimisation_envelope2022.csv')))
write_sheet(wb, 'Sens_one_at_a_time', pd.read_csv(os.path.join(RES, 'sensitivity_oat.csv')))
write_sheet(wb, 'Sens_launch_delay', pd.read_csv(os.path.join(RES, 'sensitivity_launch_delay.csv')))
write_sheet(wb, 'Sens_robustness', pd.read_csv(os.path.join(RES, 'sensitivity_robustness.csv')))

# ---------- source tables (figures taken from public sources) ----------
SRC = os.path.join(DATA, 'source_tables')
idx = pd.read_csv(os.path.join(SRC, '00_index.csv'), dtype=str)
idx.insert(0, 'sheet', ['Src_' + f[:2] for f in idx['file']])
write_sheet(wb, 'Source_index', idx, widths={'section': 60, 'columns': 70})
for f in idx['file']:
    write_sheet(wb, 'Src_' + f[:2], pd.read_csv(os.path.join(SRC, f), dtype=str).fillna(''), widths={'Source': 60, 'Fact': 90, 'Note': 80, 'How it is used': 60})

# ---------- risk table rebuilt from the run-level data (formulas) ----------
cols = {c: get_column_letter(i + 1) for i, c in enumerate(runs.columns)}
last = len(runs) + 1
rng = lambda c: f"MC_all_runs!${cols[c]}$2:${cols[c]}${last}"
CONG, COLL, FCF = 'Congestion episode (quality < 0.9 for 3+ months)', 'Service collapse (quality < 0.6 for 3+ months)', 'Free cash flow ($B)'
rc = wb.create_sheet('Risk_check')
heads = ['Sea state', 'Policy', 'Runs', 'P(congestion) rebuilt', 'P(congestion) in risk table', 'Difference', 'P(collapse) rebuilt', 'P(collapse) in risk table',
         'Difference', 'Mean free cash flow ($B)']
rc.append(heads)
for c in rc[1]: c.font, c.fill, c.alignment = HEAD_FONT, HEAD_FILL, Alignment(wrap_text=True, vertical='center')
for i, r in enumerate(risk.itertuples(index=False), 2):
    rc[f'A{i}'], rc[f'B{i}'] = r[0], r[1]
    crit = f'{rng("Sea state")},$A{i},{rng("Policy")},$B{i}'
    rc[f'C{i}'] = f'=COUNTIFS({crit})'
    rc[f'D{i}'] = f'=COUNTIFS({crit},{rng(CONG)},TRUE)/C{i}'
    rc[f'E{i}'] = f'=SUMIFS(MC_risk_table!$D$2:$D${len(risk) + 1},MC_risk_table!$A$2:$A${len(risk) + 1},$A{i},MC_risk_table!$B$2:$B${len(risk) + 1},$B{i})'
    rc[f'F{i}'] = f'=D{i}-E{i}'
    rc[f'G{i}'] = f'=COUNTIFS({crit},{rng(COLL)},TRUE)/C{i}'
    rc[f'H{i}'] = f'=SUMIFS(MC_risk_table!$E$2:$E${len(risk) + 1},MC_risk_table!$A$2:$A${len(risk) + 1},$A{i},MC_risk_table!$B$2:$B${len(risk) + 1},$B{i})'
    rc[f'I{i}'] = f'=G{i}-H{i}'
    rc[f'J{i}'] = f'=AVERAGEIFS({rng(FCF)},{crit})'
    for col in 'ABCDEFGHIJ': rc[f'{col}{i}'].font = BODY
    for col in 'DEFGHI': rc[f'{col}{i}'].number_format = '0.0%'
    rc[f'J{i}'].number_format = '#,##0.00'
nr = len(risk) + 3
rc[f'A{nr}'] = 'Largest difference from the risk table (rounding only)'; rc[f'A{nr}'].font = BOLD
rc[f'F{nr}'] = f'=MAX(MAX(F2:F{nr - 2}),-MIN(F2:F{nr - 2}))'; rc[f'I{nr}'] = f'=MAX(MAX(I2:I{nr - 2}),-MIN(I2:I{nr - 2}))'
for col in 'FI': rc[f'{col}{nr}'].number_format = '0.00%'; rc[f'{col}{nr}'].font = BOLD
rc[f'A{nr + 1}'] = 'The risk table in MC_risk_table is rounded to three decimals, so differences up to 0.05% are rounding. This sheet shows that the table comes from the 12,000 runs in MC_all_runs.'
rc[f'A{nr + 1}'].font = NOTE
for col, w in zip('ABCDEFGHIJ', (24, 32, 8, 14, 14, 11, 14, 14, 11, 16)): rc.column_dimensions[col].width = w
rc.freeze_panes = 'A2'; rc.row_dimensions[1].height = 45

# ---------- README sheet ----------
readme.column_dimensions['A'].width = 24; readme.column_dimensions['B'].width = 100
readme['A1'] = 'Starlink digital twin: data workbook'; readme['A1'].font = TITLE
readme['A2'] = 'Every table behind the project in one place. All numbers come from the model, the analysis scripts and the cited public sources. Month 0 is January 2021 and month 96 is December 2028.'
readme['A2'].font = BODY
sheets = [
    ('Observed_data', 'Public figures used to set up and test the model: subscribers, satellites in orbit, median download speed, revenue and operating income. "use" says calibration (2021 to 2025) or holdout (2026). Sources are in each row'),
    ('Model_vs_observed', 'Each observed point next to the model value for the same month or period, with the error worked out by formula and a summary by series'),
    ('Parameters_fixed', 'Every fixed model value with its unit and basis (sourced, derived, estimated or assumed)'),
    ('Parameters_uncertain', 'Every uncertain input with the distribution it is drawn from in the Monte Carlo runs'),
    ('Lookup_countries, Lookup_ARPU, Lookup_Falcon_rate', 'The three lookup tables that drive the model over time: countries served, average revenue per user, Falcon launch rate'),
    ('Monthly_output', 'Month-by-month model output (subscribers, satellites, capacity, service quality, speed, churn, revenue, costs, capex, cash flow) for each shock and policy, central values'),
    ('WhatIf', 'One shock at a time, each policy: subscribers, lowest service quality, congestion and collapse flags, income and free cash flow'),
    ('MC_baseline_500', 'The 500 random futures for the current policy: the 13 drawn inputs and the outcomes of each run'),
    ('MC_all_runs', 'Every run behind the risk table: 5 sea states x 8 policies x 300 futures = 12,000 rows, with the drawn inputs and outcomes. The same 300 futures are used in every cell'),
    ('MC_risk_table', 'The risk table: chance of a congestion episode and of collapse, median subscribers and cash flow, for each policy in each sea state'),
    ('Risk_check', 'Rebuilds the congestion and collapse probabilities from MC_all_runs by formula and compares them with MC_risk_table'),
    ('MC_drivers', 'Rank correlation of each uncertain input with each outcome'),
    ('Source_index, Src_01 to Src_17', 'The figures taken from public sources (SpaceX filings, trackers, news), kept in the shape of the source tables, with the source named in each row. Source_index lists what each sheet holds'),
    ('Optim_policies', 'The policies the Bayesian optimiser found for each risk limit, re-checked on 300 new futures'),
    ('Optim_2022_rival', 'The 2022 counterfactual: a cheap rival enters and the optimiser looks for the safest response'),
    ('Sens_one_at_a_time', 'Fifteen inputs moved to the ends of their ranges one at a time'),
    ('Sens_launch_delay, Sens_robustness', 'Launch delay from 1 to 9 months, and the optimised policy against 14 parameter extremes'),
]
readme['A4'], readme['B4'] = 'Sheet', 'What it holds'
for c in (readme['A4'], readme['B4']): c.font, c.fill = HEAD_FONT, HEAD_FILL
for i, (a, b) in enumerate(sheets, 5):
    readme[f'A{i}'], readme[f'B{i}'] = a, b
    readme[f'A{i}'].font, readme[f'B{i}'].font = BOLD, BODY
    readme[f'B{i}'].alignment = Alignment(wrap_text=True, vertical='top'); readme[f'A{i}'].alignment = Alignment(wrap_text=True, vertical='top')
k = len(sheets) + 6
for line in ['Units: result tables give subscribers in millions and money in US dollar billions, as the column names say. Monthly_output is in plain counts and dollars (a 10,000 in Subscribers means 10,000 people). Speed is in Mbps.',
             'Service quality is capacity per subscriber against full speed, so 1.0 is full speed. A congestion episode is quality below 0.9 for 3 months or more, and collapse is quality below 0.6 for 3 months or more, measured over 2026 to 2028.',
             'Everything except Model_vs_observed and Risk_check is values written by the scripts in the analysis folder, so the sheets match the CSV files in data/ and results/.']:
    readme[f'A{k}'] = line; readme[f'A{k}'].font = BODY; k += 1

wb.move_sheet('README', offset=-wb.index(wb['README']))
out = os.path.join(DATA, 'starlink_twin_data.xlsx'); wb.save(out); print('saved', out)
