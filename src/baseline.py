# Usage: python src/baseline.py [x_csv]   (default: data/x_test_final.csv)
# Reference prediction, no training: the NRC lexicon valence / arousal means already present in the data.
# Writes submissions/baseline.csv in the y_test_zero.csv format.

import os
import sys

import pandas as pd

x_csv = sys.argv[1] if len(sys.argv) > 1 else "data/x_test_final.csv"
x = pd.read_csv(x_csv, usecols=["id", "nrc_V_mean", "nrc_A_mean"])

submission = pd.DataFrame({
    "id": x["id"],
    "valence_chunks_weighted_mean": x["nrc_V_mean"],
    "arousal_chunks_weighted_mean": x["nrc_A_mean"],
})

os.makedirs("submissions", exist_ok=True)
submission.to_csv("submissions/baseline.csv", index=False)
print(f"wrote submissions/baseline.csv ({len(submission)} rows)")
