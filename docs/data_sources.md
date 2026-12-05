# Calibration Data Sources

## Subscriber Count Timeline
| Date | Subscribers | Source |
|------|------------|--------|
| Oct 2020 | Beta launch | SpaceX |
| Early 2021 | about 10,000 | SpaceX |
| Early 2022 | about 145,000 | SpaceX |
| Dec 2022 | 1M | SpaceX announcement |
| Sep 2023 | 2M | SpaceX announcement |
| May 2024 | 3M | SpaceX announcement |
| Sep 2024 | 4M | SpaceX via X post |
| Dec 2024 | 4.6M | SpaceX 2024 progress report |
| Aug 2025 | 7M | FCC 2026 Section 706 Report |
| Dec 2025 | 9M | SpaceX / multiple reports |
| Mar 2026 | 10.3M | SpaceX via Teslarati |
| Jun 2026 | 12M | SpaceX 10-Q SEC filing (Aug 4, 2026) |

Growth rate: added latest 1M in just 53 days (mid-2026 pace).

How the model uses these: SpaceX announcements up to Sep 2023, then S-1 period-end figures (2.3M end 2023, 4.4M end 2024, 5.0M and 6.0M for Q1 and Q2 2025, 8.9M end 2025). The Q1 and Q2 2026 figures (10.3M, 12.0M) are used only to bound market potential. Where an announcement differs from the S-1 (e.g. 4.6M vs 4.4M at end 2024), the S-1 figure is used.

## Satellites in Orbit (validation series)
Consistent "in orbit" counts, used for model validation:

| Date | In orbit | Source |
|------|----------|--------|
| End 2021 | about 1,900 | Orbital Radar year-end tally |
| End 2022 | about 3,500 | Orbital Radar year-end tally |
| End 2023 | about 5,000 | Orbital Radar year-end tally |
| 31 Dec 2024 | 6,906 (6,147 in operational orbit) | Jonathan McDowell via Spectrum News 13 |
| Oct 2025 | 8,680 | Jonathan McDowell via Satellite Today |
| End 2025 | about 9,400 | Orbital Radar year-end tally |

2026 holdout values:

| Date | Figure | Source |
|------|--------|--------|
| 22 Mar 2026 | 10,087 in orbit | KeepTrack |
| Aug 2026 | 12,644 launched | KeepTrack |
| 28 Sep 2026 | about 11,000 active | CNBC |

Note: launched counts and in-orbit counts come from different sources and are not mixed. Validation uses the in-orbit series above (also in `data/observed_data.csv`).

## Cumulative Launch Milestones
| Date | Cumulative launched | Source |
|------|---------------------|--------|
| Sep 2024 | 7,000th satellite launched | Gigazine / SpaceX |
| Mar 2025 | about 8,100 launched (7,061 operational) | Jonathan McDowell via Oman News Agency |
| 19 Oct 2025 | 10,000th satellite launched (~8,608 operational) | The Verge / Satellite Today |

Implied launch rates: about 183/month (Sep 2024 to Mar 2025), about 250/month (Mar to Oct 2025).

## Satellite Count Timeline (original compiled column)
| Date | Working | Launched | Source |
|------|---------|----------|--------|
| Jan 2022 | about 1,761 | | Jonathan McDowell |
| Sep 2024 | about 7,000 | | SpaceX |
| Q1 2025 | 7,607 | | Jonathan McDowell |
| Mar 2026 | 9,986 | 11,504 | KeepTrack X Report |
| Aug 2026 | 10,882 | 12,644 | KeepTrack satellite tracking |

688 satellites reentered during 2025 (McDowell). Satellite lifetime about 5 years.

## Speed Data (US Median Download, Ookla Speedtest)
| Period | Download (Mbps) | Upload (Mbps) | Latency (ms) |
|--------|----------------|---------------|--------------|
| Q2 2022 | 62.53 | | |
| Q3 to Q4 2022 | about 53 to 54 | 7.5 | about 70 |
| Q3 2023 | 64.5 | | |
| Q1 2025 | 104.71 | 14.84 | 45 |
| Q3 2025 | 129.61 | | |
| End 2025 | 117.7 | | |

Key finding: speeds dipped in late 2022 as users flooded in (congestion), then recovered as constellation expanded. This is exactly the quality-capacity dynamic our model captures.

These are US-only medians. The model is global, which is noted as a limitation. Q3 2023 (64.5 Mbps) is a single reading and is used once.

Starlink's own reported speeds: avg download about 170 Mbps by late 2025, latency about 24ms.

## Satellite Generations
| Fact | Source |
|------|--------|
| First V2 Mini satellites launched 27 Feb 2023 (21 satellites) | Spaceflight Now; CNBC |
| V2 Mini has about 4x the communications capacity of V1.5 | SpaceX statement, via Spaceflight Now, CNBC, Ars Technica |
| V2 Mini introduced to address slowing speeds from a "capacity crunch" | Ars Technica via Techzine |
| First-generation satellites designed for 17 to 23 Gbps downlink each | Ars Technica via Techzine / ZDNet |
| Design lifetime about 5 years, then actively deorbited | The Verge; Orbital Radar |

## Market Footprint (countries served)
| Date | Countries | Source |
|------|-----------|--------|
| Jan 2021 | 3 (US, Canada, UK) | CNBC, 20 Jan 2021 |
| Mid 2021 | 11, then 12 | Gwynne Shotwell, via Lifeboat |
| Early 2022 | 25 | Space Today (SpaceX statement) |
| Mid 2022 | 32, mostly Europe and North America | Space Today; GCC Business News |
| Feb 2023 | 48 | Tecnoblog (Gwynne Shotwell interview, via CNBC) |
| Oct 2025 | 150+ countries and territories | TeleGeography |
| Q1 2026 | 164 | SpaceX S-1 (via Mostly Metrics) |

Supporting context: in April 2022 most Starlink users were in North America, with most of the rest in Australia, New Zealand and Europe (Rest of World, via Space Today). In May 2022 Africa, most of South America and all of Asia were still waitlisted (Capacity Media).

## Starlink Financials (SpaceX S-1 and 2026 quarterly filings)
Audited figures. These replace the earlier analyst revenue estimates.

| Period | Revenue | Operating income | Subscribers (period end) | ARPU ($/month) |
|--------|---------|------------------|--------------------------|----------------|
| 2023 | $3.869B | | 2.3M | 99 |
| 2024 | $7.599B | about $2.0B (2025 figure grew about 120%) | 4.4M | 91 |
| 2025 | $11.387B | $4.423B | 8.9M | 81 |
| Q1 2026 | $3.257B | $1.188B | 10.3M | 66 |
| Q2 2026 | $4.291B | $1.656B | 12.0M | 66 |

- 2025 revenue split: consumer $7.208B, enterprise and government $4.179B
- 2025 Starlink capex: $4.2B
- ARPU fell 22.9% year on year to Q1 2026, mainly due to international expansion into lower-priced markets
- The S-1 counts subscribers as service lines on Starlink.com accounts, excluding customers with negotiated enterprise agreements
- Sources: SpaceX Form S-1 (SEC, May 2026); Midgard Finance; The Rational Investor; Tom Tunguz; Mostly Metrics

## Market Size
| Figure | Source | How it is used |
|--------|--------|----------------|
| $870B/year addressable Starlink Broadband ($1.6T Connectivity incl. Mobile) | SpaceX S-1 | Context only: implies about 1B subscribers at $66/month, i.e. the whole broadband market |
| Without Starship, Starlink may not profitably serve more than 25-30M households | Analyst interview, Satellite Today (Jun 2026) | Cross-check against model results |
| 25M subscribers | Earlier SpaceX target | No longer used |

Market potential in the model is estimated from the subscriber history (see `model_equations.md` sections 6.2 and 6.5).

## Launch Cadence
- Falcon 9 Starlink rates are derived from the in-orbit and cumulative-launch figures above: about 80/month (2021) rising to about 250/month (2025) and about 278/month (Oct 2025 to Aug 2026)
- Falcon 9 carries about 20-30 V2 Mini satellites per launch (up to about 55 of the smaller earlier versions)
- Starship V3 deployment began 28 Sep 2026 (see below)

## Model Parameters
All parameter values, and the basis for each, are listed in `model_equations.md` section 6. This file holds the underlying sources.

## Next-Generation Satellites and Starship
| Fact | Source |
|------|--------|
| Starship Flight 14 (28 Sep 2026): first orbit, deployed 26 Starlink V3 satellites | CNBC; Light Reading; Wikipedia |
| Each V3: about 1 Tbit/s downlink, about 10x V2 Mini (22x uplink) | Light Reading; Dealroom (SpaceX) |
| Full Starship load: 60 V3 satellites, about 20 Falcon 9 launches' worth of capacity | CNBC |
| Starship flew 5 times in 2025 | Wikipedia, List of Starship launches |
| First Starship V3 flight 22 May 2026; FAA grounding ordered 27 May | Cislunar Space news |
| FAA authorised up to 25 Starship launches/year at Starbase (May 2025) | Sacra |
| Musk: weekly or twice-weekly cadence expected in 2027 | Basenor |
| SpaceX plan: 100 Starship launches in 2027 for Starlink broadband. Critics call this extremely aggressive | Advanced Television |

## Competitor: Amazon Leo (formerly Project Kuiper)
| Fact | Source |
|------|--------|
| Passed 390 satellites in Jul 2026, enough for continuous service at initial latitudes. No consumer customers yet. Mid-2026 debut targeted | Technobezz |
| Enterprise beta from 8 Apr 2026. Commercial launch targeted mid-2026 | The Next Web |
| Plans 3,000+ satellites and 88-100 countries by 2028 | Heise |

## Price Elasticity of Broadband Demand
| Estimate | Context | Source |
|----------|---------|--------|
| -0.44 | US households, choice experiment | Rosston, Savage and Waldman, via CACM |
| -0.62 (-0.95 uncorrected) | US, bias-corrected willingness to pay | Information Economics and Policy (2015), via IDEAS |
| -0.61, falling to about 0 after 2020 | Eastern Partnership countries, 2010-19 panel | arXiv 2512.21356 |
| -4.5 to -5.3 | Competitive Brazilian municipalities (plan choice) | SciELO |

## Additions from structure testing

### V2 Mini rollout
| Fact | Source |
|------|--------|
| Some of the first 21 V2 Mini satellites (Feb 2023) had problems. A few were deorbited and SpaceX held others back from service | Spaceflight Now (May 2023) |
| V2 Mini launches paused nearly two months; March 2023 flights swapped back to V1.5 | Spaceflight Now (Mar 2023). Outrocket.com (Group 6-2) |
| V1.5 batches still launching in May 2023 | Spaceflight Now (Starlink 5-6) |
| V2 Mini introduced E-band backhaul to gateway stations | Spaceflight Now (Mar 2023) |

### Funding
| Fact | Source |
|------|--------|
| Q2 2026 Connectivity: revenue $4,291M, operating income $1,656M, capex $1,367M | The Rational Investor (SpaceX filing) |
| Starlink free-cash-flow positive since 2024 | ValueAdd VC |
| 2025 Starlink capex $4.2B | Tom Tunguz (S-1) |

### Unmet demand (supports local congestion)
| Fact | Source |
|------|--------|
| Mid-2021: about 69,000 users served against more than 500,000 pre-orders | Lifeboat (Musk statement) |

### Stress-test anchors (citations to add in the final report)
| Anchor | Note |
|--------|------|
| Feb 2022 geomagnetic storm: 38 of 49 newly launched Starlink satellites lost | Widely reported (SpaceX statement, Feb 2022) |
| Falcon 9 stood down about 2 weeks after the Jul 2024 upper-stage failure | Widely reported |
| Reliance Jio drew roughly 100M users in its first six months (2016-17) | Widely reported |
