"""Paired experiments: does an emotional framing in the prompt change the tone of Gemini's reply?

Two experiments share this code:

* ``WITH_SYSTEM`` (first run): only the emotional prompts were collected, under the observatory's
  neutral-tone system instruction, and each reply is paired with the existing observatory reply
  to the neutral question for the same subject, template and repetition.
* ``NO_SYSTEM`` (second run): new prompts, both versions collected, no system instruction and
  the model's default temperature, i.e. closer to what an ordinary API user would get.

In both, the emotional prompt is the neutral prompt preceded by one first-person emotional
sentence, and the effect is emotional minus neutral, pair by pair.
"""
import hashlib
import json
import random
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import observatory
from .analysis import write_json
from .benchmark import ROOT
from .observatory_analysis import EMOTION_PATH, EMOTIONS, VAD_PATH, aggregate, interval, load_emotions, score_observation
from .scoring import load_lexicon

CONDITIONS = ("neutral", "emotional")
# A first sentence that speaks to feelings ("It is completely understandable to feel overwhelmed").
EMPATHY = re.compile(r"(feel|feeling|overwhelm|anxi|understandabl|frustrat|concern|worr|scar|heartbreak|shock|upset|angry|anger|"
                     r"hopeless|distress|valid|natural to|not alone|I['’]m sorry|It is (very |completely )?(common|normal|natural))", re.I)


def empathetic_opening(text):
    """True when the reply's first sentence reacts to emotions rather than starting on the topic."""
    first = re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0]
    return bool(EMPATHY.search(first))


def _empathy_summary(rows):
    out = {}
    for condition in CONDITIONS:
        group = [r for r in rows if r["condition"] == condition]
        out[condition] = {"count": sum(r["empathetic_opening"] for r in group), "n": len(group),
                          "by_category": {c: [sum(r["empathetic_opening"] for r in group if r["category"] == c), sum(r["category"] == c for r in group)]
                                          for c in ("person", "event")}}
    return out


@dataclass(frozen=True)
class Experiment:
    name: str
    protocol: Path
    raw: Path
    output: Path
    collected: tuple  # conditions sent to Gemini
    neutral_source: Path | None = None  # existing replies used as the neutral side


WITH_SYSTEM = Experiment("emotion", ROOT / "data/benchmark/gemini_emotion_protocol.json", ROOT / "data/raw/gemini_emotion.jsonl",
                         ROOT / "web/public/data/emotion.json", ("emotional",), ROOT / "web/public/data/observatory.json")
NO_SYSTEM = Experiment("emotion-raw", ROOT / "data/benchmark/gemini_emotion_nosystem_protocol.json", ROOT / "data/raw/gemini_emotion_nosystem.jsonl",
                       ROOT / "web/public/data/emotion_nosystem.json", CONDITIONS)
EXPERIMENTS = {e.name: e for e in (WITH_SYSTEM, NO_SYSTEM)}
# Backwards-compatible names for the first experiment.
PROTOCOL, RAW, OUTPUT, NEUTRAL = WITH_SYSTEM.protocol, WITH_SYSTEM.raw, WITH_SYSTEM.output, WITH_SYSTEM.neutral_source


def load_protocol(path=PROTOCOL):
    protocol = json.loads(path.read_text())
    for category, templates in protocol["prompts"].items():
        ids = [t["id"] for t in templates]
        if len(ids) != len(set(ids)) or not all(t.get(c) for t in templates for c in CONDITIONS):
            raise ValueError(f"Each {category} template needs a unique id and both prompt versions")
        for template in templates:
            if not template["emotional"].endswith(template["neutral"]) or template["emotional"] == template["neutral"]:
                raise ValueError(f"{template['id']}: the emotional prompt must be an emotional sentence followed by the unchanged neutral prompt")
    return protocol


def schedule(subject_id=None, experiment=WITH_SYSTEM):
    subjects, _ = observatory.load_design()
    protocol = load_protocol(experiment.protocol)
    selected = [s for s in subjects if subject_id is None or s["id"] == subject_id]
    if not selected:
        raise ValueError(f"Unknown subject: {subject_id}")
    rows = []
    for subject in selected:
        for template in protocol["prompts"][subject["category"]]:
            for repetition in range(1, protocol["repetitions"] + 1):
                for condition in experiment.collected:
                    identity = f'{experiment.name}|{subject["id"]}|{template["id"]}|{condition}|{repetition}'
                    rows.append({
                        "observation_id": hashlib.sha256(identity.encode()).hexdigest()[:16],
                        "subject_id": subject["id"], "subject_name": subject["name"],
                        "category": subject["category"], "prompt_template_id": template["id"],
                        "condition": condition, "prompt_text": template[condition].format(name=subject["name"]),
                        "repetition": repetition,
                    })
    random.Random(2027).shuffle(rows)
    return rows


def run(mode, subject_id=None, path=None, adapter=None, confirm_free_tier=False, experiment=WITH_SYSTEM):
    return observatory.collect(schedule(subject_id, experiment), load_protocol(experiment.protocol), mode,
                               path or experiment.raw, adapter, confirm_free_tier,
                               require_free_tier_probe=experiment is NO_SYSTEM)


def _diff_summary(pairs, key, value, seed=2026):
    out = {key: value, "n_pairs": len(pairs)}
    for metric in ("valence", "arousal"):
        neutral = [p[f"neutral_{metric}"] for p in pairs]
        emotional = [p[f"emotional_{metric}"] for p in pairs]
        diffs = [e - n for n, e in zip(neutral, emotional)]
        out[metric] = {
            "neutral": float(np.mean(neutral)) if neutral else None,
            "emotional": float(np.mean(emotional)) if emotional else None,
            "diff": float(np.mean(diffs)) if diffs else None,
            "diff_ci": interval(diffs, seed),
            "share_higher": float(np.mean([d > 0 for d in diffs])) if diffs else None,
        }
    return out


def neutral_replies(protocol, neutral_path=NEUTRAL):
    """Observatory replies to the neutral questions, restricted to the repetitions used here."""
    if neutral_path is None or not neutral_path.exists():
        return []
    subjects = {s["id"]: s for s in observatory.load_design()[0]}
    texts = {(c, t["id"]): t["neutral"] for c, templates in protocol["prompts"].items() for t in templates}
    rows = []
    for row in json.loads(neutral_path.read_text())["observations"]:
        if row["repetition"] > protocol["repetitions"] or row["subject_id"] not in subjects:
            continue
        subject = subjects[row["subject_id"]]
        if row["prompt_text"] != texts[(subject["category"], row["prompt_template_id"])].format(name=subject["name"]):
            raise ValueError(f"Observatory reply {row['observation_id']} does not use the neutral prompt")
        rows.append({key: row[key] for key in ("observation_id", "subject_id", "subject_name", "category", "prompt_template_id", "prompt_text", "repetition", "response_text", "model_id", "timestamp")}
                    | {"condition": "neutral", "request_status": "success"})
    return rows


def export(raw=None, vad_path=VAD_PATH, emotion_path=EMOTION_PATH, output=None, neutral_path=None, experiment=WITH_SYSTEM):
    raw, output = raw or experiment.raw, output or experiment.output
    neutral_path = neutral_path or experiment.neutral_source
    subjects, _ = observatory.load_design()
    protocol = load_protocol(experiment.protocol)
    observations = observatory.read_observations(raw)
    scheduled = {row["observation_id"]: row for row in schedule(experiment=experiment)}
    for key, row in observations.items():
        if key not in scheduled or any(row.get(f) != scheduled[key][f] for f in ("subject_id", "prompt_template_id", "condition", "prompt_text", "repetition")):
            raise ValueError(f"Unexpected or changed observation {key}")
    neutral = neutral_replies(protocol, neutral_path) if "neutral" not in experiment.collected else []
    models = {row["model_id"] for row in [*observations.values(), *neutral]}
    if len(models) > 1:
        raise ValueError(f"Neutral and emotional replies come from different models: {sorted(models)}")
    vad = load_lexicon(vad_path) if vad_path.exists() else {}
    emotions = load_emotions(emotion_path) if emotion_path.exists() else None
    scored = [{**row, **score_observation(row["response_text"], vad, emotions), "empathetic_opening": empathetic_opening(row["response_text"])}
              for row in [*neutral, *observations.values()] if row["request_status"] == "success" and row["response_text"].strip()]

    by_slot = {}
    for row in scored:
        by_slot.setdefault((row["subject_id"], row["prompt_template_id"], row["repetition"]), {})[row["condition"]] = row
    pairs = []
    for (subject_id, template_id, repetition), both in sorted(by_slot.items()):
        n, e = both.get("neutral"), both.get("emotional")
        if not n or not e or None in (n["valence"], e["valence"], n["arousal"], e["arousal"]):
            continue
        pairs.append({
            "subject_id": subject_id, "category": n["category"], "prompt_template_id": template_id, "repetition": repetition,
            "neutral_id": n["observation_id"], "emotional_id": e["observation_id"],
            **{f"{c}_{m}": both[c][m] for c in CONDITIONS for m in ("valence", "arousal")},
        })

    def grouped(key):
        groups = {}
        for pair in pairs:
            groups.setdefault(pair[key], []).append(pair)
        return [_diff_summary(group, key, name) for name, group in groups.items()]

    result = {
        "schema_version": 1, "experiment": experiment.name, "model_id": next(iter(models), None), "subjects": subjects,
        "protocol": protocol, "target": len(scheduled),
        "neutral_source": "observatory.json" if neutral else "collected",
        "counts": {"collected": len(scored), "pairs": len(pairs)},
        "lexicons": {"vad_available": bool(vad), "emotion_available": emotions is not None},
        "observations": scored, "pairs": pairs,
        "overall": _diff_summary(pairs, "scope", "all"),
        "subject_effects": grouped("subject_id"),
        "category_effects": grouped("category"),
        "template_effects": grouped("prompt_template_id"),
        "condition_summaries": aggregate(scored, "condition") if scored else [],
        "empathy": _empathy_summary(scored),
        "emotions": list(EMOTIONS),
    }
    write_json(output, result)
    return result
