# Usage: python src/shrinkage.py [x_csv]   (default: data/x_test_final.csv)
# Baseline + shrinkage. A speech with few NRC lexicon words gets a noisy, often extreme score,
# so each score is pulled toward the average speech, more strongly when there are fewer words:
#     shrunk = (n * score + k * prior) / (n + k)        n = number of lexicon words in the speech
# prior and k are estimated on x_train_final.csv without any label (empirical Bayes):
#     k = variance of one word's score / true variance of the score between speeches
# Writes submissions/shrinkage.csv in the y_test_zero.csv format.

import os
import sys

import numpy as np
import pandas as pd

COLS = ["id", "nrc_hit_count_log", "nrc_V_mean", "nrc_V_std", "nrc_A_mean", "nrc_A_std"]


def fit(df, axis):
    """Return (prior, k) for one axis, "V" (valence) or "A" (arousal)."""
    n = np.expm1(df["nrc_hit_count_log"])
    mean, std = df[f"nrc_{axis}_mean"], df[f"nrc_{axis}_std"]
    noise = (std**2 * n / (n - 1))[n >= 2].mean()  # variance of one word's score inside a speech
    signal = mean[n >= 1].var() - (noise / n[n >= 1]).mean()  # true variance between speeches
    return mean[n >= 1].mean(), noise / signal


def shrink(df, axis, prior, k):
    """Pull each speech's lexicon score toward prior, weighted by its number of lexicon words."""
    n = np.expm1(df["nrc_hit_count_log"])
    return (n * df[f"nrc_{axis}_mean"] + k * prior) / (n + k)


train = pd.read_csv("data/x_train_final.csv", usecols=COLS)
x = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "data/x_test_final.csv", usecols=COLS)

submission = pd.DataFrame({"id": x["id"]})
for axis, target in [("V", "valence_chunks_weighted_mean"), ("A", "arousal_chunks_weighted_mean")]:
    prior, k = fit(train, axis)
    print(f"{target}: prior {prior:.3f}, k {k:.1f}")
    submission[target] = shrink(x, axis, prior, k)

os.makedirs("submissions", exist_ok=True)
submission.to_csv("submissions/shrinkage.csv", index=False)
print(f"wrote submissions/shrinkage.csv ({len(submission)} rows)")
