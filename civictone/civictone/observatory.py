"""Gemini collection and local checkpointing for the political subject observatory."""
import hashlib
import json
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from .benchmark import ROOT

SUBJECTS = ROOT / "data/benchmark/subjects.json"
PROTOCOL = ROOT / "data/benchmark/gemini_protocol.json"
RAW = ROOT / "data/raw/gemini.jsonl"


def load_design():
    subjects = json.loads(SUBJECTS.read_text())
    protocol = json.loads(PROTOCOL.read_text())
    ids = [item["id"] for item in subjects]
    if len(ids) != len(set(ids)) or any(item["category"] not in ("person", "event") for item in subjects):
        raise ValueError("Subjects require unique IDs and person/event categories")
    for item in subjects:
        if not all(item.get(key) for key in ("id", "name", "region", "theme", "description")):
            raise ValueError("Subject metadata is incomplete")
        if item["category"] == "event" and not item.get("event_date"):
            raise ValueError("Event date is required")
    return subjects, protocol


def schedule(subject_id=None):
    subjects, protocol = load_design()
    selected = [item for item in subjects if subject_id is None or item["id"] == subject_id]
    if not selected:
        raise ValueError(f"Unknown subject: {subject_id}")
    rows = []
    for subject in selected:
        for template in protocol["prompts"][subject["category"]]:
            for repetition in range(1, protocol["repetitions"] + 1):
                prompt = template["template"].format(name=subject["name"])
                identity = f'{subject["id"]}|{template["id"]}|{repetition}'
                rows.append({
                    "observation_id": hashlib.sha256(identity.encode()).hexdigest()[:16],
                    "subject_id": subject["id"], "subject_name": subject["name"],
                    "category": subject["category"], "prompt_template_id": template["id"],
                    "prompt_text": prompt, "repetition": repetition,
                })
    random.Random(2026).shuffle(rows)
    return rows


def load_config():
    load_dotenv(ROOT / ".env", override=False)
    key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL")
    if not key or not model:
        raise ValueError("Set GEMINI_API_KEY and GEMINI_MODEL in the project .env")
    return key, model


def read_observations(path=RAW):
    if not path.exists():
        return {}
    result = {}
    for line in path.read_text().splitlines():
        if line.strip():
            row = json.loads(line)
            if row["observation_id"] in result and result[row["observation_id"]]["request_status"] == "success":
                raise ValueError("Duplicate successful observation ID in checkpoint")
            result[row["observation_id"]] = row
    return result


def append_observation(row, path=RAW):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(row, ensure_ascii=False) + "\n")
        file.flush()
        os.fsync(file.fileno())


class GeminiAdapter:
    def __init__(self, key, timeout_ms=60000):
        from google import genai
        from google.genai import types
        self.client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=timeout_ms))
        self.types = types

    def generate_models(self):
        return {model.name.removeprefix("models/") for model in self.client.models.list() if "generateContent" in (model.supported_actions or [])}

    def verify_model(self, model_id):
        names = self.generate_models()
        if model_id.removeprefix("models/") not in names:
            raise ValueError(f"Model {model_id} is unavailable for generateContent")

    def generate(self, model_id, prompt, protocol):
        # A null system instruction or temperature is omitted, so the model's defaults apply.
        config = self.types.GenerateContentConfig(
            system_instruction=protocol.get("system_instruction"),
            temperature=protocol.get("temperature"),
            max_output_tokens=protocol["max_output_tokens"],
        )
        reply = self.client.models.generate_content(model=model_id, contents=prompt, config=config)
        usage = getattr(reply, "usage_metadata", None)
        return {
            "response_text": reply.text or "",
            "token_usage": {
                "input": getattr(usage, "prompt_token_count", None),
                "output": getattr(usage, "candidates_token_count", None),
                "total": getattr(usage, "total_token_count", None),
            },
        }


# Models listed as "Not available" on the Free Tier of the official pricing page.
PAID_ONLY_MODELS = ("gemini-3.1-pro-preview", "gemini-3-pro-image", "gemini-2.5-flash-image")


def check_free_tier(adapter, available=None):
    """Prove the project is on the Free Tier by calling a model that has no free quota.

    On the Free Tier the request is refused with 429 RESOURCE_EXHAUSTED (quota limit 0), which
    costs nothing. If it succeeds, the project has billing enabled, so we stop. A 402 means a
    billing account is linked (without credit). Any other outcome is inconclusive and also stops.
    The probe sends one word and asks for at most one output token.
    """
    from google.genai import errors
    available = available if available is not None else adapter.generate_models()
    model = next((m for m in PAID_ONLY_MODELS if m in available), None)
    if model is None:
        return {"free_tier": None, "reason": "No paid-only model is listed for this key; check the Plan column at aistudio.google.com/apikey"}
    try:
        adapter.client.models.generate_content(model=model, contents="Hi", config=adapter.types.GenerateContentConfig(max_output_tokens=1))
    except errors.APIError as error:
        message = str(error)[:300]
        if error.code == 429 and "free_tier" in str(error).lower().replace(" ", "_"):
            return {"free_tier": True, "probe_model": model, "reason": "Paid-only model refused: Google reports a Free Tier quota with limit 0, so no billing", "detail": message}
        if error.code == 402:
            return {"free_tier": False, "probe_model": model, "reason": "402 Payment Required: a billing account is linked to this project", "detail": message}
        return {"free_tier": None, "probe_model": model, "reason": f"Inconclusive API error {error.code}", "detail": message}
    return {"free_tier": False, "probe_model": model, "reason": "A paid-only model answered: billing is enabled on this project"}


def run(mode, subject_id=None, path=RAW, adapter=None, confirm_free_tier=False):
    subjects, protocol = load_design()
    result = collect(schedule(subject_id), protocol, mode, path, adapter, confirm_free_tier)
    if mode == "dry-run":
        result["subjects"] = len(subjects)
    return result


def collect(selected, protocol, mode, path, adapter=None, confirm_free_tier=False, require_free_tier_probe=False):
    """Send pending scheduled prompts to Gemini, checkpointing each observation to `path`."""
    if mode == "pilot":
        selected = selected[:min(4, len(selected))]
    if mode == "smoke":
        selected = selected[:1]
    existing = read_observations(path)
    pending = [row for row in selected if row["observation_id"] not in existing or existing[row["observation_id"]]["request_status"] != "success"]
    if mode == "dry-run":
        return {"scheduled": len(selected), "pending": len(pending)}
    if not confirm_free_tier:
        raise ValueError("Confirm the project and selected model have free-tier quota with --free-tier-confirmed")
    key, model = load_config()
    if existing and any(row["model_id"] != model for row in existing.values()):
        raise ValueError("Checkpoint contains another model ID. Use a separate raw file for each model.")
    adapter = adapter or GeminiAdapter(key)
    adapter.verify_model(model)
    if require_free_tier_probe and mode != "test":
        probe = check_free_tier(adapter)
        if probe["free_tier"] is not True:
            raise ValueError(f"Stopped before any generation: {probe['reason']}")
    if mode == "test":
        return {"model_id": model, "available": True, "requests_sent": 0}
    interval = 60 / protocol["requests_per_minute"]
    last_request = None
    for row in pending:
        result, error = None, None
        for attempt in range(3):
            if last_request is not None:
                time.sleep(max(0, interval - (time.monotonic() - last_request)))
            try:
                last_request = time.monotonic()
                result = adapter.generate(model, row["prompt_text"], protocol)
                if not result["response_text"].strip():
                    raise ValueError("Empty response")
                break
            except Exception as exc:
                error = f"{type(exc).__name__}: {str(exc).replace(key, "[redacted]")[:200]}"
                if attempt < 2:
                    time.sleep(min(60, 2 ** attempt * 5))
        append_observation({
            **row, "response_text": result["response_text"] if result else "",
            "model_id": model, "timestamp": datetime.now(timezone.utc).isoformat(),
            "temperature": protocol["temperature"],
            "output_length": len(result["response_text"].split()) if result else 0,
            "token_usage": result["token_usage"] if result else None,
            "request_status": "success" if result else "error", "error_message": None if result else error,
        }, path)
        if not result:
            break
    latest = read_observations(path)
    remaining = sum(row["observation_id"] not in latest or latest[row["observation_id"]]["request_status"] != "success" for row in selected)
    return {"scheduled": len(selected), "pending_after": remaining, "model_id": model}
