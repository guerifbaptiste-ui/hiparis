# Word scores computed from the raw text: each word or pair of words has a weight for valence and for
# arousal, learned separately for English and French speeches (TF-IDF word frequencies, no trained model).
# The table is a CSV next to the weights file (<weights file>.words.csv) with columns
#   language (en / fr), term, idf, valence, arousal     and one row term = "(intercept)" per language.
# Score of a speech = intercept + sum over its terms of (TF-IDF value * weight).

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from vader import ENGLISH

WORDS = ["words_valence", "words_arousal"]  # feature names usable in a weights file
NGRAMS = (1, 2)  # single words and pairs of words


def words_features(x, table_path):
    """Return the word-score columns for the rows of x (needs the clean_text and source columns)."""
    table = pd.read_csv(table_path, keep_default_na=False)  # keep words such as "nan" or "null" as text
    english = x["source"].isin(ENGLISH)
    out = pd.DataFrame(index=x.index, columns=WORDS, dtype=float)
    for language, rows in [("en", english), ("fr", ~english)]:
        if not rows.any():  # e.g. a file with no English speech
            continue
        terms = table[(table["language"] == language) & (table["term"] != "(intercept)")]
        intercept = table[(table["language"] == language) & (table["term"] == "(intercept)")].iloc[0]
        vectorizer = TfidfVectorizer(ngram_range=NGRAMS, sublinear_tf=True, vocabulary=list(terms["term"]))
        vectorizer.idf_ = terms["idf"].astype(float).to_numpy()
        tfidf = vectorizer.transform(x.loc[rows, "clean_text"].fillna(""))
        for target in ["valence", "arousal"]:
            out.loc[rows, f"words_{target}"] = float(intercept[target]) + tfidf @ terms[target].astype(float).to_numpy()
    return out
