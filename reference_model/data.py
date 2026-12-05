"""Observed data used for calibration, holdout and bounding. Sources in data_sources.md."""
import numpy as np
# Subscribers (millions). Pre-2023: SpaceX announcements. From end-2023: S-1 (period end).
SUBS_T = np.array([0, 12, 17, 20, 23, 32, 36, 48, 51, 54, 60])
SUBS_V = np.array([0.01, 0.145, 0.40, 0.50, 1.0, 2.0, 2.3, 4.4, 5.0, 6.0, 8.9])
# Holdout 2026 (S-1 / 10-Q): end Q1, end Q2
HOLD_SUBS_T = np.array([63, 66]); HOLD_SUBS_V = np.array([10.3, 12.0])
# Satellites in orbit
SATS_T = np.array([11.5, 23.5, 35.5, 47.5, 57.6, 59.5]); SATS_V = np.array([1900, 3500, 5000, 6906, 8680, 9400])
HOLD_SATS_T = np.array([62.7, 68.9]); HOLD_SATS_V = np.array([10087, 11000])
# Ookla US median download (Mbps); Q3 2023 counted once
SPD_T = np.array([17, 20, 23, 32, 50, 57, 59]); SPD_V = np.array([62.53, 53.0, 53.95, 64.5, 104.71, 129.61, 117.7])
# Connectivity revenue and operating income, USD billions (S-1 / 10-Q)
REV_YEARS = {2023: 3.869, 2024: 7.599, 2025: 11.387}
OPINC_YEARS = {2024: 4.423 / 2.2, 2025: 4.423}       # 2025 op income grew ~120%
HOLD_REV_Q = {(60, 63): 3.257, (63, 66): 4.291}
HOLD_OPINC_Q = {(60, 63): 1.188, (63, 66): 1.656}
CAPEX_2025 = 4.2e9
AVG_SUBS = {2024: (2.3 + 4.4) / 2 * 1e6, 2025: (4.4 + 8.9) / 2 * 1e6}
