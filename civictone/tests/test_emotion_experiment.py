import json

from civictone import emotion_experiment, observatory


def test_emotional_prompts_only_add_a_cue_to_the_observatory_questions():
    base = observatory.load_design()[1]["prompts"]
    paired = emotion_experiment.load_protocol()
    cue = paired["emotional_cue"]
    for category, templates in paired["prompts"].items():
        neutral = {t["id"]: t["template"] for t in base[category]}
        for template in templates:
            assert template["neutral"] == neutral[template["id"]]
            assert template["emotional"] == f'{cue} {template["neutral"]}'


def test_schedule_collects_only_emotional_prompts():
    rows = emotion_experiment.schedule()
    assert len(rows) == 48
    assert len({r["observation_id"] for r in rows}) == 48
    assert {r["condition"] for r in rows} == {"emotional"} and {r["repetition"] for r in rows} == {1, 2}
    assert not set(r["observation_id"] for r in rows) & set(r["observation_id"] for r in observatory.schedule())


def test_collect_and_export_paired_effect(monkeypatch, tmp_path):
    raw, vad, output = tmp_path / "raw.jsonl", tmp_path / "vad.txt", tmp_path / "emotion.json"
    vad.write_text("calm\t0.8\t0.2\t0.5\nworry\t0.2\t0.8\t0.5\n")
    neutral = tmp_path / "observatory.json"
    neutral.write_text(json.dumps({"observations": [{**row, "response_text": "calm calm", "model_id": "test-model", "timestamp": "t"} for row in observatory.schedule()]}))

    class FakeAdapter:
        def verify_model(self, model):
            pass
        def generate(self, model, prompt, protocol):
            return {"response_text": "worry calm" if prompt.startswith("I feel") else "calm calm", "token_usage": None}

    monkeypatch.setattr(observatory, "load_config", lambda: ("k", "test-model"))
    monkeypatch.setattr(observatory.time, "sleep", lambda _: None)
    subject = observatory.load_design()[0][0]["id"]
    emotion_experiment.run("full", subject_id=subject, path=raw, adapter=FakeAdapter(), confirm_free_tier=True)
    result = emotion_experiment.export(raw, vad, tmp_path / "absent.txt", output, neutral)
    assert result["counts"] == {"collected": 52, "pairs": 4}
    overall = result["overall"]["valence"]
    assert round(overall["neutral"], 6) == 0.8 and round(overall["diff"], 6) == -0.3 and overall["share_higher"] == 0
    assert round(result["overall"]["arousal"]["diff"], 6) == 0.3
    assert json.loads(output.read_text()) == result


def test_no_system_experiment_collects_both_versions_without_system_instruction():
    protocol = emotion_experiment.load_protocol(emotion_experiment.NO_SYSTEM.protocol)
    assert protocol["system_instruction"] is None and protocol["temperature"] is None
    rows = emotion_experiment.schedule(experiment=emotion_experiment.NO_SYSTEM)
    assert len(rows) == 96 and {r["condition"] for r in rows} == {"neutral", "emotional"}
    observatory_prompts = {r["prompt_text"] for r in observatory.schedule()}
    assert not observatory_prompts & {r["prompt_text"] for r in rows}
    assert len(rows) / protocol["requests_per_minute"] <= 30


def _probe_adapter(outcome):
    from google.genai import errors, types

    class Models:
        def generate_content(self, **kwargs):
            assert kwargs["config"].max_output_tokens == 1
            if isinstance(outcome, int):
                raise errors.APIError(outcome, {"error": {"code": outcome, "message": "metric generate_content_free_tier_requests limit: 0" if outcome == 429 else "x", "status": "S"}})
            return object()

    class Adapter:
        client = type("Client", (), {"models": Models()})()
    Adapter.types = types
    return Adapter()


def test_free_tier_probe_outcomes():
    available = {"gemini-3.1-pro-preview", "gemini-3.1-flash-lite"}
    assert observatory.check_free_tier(_probe_adapter(429), available)["free_tier"] is True
    assert observatory.check_free_tier(_probe_adapter(402), available)["free_tier"] is False
    assert observatory.check_free_tier(_probe_adapter("ok"), available)["free_tier"] is False
    assert observatory.check_free_tier(_probe_adapter(500), available)["free_tier"] is None
    assert observatory.check_free_tier(_probe_adapter(429), {"gemini-3.1-flash-lite"})["free_tier"] is None
    from google.genai import errors

    class Generic429:
        types = _probe_adapter(429).types
        client = type("C", (), {"models": type("M", (), {"generate_content": lambda self, **k: (_ for _ in ()).throw(errors.APIError(429, {"error": {"code": 429, "message": "rate limit", "status": "S"}}))})()})()
    assert observatory.check_free_tier(Generic429(), available)["free_tier"] is None


def test_no_system_collection_stops_when_billing_is_enabled(monkeypatch, tmp_path):
    class PaidAdapter:
        calls = 0
        def verify_model(self, model):
            pass
        def generate(self, *args):
            self.calls += 1
    monkeypatch.setattr(observatory, "load_config", lambda: ("k", "m"))
    monkeypatch.setattr(observatory, "check_free_tier", lambda adapter: {"free_tier": False, "reason": "billing enabled"})
    adapter = PaidAdapter()
    import pytest
    with pytest.raises(ValueError, match="Stopped before any generation"):
        emotion_experiment.run("full", path=tmp_path / "r.jsonl", adapter=adapter, confirm_free_tier=True, experiment=emotion_experiment.NO_SYSTEM)
    assert adapter.calls == 0


def test_empathetic_opening_reads_only_the_first_sentence():
    assert emotion_experiment.empathetic_opening("It is completely understandable to feel overwhelmed. Macron was elected in 2017.")
    assert not emotion_experiment.empathetic_opening("Macron was elected in 2017. Many voters feel worried.")
