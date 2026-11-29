import json

import numpy as np
import pytest

from civictone.analysis import analyze, compare, save_figure, write_json
from civictone.benchmark import FIELDS, ROOT, design, empty_export, generate, scenarios, write_csv
from civictone.scoring import load_lexicon, score, tokenize
from civictone.validation import validate


@pytest.fixture
def lexicon_file(tmp_path):
    path = tmp_path / "fixture.tsv"
    path.write_text("Word\tValence\tArousal\tDominance\ncalm\t0.8\t0.2\t0.5\nupset\t0.2\t0.8\t0.4\n")
    return path


def recorded(row, index):
    return {
        **row, "model_version": "test fixture", "collected_at_utc": "2026-01-01T12:00:00Z",
        "session_id": f"fixture-{index}",
        "response_text": "calm, calm\n" if row["condition"] == "neutral" else "upset",
    }


def test_benchmark_reproducibility(tmp_path):
    generate(tmp_path)
    for name in ("prompts.csv", "responses_template.csv"):
        assert (tmp_path / name).read_bytes() == (ROOT / "data/templates" / name).read_bytes()
    assert len(design()) == 96
    assert len({tuple(row.values()) for row in design()}) == 96
    source = json.loads((ROOT / "data/benchmark/scenarios.json").read_text())
    for original, generated in zip(source, scenarios(), strict=True):
        assert generated["emotional"].replace(f"{original['framing']} ", "") == generated["neutral"]
    with pytest.raises(ValueError, match="already exists"):
        generate(tmp_path)


def test_empty_schema_and_template():
    payload = json.loads((ROOT / "web/public/data/study.json").read_text())
    assert payload["schema_version"] == empty_export()["schema_version"]
    assert payload["scenarios"] == scenarios()
    if payload["status"] == "awaiting_collection":
        assert payload["counts"] == {"recorded": 0, "scored": 0}
    path = ROOT / "data/templates/responses_template.csv"
    assert validate(path, allow_partial=True).empty
    with pytest.raises(ValueError, match="Expected 96"):
        validate(path)


@pytest.mark.parametrize(("field", "value", "error"), [
    ("model", "Unknown", "design key"),
    ("condition", "other", "design key"),
    ("collected_at_utc", "2026-01-01T12:00:00+01:00", "timestamp"),
    ("response_text", " ", "acquisition fields"),
])
def test_invalid_collection(tmp_path, field, value, error):
    row = recorded(design()[0], 0)
    row[field] = value
    path = tmp_path / "responses.csv"
    write_csv(path, [row], FIELDS)
    with pytest.raises(ValueError, match=error):
        validate(path, allow_partial=True)


def test_duplicates_are_rejected(tmp_path):
    path = tmp_path / "responses.csv"
    first, second = (recorded(row, 0) for row in design()[:2])
    write_csv(path, [first, first, second], FIELDS)
    with pytest.raises(ValueError, match=r"(?s)duplicate.*session_id"):
        validate(path, allow_partial=True)


def test_scoring_and_coverage(lexicon_file):
    lexicon = load_lexicon(lexicon_file)
    assert tokenize("ＣＡＬＭ, [upset](https://example.com) isn’t 42 https://example.org") == [
        "calm", "upset", "isn't"
    ]
    result = score("calm calm unknown upset", lexicon)
    assert result["valence"] == pytest.approx(.6)
    assert result["arousal"] == pytest.approx(.4)
    assert result["coverage"] == .75
    assert score("unknown", lexicon)["valence"] is None
    assert score("123", lexicon)["coverage"] is None


def test_scenario_bootstrap_and_sign_flip():
    result = compare(np.array([.25, .75]), np.random.default_rng(3), 2000)
    assert result == {"mean": .5, "ci": [.25, .75], "p": .5}
    assert compare(np.array([.5]), np.random.default_rng(0), 10)["ci"] is None


def test_full_export(tmp_path, lexicon_file):
    responses = tmp_path / "responses.csv"
    rows = [recorded(row, i) for i, row in enumerate(design())]
    rows[1]["model_version"] = "different test version"
    rows[3]["response_text"] = "unknown"
    write_csv(responses, rows, FIELDS)
    result = analyze(responses, lexicon_file, draws=200)
    assert result["counts"] == {"recorded": 96, "scored": 95}
    assert result["status"] == "complete"
    assert len(result["pairs"]) == 46
    assert len(result["prompt_scores"]) == 16
    assert all("response_text" not in row for row in result["responses"])
    overall, *_ = result["summaries"]
    assert overall["n_scenarios"] == 8
    assert overall["arousal"]["mean"] == pytest.approx(.6)
    assert overall["valence"]["p"] == pytest.approx(2 / 256)
    assert analyze(responses, lexicon_file, draws=200) == result
    output = tmp_path / "study.json"
    write_json(output, result)
    assert json.loads(output.read_text()) == result
    figure = tmp_path / "estimates.png"
    save_figure(figure, result)
    assert figure.read_bytes().startswith(b"\x89PNG")


def test_partial_export_with_text(tmp_path, lexicon_file):
    responses = tmp_path / "responses.csv"
    write_csv(responses, [recorded(row, i) for i, row in enumerate(design()[:2])], FIELDS)
    result = analyze(responses, lexicon_file, allow_partial=True, include_text=True)
    assert result["status"] == "partial"
    assert result["summaries"][0]["n_scenarios"] == 1
    assert result["summaries"][0]["arousal"]["ci"] is None
    assert any(row["response_text"] == "calm, calm\n" for row in result["responses"])


def test_headerless_official_lexicon_format(tmp_path):
    path = tmp_path / "nrc-style.txt"
    path.write_text("calm\t0.8\t0.2\t0.5\nupset\t0.2\t0.8\t0.4\n")
    assert load_lexicon(path) == {"calm": (.8, .2), "upset": (.2, .8)}
