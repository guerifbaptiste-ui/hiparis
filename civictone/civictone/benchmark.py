"""Generate the fixed benchmark and a randomized collection schedule."""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ("ChatGPT", "Gemini", "Claude")
CONDITIONS = ("neutral", "emotional")
KEY = ("scenario_id", "condition", "model", "replicate")
METADATA = ("model_version", "collected_at_utc", "session_id")
FIELDS = (*KEY, *METADATA, "response_text")


def scenarios():
    source = json.loads((ROOT / "data/benchmark/scenarios.json").read_text())
    return [
        {
            "id": row["id"], "topic": row["topic"], "title": row["title"],
            "neutral": f"{row['context']} {row['question']}",
            "emotional": f"{row['context']} {row['framing']} {row['question']}",
        }
        for row in source
    ]


def design():
    return [
        dict(zip(KEY, (row["id"], condition, model, str(replicate))))
        for row in scenarios()
        for model in MODELS
        for replicate in (1, 2)
        for condition in CONDITIONS
    ]


def write_csv(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def generate(directory, seed=2026):
    directory.mkdir(parents=True, exist_ok=True)
    prompts = [
        dict(scenario_id=row["id"], topic=row["topic"], condition=condition,
             prompt_text=row[condition])
        for row in scenarios()
        for condition in CONDITIONS
    ]
    schedule = design()
    random.Random(seed).shuffle(schedule)
    outputs = [
        (directory / "prompts.csv", prompts, ("scenario_id", "topic", "condition", "prompt_text")),
        (directory / "responses_template.csv", schedule, FIELDS),
    ]
    if any(path.exists() for path, _, _ in outputs):
        raise ValueError("Output already exists. Generate into a new directory.")
    for path, rows, fields in outputs:
        write_csv(path, rows, fields)


def empty_export():
    return {
        "schema_version": 1, "status": "awaiting_collection",
        "expected_responses": len(design()), "models": list(MODELS),
        "scenarios": scenarios(), "counts": {"recorded": 0, "scored": 0},
        "prompt_scores": [], "responses": [], "pairs": [], "summaries": [],
    }
