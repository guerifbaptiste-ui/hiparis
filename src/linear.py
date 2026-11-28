# Usage: python src/linear.py <weights_csv> [x_csv]   e.g. python src/linear.py weights/p0_10feat_x1.5.csv
# Hand-tuned linear model. Each file in weights/ is one complete configuration:
#   - row CENTER: mean of the predictions, row SPREAD: std of the predictions
#   - one row per feature used: its weight for valence and for arousal
#     (a column of the data, or a VADER feature computed from the text, see src/vader.py)
#
#   score      = sum of (weight * standardized feature)      standardized features capped at +-CLIP
#   prediction = score rescaled so that its mean is CENTER and its std is SPREAD
#
# The weights only decide the ORDER of the speeches. Each target needs at least one non-zero weight.
# A missing feature value (VADER on a French speech) counts as average, i.e. it has no effect.
# Writes submissions/<weights file name>.csv in the y_test_zero.csv format.

import os
import sys

import pandas as pd

from vader import VADER, vader_features

CLIP = 5  # cap standardized features at +-CLIP to tame features with extreme values

config_path = sys.argv[1]
config = pd.read_csv(config_path, index_col="feature")
center, spread = config.loc["CENTER"], config.loc["SPREAD"]
weights = config.drop(index=["CENTER", "SPREAD"])

needs_vader = weights.index.isin(VADER).any()
columns = [f for f in weights.index if f not in VADER] + (["source", "clean_text"] if needs_vader else [])
x = pd.read_csv(sys.argv[2] if len(sys.argv) > 2 else "data/x_test_final.csv", usecols=["id", *columns])
if needs_vader:
    x = x.join(vader_features(x))
features = x[weights.index]
z = ((features - features.mean()) / features.std()).clip(-CLIP, CLIP).fillna(0)

submission = pd.DataFrame({"id": x["id"]})
for target in ["valence", "arousal"]:
    score = z @ weights[target]
    prediction = center[target] + spread[target] * (score - score.mean()) / score.std()
    submission[f"{target}_chunks_weighted_mean"] = prediction

name = os.path.splitext(os.path.basename(config_path))[0]
os.makedirs("submissions", exist_ok=True)
submission.to_csv(f"submissions/{name}.csv", index=False)
print(f"wrote submissions/{name}.csv ({len(submission)} rows, {len(weights)} features)")
