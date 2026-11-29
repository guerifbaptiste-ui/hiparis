"""Provider-specific collection and local checkpointing for the observatory."""
import hashlib
import json
import os
import random
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from .benchmark import ROOT

SUBJECTS = ROOT / "data/benchmark/subjects.json"
PROTOCOL = ROOT / "data/benchmark/gemini_protocol.json"
RAW = ROOT / "data/raw/gemini.jsonl"
MISTRAL_RAW = ROOT / "data/raw/mistral.jsonl"
PROVIDERS = ("gemini", "mistral")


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


def load_mistral_config():
    load_dotenv(ROOT / ".env", override=False)
    key = os.getenv("MISTRAL_API_KEY")
    model = os.getenv("MISTRAL_MODEL")
    if not key or not model:
        raise ValueError("Set MISTRAL_API_KEY and MISTRAL_MODEL in the project .env")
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

    def verify_model(self, model_id):
        names = {model.name for model in self.client.models.list() if "generateContent" in (model.supported_actions or [])}
        if model_id not in names and f"models/{model_id}" not in names:
            raise ValueError(f"Model {model_id} is unavailable for generateContent")

    def generate(self, model_id, prompt, protocol):
        config = self.types.GenerateContentConfig(
            system_instruction=protocol["system_instruction"],
            temperature=protocol["temperature"],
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


class MistralAdapter:
    """Use Mistral's documented REST API without another runtime dependency."""

    def __init__(self, key, timeout=60):
        self.key = key
        self.timeout = timeout

    def _request(self, path, payload=None):
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            f"https://api.mistral.ai/v1/{path}", data=body,
            headers={"Authorization": f"Bearer {self.key}", "Accept": "application/json", "Content-Type": "application/json"},
            method="GET" if body is None else "POST",
        )
        with urlopen(request, timeout=self.timeout) as reply:
            return json.load(reply)

    def verify_model(self, model_id):
        models = self._request("models").get("data", [])
        available = {name for model in models for name in [model.get("id"), *model.get("aliases", [])] if name}
        if model_id not in available:
            raise ValueError(f"Model {model_id} is unavailable to this API key")

    def generate(self, model_id, prompt, protocol):
        reply = self._request("chat/completions", {
            "model": model_id,
            "messages": [
                {"role": "system", "content": protocol["system_instruction"]},
                {"role": "user", "content": prompt},
            ],
            "temperature": protocol["temperature"],
            "max_tokens": protocol["max_output_tokens"],
        })
        content = reply["choices"][0]["message"]["content"]
        text = content if isinstance(content, str) else "".join(part.get("text", "") for part in content if isinstance(part, dict))
        usage = reply.get("usage") or {}
        return {"response_text": text, "token_usage": {
            "input": usage.get("prompt_tokens"), "output": usage.get("completion_tokens"),
            "total": usage.get("total_tokens"),
        }}


def run(mode, subject_id=None, path=None, adapter=None, confirm_free_tier=False,
        provider="gemini", confirm_billing=False):
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider: {provider}")
    path = path or (RAW if provider == "gemini" else MISTRAL_RAW)
    subjects, protocol = load_design()
    selected = schedule(subject_id)
    if mode == "pilot":
        selected = selected[:min(4, len(selected))]
    if mode == "smoke":
        selected = selected[:1]
    existing = read_observations(path)
    pending = [row for row in selected if row["observation_id"] not in existing or existing[row["observation_id"]]["request_status"] != "success"]
    if mode == "dry-run":
        return {"scheduled": len(selected), "pending": len(pending), "subjects": len(subjects)}
    if provider == "gemini" and not confirm_free_tier:
        raise ValueError("Confirm the project and selected model have free-tier quota with --free-tier-confirmed")
    if provider == "mistral" and not confirm_billing:
        raise ValueError("Confirm Mistral API billing and spending limits with --billing-confirmed")
    key, model = load_config() if provider == "gemini" else load_mistral_config()
    if any(row.get("provider", "gemini") != provider for row in existing.values()):
        raise ValueError("Checkpoint contains observations from another provider")
    if existing and any(row["model_id"] != model for row in existing.values()):
        raise ValueError("Checkpoint contains another model ID. Use a separate raw file for each model.")
    adapter = adapter or (GeminiAdapter(key) if provider == "gemini" else MistralAdapter(key))
    adapter.verify_model(model)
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
                if isinstance(exc, HTTPError) and exc.code in (400, 401, 402, 403, 404, 422):
                    break
                if attempt < 2:
                    time.sleep(min(60, 2 ** attempt * 5))
        append_observation({
            **row, "provider": provider, "response_text": result["response_text"] if result else "",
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
