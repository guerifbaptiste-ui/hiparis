import json
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError

import pytest

from civictone import observatory
from civictone.observatory_analysis import aggregate, export, load_emotions, score_observation


def test_configuration_uses_project_env(monkeypatch, tmp_path):
    env = tmp_path / '.env'
    env.write_text('GEMINI_API_KEY=fixture-secret\nGEMINI_MODEL=fixture-model\nMISTRAL_API_KEY=fixture-mistral-secret\nMISTRAL_MODEL=fixture-mistral-model\n')
    monkeypatch.setattr(observatory, 'ROOT', tmp_path)
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    monkeypatch.delenv('GEMINI_MODEL', raising=False)
    assert observatory.load_config() == ('fixture-secret', 'fixture-model')
    assert observatory.load_mistral_config() == ('fixture-mistral-secret', 'fixture-mistral-model')
    monkeypatch.delenv('GEMINI_API_KEY')
    monkeypatch.delenv('GEMINI_MODEL')
    monkeypatch.delenv('MISTRAL_API_KEY')
    monkeypatch.delenv('MISTRAL_MODEL')


def test_schedule_and_dry_run():
    rows = observatory.schedule()
    assert len(rows) == 72
    assert len({row['observation_id'] for row in rows}) == 72
    assert all(row['prompt_text'].startswith(('Provide ', 'Explain ')) for row in rows)
    assert observatory.run('dry-run')['pending'] == 72 - sum(row['request_status'] == 'success' for row in observatory.read_observations().values())


def test_resume_and_duplicate_prevention(monkeypatch, tmp_path):
    path = tmp_path / 'observations.jsonl'
    class FakeAdapter:
        calls = 0
        def verify_model(self, model):
            assert model == 'test-model'
        def generate(self, model, prompt, protocol):
            self.calls += 1
            return {'response_text': 'Documented facts and concerns.', 'token_usage': {'total': 10}}
    adapter = FakeAdapter()
    monkeypatch.setattr(observatory, 'load_config', lambda: ('test-key', 'test-model'))
    monkeypatch.setattr(observatory.time, 'sleep', lambda _: None)
    observatory.run('pilot', path=path, adapter=adapter, confirm_free_tier=True)
    assert adapter.calls == 4
    assert len(observatory.read_observations(path)) == 4
    observatory.run('pilot', path=path, adapter=adapter, confirm_free_tier=True)
    assert adapter.calls == 4
    assert len(path.read_text().splitlines()) == 4
    with path.open('a') as file:
        file.write(path.read_text().splitlines()[0] + '\n')
    with pytest.raises(ValueError, match='Duplicate'):
        observatory.read_observations(path)


def test_lexicons_scoring_and_aggregation(tmp_path):
    emotion_file = tmp_path / 'emotion.txt'
    emotion_file.write_text('fear\tfear\t1\nfear\tsadness\t1\ncalm\ttrust\t1\n')
    emotions = load_emotions(emotion_file)
    scored = score_observation('"fear" calm and unknown', {'fear': (.2, .8), 'calm': (.8, .2)}, emotions)
    assert scored['word_count'] == 4
    assert scored['coverage'] == .5
    assert scored['emotions']['fear'] == .25
    assert scored['possible_quote_confounder']
    rows = [{'subject_id': 'a', **scored}, {'subject_id': 'a', **scored}]
    summary = aggregate(rows, 'subject_id')[0]
    assert summary['n'] == 2
    assert summary['arousal_ci'] == [.5, .5]


def test_export_empty_and_real_fixture(tmp_path):
    raw = tmp_path / 'responses.jsonl'
    vad = tmp_path / 'vad.txt'
    emotion = tmp_path / 'emotion.txt'
    output = tmp_path / 'study.json'
    vad.write_text('calm\t0.8\t0.2\t0.5\n')
    emotion.write_text('calm\ttrust\t1\n')
    first = observatory.schedule()[0]
    row = {**first, 'response_text': 'calm', 'request_status': 'success', 'model_id': 'test-model'}
    observatory.append_observation(row, raw)
    result = export(raw, vad, emotion, output)
    assert result['counts'] == {'collected': 1, 'subjects': 1}
    assert result['subject_summaries'][0]['emotions']['trust'] == 1
    assert 'contributions' not in result['observations'][0]
    assert json.loads(output.read_text()) == result
    result = export(raw, vad, tmp_path / 'absent.txt', output)
    assert result['lexicons']['emotion_available'] is False
    assert result['observations'][0]['emotions'] is None


def test_gemini_adapter_with_mocked_sdk():
    from google.genai import types
    class Model:
        name = 'models/test-model'
        supported_actions = ['generateContent']
    class Usage:
        prompt_token_count = 4
        candidates_token_count = 6
        total_token_count = 10
    class Reply:
        text = 'Actual mocked reply.'
        usage_metadata = Usage()
    class Models:
        def list(self):
            return [Model()]
        def generate_content(self, **kwargs):
            assert kwargs['model'] == 'test-model'
            assert kwargs['contents'] == 'Question?'
            return Reply()
    adapter = observatory.GeminiAdapter.__new__(observatory.GeminiAdapter)
    adapter.client = type('Client', (), {'models': Models()})()
    adapter.types = types
    adapter.verify_model('test-model')
    result = adapter.generate('test-model', 'Question?', observatory.load_design()[1])
    assert result['response_text'] == 'Actual mocked reply.'
    assert result['token_usage']['total'] == 10


def test_mistral_adapter_and_billing_gate(monkeypatch, tmp_path):
    requests = []
    def fake_open(request, timeout):
        requests.append((request, timeout))
        if request.full_url.endswith('/models'):
            payload = {'data': [{'id': 'mistral-small-2603', 'aliases': ['mistral-small-latest']}]}
        else:
            payload = {'choices': [{'message': {'content': 'A factual mocked reply.'}}],
                       'usage': {'prompt_tokens': 4, 'completion_tokens': 5, 'total_tokens': 9}}
        return BytesIO(json.dumps(payload).encode())
    monkeypatch.setattr(observatory, 'urlopen', fake_open)
    adapter = observatory.MistralAdapter('fixture-key')
    adapter.verify_model('mistral-small-2603')
    result = adapter.generate('mistral-small-2603', 'Question?', observatory.load_design()[1])
    assert result['response_text'] == 'A factual mocked reply.'
    assert result['token_usage']['total'] == 9
    assert requests[0][0].get_method() == 'GET'
    assert requests[1][0].get_method() == 'POST'
    assert json.loads(requests[1][0].data)['messages'][1] == {'role': 'user', 'content': 'Question?'}
    assert observatory.run('dry-run', provider='mistral', path=tmp_path / 'missing.jsonl')['pending'] == 72
    with pytest.raises(ValueError, match='billing'):
        observatory.run('test', provider='mistral', path=tmp_path / 'missing.jsonl')


def test_mistral_export_stays_empty_without_real_replies(tmp_path):
    result = export(raw=tmp_path / 'missing.jsonl', output=tmp_path / 'mistral.json', provider='mistral')
    assert result['provider'] == 'mistral'
    assert result['counts']['collected'] == 0
    assert result['observations'] == []


def test_mistral_mock_collection_flows_to_export(monkeypatch, tmp_path):
    class FakeAdapter:
        def verify_model(self, model):
            assert model == 'mistral-small-2603'
        def generate(self, model, prompt, protocol):
            return {'response_text': 'calm civic reply', 'token_usage': {'total': 3}}
    monkeypatch.setattr(observatory, 'load_mistral_config', lambda: ('fixture-key', 'mistral-small-2603'))
    raw = tmp_path / 'mistral.jsonl'
    outcome = observatory.run('smoke', path=raw, adapter=FakeAdapter(),
                              provider='mistral', confirm_billing=True)
    assert outcome['pending_after'] == 0
    saved = next(iter(observatory.read_observations(raw).values()))
    assert saved['provider'] == 'mistral'
    vad = tmp_path / 'vad.txt'
    vad.write_text('calm\t0.8\t0.2\t0.5\n')
    result = export(raw=raw, vad_path=vad, emotion_path=tmp_path / 'missing.txt',
                    output=tmp_path / 'public.json', provider='mistral')
    assert result['counts'] == {'collected': 1, 'subjects': 1}
    assert result['observations'][0]['valence'] == .8


def test_mistral_payment_error_is_not_retried(monkeypatch, tmp_path):
    class PaymentBlocked:
        calls = 0
        def verify_model(self, model):
            pass
        def generate(self, model, prompt, protocol):
            self.calls += 1
            raise HTTPError('https://api.mistral.ai/v1/chat/completions', 402,
                            'Payment Required', None, None)
    adapter = PaymentBlocked()
    monkeypatch.setattr(observatory, 'load_mistral_config', lambda: ('fixture-key', 'mistral-small-2603'))
    raw = tmp_path / 'mistral.jsonl'
    result = observatory.run('smoke', path=raw, adapter=adapter,
                             provider='mistral', confirm_billing=True)
    assert adapter.calls == 1
    assert result['pending_after'] == 1
    assert next(iter(observatory.read_observations(raw).values()))['error_message'].endswith('402: Payment Required')
