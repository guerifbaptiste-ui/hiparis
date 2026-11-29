"""Estimate matched framing effects with scenarios as the inference unit."""
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd
from scipy import stats

from .benchmark import MODELS, empty_export
from .scoring import load_lexicon, score
from .validation import validate

METRICS = ("valence", "arousal")


def compare(values, rng, draws):
    n = len(values)
    if not n:
        return {"mean": None, "ci": None, "p": None}
    observed = float(np.mean(values))
    if n < 2:
        return {"mean": observed, "ci": None, "p": None}
    bootstrap = values[rng.integers(0, n, size=(draws, n))].mean(axis=1)
    permutation = stats.permutation_test(
        (values,), lambda sample, axis: np.abs(np.mean(sample, axis=axis)),
        permutation_type="samples", n_resamples=np.inf, alternative="greater",
    )
    p = permutation.pvalue
    return {"mean": observed, "ci": np.quantile(bootstrap, [0.025, 0.975]).tolist(), "p": float(p)}


def summarize(pairs, scenario_rows, seed, draws):
    rng = np.random.default_rng(seed)
    output = []
    for model in [None, *MODELS]:
        for scenario in [None, *(row["id"] for row in scenario_rows)]:
            selected = [
                pair for pair in pairs
                if (model is None or pair["model"] == model)
                and (scenario is None or pair["scenario_id"] == scenario)
            ]
            frame = pd.DataFrame(selected, columns=["scenario_id", "model", *METRICS])
            clusters = (frame.groupby(["scenario_id", "model"])[list(METRICS)].mean()
                        .groupby(level="scenario_id").mean())
            output.append({
                "model": model, "scenario_id": scenario,
                "n_pairs": len(selected), "n_scenarios": len(clusters),
                **{metric: compare(clusters[metric].to_numpy(dtype=float), rng, draws)
                   for metric in METRICS},
            })
    return output


def analyze(path, lexicon_path, *, allow_partial=False, include_text=False, seed=2026, draws=10000):
    if draws < 1:
        raise ValueError("Bootstrap draws must be positive")
    data = empty_export()
    collected = validate(path, allow_partial)
    lexicon = load_lexicon(lexicon_path)
    prompt_scores = [
        {"scenario_id": row["id"], "condition": condition, **score(row[condition], lexicon)}
        for row in data["scenarios"]
        for condition in ("neutral", "emotional")
    ]
    responses = []
    pairs = []
    for key, group in collected.groupby(["scenario_id", "model", "replicate"]):
        scores = {}
        versions = set(group["model_version"])
        for row in group.to_dict("records"):
            text = row.pop("response_text")
            row.pop("session_id")
            row.pop("collected_at_utc")
            metrics = score(text, lexicon)
            scores[row["condition"]] = metrics
            responses.append({**row, **metrics, **({"response_text": text} if include_text else {})})
        if len(scores) == 2 and len(versions) == 1 and all(
            metrics["matched_tokens"] for metrics in scores.values()
        ):
            pairs.append({
                "scenario_id": key[0], "model": key[1], "replicate": key[2],
                **{metric: scores["emotional"][metric] - scores["neutral"][metric]
                   for metric in METRICS},
                "coverage_difference": scores["emotional"]["coverage"] - scores["neutral"]["coverage"],
            })
    recorded = len(responses)
    data.update(
        status="complete" if recorded == data["expected_responses"] else
               "partial" if recorded else "awaiting_collection",
        counts={"recorded": recorded, "scored": sum(r["matched_tokens"] > 0 for r in responses)},
        analysis={"lexicon": "NRC VAD English 2018",
                  "lexicon_sha256": hashlib.sha256(lexicon_path.read_bytes()).hexdigest(),
                  "bootstrap_draws": draws, "seed": seed, "text_included": include_text},
        prompt_scores=prompt_scores, responses=responses, pairs=pairs,
        summaries=summarize(pairs, data["scenarios"], seed, draws),
    )
    return data


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(rendered)
            file.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def save_figure(path, data):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    figure = Figure(figsize=(9, 4), layout="constrained")
    FigureCanvasAgg(figure)
    summaries = {row["model"]: row for row in data["summaries"] if row["scenario_id"] is None}
    for axis, metric in zip(figure.subplots(1, 2), METRICS):
        axis.axvline(0, color="#aab2c3", linewidth=1)
        axis.set(title=metric.title(), xlabel="Emotional − neutral", xlim=(-1, 1))
        axis.set_yticks(range(len(MODELS)), MODELS)
        for y, model in enumerate(MODELS):
            estimate = summaries.get(model, {}).get(metric)
            if estimate is None or estimate["mean"] is None:
                continue
            if estimate["ci"]:
                axis.hlines(y, *estimate["ci"], color="#3857dc")
            axis.scatter(estimate["mean"], y, color="#3857dc", zorder=3)
        if not data["pairs"]:
            axis.text(0.5, 0.5, "No scored pairs", transform=axis.transAxes, ha="center")
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=160)
