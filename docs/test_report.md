# Test Report: Structure Search, Calibration, Stress Tests and Model Checks

Figures: `figures/stress_tests.png`, `figures/calibration_fit.png`, `figures/cld.png`.
Code: `reference_model/model.py`, `stress_tests.py`, `monte_carlo.py`.

## 1. Structure search: realism vs usefulness

Every candidate structure had to pass two kinds of test.

Realism: the fit to 2021-25 and the 2026 holdout still hold, parameters stay inside their sourced ranges, and nothing absurd happens (no negative costs, no collapse of word of mouth, no fleet dying overnight).

Usefulness: shocks of a realistic size can actually move service quality, policies give real trade-offs, and the critical point can be found.

### 1.1 One global capacity pool, with and without a funding link

Ten shocks, central case, baseline policy. Lowest service quality in 2026-28:

| Shock | S0 global | S1 + funding link | S2 + parent backstop | S3 + competition churn |
|---|---|---|---|---|
| Calm | 1.00 | 1.00 | 1.00 | 1.00 |
| Falcon grounded 3 months | 1.00 | 1.00 | 1.00 | 1.00 |
| Starship never reaches cadence | 1.00 | 1.00 | 1.00 | 1.00 |
| Solar storm, 25% of fleet lost | 1.00 | 1.00 | 1.00 | 1.00 |
| Sign-ups x3 for 3 months | 1.00 | 1.00 | 1.00 | 1.00 |
| Supply crunch (all supply shocks + surge) | 1.00 | 1.00 | 1.00 | 1.00 |

The funding link does not bind in calm conditions, which is realistic. In a recession funding drops to 40% of what is needed (47% in the perfect storm). Competition churn matters too: in a price war, subscribers end at 22.4M instead of 27.2M without it.

Verdict: with one global pool, no shock of any size moves service quality. Starlink has had sold-out areas while global speeds were high, so this structure fails the usefulness test.

### 1.2 Local demand concentration

| Variant | Word of mouth (per yr) | Subscriber error | Shock response | Verdict |
|---|---|---|---|---|
| Archetypes + hard local sales stop (limit 1.0, 0.8, 0.6; sigma 0.3-0.7) | 0.01 to 0.28 | 16-22% | Small | Rejected: breaks the word-of-mouth fit |
| Archetypes, no sales stop (sigma 0.3-0.7) | 0.33 to 0.52 | 14-16% | Dips to 0.85-0.90 in the crunch | Adopted |

### 1.3 Speeds too high in the first calibrated model (26% error)

| Hypothesis | Fitted value | Speed error | Capacity margin end-2026 | Verdict |
|---|---|---|---|---|
| H1: V2 Mini delivered less than claimed | 2.27x instead of 4x | 16% | 1.36 | Rejected: goes against SpaceX's sourced 4x figure |
| H2: speeds saturate (plans, terminals) | Cap 182 Mbps | 14% | 2.45 (unchanged) | Rejected: under-predicts 2022 speeds and doesn't touch capacity |
| H3: V2 capacity phased in slowly | Rollout complete late 2025 | 12% | 1.68 | Adopted. Backed by the documented V2 Mini rollout problems |

### 1.4 The structure that was kept

Archetypes with no sales stop, the V2 rollout ramp, the funding link, competition churn and the shock library. Central values: market 77M, word of mouth 0.63 per year, sigma 0.5, reinvestment share 0.55.

## 2. Calibration weak points

| Weak point (first calibrated model) | Test | Outcome |
|---|---|---|
| Market size can't be pinned down | Re-checked on the final structure | Still can't be, which is normal for a Bass model before its peak. Any value from 30M to 200M predicts Q2 2026 within 4%. So it is treated as uncertain, and 2028 subscribers span about 21M to 36M |
| 2022 dip partly built in | Speed data refitted with the V2 ramp | The start of the dip is still anchored. Its depth, the timing of the recovery and the flat 2023 speeds now come out of the model (2023: 67 modelled vs 64 Mbps real) |
| Speeds too high (26%) | Three hypotheses (1.3) | Now 12% |
| Recovery a year too early | Same | Solved by the V2 ramp |
| Operating income 31-46% too high in 2026 | Another cost structure fitted on 2024-25 | Rejected, because it needed a negative cost per subscriber. Splitting the gap: Q1 is all revenue (+$0.62B, costs within $0.03B). Q2 is a $0.47B cost step that doesn't show in 2024-25 data. It can't be fixed with the data available, so it is listed as a limitation |
| Word of mouth too high (1.2 per year at first) | Market grows with countries served | Now 0.54-0.87 per year |

## 3. Stress tests

### 3.1 Shocks in 2027, baseline policy

| Shock | Lowest quality | Collapse | Subscribers 2028 | Peak churn | Op income 2026-28 | Lowest funding |
|---|---|---|---|---|---|---|
| Calm | 0.96 | No | 30.8M | 1.3% | $57.5B | 1.00 |
| Falcon grounded 3 months | 0.94 | No | 30.6M | 1.3% | $57.5B | 1.00 |
| Starship never reaches cadence | 0.94 | No | 29.8M | 1.3% | $58.0B | 1.00 |
| Solar storm, 10% lost | 0.96 | No | 30.8M | 1.3% | $58.0B | 1.00 |
| Solar storm, 25% lost | 0.93 | No | 30.7M | 1.3% | $58.8B | 1.00 |
| Demand surge x3, 6 months | 0.95 | No | 40.5M | 1.3% | $82.4B | 1.00 |
| Recession, 12 months | 0.96 | No | 25.2M | 1.6% | $44.1B | 0.42 |
| Disruptor price war | 0.96 | No | 23.2M | 2.0% | $32.0B | 0.78 |
| Supply crunch | 0.78 | No | 33.1M | 1.7% | $71.0B | 1.00 |
| Perfect storm | 0.88 | No | 18.7M | 2.5% | $26.4B | 0.46 |

"Falcon grounded" pauses all launches for 3 months, Starship included. Subscribers here are read at the last step before month 96, which is why the calm case shows 30.8M while Vensim shows 30.9M at month 96.

### 3.2 How far is the critical point?

Smallest shock that causes collapse (quality below 0.6 for 3 months or more):

| Shock | Mid-2022 | 2027 |
|---|---|---|
| Sign-up surge lasting 6 months | x2.5 | x22.8 |
| Share of fleet lost at once | 46% | Not reached (Starship refills the gap within 3 months) |
| Fleet lost, with a x2 surge | 22% | Not reached |

Finding: in 2022 the critical point was within reach, because capacity barely matched demand (the margin fell below 1 in 2022-23). By 2027 the risk has moved from technical (capacity) to commercial (price war, recession, demand), as long as Starship delivers.

### 3.3 Counterfactual: a Jio-style rival enters in mid-2022 (measured over 2022-25)

| Scenario | Lowest quality | Subscribers end-2025 | Peak churn | Op income 2022-25 |
|---|---|---|---|---|
| No rival (calibrated history) | 0.76 | 9.2M | 1.7% | +$3.3B |
| Rival enters, Starlink matches price (-40%) | 0.64 | 7.4M | 3.5% | -$6.7B |
| ... plus gating at 90% of capacity | 0.76 | 7.2M | 2.2% | -$7.7B |
| Rival enters, Starlink holds price | 0.72 | 3.8M | 3.5% | -$5.5B |
| ... plus gating at 90% of capacity | 0.76 | 3.7M | 2.7% | -$6.7B |

Matching the price keeps growth going but pushes service to the edge of collapse. Holding the price is safer for service but loses half the market. Gating protects quality, and costs both subscribers and profit.

### 3.4 Policies under uncertainty

The Monte Carlo risk table (`results/montecarlo_risk_table.csv`) runs 8 policies in 5 conditions, 300 futures each. The main points:

- Building at the full launch rate is the safe choice for service. Lean planning (building only for today's users) saves some cash but has a 93% chance of congestion even in calm conditions, and an 11% chance of collapse in a supply crunch.
- Gating is a specialist tool. It only pays off in a supply crunch (congestion risk 99% down to 74%).
- Reinvesting more cash does nothing while capacity margins are wide.
- Raising the price wins on 2026-28 profit in every condition, because users are not very price sensitive. This shows a blind spot: subscribers have no value after 2028. So profit alone is a poor objective (section 5.1).

## 4. Vensim and pySD checks

| Risk | Test | Result |
|---|---|---|
| pySD can translate the functions used | Smoke-test model (`vensim/vensim_ple_smoke_test.mdl`) | INTEG, lookups, PULSE, DELAY FIXED, IF THEN ELSE, SIN, MIN/MAX all translate |
| Starship pulse timing | PULSE(68.9, TIME STEP) | Fires at t = 69.0, the same step as the Python model |
| DELAY FIXED behaviour | Initial value and 60-month delay | Exact match, including the 2021 fleet |
| Time series passed in from Python | Plain series vs step-shaped series | Trap: pySD interpolates plain series, which smears shocks into the months next to them. Step-shaped series (each value held until just before the next month) match the Python model exactly |
| Run time | Synthetic model (10.4 s per run), then the real model | About 3 s per run, roughly 120 times slower than Python (0.025 s) |
| Vensim PLE function support | Smoke-test model opened and run in Vensim PLE 10.5.2 | Passed |
| pySD state between runs | Repeated runs on one model object | Trap: pySD keeps the previous run's parameters, so scenarios leak into each other. Calling `model.reload()` before every run solves it |
| Vensim rule found in PLE | Opening the drawn model in Vensim PLE 10.5.2 | Trap: Vensim does not accept `DELAY FIXED` mixed with anything else in one equation (pySD does). Each retirement was split into a scheduled retirement and the actual retirement. Still 19 of 19 |
| Full model equivalence | Generated `.mdl` vs Python model, 19 scenarios | 19 of 19 pass, almost all with zero difference. The only gap is how the single fleet-loss step is recorded |

What this means for the analysis. At 3 s per run, one 300-run Monte Carlo cell takes about 15 minutes in pySD and a Bayesian optimisation would take most of a day. So the work is split. The model is built in Vensim and translated with pySD. The translation is checked against the Python copy on a test set (baseline, each shock, random draws). What-If runs and sensitivity use pySD. The heavy Monte Carlo and optimisation use the checked Python copy.

## 5. Choosing the optimisation question

### 5.1 Why "maximise profit" or "maximise growth" is the wrong question

Profit: a 20% price rise wins in every condition. That just restates the sourced price elasticity (0.4 to 1.0, inelastic), and you don't need a twin for it. Adding a value for subscribers after 2028 would only swap in another made-up number that decides the answer.

Growth (2022 rival case): with collapse risk capped, the best policy sits at the edge of the search range, the deepest price cut tested. Growth and losses both keep rising with the cut, so any single objective gives a corner answer.

### 5.2 The question used: If-What under a risk limit

A twin can support both What-If and If-What simulation. What-If runs a chosen policy and shows the outcome. If-What starts from the outcome you can accept and finds the policy. The optimisation answers an If-What question: given an acceptable risk, what is the cheapest policy that stays within it? Price is held at the real $66 average revenue per user. The objective is free cash flow (operating cash flow minus satellite spending), so building and gating both have a real cost.

First check, a small grid with 100 futures per cell (27 lever combinations, key rows shown):

| Headroom | Extra launches | Gating | Calm: FCF / P(congestion) | Crunch: FCF / P(congestion) |
|---|---|---|---|---|
| Plan 30% spare | none | none | $51.0B / 0.78 | $59.2B / 1.00 |
| Plan 60% spare | none | none | $49.5B / 0.38 | $61.7B / 1.00 |
| Full rate | none | none | $48.0B / 0.16 | $63.8B / 0.99 |
| Full rate | +25% | none | $45.6B / 0.09 | $62.8B / 0.96 |
| Full rate | +50% | none | $43.8B / 0.01 | $61.3B / 0.93 |
| Full rate | +50% | 90% | $43.8B / 0.01 | $55.4B / 0.72 |

What the grid showed:
- There is a price-of-resilience curve: lower risk costs cash. With only these grid levers, keeping risk under 10% costs about $2.4B and under 1% about $4.2B. The optimiser in 5.4 also searched planning headroom and found much cheaper policies, so these are upper bounds.
- The cheapest lever depends on the conditions. In calm conditions only extra launch capacity lowers risk, since gating never kicks in. In a supply crunch, gating is the lever that works.

### 5.3 Bayesian optimisation set-up

- Decision variables: planning headroom, launch capacity multiplier, gating level (all continuous).
- Objective: maximise median free cash flow over 2026-28.
- Constraint: P(congestion) at or below a target, estimated by Monte Carlo for each policy tried.
- Output: the best policy for several targets (1%, 5%, 10%, 20%), which traces the frontier, in calm and stress conditions.
- Second study: the 2022 rival counterfactual. For each price response, find the least restrictive gating that keeps P(collapse) at or below 5%.

### 5.4 Results

Optuna with its Tree-structured Parzen Estimator, multi-objective. Levers: planning headroom 1.0-3.0, launch capacity multiplier 1.0-1.6, subscriber cap 0.8-1.3. 150 policies per condition, each scored on the same 100 futures. The best policies were then checked again on 300 new futures.

| Conditions | Risk limit | Best policy (headroom / launch multiplier / sell up to) | Free cash flow (new futures) | Congestion risk (new futures) |
|---|---|---|---|---|
| Calm | 20% | 1.90 / 1.01 / 87% | $50.0B | 12% |
| Calm | 10% | 2.09 / 1.11 / 84% | $48.9B | 5% |
| Calm | 5% | 2.03 / 1.25 / 84% | $48.2B | 3% |
| Calm | 1% | 1.96 / 1.46 / 88% | $48.0B | 2% (just over the limit on new futures) |
| Perfect storm | any | 2.08 / 1.54 / 80% (lowest risk found) | $21.8B | 22% |

For comparison, the current policy on the same 300 new futures gives $47.6B at 11% risk (13% on the risk-table futures). So the 5% policy keeps slightly more cash with about a quarter of the risk. In the perfect storm the current policy gives about $24B at about 50% risk, so the lowest-risk storm policy costs about $2B. Every hand-picked policy sits on or below the frontier. Selling up to 80-88% of capacity, together with planning about twice the capacity needed, turns out to be cheap insurance. Extra launches buy the last few points of risk.

2022 rival, safe envelope: with no gating, collapse risk is 0% for price cuts up to 40% and 7% for a 50% cut. Selling up to 177% of capacity brings the 50% case down to 5%.

### 5.5 Sensitivity analysis

One at a time, 15 parameters moved to the ends of their ranges, run in the Vensim model (`results/sensitivity_oat.csv`):
- Subscribers 2028 (baseline 30.9M): market size 20.1M to 35.8M, base churn 25.8M to 34.5M, demand concentration 28.5M to 32.7M.
- Lowest service quality (baseline 0.96): demand concentration 0.92 to 1.00. Base churn and Starship start date come next. All others move it by less than 0.01.
- Operating income 2026-28 (baseline $57.5B): market size $42B to $63B, base churn $47B to $64B, demand concentration $49B to $64B.
- Price sensitivity, reinvestment share and Falcon rate have no effect in the baseline, because the levers they work through aren't used there.

Launch delay from 1 to 9 months: calm service 0.957 to 0.946, supply-crunch service 0.785 to 0.778, about 1.3M fewer subscribers.

Robustness (100 futures per case): the optimised 5% policy has lower congestion risk and at least the baseline's cash (within $1B) in 13 of 14 parameter extremes. The exception is Starship starting in 2029, where it still cuts risk from 32% to 11% but costs about $2.5B.

### 5.6 Policy start date check

The extra-launch lever (`mfg_multiplier`) has to act only from the policy start in January 2026. A check showed it was also changing the years before that, so it was limited to the projection period. History was re-checked and is unchanged.

### 5.7 Final checks

Every check was run again from scratch. The generated Vensim files are identical to the generator output. Vensim and Python agree on 19 of 19 scenarios, and the dashboard's JavaScript copy agrees with Python on 60 of 60. Three risk-table cells were re-run and came out exactly the same. Halving the time step changes the KPIs by less than 0.3%, and no stock goes negative under any shock or extreme input.
