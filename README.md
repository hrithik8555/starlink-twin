# Digital Twin of a LEO Satellite Internet Constellation

A System Dynamics digital twin of the Starlink network, January 2021 to December 2028. It links subscribers, satellites, service quality, cash flow and a competitor, and it is used to ask one question: if something goes wrong in 2027, which operating policy keeps service quality acceptable at the lowest cost?

The model is built in Vensim, copied into Python so it can run thousands of times, and wrapped with What-If scenarios, Monte Carlo risk estimates, Bayesian optimisation of the operating policy and a sensitivity analysis. A single-file dashboard lets you try shocks and policies in a browser.

## What it found

- Calm baseline: about 30.9M subscribers at the end of 2028. Across random futures the median is 29.2M, with a 90% range of 21.3M to 36.8M.
- In mid-2022 a 2.5 times sign-up surge would have collapsed service. By 2027 it takes about a 23 times surge, because Starship can refill lost capacity quickly. The bigger risk now is commercial: a price war cuts 2026 to 2028 operating income by about 44%.
- Planning capacity lean is the riskiest policy. It gives a 93% chance of a congestion episode even in calm conditions, and an 11% chance of collapse in a supply crunch.
- Asking the optimiser for maximum profit only gives "raise the price" or "build everything", which needs no twin. So the question was turned around: for a given risk limit, which policy keeps the most free cash flow? The best 5% policy (plan about 2 times the capacity needed, 25% extra launches, stop selling at 84% of capacity) keeps roughly the same cash as the current policy ($48.2B against $47.6B) and cuts congestion risk from 11% to 3%. Both were tested on the same 300 new random futures.
- Demand concentration and base churn move the results most. Both are assumptions, so they are the inputs most worth measuring better.

## How well it fits

| Measure | Period | Average error |
| --- | --- | --- |
| Satellites in orbit | 2021 to 2025 | 5% |
| Subscribers | 2021 to 2025 | 16% |
| Median download speed (Ookla) | 2022 to 2025 | 12% |
| Satellites, held out | Mar and Sep 2026 | 1% |
| Subscribers, held out | Mar and Jun 2026 | 5% |

Data from 2021 to 2025 was used to set up the model. January to September 2026 was kept aside and only compared at the end. Money is the weak spot: operating income is too high for 2026 (model $4.2B against $2.8B reported for the first half), so money results are used to compare policies, not as a forecast. Every limitation is listed in `docs/model_equations.md` section 10.4.

## What is where

| Folder | What it holds |
| --- | --- |
| `docs/` | Problem statement and solution overview (PDF), model equations with the basis of every value, test report, data sources, and the figures they use |
| `vensim/` | The Vensim model, plus the Python generator that writes it from one file of equations, and a script that checks it against the Python copy |
| `reference_model/` | Python copy of the model (same results, about 120 times faster), parameters, observed data, shock library, Monte Carlo wrapper |
| `analysis/` | What-If, Monte Carlo, optimisation and sensitivity scripts |
| `results/` | Tables and figures produced by the analysis scripts |
| `dashboard/` | The interactive dashboard (one HTML file that works offline), three static snapshots and its source |
| `data/` | Observed data, the model against observed, the source tables behind them, one Excel workbook with every data table, and test cases for the dashboard's JavaScript copy. See `data/README.md` |

Start with `docs/solution_overview.pdf`, then open `vensim/starlink_dt_model.mdl` in Vensim PLE (tested on 10.5.2) and `dashboard/starlink_twin_console.html` in a browser.

The Vensim folder has three versions of the same model: `starlink_dt_model.mdl` (drawn in three views, the main one), `starlink_dt_model_single_view.mdl` (one view) and `starlink_dt_equations.mdl` (equations only, no diagram).

## How it is built

Why stock and flow. The question is about the whole network, there is no per-user data, and the model has to run thousands of times. An agent-based model would be finer than the question needs. Local congestion still matters, so demand is split into five density levels, from quiet areas to sold-out ones.

Why three copies of the model. The Vensim model is the main one. pySD runs it from Python at about 3 seconds per run, which is too slow for thousands of Monte Carlo and optimisation runs. So there is a Python copy at about 0.025 seconds per run, and a JavaScript copy inside the dashboard at under a millisecond. The Python copy matches Vensim on 19 scenarios, and the JavaScript copy matches Python on 60 test runs.

Where the values come from. Every value is marked as sourced (a published figure), derived (worked out from sourced figures), estimated (fitted to history, only the adoption rates and the V2 Mini rollout timing) or assumed (a judgement where no data exists, tested in the sensitivity analysis). The full tables are in `docs/model_equations.md`.

Time. Month 0 is January 2021 and month 96 is December 2028, with a time step of 0.125 months.

## Running it

Python 3.11 or newer.

```
pip install -r requirements.txt
```

Check that the Vensim model and the Python copy agree (19 scenarios, about 1 minute):

```
cd vensim
python verify_vensim.py starlink_dt_model.mdl
```

Analysis scripts (run from `analysis/`). The long ones are split into parts that save their progress, so each command finishes in a few minutes:

```
python whatif.py
python montecarlo.py baseline
python montecarlo.py risk 0      (then 1, 2, 3, 4)
python montecarlo.py riskplot
python optimise.py search Calm 150
python optimise.py search "Perfect storm" 150
python optimise.py frontier
python optimise.py envelope2022
python sensitivity.py oat
python sensitivity.py delay
python sensitivity.py robust
```

Raw data exports (month-by-month model output, all 12,000 Monte Carlo runs, model against observed) and the Excel workbook:

```
python export_raw_data.py monthly
python export_raw_data.py compare
python export_raw_data.py runs 0      (then 1, 2, 3, 4)
python export_raw_data.py combine
python export_source_tables.py
python make_workbook.py
```

The optimiser saves its studies in `results/optimisation/`. Running `search` again adds trials to the saved study, so delete the `.db` file first to start fresh.

The What-If and sensitivity runs use the Vensim model through pySD. The Monte Carlo and optimisation runs use the Python copy.

To rebuild the Vensim files after changing an equation, edit `vensim/generator/equations.py`, then run `make_mdl.py` and `make_sketch_views.py` from `vensim/generator/` (the usage line is at the top of each script).

## Limits

- No live data. The twin is updated by hand from public reports, so it is only as current as the last report.
- The market size cannot be pinned down from history (anything from 30M to 200M fits equally well), so it is treated as uncertain.
- Demand concentration and base churn are assumptions with no direct data.
- The whole network is one model. Countries, beams and ground stations are not modelled.
- Nothing is valued after 2028, which is why a price rise looks good in the results.
- Policies are fixed settings chosen at the start. Rules that react to the state of the system, or learned by reinforcement learning, are a natural next step.

Public data only. Sources and links are in `docs/data_sources.md`.
