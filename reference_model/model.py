"""Satellite constellation SD model. Jan 2021 (t=0) to Dec 2028 (t=96), months, dt 0.125.

Reference implementation of docs/model_equations.md, used to verify the Vensim model after pySD translation.
Features: demand-density archetypes, V2 Mini rollout ramp, funding link, competition churn and price response,
and a shock library (fleet loss, launch halts with backlog, churn / ARPU / reinvestment multipliers).
Each feature can be switched off through its parameter (for example cell_sigma=None for one global capacity pool).
"""
import numpy as np
from scipy.stats import norm

N_REF = 150
FOOT_T = [0, 6, 12, 17, 25, 57, 63]; FOOT_N = [3, 12, 25, 32, 48, 150, 164]
ARPU_T = [0, 29.5, 41.5, 49, 52, 57, 61, 64]; ARPU_V = [99, 99, 91, 86, 85, 76, 66, 66]
FALCON_T = [6, 18, 30, 42, 54, 64]; FALCON_R = [80, 146, 160, 183, 250, 278]
T_STARSHIP_FIRST = 68.9

DEFAULTS = dict(
    S0=10_000, A0=1_000, M0=250,
    m_ref=40e6, p_innov=0.0003, q_imit=0.09, market_scales_with_footprint=True,
    cap_v1=718.0, v2_multiplier=4.0, t_v2=25, v2_ramp_end=None, v3_multiplier=10.0,
    sat_lifetime=60, launch_delay=3, adjustment_fraction=0.3, target_headroom=np.inf,
    quality_threshold=0.6, base_churn=0.01, max_churn=0.12,
    speed_reference=62.5, speed_cap=None, seasonal_amplitude=0.12, phase=9,
    policy_start=60, price_change=0.0, price_elasticity=0.6,
    k_rev=1.94, capex_per_sat=1.4e6, v3_capex_ratio=2.5, fixed_opex=270e6, var_opex=20.0,
    extra_countries=10, falcon_factor=1.0,
    starship_flights_per_year=20, starship_success=0.85, sats_per_starship=60, first_starship_sats=26,
    starship_scale=1.0, ramp_start=72,
    leo_entry=72, leo_max_diversion=0.13, comp_ramp=None, comp_churn=0.0, comp_price_cut=0.0,
    subscriber_cap=None, gate_softness=0.1, mfg_multiplier=1.0,
    reinvest_share=None, external_funding=0.0, fund_start=60,
    fleet_loss=(), launch_halt=(), catchup=0.5,
    cell_sigma=None, cell_classes=5, local_gating=False, local_sell_limit=1.0, local_soft=0.1,
    T=96, dt=0.125,
    demand_mult=None, falcon_reliability=None, starship_sats=None,
    churn_mult=None, arpu_mult=None, reinvest_mult=None,
)


def footprint(t, extra):
    return np.interp(t, FOOT_T, FOOT_N) if t <= 63 else 164 + extra * min(1.0, (t - 63) / (96 - 63))


def falcon_rate(t, factor):
    base = np.interp(t, FALCON_T, FALCON_R)
    return base * factor if t >= 72 else base


def run(**overrides):
    p = {**DEFAULTS, **overrides}
    dt, n = p["dt"], int(round(p["T"] / p["dt"]))
    t = np.arange(n) * dt
    keys = ["S", "P", "A", "C", "M", "W", "churned", "book", "quality", "speed", "adoption", "churn_frac", "revenue",
            "opex", "dep", "capex", "ocf", "fund_factor", "launch_f", "launch_s", "ratio", "market", "comp", "sold_out"]
    o = {k: np.zeros(n) for k in keys}
    S, A, M, W = float(p["S0"]), float(p["A0"]), float(p["M0"]), 0.0
    C = A * p["cap_v1"]; churned = 0.0; book = A * p["capex_per_sat"]
    lag = max(1, int(round(p["launch_delay"] / dt))); life = int(round(p["sat_lifetime"] / dt))
    pipe = [M / lag] * lag
    ret_s = [A / p["sat_lifetime"] * dt] * life
    ret_c = [C / p["sat_lifetime"] * dt] * life
    ret_b = [book / p["sat_lifetime"] * dt] * life
    first_done = False
    events = sorted(p["fleet_loss"]); ev = 0
    if p["cell_sigma"]:
        x = np.exp(p["cell_sigma"] ** 2 / 2 + p["cell_sigma"] * norm.ppf((np.arange(p["cell_classes"]) + 0.5) / p["cell_classes"]))  # user-weighted demand density per class

    for i in range(n):
        ti = t[i]; mo = min(int(ti), int(p["T"]) - 1); proj = ti >= p["policy_start"]
        while ev < len(events) and ti >= events[ev][0]:
            f = events[ev][1]; ev += 1
            A *= 1 - f; C *= 1 - f; book *= 1 - f
            ret_s = [x * (1 - f) for x in ret_s]; ret_c = [x * (1 - f) for x in ret_c]; ret_b = [x * (1 - f) for x in ret_b]
        N = footprint(ti, p["extra_countries"]); u = N / N_REF
        m = p["m_ref"] * u if p["market_scales_with_footprint"] else p["m_ref"]
        P = max(m - S - churned, 0.0)
        C_eff = C * u; ratio = C_eff / max(S, 1.0); q = min(1.0, ratio)
        lgate = 1.0; qterm_local = None
        if p["cell_sigma"]:
            K = p["cell_classes"]; sg = p["cell_sigma"]
            lr = ratio / x; qk = np.minimum(1.0, lr)
            q = qk.mean()
            qterm_local = (p["max_churn"] - p["base_churn"]) * np.maximum(0.0, (p["quality_threshold"] - qk) / p["quality_threshold"]).mean()
            if p["local_gating"]:
                lgate = np.clip((lr - p["local_sell_limit"]) / p["local_soft"], 0.0, 1.0).mean()

        comp = 0.0
        if ti >= p["leo_entry"]:
            ramp = p["comp_ramp"] if p["comp_ramp"] else max(96 - p["leo_entry"], 1e-9)
            comp = min(1.0, (ti - p["leo_entry"]) / ramp)
        div = p["leo_max_diversion"] * comp

        cm = p["churn_mult"][mo] if (p["churn_mult"] is not None and proj) else 1.0
        qterm = 0.0 if q > p["quality_threshold"] else (p["max_churn"] - p["base_churn"]) * (p["quality_threshold"] - q) / p["quality_threshold"]
        if qterm_local is not None: qterm = qterm_local
        cf = p["base_churn"] * cm + qterm + p["comp_churn"] * comp

        pc = (p["price_change"] if proj else 0.0) - p["comp_price_cut"] * comp
        price_eff = (1.0 / (1.0 + pc)) ** p["price_elasticity"]
        seasonal = 1 + p["seasonal_amplitude"] * np.sin(2 * np.pi * (ti - p["phase"]) / 12)
        dm = p["demand_mult"][mo] if (p["demand_mult"] is not None and proj) else 1.0
        gate = 1.0
        if p["subscriber_cap"] is not None and proj:
            lim = p["subscriber_cap"] * C_eff
            gate = max(0.0, min(1.0, (lim - S) / (p["gate_softness"] * lim)))
        adoption = P * (p["p_innov"] + p["q_imit"] * S / m) * price_eff * max(0.2, q) * seasonal * dm * (1 - div) * gate * lgate
        churn = S * cf

        arpu_t = np.interp(ti, ARPU_T, ARPU_V) * (1 + pc) * (p["arpu_mult"][mo] if (p["arpu_mult"] is not None and proj) else 1.0)
        revenue = S * arpu_t * p["k_rev"]
        ocf = revenue - (p["fixed_opex"] + p["var_opex"] * S)

        avg_cap = C / max(A, 1.0)
        hr = p["target_headroom"] if proj else np.inf
        req = S * hr / max(avg_cap * u, 1e-9) if np.isfinite(hr) else np.inf
        desired = (req - A) * p["adjustment_fraction"] + A / p["sat_lifetime"] if np.isfinite(req) else np.inf
        fcap = falcon_rate(ti, p["falcon_factor"]) * (p["mfg_multiplier"] if proj else 1.0)
        production = min(max(desired, 0.0), fcap)

        ls = 0.0; ss_att = 0.0
        if ti >= p["ramp_start"]:
            if p["starship_sats"] is not None:
                ls = p["starship_sats"][mo] * dt * p["starship_scale"]
                ss_att = p["starship_sats"][mo] * dt / max(p["starship_success"], 1e-9) * p["starship_scale"]
            else:
                ls = p["starship_flights_per_year"] / 12 * p["starship_success"] * p["sats_per_starship"] * dt * p["starship_scale"]
                ss_att = p["starship_flights_per_year"] / 12 * p["sats_per_starship"] * dt * p["starship_scale"]

        halted = any(a <= ti < b for a, b in p["launch_halt"])
        ff = 1.0
        if p["reinvest_share"] is not None and ti >= p["fund_start"]:
            need = production * p["capex_per_sat"] + ss_att / dt * p["capex_per_sat"] * p["v3_capex_ratio"]
            if need > 0:
                rm = p["reinvest_mult"][mo] if p["reinvest_mult"] is not None else 1.0
                ff = min(1.0, (p["reinvest_share"] * rm * max(ocf, 0.0) + p["external_funding"]) / need)
        production *= ff; ls *= ff; ss_att *= ff
        if halted:
            ss_att = 0.0
        pipe.append(production * dt); attempted = pipe.pop(0)
        rel = p["falcon_reliability"][mo] if (p["falcon_reliability"] is not None and proj) else 1.0
        if halted:
            W += attempted; lf = 0.0; ls = 0.0
        else:
            extra = min(W, p["catchup"] * fcap * dt) if W > 0 else 0.0
            W -= extra; lf = (attempted + extra) * rel
        if not first_done and ti >= T_STARSHIP_FIRST:
            ls += p["first_starship_sats"]; first_done = True
        if p["v2_ramp_end"]:
            share = min(1.0, max(0.0, (ti - p["t_v2"]) / (p["v2_ramp_end"] - p["t_v2"])))
            cap_f = p["cap_v1"] * (1 + (p["v2_multiplier"] - 1) * share)
        else:
            cap_f = p["cap_v1"] * p["v2_multiplier"] if ti >= p["t_v2"] else p["cap_v1"]
        cap_s = p["cap_v1"] * p["v2_multiplier"] * p["v3_multiplier"]
        capex = production * dt * p["capex_per_sat"] + ss_att * p["capex_per_sat"] * p["v3_capex_ratio"]

        ret_s.append(lf + ls); ret_c.append(lf * cap_f + ls * cap_s); ret_b.append(capex)
        rs, rc, rb = ret_s.pop(0), ret_c.pop(0), ret_b.pop(0)
        dep = book / p["sat_lifetime"]
        opex = dep + p["fixed_opex"] + p["var_opex"] * S
        spd = p["speed_reference"] * ratio
        if p["speed_cap"]:
            spd = p["speed_cap"] * (1 - np.exp(-spd / p["speed_cap"]))
        for k, v in dict(S=S, P=P, A=A, C=C, M=M, W=W, churned=churned, book=book, quality=q, speed=spd, adoption=adoption,
                         churn_frac=cf, revenue=revenue, opex=opex, dep=dep, capex=capex / dt, ocf=ocf, fund_factor=ff,
                         launch_f=lf / dt, launch_s=ls / dt, ratio=ratio, market=m, comp=comp, sold_out=1 - lgate).items():
            o[k][i] = v
        S += (adoption - churn) * dt; churned += churn * dt
        M += production * dt - attempted
        A += lf + ls - rs; C += lf * cap_f + ls * cap_s - rc; book += capex - rb

    o["t"] = t; o["params"] = p
    return o


def window_sum(o, key, t0, t1):
    t, dt = o["t"], o["params"]["dt"]
    return o[key][(t >= t0) & (t < t1)].sum() * dt
