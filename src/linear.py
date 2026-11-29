# Usage: python src/linear.py <weights_csv> [x_csv] [output_csv]
#   e.g. python src/linear.py weights/p7_fit2000_words_cal.csv                          -> leaderboard submission
#        python src/linear.py weights/p7_fit2000_words_cal.csv data/sample_x_test.csv    -> predictions/ folder
# Linear model. Each file in weights/ is one complete configuration:
#   - row CENTER: mean of the predictions, row SPREAD: std of the predictions
#   - one row per feature used: its weight for valence and for arousal
#     (a column of the data, a VADER feature computed from the text, see src/vader.py, or a word score
#     computed from the text with the table <weights file>.words.csv, see src/words.py)
#   - optional: one set of weights per language, in columns <target>_en and <target>_fr (English =
#     UK Commons + US Congress, French = Assemblée + Sénat), with a row INTERCEPT for the constant
#     term of each language; CENTER and SPREAD are then written in both columns
#
#   score      = (INTERCEPT +) sum of (weight * standardized feature)      features capped at +-CLIP
#   prediction = score rescaled so that, on the test set, its mean is CENTER and its std is SPREAD
#
# The weights only decide the ORDER of the speeches. Each target needs at least one non-zero weight.
# A missing feature value (VADER on a French speech) counts as average, i.e. it has no effect.
#
# Test set (default): writes submissions/<weights name>.csv and saves the test-set statistics used for the
# standardization in <weights file>.stats.csv.
# Any other file: features and scores are standardized with those saved test-set statistics, so predictions
# are on the same scale as the submission and comparable between datasets. Written to
# predictions/<weights name>__<file name>.csv unless output_csv is given. A file without an "id" column gets
# row numbers; without a "source" column, speeches are treated like the French (non-English) ones.

import os
import sys

import pandas as pd

from vader import ENGLISH, VADER, vader_features
from words import WORDS, words_features

CLIP = 5  # cap standardized features at +-CLIP to tame features with extreme values
TEST = "data/x_test_final.csv"

config_path = sys.argv[1]
x_path = sys.argv[2] if len(sys.argv) > 2 else TEST
on_test = x_path == TEST
name = os.path.splitext(os.path.basename(config_path))[0]
stats_path = config_path.removesuffix(".csv") + ".stats.csv"

config = pd.read_csv(config_path, index_col="feature")
per_language = "valence_en" in config.columns
weights = config.drop(index=["CENTER", "SPREAD", "INTERCEPT"], errors="ignore")

needs_vader, needs_words = weights.index.isin(VADER).any(), weights.index.isin(WORDS).any()
wanted = {"id", "source", "clean_text", *weights.index}
x = pd.read_csv(x_path, usecols=lambda c: c in wanted)
defaults = {"id": range(len(x)), "source": "unknown"}  # no source: not English -> French weights, no VADER
x = x.join(pd.DataFrame({k: v for k, v in defaults.items() if k not in x}, index=x.index))
if needs_vader:
    x = x.join(vader_features(x))
if needs_words:
    x = x.join(words_features(x, config_path.removesuffix(".csv") + ".words.csv"))
features = x[weights.index]

if on_test:
    stats = pd.DataFrame({"mean": features.mean(), "std": features.std()})
elif os.path.exists(stats_path):
    stats = pd.read_csv(stats_path, index_col=0)
else:
    print(f"warning: {stats_path} not found (run on the test set first); using this file's own statistics")
    stats = None
mean, std = (features.mean(), features.std()) if stats is None else (stats["mean"], stats["std"])
z = ((features - mean[weights.index]) / std[weights.index]).clip(-CLIP, CLIP).fillna(0)

out = pd.DataFrame({"id": x["id"]})
for target in ["valence", "arousal"]:
    if per_language:
        en, fr = f"{target}_en", f"{target}_fr"
        score_en = config.loc["INTERCEPT", en] + z @ weights[en]
        score_fr = config.loc["INTERCEPT", fr] + z @ weights[fr]
        score = score_en.where(x["source"].isin(ENGLISH), score_fr)
        center, spread = config.loc["CENTER", en], config.loc["SPREAD", en]
    else:
        score = z @ weights[target]
        center, spread = config.loc["CENTER", target], config.loc["SPREAD", target]
    if on_test:
        stats.loc[f"score_{target}"] = [score.mean(), score.std()]
    score_mean, score_std = (score.mean(), score.std()) if stats is None else stats.loc[f"score_{target}"]
    out[f"{target}_chunks_weighted_mean"] = center + spread * (score - score_mean) / score_std

if on_test:
    stats.to_csv(stats_path)
    path = sys.argv[3] if len(sys.argv) > 3 else f"submissions/{name}.csv"
else:
    path = sys.argv[3] if len(sys.argv) > 3 else f"predictions/{name}__{os.path.splitext(os.path.basename(x_path))[0]}.csv"
os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
out.to_csv(path, index=False)
print(f"wrote {path} ({len(out)} rows, {len(weights)} features)" + (f" and {stats_path}" if on_test else ""))
