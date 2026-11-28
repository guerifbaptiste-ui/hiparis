"""
The present code is developed during a contest called « HI!CKATHON » organized at the
request of HEC Paris and Institut Polytechnique de Paris, in the context of the
Hi ! PARIS Center.

Unsupervised estimators of speech Valence and Arousal.

No training labels are provided, so every estimator here is built from the
lexicon-based features shipped with the dataset (NRC VAD scores of the words
recognised in each speech).

Estimators
----------
raw     : nrc_<axis>_mean, the mean lexicon score of the recognised words.
shrink  : empirical-Bayes shrinkage of the raw mean towards the mean of its
          parliament. A speech with n recognised words gets
              est = (n * raw + k * prior) / (n + k),   k = sigma_w^2 / tau^2
          where sigma_w^2 is the word-level variance inside a speech and tau^2
          the true between-speech variance (raw variance minus sampling noise).
          Short speeches, whose raw mean is mostly noise, are pulled towards
          the prior; long speeches keep their own score.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

AXES = {"V": "valence_chunks_weighted_mean", "A": "arousal_chunks_weighted_mean"}


def load_features(path: str) -> pd.DataFrame:
    """Load a features Parquet file and add the integer NRC hit count ``n_hits``."""
    df = pd.read_parquet(path)
    df["n_hits"] = np.expm1(df["nrc_hit_count_log"]).round()
    return df


@dataclass
class ShrinkageEstimator:
    """Empirical-Bayes shrinkage of NRC means towards a per-parliament prior.

    Attributes:
        axis: "V" (valence) or "A" (arousal).
        min_hits: speeches with fewer hits are ignored when fitting the priors.
        priors_: per-source prior mean, learned in ``fit``.
        k_: per-source shrinkage strength (in number of hits), learned in ``fit``.
    """

    axis: str = "V"
    min_hits: int = 2
    priors_: dict = field(default_factory=dict)
    k_: dict = field(default_factory=dict)

    def fit(self, df: pd.DataFrame) -> "ShrinkageEstimator":
        """Estimate the prior mean and the shrinkage strength of each source.

        Only the features are used (no target), so it is safe to fit on
        train and test features together.
        """
        mean_col, std_col = f"nrc_{self.axis}_mean", f"nrc_{self.axis}_std"
        for src, g in df[df["n_hits"] >= self.min_hits].groupby("source"):
            word_var = g[std_col] ** 2
            sampling_noise = (word_var / g["n_hits"]).mean()
            tau2 = max(g[mean_col].var() - sampling_noise, 1e-6)
            self.k_[src] = word_var.mean() / tau2
            # Prior = precision-weighted mean, so long speeches count more.
            w = g["n_hits"] / (g["n_hits"] + self.k_[src])
            self.priors_[src] = np.average(g[mean_col], weights=w)
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Return the shrunk estimate for every row of ``df``."""
        prior = df["source"].map(self.priors_).to_numpy()
        k = df["source"].map(self.k_).to_numpy()
        n = df["n_hits"].to_numpy()
        raw = df[f"nrc_{self.axis}_mean"].to_numpy()
        return (n * raw + k * prior) / (n + k)


def predict_raw(df: pd.DataFrame, axis: str) -> np.ndarray:
    """Baseline: the raw NRC mean score of the speech."""
    return df[f"nrc_{axis}_mean"].to_numpy()


def build_submission(test: pd.DataFrame, preds: dict[str, np.ndarray]) -> pd.DataFrame:
    """Format predictions like ``y_test_zero.csv`` (id + one column per axis)."""
    out = pd.DataFrame({"id": test["id"].to_numpy()})
    for axis, col in AXES.items():
        out[col] = preds[axis]
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    parser.add_argument("--train", default="data/train_features.parquet")
    parser.add_argument("--test", default="data/test_features.parquet")
    parser.add_argument("--out-dir", default="submissions")
    args = parser.parse_args()

    train, test = load_features(args.train), load_features(args.test)
    both = pd.concat([train, test], ignore_index=True)

    import os
    os.makedirs(args.out_dir, exist_ok=True)

    raw = {ax: predict_raw(test, ax) for ax in AXES}
    build_submission(test, raw).to_csv(f"{args.out_dir}/sub_raw.csv", index=False)

    shrink = {}
    for ax in AXES:
        est = ShrinkageEstimator(axis=ax).fit(both)
        shrink[ax] = est.predict(test)
        print(ax, "priors", {s: round(p, 4) for s, p in est.priors_.items()},
              "k", {s: round(v, 1) for s, v in est.k_.items()})
    build_submission(test, shrink).to_csv(f"{args.out_dir}/sub_shrink.csv", index=False)

    for name, p in [("raw", raw), ("shrink", shrink)]:
        print(name, {ax: (round(float(np.mean(v)), 4), round(float(np.std(v)), 4)) for ax, v in p.items()})
    print("corr raw vs shrink:", {ax: round(float(np.corrcoef(raw[ax], shrink[ax])[0, 1]), 3) for ax in AXES})


if __name__ == "__main__":
    main()
