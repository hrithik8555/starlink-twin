# Data

Raw data behind the project. The same tables are in `starlink_twin_data.xlsx` (one sheet each, with a README sheet at the front) and as CSV files.

Month 0 is January 2021 and month 96 is December 2028. Money in result tables is in US dollar billions and subscribers in millions, as the column names say. The monthly output uses plain counts and dollars.

## Files in this folder

| File | What it is |
| --- | --- |
| `observed_data.csv` | 37 public figures: subscribers, satellites in orbit, median download speed, revenue and operating income. The `use` column says calibration (2021 to 2025) or holdout (2026), and `source` names where each number came from |
| `model_vs_observed.csv` | Each observed point next to the model value for the same month or period |
| `starlink_twin_data.xlsx` | Everything below in one workbook |
| `js_port_test_cases.json` | 60 test cases used to check the dashboard's JavaScript copy of the model |

## Source tables

`source_tables/` holds every table from `docs/data_sources.md` as a CSV (17 tables, with `00_index.csv` listing them): subscriber announcements, satellite counts, launch milestones, Ookla speeds, countries served, SpaceX S-1 financials, satellite generations, Starship, Amazon Leo, price elasticity estimates and the stress-test anchors. Each row names its source. The same tables are in the workbook as Source_index and Src_01 to Src_17.

These are figures copied from public reports (the SpaceX S-1 and 10-Q, Jonathan McDowell's catalogue as quoted in news, Ookla reports, KeepTrack and others), not the raw datasets themselves. For the raw files, go to the original publishers. `observed_data.csv` is the cleaned subset of these that the model is set up and tested against.

## In the results folder

| File | Rows | What it is |
| --- | --- | --- |
| `trajectories_central.csv` | 7,760 | Month-by-month model output for each shock and policy at central values |
| `whatif_matrix.csv` | | One shock at a time against each policy |
| `montecarlo_baseline_runs.csv` | 500 | Random futures for the current policy: the 13 drawn inputs and the outcomes |
| `montecarlo_all_runs.csv` | 12,000 | 5 sea states x 8 policies x 300 futures. The same 300 futures are used in every cell |
| `montecarlo_risk_table.csv` | 40 | Chance of a congestion episode and of collapse for each policy in each sea state, built from the runs above |
| `montecarlo_drivers.csv` | | Rank correlation of each uncertain input with each outcome |
| `optimisation_best_policies.csv`, `optimisation_envelope2022.csv` | | Policies found by the optimiser, and the 2022 rival case |
| `sensitivity_oat.csv`, `sensitivity_launch_delay.csv`, `sensitivity_robustness.csv` | | One-at-a-time ranges, launch delay, and the optimised policy against parameter extremes |

## Workbook sheets

README, Observed_data, Source_index, Src_01 to Src_17, Model_vs_observed, Parameters_fixed, Parameters_uncertain, Lookup_countries, Lookup_ARPU, Lookup_Falcon_rate, Monthly_output, WhatIf, MC_baseline_500, MC_risk_table, MC_all_runs, MC_drivers, Optim_policies, Optim_2022_rival, Sens_one_at_a_time, Sens_launch_delay, Sens_robustness, Risk_check.

Two sheets use live formulas. Model_vs_observed works out the error for each point and the average by series. Risk_check rebuilds the congestion and collapse chances from the 12,000 runs and compares them with the risk table (they match to rounding). The other sheets hold values written by the scripts.

## Definitions

Service quality is capacity per subscriber against full speed, so 1.0 is full speed. A congestion episode is quality below 0.9 for 3 months or more. Collapse is quality below 0.6 for 3 months or more. Both are measured over 2026 to 2028.

## Notes

The starting subscriber point (January 2021) is the model's initial value, so its error is zero. The headline 16% subscriber error leaves it out.
Operating income is the weakest fit: the model over-predicts it in 2026.
Rebuild with `analysis/export_raw_data.py` and `analysis/make_workbook.py`.
