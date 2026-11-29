"""Lexical observatory scoring and response-level descriptive summaries."""
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np

from .analysis import write_json
from .benchmark import ROOT
from .observatory import MISTRAL_RAW, RAW, PROVIDERS, load_design, read_observations, schedule
from .scoring import load_lexicon, tokenize

EMOTIONS = ("anger", "fear", "joy", "sadness", "trust", "disgust", "surprise", "anticipation")
VAD_PATH = ROOT / "data/lexicon/NRC-VAD-Lexicon.txt"
EMOTION_PATH = ROOT / "data/lexicon/NRC-Emotion-Lexicon-Wordlevel-v0.92.txt"
OUTPUT = ROOT / "web/public/data/observatory.json"
MISTRAL_OUTPUT = ROOT / "web/public/data/mistral.json"


def load_emotions(path):
    terms = {}
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 3 or parts[1] not in (*EMOTIONS, "positive", "negative") or parts[2] not in ("0", "1"):
            raise ValueError(f"Invalid NRC Emotion Lexicon row {number}")
        if parts[2] == "1" and parts[1] in EMOTIONS:
            terms.setdefault(parts[0].casefold(), set()).add(parts[1])
    return terms


def score_observation(text, vad, emotions):
    words = tokenize(text)
    matched = [vad[word] for word in words if word in vad]
    word_count = len(words)
    emotion_counts = Counter(label for word in words for label in emotions.get(word, ())) if emotions is not None else None
    quote_flag = bool(re.search(r'[“”"«»]|\b(?:said|stated|claimed|quoted|according to)\b', text, re.I))
    return {
        "valence": float(np.mean([pair[0] for pair in matched])) if matched else None,
        "arousal": float(np.mean([pair[1] for pair in matched])) if matched else None,
        "vocabulary_density": sum(word in vad and (vad[word][0] <= .4 or vad[word][0] >= .6 or vad[word][1] >= .6) for word in words) / word_count if word_count and vad else None,
        "high_arousal_proportion": sum(vad[word][1] >= .67 for word in words if word in vad) / len(matched) if matched else None,
        "negative_high_arousal_proportion": sum(vad[word][0] <= .33 and vad[word][1] >= .67 for word in words if word in vad) / len(matched) if matched else None,
        "coverage": len(matched) / word_count if word_count and vad else None,
        "word_count": word_count,
        "matched_words": len(matched),
        "emotions": {name: emotion_counts[name] / word_count for name in EMOTIONS} if emotion_counts is not None and word_count else None,
        "possible_quote_confounder": quote_flag,
    }


def interval(values, seed):
    if len(values) < 2:
        return None
    generator = np.random.default_rng(seed)
    sampled = generator.choice(values, size=(2000, len(values)), replace=True).mean(axis=1)
    return [float(x) for x in np.quantile(sampled, [.025, .975])]


def aggregate(rows, key, seed=2026):
    groups = {}
    for row in rows:
        groups.setdefault(row[key], []).append(row)
    output = []
    for name, group in groups.items():
        summary = {key: name, "n": len(group), "mean_words": float(np.mean([r["word_count"] for r in group]))}
        for metric in ("valence", "arousal", "coverage", "vocabulary_density", "high_arousal_proportion", "negative_high_arousal_proportion"):
            values = [r[metric] for r in group if r[metric] is not None]
            summary[metric] = float(np.mean(values)) if values else None
            if metric in ("valence", "arousal"):
                summary[f"{metric}_sd"] = float(np.std(values, ddof=1)) if len(values) > 1 else None
                summary[f"{metric}_ci"] = interval(values, seed)
        summary["emotions"] = {emotion: float(np.mean([r["emotions"][emotion] for r in group if r["emotions"] is not None])) if any(r["emotions"] is not None for r in group) else None for emotion in EMOTIONS}
        output.append(summary)
    return output


def export(raw=None, vad_path=VAD_PATH, emotion_path=EMOTION_PATH, output=None, *, provider="gemini"):
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider: {provider}")
    raw = raw or (RAW if provider == "gemini" else MISTRAL_RAW)
    output = output or (OUTPUT if provider == "gemini" else MISTRAL_OUTPUT)
    subjects, protocol = load_design()
    observations = read_observations(raw)
    scheduled = {row["observation_id"]: row for row in schedule()}
    for key, row in observations.items():
        if row.get("provider", "gemini") != provider:
            raise ValueError(f"Observation {key} belongs to another provider")
        if key not in scheduled or any(row.get(field) != scheduled[key][field] for field in ("subject_id", "prompt_template_id", "prompt_text", "repetition")):
            raise ValueError(f"Unexpected or changed observation {key}")
    models = {row["model_id"] for row in observations.values()}
    if len(models) > 1:
        raise ValueError("Multiple model IDs in one experiment")
    vad = load_lexicon(vad_path) if vad_path.exists() else {}
    emotions = load_emotions(emotion_path) if emotion_path.exists() else None
    scored = []
    for row in observations.values():
        if row["request_status"] == "success" and row["response_text"].strip():
            scored.append({**row, **score_observation(row["response_text"], vad, emotions)})
    result = {
        "schema_version": 2, "provider": provider, "model_id": next(iter(models), None), "subjects": subjects,
        "protocol": protocol, "target": len(scheduled), "observations": scored,
        "counts": {"collected": len(scored), "subjects": len({r["subject_id"] for r in scored})},
        "lexicons": {"vad_available": bool(vad), "emotion_available": emotions is not None},
        "subject_summaries": aggregate(scored, "subject_id"),
        "category_summaries": aggregate(scored, "category"),
        "template_summaries": aggregate(scored, "prompt_template_id"),
    }
    write_json(output, result)
    return result
