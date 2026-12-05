# Model Specification: Starlink Digital Twin (2021 to 2028)

Every equation, stock, parameter and its basis. The Python copy is `reference_model/model.py`. The Vensim version is generated from `vensim/generator/equations.py` and checked against the Python copy on 19 scenarios.

## 0. Modelling approach

Timeline. `t = 0` is January 2021 and `t = 96` is December 2028, in months, with a time step of 0.125 months. The run has three periods:

| Period | Months | Purpose |
|---|---|---|
| Calibration | 2021 to 2025 (`t` 0 to 60) | Driven by sourced history. Adoption parameters and the V2 rollout are estimated here |
| Holdout | Jan to Sep 2026 (`t` 60 to 69) | Reported 2026 figures compared against model output, untouched by estimation |
| Projection | 2026 to 2028 (`t` 60 to 96) | Monte Carlo over uncertain future inputs. Policies and shocks act from January 2026 (or any chosen date for counterfactuals) |

Basis labels used for every value:
- Sourced: a published figure
- Derived: calculated from sourced figures, with the calculation shown
- Estimated: fitted to history
- Assumed: reasoned values with no direct source. These are the focus of the sensitivity analysis

How the structure was chosen. Candidate structures were tested against two criteria. Realism: calibration and holdout must hold, parameters must sit in sourced ranges, and nothing absurd may happen. Usefulness: shocks must be able to move service quality, and policies must produce real trade-offs. The results are in `test_report.md`. The structure that passed has:

| Feature | Why |
|---|---|
| Demand-density archetypes | One global capacity pool could not be dented by any shock, which is unrealistic given Starlink's sold-out areas. Five archetypes give local congestion while keeping the calibration |
| V2 Mini rollout ramp | Fixes the speed overshoot (error 26% to 12%) using the documented troubled V2 rollout, and keeps SpaceX's 4x claim |
| Funding link | Capex limited by a sourced share of operating cash flow. Realistic, and not binding in calm conditions |
| Competition churn and price response | Lets a price war act on churn and price, not only on new sign-ups |
| Shock library | Fleet loss events, launch halts with backlog, and multipliers on demand, churn, ARPU and reinvestment, for stress testing |

Rejected: hard local sales stops (destroyed the word-of-mouth calibration), a lower realised V2 multiplier (contradicts the sourced 4x claim), speed saturation alone (fits speeds but leaves capacity unchanged), and a fleet-driven cost structure (implied a negative cost per subscriber).

---

## 1. Stocks

| Symbol | Name | Unit | Initial value | Equation |
|---|---|---|---|---|
| `S` | Active subscribers | subscribers | 10,000 (Sourced) | `INTEG(adoption - churn)` |
| `X` | Churned subscribers | subscribers | 0 | `INTEG(churn)` |
| `M` | Satellites in production (Falcon) | satellites | 250 (Assumed) | `INTEG(production - falcon_launch_attempted)` |
| `W` | Satellites built, waiting to launch | satellites | 0 | `INTEG(held_by_halt - released_after_halt)` |
| `A` | Satellites in orbit | satellites | 1,000 (Sourced) | `INTEG(falcon_launch + starship_launch - retirement)` |
| `C` | Constellation capacity | subscribers | A0 x cap_v1 | `INTEG(capacity_added - capacity_retired)` |
| `B` | Capital in service | USD | A0 x capex_per_sat | `INTEG(capex - capex_retired)` |

Two more stocks in Vensim hold the KPIs: cumulative operating income and cumulative free cash flow.

`C` and `B` are coflows of `A`: they track the serving capacity and the capital cost carried by the satellites in orbit, so V1, V2 Mini and V3 satellites can coexist with different capacities and costs. Churned subscribers leave the market for good.

Potential subscribers is an auxiliary, `P = MAX(market_potential - S - X, 0)`, not a stock. This keeps `P + S + X = market potential` by construction and needs no derivative of the country lookup.

---

## 2. Demand-density archetypes

Users are split into `K = 5` equal-sized archetypes by local demand density. Archetype `k` has relative density

```
x_k = EXP(cell_sigma^2 / 2 + cell_sigma * z_k)      z_k = normal quantiles at (k - 0.5) / K: -1.28, -0.52, 0, 0.52, 1.28
```

so its local capacity ratio is `capacity_ratio / x_k`. Then:

```
local_quality_k  = MIN(1, capacity_ratio / x_k)
quality          = average of local_quality_k
quality_churn    = average over k of (max_churn - base_churn) * MAX(0, (quality_threshold - local_quality_k) / quality_threshold)
```

In Vensim this is five explicit auxiliaries per quantity (no subscripts needed, so it works in PLE).

---

## 3. Flows

### 3.1 Adoption (Bass diffusion)
```
adoption = P * (p_innov + q_imit * S / market_potential) * price_effect * MAX(0.2, quality)
             * seasonal * demand_mult * (1 - leo_diversion) * gate
price_change_effective = price_change (policy, from policy_start) - comp_price_cut * competitor_strength
price_effect           = (1 / (1 + price_change_effective)) ^ price_elasticity      (1 before 2026)
```
As Starlink is licensed in new countries, `market_potential` grows with the footprint (section 4).

### 3.2 Churn
```
churn_fraction = base_churn * churn_mult + quality_churn + comp_churn * competitor_strength
churn          = S * churn_fraction
```

### 3.3 Competitor strength
```
competitor_strength = IF THEN ELSE(Time >= leo_entry, MIN(1, (Time - leo_entry) / comp_ramp), 0)
leo_diversion       = leo_max_diversion * competitor_strength
```
`comp_ramp` defaults to the time remaining until end 2028.

### 3.4 Falcon channel (V1, then V2 Mini from Feb 2023)
```
production           = MIN(MAX(desired_production, 0), falcon_capacity(Time) * mfg_multiplier) * funding_factor
falcon_launch        = DELAY FIXED(production, launch_delay, M0 / launch_delay) * falcon_reliability
v2_share             = MIN(1, MAX(0, (Time - t_v2) / (v2_ramp_end - t_v2)))
falcon_sat_capacity  = cap_v1 * (1 + (v2_multiplier - 1) * v2_share)
```
The V2 Mini capacity is phased in between `t_v2` and `v2_ramp_end`, not switched on at once.

### 3.5 Starship channel (V3)
```
starship_launch = first_flight_pulse + starship_sats_input
```
`first_flight_pulse` adds the 26 V3 satellites of 28 Sep 2026. After that, `starship_sats_input` is a monthly series (satellites delivered) generated by the Monte Carlo wrapper. It is scaled by the funding factor too.

### 3.6 Retirement (fixed 5-year lifetime)
```
retirement        = DELAY FIXED(falcon_launch + starship_launch, sat_lifetime, A0 / sat_lifetime) * survival_factor
capacity_retired  = DELAY FIXED(capacity_added, sat_lifetime, A0 * cap_v1 / sat_lifetime) * survival_factor
capex_retired     = DELAY FIXED(capex, sat_lifetime, A0 * capex_per_sat / sat_lifetime) * survival_factor
```

### 3.7 Capacity added and capex
```
capacity_added = falcon_launch * falcon_sat_capacity + starship_launch * cap_v1 * v2_multiplier * v3_multiplier
capex          = production * capex_per_sat + starship_attempted * capex_per_sat * v3_capex_ratio
```

### 3.8 Funding link (from January 2026)
```
operating_cash_flow = revenue - (fixed_opex + var_opex * S)
capex_needed        = desired_production * capex_per_sat + starship_attempts * capex_per_sat * v3_capex_ratio
funds_available     = reinvest_share * reinvest_mult * MAX(0, operating_cash_flow) + external_funding
funding_factor      = MIN(1, funds_available / capex_needed)
```
Production and Starship deliveries are both multiplied by `funding_factor`.

### 3.9 Launch halts and backlog
During a halt, satellites leaving production go to `W` instead of orbit, and Starship deliveries stop too (the shock named "Falcon grounded" pauses all launches). After the halt, `W` is released at up to `catchup x Falcon capacity` per month on top of normal launches.

### 3.10 Fleet loss events
At an event time, a share `f` of satellites in orbit is lost. `A`, `C`, `B` and every cohort waiting in the retirement delays are scaled by `(1 - f)`, so lost satellites are not retired a second time. In Vensim: a `PULSE` outflow from each stock, with the `DELAY FIXED` retirement inputs reduced by the same share (the `survival_factor` above, equal to `1 - f` for the next 60 months).

---

## 4. Auxiliary variables

```
footprint            = lookup (section 4.1), then rises by extra_countries over 2026-28
usable_share         = footprint / N_REF                        (N_REF = 150, the Oct 2025 footprint)
market_potential     = m_ref * usable_share
effective_capacity   = C * usable_share
capacity_ratio       = effective_capacity / S
speed                = speed_reference * capacity_ratio         (Mbps, used for comparison with Ookla)
seasonal             = 1 + seasonal_amplitude * SIN(2 * 3.14159 * (Time - phase) / 12)
arpu                 = arpu_lookup(Time) * (1 + price_change_effective) * arpu_mult
revenue              = S * arpu * k_rev
depreciation         = B / sat_lifetime
operating_cost       = depreciation + fixed_opex + var_opex * S
operating_income     = revenue - operating_cost
average_capacity     = C / A
required_satellites  = S * target_headroom / (average_capacity * usable_share)
desired_production   = (required_satellites - A) * adjustment_fraction + A / sat_lifetime
```
`quality` and `quality_churn` come from the archetypes in section 2.

### 4.1 Lookups

Countries served

| t | Countries | Basis |
|---|---|---|
| 0 | 3 | Sourced: US, Canada and UK in the beta, Jan 2021 |
| 6 | 12 | Sourced: Shotwell, mid-2021 (11 countries, then 12) |
| 12 | 25 | Sourced: early 2022 |
| 17 | 32 | Sourced: mid 2022 |
| 25 | 48 | Sourced: Feb 2023 |
| 57 | 150 | Sourced: Oct 2025 |
| 63 | 164 | Sourced: S-1, Q1 2026 |

Starlink ARPU (USD/month)

| t | ARPU | Basis |
|---|---|---|
| 0 to 29.5 | 99 | Sourced: 2023 value (S-1), held for 2021-22 |
| 41.5 | 91 | Sourced: 2024 (S-1) |
| 49, 52 | 86, 85 | Sourced: Q1, Q2 2025 (S-1) |
| 57 | 76 | Derived: second half of 2025, consistent with the 2025 average of 81 |
| 61, 64 | 66 | Sourced: Q1, Q2 2026 |
| after 64 | 66 | Held at latest value |

Falcon Starlink launch rate (satellites/month)

| t | Rate | Basis |
|---|---|---|
| 6 | 80 | Derived: in-orbit about 1,000 to about 1,900 over 2021 |
| 18 | 146 | Derived: in-orbit about 1,900 to about 3,500 over 2022 |
| 30 | 160 | Derived: in-orbit about 3,500 to about 5,000 over 2023, plus early deorbits |
| 42 | 183 | Derived: 7,000th launched Sep 2024 to about 8,100 by Mar 2025 |
| 54 | 250 | Derived: about 8,100 Mar 2025 to 10,000th Oct 2025 |
| 64 | 278 | Derived: 10,000th Oct 2025 to 12,644 launched Aug 2026 |
| 2027-28 | 278 x falcon_factor | See section 6.2 |

---

## 5. Policy levers (from `policy_start`, default January 2026)

| Lever | Symbol | Baseline | Meaning |
|---|---|---|---|
| Price change | `price_change` | 0 | Relative change to ARPU. E.g. -0.3 is a 30% cut |
| Capacity planning target | `target_headroom` | unlimited | Spare capacity the operator plans for. Unlimited means build V2 at full Falcon rate (a switch, `Build at full rate` = 1, in Vensim) |
| Subscriber gating | `subscriber_cap` | off | Share of effective capacity the operator will sell |
| Launch capacity investment | `mfg_multiplier` | 1 | Scales Falcon launch capacity from the policy start only |
| Reinvestment share | `reinvest_share` | 0.55 | Share of operating cash flow spent on satellites |

Gating formula: `gate = MAX(0, MIN(1, (subscriber_cap * effective_capacity - S) / (gate_softness * subscriber_cap * effective_capacity)))`

---

## 6. Parameters

### 6.1 Fixed values

| Symbol | Value | Unit | Basis |
|---|---|---|---|
| `cap_v1` | 718 | subscribers/satellite | Derived (section 6.3) |
| `v2_multiplier` | 4 | dimensionless | Sourced: SpaceX, V2 Mini about 4x V1.5 capacity |
| `t_v2` | 25 | months | Sourced: first V2 Mini launch, 27 Feb 2023 |
| `v2_ramp_end` | 58.9 (late 2025) | months | Estimated from Ookla speeds (speed error 26% to 12%). Consistent with the documented rollout: first V2 Mini batch faulty, some deorbited, others held from service, V2 launches paused about 2 months, V1.5 launches continued into mid-2023, and new E-band gateways were needed |
| `sat_lifetime` | 60 | months | Sourced: about 5 year design life |
| `sats_per_starship` | 60 | satellites | Sourced: SpaceX, full Starship V3 load |
| `first_flight` | 26 at t = 68.9 | satellites | Sourced: Flight 14, 28 Sep 2026 |
| `speed_reference` | 62.5 | Mbps | Sourced: Ookla US median at congestion onset, Q2 2022 |
| `k_rev` | 1.94 | dimensionless | Derived: total Starlink revenue / (subscribers x ARPU x 12), averaged over 2023-25 (1.97, 2.08, 1.76) |
| `capex_per_sat` | 1.51 | USD million | Derived: 2025 Starlink capex $4.2B / about 2,780 satellites launched |
| `fixed_opex` | 259 | USD million/month | Derived (section 6.4) |
| `var_opex` | 16.5 | USD/subscriber/month | Derived (section 6.4) |
| `cell_classes` | 5 | dimensionless | Assumed |
| `catchup` | 0.5 | dimensionless | Assumed: backlog launched at up to 50% extra cadence after a halt |
| `external_funding` | 0 | USD | Assumed: Starlink treated as self-funding (free-cash-flow positive since 2024) |
| `launch_delay` | 3 | months | Assumed |
| `adjustment_fraction` | 0.3 | 1/month | Assumed |
| `quality_threshold` | 0.6 | dimensionless | Assumed |
| `base_churn` | 0.01 | 1/month | Assumed: about 12% per year |
| `max_churn` | 0.12 | 1/month | Assumed |
| `v3_capex_ratio` | 2.5 | dimensionless | Assumed: V3 is much larger and launched on Starship |
| `seasonal_amplitude`, `phase` | 0.12, 9 | -, months | Assumed |
| `gate_softness` | 0.1 | dimensionless | Assumed |

### 6.2 Uncertain values (sampled per Monte Carlo run)

| Symbol | Distribution | Central | Basis |
|---|---|---|---|
| `m_ref` (market potential at 150 countries) | Log-uniform, 30M to 200M | 77M | Estimated (section 6.5). Values from 30M up predict Q2 2026 within 4% |
| `p_innov`, `q_imit` | Re-estimated for each `m_ref` | 0.00267, 0.63/yr | Estimated (q ranges 0.54 to 0.87/yr across market sizes) |
| `cell_sigma` | Uniform 0.3 to 0.7 | 0.5 | Assumed. All values keep the calibration (word of mouth 0.33 to 0.52/yr, subscriber error 14-16%) |
| `price_elasticity` | Triangular(0.4, 0.6, 1.0) | 0.6 | Sourced: broadband studies, -0.44 (US), -0.62 (US, bias-corrected), -0.61 (Eastern Partnership). -0.95 uncorrected as upper |
| `reinvest_share` | Triangular(0.46, 0.55, 0.60) | 0.55 | Derived: capex / operating cash flow is 0.60 (2025) and 0.55 (Q2 2026) on sourced figures, 0.46-0.54 on modelled cash flow |
| `comp_churn` | Uniform 0 to 0.006 per month | 0.003 | Assumed |
| `v3_multiplier` (vs V2 Mini) | Triangular(6, 10, 10) | 10 | Sourced claim of about 10x as upper bound. Lower values allow for shortfall |
| `starship_flights_per_year` | Triangular(4, 20, 100) | 20 | Sourced range: 5 flights in 2025, FAA limit 25/yr at Starbase, SpaceX plan of 100 Starlink launches in 2027 |
| `starship_success` (per flight) | Uniform(0.70, 0.95) | 0.85 | Assumed from the recent flight record |
| `ramp_start` (operational V3 cadence begins) | Uniform(Jan 2027, Jan 2029) | Jan 2027 | Assumed: allows for programme delays such as the May 2026 grounding |
| `falcon_factor` (2027-28 V2 rate vs 2026) | Uniform(0.4, 1.0) | 1.0 | Assumed: production may shift towards V3 |
| `extra_countries` by end 2028 | Uniform(0, 20) | 10 | Assumed |
| `leo_entry` (Amazon Leo consumer launch) | Uniform(Jul 2026, Jul 2027) | Jan 2027 | Sourced window: mid-2026 target, no consumer customers as of Jul 2026 |
| `leo_max_diversion` (share of new sign-ups by end 2028) | Uniform(5%, 21%) | 13% | Derived upper bound: Leo's about 3,000 planned satellites are about 21% of the combined fleet |
| `demand_mult` | Monthly AR(1), rho 0.8, innovation sd 0.048 (stationary about 8%) | 1 | Assumed |
| `falcon_reliability` | Per batch success 0.997 | 1 | Derived: one Starlink batch lost (Jul 2024) out of about 330 |

### 6.3 Derivation of V1 capacity
Ookla speeds first fell between Q2 and Q3 2022, which marks the onset of congestion (effective capacity equals subscribers). At mid-2022 (`t = 18`) there were about 450,000 subscribers and about 2,770 satellites, with footprint share 34/150:
```
cap_v1 = 450,000 / (2,770 x 0.227) = 718 subscribers per satellite at full footprint
```

### 6.4 Derivation of operating costs
Costs = revenue minus operating income (S-1): 2024 $7.60B - $2.01B = $5.59B, 2025 $11.39B - $4.42B = $6.96B. Removing modelled depreciation ($1.82B, $2.54B) leaves cash costs of $3.77B and $4.42B. Fitting `cash = fixed + variable x average subscribers` across the two years (3.35M and 6.65M average subscribers) gives $3.10B/year fixed and $198/subscriber/year variable.

### 6.5 Estimation of market potential
`m_ref`, `p_innov` and `q_imit` were estimated from subscriber history (2021-25). The fit cannot pin down `m_ref`: fit quality changes very little between 20M and 1.5B, a known property of Bass models before adoption peaks. For each candidate `m_ref`, `p_innov` and `q_imit` were re-estimated. Values below about 30M under-predict the first two quarters of 2026, so the range was bounded at 30M to 200M (results change little above 100M). Those two subscriber figures are therefore used only for bounding. All other 2026 figures remain an untouched holdout.

---

## 7. Stochastic drivers

The Vensim model is deterministic. The Python wrapper draws the section 6.2 values for each run and passes them in through pySD: scalars as constants, and `demand_mult`, `falcon_reliability`, `starship_sats_input`, `churn_mult`, `arpu_mult` and `reinvest_mult` as monthly time series. Starship deliveries are generated as Poisson-distributed flights per month, each succeeding with `starship_success`, at 60 satellites per flight, starting at `ramp_start`. Random inputs act only from 2026. The 2021-25 history is deterministic.

---

## 8. Shock library (stress tests)

Magnitudes are scenarios, anchored where possible to real events:

| Shock | Setting | Real-world anchor |
|---|---|---|
| Falcon grounding | Halt 3 months | Falcon 9 stood down about 2 weeks after the Jul 2024 upper-stage failure |
| Starship never reaches cadence | No V3 deliveries in 2027-28 | May 2026 grounding. First orbit only in Sep 2026 |
| Solar storm | 10% or 25% of fleet lost | Feb 2022 storm destroyed 38 of 49 newly launched satellites (about 2% of fleet) |
| Demand surge | Sign-ups x3 for 6 months | Reliance Jio's 2016 launch drew roughly 100M users in about six months |
| Recession | 12 months: sign-ups x0.6, ARPU -15%, base churn x1.5, half of cash diverted | Assumed |
| Disruptor price war | Rival takes 40% of new sign-ups, +1%/month churn, forces a 30% price cut, ramps over 6 months | Jio-style entry |
| Supply crunch | 25% fleet loss + no Starship + 3-month grounding + x3 surge | Combination |
| Perfect storm | 25% fleet loss + no Starship + 3-month grounding, plus recession and price war (no surge) | Combination |

---

## 9. Key performance indicators

| KPI | Definition |
|---|---|
| Subscribers 2028 | `S` at end 2028 (5th, 50th, 95th percentile) |
| Satellites 2028 | `A` at end 2028 |
| Operating income 2026-28 | Sum of `operating_income` over the projection |
| Congestion probability | Share of runs where quality stays below 0.9 for 3+ consecutive months |
| Collapse probability | Share of runs where quality stays below 0.6 for 3+ consecutive months |
| Worst-case quality | 5th percentile of minimum quality over 2026-28 |
| Peak churn | Highest monthly churn fraction in 2026-28 |
| Minimum funding factor | Lowest share of capex needs that could be funded |
| Critical shock size | Smallest shock of a given type that causes collapse |

Unit consistency:
- `S`, `X` [subscribers] = INTEG(flows [subscribers/month]) over Time [months]
- `A`, `M`, `W` [satellites] = INTEG(flows [satellites/month])
- `C` [subscribers] = INTEG([satellites/month] x [subscribers/satellite])
- `B` [USD] = INTEG(capex [USD/month])
- `revenue` = [subscribers] x [USD/subscriber/month] x [dimensionless] = [USD/month]
- `quality`, `capacity_ratio`, `price_effect` are dimensionless ratios

---

## 10. Validation

### 10.1 Calibration period (2021-25)

| Measure | Result |
|---|---|
| Subscribers | 16% mean absolute error (starting value excluded). Same accelerating shape |
| Satellites in orbit | 5% mean absolute error |
| 2022 congestion | Quality dips to about 0.74 in mid 2022, recovering as V2 Mini arrives |
| Revenue | $2.9B / $6.6B / $12.3B vs reported $3.9B / $7.6B / $11.4B (2023 / 2024 / 2025) |
| Speed | Same shape (2022 dip, then rise). 12% mean absolute error |

### 10.2 Holdout (2026, not used in estimation)

| Measure | Model | Reported | Error |
|---|---|---|---|
| Satellites in orbit, Mar 2026 | about 9,800 | 10,087 | -3% |
| Satellites in orbit, Sep 2026 | about 11,000 | about 11,000 | 0% |
| Revenue Q1 2026 | $3.88B | $3.26B | +19% |
| Revenue Q2 2026 | $4.47B | $4.29B | +4% |
| Operating income Q1 2026 | $1.84B | $1.19B | +55% |
| Operating income Q2 2026 | $2.31B | $1.66B | +39% |
| Capex Q2 2026 | $1.26B | $1.37B | -8% |

### 10.3 Structural tests

| Test | Result |
|---|---|
| Mass balance: `P + S + X` = market potential | Holds by construction |
| Time step 0.125 vs 0.0625 | KPIs differ by under 0.3% |
| Zero adoption: decay at base churn | 3,831 at month 96 vs analytic 3,829 |
| Zero launches | Fleet retires completely. Quality falls to 0 |
| Competitor takes all new sign-ups | Adoption falls to about 0 |
| Stocks under every shock and extreme input | None goes negative |
| Vensim vs Python | 19 of 19 scenarios agree (`vensim/verify_vensim.py`) |

### 10.4 Known limitations

- Operating income is over-predicted in 2026. The Q1 gap is entirely revenue (costs match to $0.03B). The Q2 gap is a $0.47B cost step that 2024-25 data cannot explain. Profit is for comparing policies, not forecasting.
- Capacity margin depends on Starship. 2027-28 resilience assumes V3 deliveries. The Monte Carlo samples their timing and cadence.
- Demand concentration (`cell_sigma`) is assumed, not measured. Results are reported across its range.
- Single global price and elasticity. Studies range from about -0.4 to -5 in competitive markets. ARPU is held at $66 from Q2 2026, though the international mix may keep pushing it down.
- No value for subscribers beyond 2028, so pricing comparisons favour short-term profit (this matters for the choice of optimisation objective).
- Speeds overshoot Ookla's 2024-25 readings in places. Ookla is US-only while the model is global, and real speeds are also limited by plans and terminals.
- Satellite counts include direct-to-cell satellites, which do not serve broadband.
- V3 satellite costs are not published, so `v3_capex_ratio` is an assumption.

---

## 11. Vensim implementation

The Vensim equations are in `vensim/starlink_dt_equations.mdl`, generated from one source file (`vensim/generator/equations.py`). The main model, `vensim/starlink_dt_model.mdl`, adds the three-view diagram. The model was translated with pySD and matches the Python reference on 19 scenarios (every shock, policy combinations, the 2022 counterfactual, five random Monte Carlo draws).

Implementation notes:
- Fleet loss is a one-step `PULSE` outflow from `A`, `C` and `B`, with the three retirement delays multiplied by a survival factor for the following 60 months.
- Vensim requires `DELAY FIXED` to be the only thing in its equation, so each retirement is split into two variables: a scheduled retirement (the delay alone) and the actual retirement (scheduled retirement x survival factor). The maths is unchanged.
- Monte Carlo inputs (`Demand mult`, `Falcon reliability`, `Starship input`, `Churn mult`, `ARPU mult`, `Reinvest mult`) are constants in Vensim, replaced by step-shaped time series through pySD.
- One recording convention differs: at the step of a fleet loss, the reference code records stocks after the loss and Vensim before it. Values are identical from the next step.

---

## 12. Causal loops

Diagram: `figures/cld.png` (SVG alongside). The model has five demand-density levels, a funding loop and a competitor. These are the loops.

| Loop | Type | Path | Status |
|---|---|---|---|
| R1 word of mouth | Reinforcing | Subscribers, adoption rate, subscribers | Active. Drives the early exponential growth |
| B1 market saturation | Balancing | Subscribers, potential subscribers, adoption rate, subscribers | Active. Slows growth as the market fills |
| B2 quality and churn | Balancing | Subscribers, capacity per subscriber, service quality, churn, subscribers | Responds locally: dense archetypes congest first. Reaches collapse in the 2022 regime under plausible shocks |
| B5 quality and adoption | Balancing | Subscribers, capacity per subscriber, service quality, adoption rate, subscribers | Active. A quality dip of 10% trims sign-ups by 10% |
| R2 capacity follows demand | Reinforcing | Subscribers, satellites required, launch orders (delay), satellites in orbit, capacity per subscriber, service quality, churn or adoption, subscribers | Active only when the operator plans capacity from demand. With unlimited planning the first link is cut |
| R3 funding | Reinforcing | Subscribers, revenue, operating cash flow, funding for launches, satellites in orbit, service quality, subscribers | Present. Binds in recessions (funding down to 42% of need) but rarely moves service while capacity margins are wide |
| B3 fleet gap closing | Balancing | Satellites in orbit, launch orders (delay), satellites in orbit | Active only when capacity is planned from demand (same as R2) |
| B4 retirement | Balancing | Satellites in orbit, retirement, satellites in orbit | Active. Fixed 5 year life |

How the diagram grew. The first draft was drawn before any data, with a revenue-funds-launches chain, a separate "word of mouth" variable and no market limit. Building the model from sourced data replaced several assumed links:

| Change | Why |
|---|---|
| Added "Potential subscribers" and a market limit | Without it growth never saturates |
| Replaced "Bandwidth per user" with "Capacity per subscriber" | Capacity is a stock carrying satellites of different generations (V1, V2 Mini with about 4x the capacity, V3 with about 10x a V2 Mini) |
| Added "Countries served" | Capacity only serves paying users in countries where the service is licensed. The footprint grew from 3 countries (Jan 2021) to 164 (2026) |
| Replaced generic "Satellite decay" with a fixed 5 year "Retirement" | Satellites are retired one design lifetime after launch |
| Added the Starship channel and the Amazon Leo competitor | Starship is the main source of future capacity. Leo is the main announced rival |
| Replaced the lever "Mfg capacity" with "Planning headroom" | Calibration showed the 2022 slowdown came from weak early satellites, not too few of them. How much spare capacity the operator plans is the lever that changes outcomes |
| Added "Demand concentration" (five density archetypes) | With one global capacity pool, no shock of any size could dent quality, which contradicts Starlink's real sold-out areas |
| Brought back "Operating cash flow" and "Funding for launches" (loop R3) | The revenue-funds-launches link was dropped at first because it was untested. It returned once it could be grounded in reported capex and cash flow (capex is 46-60% of operating cash flow). A link only enters the diagram when it can be backed |
| Added a price-war effect on churn, storms and groundings, and a gradual V2 Mini rollout | A price war should pull existing customers away. Supply shocks are needed for stress tests. A gradual rollout fits Ookla speeds far better |
| Shadow variables (grey) in the diagram | Avoids long crossing links, as in Vensim |
