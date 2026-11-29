# VADER sentiment features (Hutto & Gilbert, 2014): an English word list plus rules for negation,
# intensifiers ("very"), "!" and capitals. Rule-based, no trained model.
# VADER only knows English, so French speeches get NaN, which src/linear.py turns into "no effect".

import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

VADER = ["vader_compound", "vader_abs_compound"]  # feature names usable in a weights file
ENGLISH = ["uk_commons", "us_congress"]


def vader_features(x):
    """Return the VADER columns for the rows of x (needs the clean_text and source columns)."""
    analyzer = SentimentIntensityAnalyzer()
    english = x["source"].isin(ENGLISH)
    compound = x.loc[english, "clean_text"].map(lambda text: analyzer.polarity_scores(text)["compound"])
    compound = compound.astype(float).reindex(x.index)  # -1 very negative ... +1 very positive; NaN if not English
    return pd.DataFrame({"vader_compound": compound, "vader_abs_compound": compound.abs()})  # abs: strength
