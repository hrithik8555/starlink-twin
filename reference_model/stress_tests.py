"""Shock library, policies and KPIs (see docs/test_report.md)."""
import json, os, numpy as np
from model import run, window_sum
HERE = os.path.dirname(os.path.abspath(__file__))
P7 = json.load(open(os.path.join(HERE, 'parameters.json')))

def arr(val, start, n, base=1.0):
    x = np.full(96, base, float); x[start:start + n] = val; return x

def kpi(o, t0=60, t1=96):
    t = o['t']; m = (t >= t0) & (t < t1); q = o['quality'][m]; dt = o['params']['dt']
    run_len = worst = 0
    for v in q < 0.6:
        run_len = run_len + 1 if v else 0; worst = max(worst, run_len)
    return dict(minq=q.min(), mo06=(q < 0.6).sum() * dt, collapse=worst * dt >= 3, s_end=o['S'][m][-1] / 1e6,
                peak_churn=o['churn_frac'][m].max() * 100,
                oi=(window_sum(o, 'revenue', t0, t1) - window_sum(o, 'opex', t0, t1)) / 1e9, minff=o['fund_factor'][m].min())

def shock(at=72):
    return {
     'Falcon grounded 3 months':                  dict(launch_halt=((at, at + 3),)),
     'Starship never reaches cadence':            dict(starship_scale=0.0),
     'Solar storm: 10% of fleet lost':            dict(fleet_loss=((at + 2, 0.10),)),
     'Solar storm: 25% of fleet lost':            dict(fleet_loss=((at + 2, 0.25),)),
     'Demand surge: sign-ups x3 for 6 months':    dict(demand_mult=arr(3.0, at, 6)),
     'Recession, 12 months':                      dict(demand_mult=arr(0.6, at, 12), arpu_mult=arr(0.85, at, 12), churn_mult=arr(1.5, at, 12), reinvest_mult=arr(0.5, at, 12)),
     'Disruptor price war (Jio style)':           dict(leo_entry=at, leo_max_diversion=0.4, comp_ramp=6, comp_churn=0.01, comp_price_cut=0.3),
     'Supply crunch (25% loss, no Starship, grounding, surge x3)':
         dict(fleet_loss=((at + 2, 0.25),), starship_scale=0.0, launch_halt=((at, at + 3),), demand_mult=arr(3.0, at + 2, 6)),
     'Perfect storm (supply crunch + recession + price war)':
         dict(fleet_loss=((at + 2, 0.25),), starship_scale=0.0, launch_halt=((at, at + 3),), demand_mult=arr(0.6, at, 12),
              arpu_mult=arr(0.85, at, 12), churn_mult=arr(1.5, at, 12), reinvest_mult=arr(0.5, at, 12),
              leo_entry=at, leo_max_diversion=0.4, comp_ramp=6, comp_churn=0.01, comp_price_cut=0.3),
    }

POLICY = {
 'Build at full rate (baseline)': {},
 'Lean planning':                 dict(target_headroom=1.0),
 'Plan 30% spare capacity':       dict(target_headroom=1.3),
 'Gate sales at 90% of capacity': dict(subscriber_cap=0.9),
 'Price +20%':                    dict(price_change=0.2),
 'Price -30%':                    dict(price_change=-0.3),
 'Reinvest 80% of cash flow':     dict(reinvest_share=0.8),
}
