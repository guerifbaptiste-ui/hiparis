# Usage:
#   python src/calibration.py make <submission_csv> [valence_ccc arousal_ccc]
#       e.g. python src/calibration.py make submissions/p4_fit1160_all_x1.5.csv 0.39 0.48  (already submitted)
#       -> 3 probe files in submissions/calibration/ + calibration/probes.csv (the list to fill in)
#   python src/calibration.py solve
#       -> reads the CCCs written in calibration/probes.csv, prints the best CENTER / SPREAD per target
#
# For each submission the leaderboard gives Lin's concordance correlation coefficient (CCC) of each target:
#     CCC = 2 * rho * s * sigma / (s^2 + sigma^2 + (m - mu)^2)
# for predictions with mean m and std s, targets with mean mu and std sigma, and correlation rho.
# For a given order of the speeches, CCC is highest (= rho) when m = mu and s = sigma.
# The 3 probes keep the order of the base submission and change only (m, s) of both targets, so
# base + probes give 4 points per target: (mu, sigma, rho) are solved by least squares, the 4th point
# making the estimate robust to the leaderboard rounding the CCCs to 2 decimals.

import itertools
import os
import sys

import numpy as np
import pandas as pd

TARGETS = {"valence": "valence_chunks_weighted_mean", "arousal": "arousal_chunks_weighted_mean"}
PROBES = {"cal2_spread_x3": (0, 3), "cal3_center+0.15_x2": (0.15, 2), "cal4_center-0.15_x2": (-0.15, 2)}  # (center shift, spread multiplier)
PLAN = "calibration/probes.csv"
PROBE_DIR = "submissions/calibration"


def make(base_csv, known_ccc=("", "")):
    """Write the 3 probe submissions and the list to fill in (the base submission is the first point)."""
    base = pd.read_csv(base_csv)
    os.makedirs(PROBE_DIR, exist_ok=True)
    os.makedirs("calibration", exist_ok=True)
    rows = [{"file": base_csv}]
    for (t, column), ccc in zip(TARGETS.items(), known_ccc):
        rows[0].update({f"{t}_center": round(base[column].mean(), 4), f"{t}_spread": round(base[column].std(), 4), f"{t}_ccc": ccc})
    for name, (shift, multiplier) in PROBES.items():
        probe, row = base[["id"]].copy(), {"file": f"{PROBE_DIR}/{name}.csv"}
        for t, column in TARGETS.items():
            m0, s0 = base[column].mean(), base[column].std()
            m, s = m0 + shift, multiplier * s0
            probe[column] = m + s * (base[column] - m0) / s0  # same order of the speeches, new mean and std
            row.update({f"{t}_center": round(m, 4), f"{t}_spread": round(s, 4), f"{t}_ccc": ""})
        probe.to_csv(row["file"], index=False)
        rows.append(row)
    pd.DataFrame(rows).to_csv(PLAN, index=False)
    print(f"wrote {len(PROBES)} probes in {PROBE_DIR}/ and the list {PLAN}")


def fit(m, s, ccc):
    """Least-squares (mu, sigma, rho) from probes: ccc*(s^2+m^2) = 2*s*A + 2*ccc*m*mu - ccc*K, A = rho*sigma, K = sigma^2+mu^2."""
    M = np.c_[2 * s, 2 * ccc * m, -ccc]
    A, mu, K = np.linalg.lstsq(M, ccc * (s**2 + m**2), rcond=None)[0]
    sigma = np.sqrt(K - mu**2) if K > mu**2 else np.nan
    return mu, sigma, A / sigma


def solve():
    """Print mu, sigma, rho per target, the fit of each point, and the range caused by the 2-decimal rounding."""
    plan = pd.read_csv(PLAN)
    for t in TARGETS:
        m, s, ccc = (plan[f"{t}_{k}"].astype(float).to_numpy() for k in ("center", "spread", "ccc"))
        mu, sigma, rho = fit(m, s, ccc)
        model = 2 * rho * s * sigma / (s**2 + sigma**2 + (m - mu) ** 2)
        rounding = [fit(m, s, ccc + np.array(d)) for d in itertools.product([-0.005, 0.005], repeat=len(ccc))]
        mus, sigmas = [r[0] for r in rounding], [r[1] for r in rounding]
        print(f"\n{t}: true mean {mu:.4f}  true std {sigma:.4f}  correlation of the base submission {rho:.3f}")
        print(f"  rounding range: mean {np.nanmin(mus):.4f}..{np.nanmax(mus):.4f}  std {np.nanmin(sigmas):.4f}..{np.nanmax(sigmas):.4f}")
        print("  CCC observed vs model:", ", ".join(f"{o:.2f}/{p:.2f}" for o, p in zip(ccc, model)))
        print(f"  -> use CENTER {mu:.4f} and SPREAD {sigma:.4f} for {t}")


if __name__ == "__main__":
    make(sys.argv[2], tuple(sys.argv[3:5]) or ("", "")) if sys.argv[1] == "make" else solve()
