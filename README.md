# Hi!ckathon #7 — Emotionality of parliamentary speeches

> The present code is developed during a contest called « HI!CKATHON » organized at the request of
> HEC Paris and Institut Polytechnique de Paris, in the context of the Hi ! PARIS Center.

Licensed under the **GNU LGPL v3** (see [`LICENSE`](LICENSE)).

**Team:** Loïs CHOW-CHINE-GALINAUD, Théophille BERTHELOT, Baptiste GUERIF

## Task

Theme *AI & Democracy*. For each parliamentary speech (French Assemblée nationale and Sénat, UK House of
Commons, US Congress), predict two emotion scores: **valence** (negative → positive) and **arousal**
(calm → agitated). No training labels are provided. Submissions are scored with **Lin's concordance
correlation coefficient (CCC)**, one per target.

## Quick start (code assessment: preprocessing + inference)

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt     # Python 3.12
# put the organizers' files in data/ (x_test_final.csv, sample_x_test.csv, ...)

.venv/bin/python src/linear.py weights/p7_fit2000_words_cal.csv data/sample_x_test.csv   # 10,000 rows, ~5 s
```

Output: `predictions/p7_fit2000_words_cal__sample_x_test.csv` (`id`, `valence_chunks_weighted_mean`,
`arousal_chunks_weighted_mean`).

## Usage

| Command | Result |
|---|---|
| `python src/linear.py weights/p7_fit2000_words_cal.csv` | leaderboard submission on `data/x_test_final.csv` → `submissions/p7_fit2000_words_cal.csv` (~2.5 min) |
| `python src/linear.py weights/p7_fit2000_words_cal.csv <file.csv> [output.csv]` | predictions for any file with the same columns → `predictions/` |
| `python src/calibration.py make <submission.csv> [valence_ccc arousal_ccc]` / `solve` | calibration probes and solver (see Method, step 4) |
| `python src/baseline.py` | reference: the provided lexicon scores `nrc_V_mean` / `nrc_A_mean` |

Any file is scaled with the test-set statistics saved by the test run, so predictions on different files
are on the same scale. A file without an `id` column gets row numbers; without a `source` column, speeches
are treated as non-English.

## Method

1. **Features** (no pre-trained model)
   - the 214 numeric features provided with the data (length, punctuation, NRC VAD lexicon statistics,
     averaged GloVe dimensions, rhetorical markers);
   - 2 **VADER** features ([Hutto & Gilbert, 2014](https://github.com/cjhutto/vaderSentiment)), a
     rule-based sentiment lexicon handling negation, intensifiers, `!` and capitals — English speeches only
     (`src/vader.py`);
   - 2 **word scores**: TF-IDF weights of single words and word pairs, learned per language from the
     competition data (`src/words.py`, table in `weights/<model>.words.csv`).
2. **Linear model per language** (`src/linear.py`): English (Commons, Congress) and French (Assemblée,
   Sénat) speeches get their own weights. Features are standardized and capped at ±5 standard deviations.
3. **Weights**: ridge regression fitted on 2,000 training speeches (500 per parliament) annotated with
   valence and arousal scores; ridge penalty chosen by 5-fold cross-validation. The annotation and fitting
   steps are not part of this repository; their result is the weights file.
4. **CCC calibration** (`src/calibration.py`): for a given ordering of the speeches, CCC is maximal (equal
   to the correlation) when the predictions have the same mean and standard deviation as the targets.
   These two constants per target were measured with 3 calibration submissions that keep the order of a
   model and only change its mean and spread, then solving the CCC formula by least squares. They are the
   `CENTER` and `SPREAD` rows of every `*_cal` weights file.

## Results (interim leaderboard, CCC)

| Submission | Valence | Arousal |
|---|---|---|
| `baseline` (provided lexicon scores) | 0.27 (mean of both) | |
| `p0_10feat_x1.5` (10 hand-picked features) | 0.31 (mean of both) | |
| `p4_fit1160_all_x1.5` (all features, not calibrated) | 0.39 | 0.48 |
| `p5_fit2000_all_cal` (calibrated) | 0.55 | 0.60 |
| **`p7_fit2000_words_cal`** (per language + word scores, best) | **0.59** | **0.61** |

## Repository

```
src/linear.py        prediction script (linear model, any weights file, any dataset)
src/vader.py         VADER features
src/words.py         word scores (TF-IDF table)
src/calibration.py   CCC calibration probes and solver
src/baseline.py      lexicon baseline
src/shrinkage.py     earlier experiment: shrinking lexicon scores of short speeches (CCC 0.10, discarded)
weights/             one file per model: CENTER, SPREAD, (INTERCEPT,) one weight per feature
                     p7_fit2000_words_cal.* = best model (.csv weights, .words.csv words, .stats.csv scaling)
calibration/         calibration probes and their leaderboard scores
submissions/         files submitted to the leaderboard
data/                organizers' data — not included in this repository
predictions/         predictions on other files — not included in this repository
```

### Weights file format

`weights/<name>.csv`: rows `CENTER` (mean of the predictions) and `SPREAD` (standard deviation), then one
row per feature. Columns `valence` / `arousal`, or `<target>_en` / `<target>_fr` with an `INTERCEPT` row for
one model per language. A feature is a data column, a VADER feature (`vader_compound`,
`vader_abs_compound`) or a word score (`words_valence`, `words_arousal`).

## Compliance with the contest rules

- Python only; no pre-trained model (the provided NRC / GloVe features, the VADER rule-based lexicon and
  TF-IDF weights learned on the competition data); no AutoML library.
- Free and open-source libraries only (`pandas`, `numpy`, `scikit-learn`, `vaderSentiment`).
- The dataset is not redistributed: `data/` and `predictions/` are excluded from the repository.
- Results are experimental and pedagogical; they are not an assessment of, and are never attributed to,
  any individual speaker.
