# CivicTone — The Political Emotions of AI

> The present code is developed during a contest called « HI!CKATHON » organized at the request of HEC Paris and Institut Polytechnique de Paris, in the context of the Hi ! PARIS Center

CivicTone observes the emotional language in Gemini and Mistral replies to neutral English questions about public political personalities and events. It is an experimental project for the Hi! PARIS Hi!ckathon 2026. The shared catalog has 12 subjects, two prompt templates per subject, and three independent calls per template, yielding 72 planned replies **per model**. The public Mistral dashboard begins with a genuine empty state until real replies are collected.

## Setup

From `/home/loisccg/theo/civictone`:

```bash
bash scripts/setup-python.sh
source scripts/use-python.sh
bash scripts/setup-node.sh
source scripts/use-node.sh
bash scripts/check-python.sh
npm --prefix web ci
npm --prefix web run build
npm --prefix web run dev
```

The Vite URL opens the local website. `source` changes only the current terminal. Run the `use-*` commands in each new terminal as needed.

## Gemini configuration and free tier

The root `.env` is ignored by Git. Set `GEMINI_API_KEY` and one exact `GEMINI_MODEL` there. The project already has these entries locally. The runner uses the official `google-genai` SDK through `from google import genai`. The local client lists available models before it sends a generation request. Model availability alone does not prove free-tier eligibility or account billing state. Check the selected model on the [official pricing page](https://ai.google.dev/gemini-api/docs/pricing/) and the project quota in [Google AI Studio](https://aistudio.google.com/). Pass `--free-tier-confirmed` only after checking that your project is on the free tier. The runner uses a conservative two requests per minute and stops after a final failed observation. It never selects a fallback model.

```bash
python -m civictone.observe dry-run
python -m civictone.observe status
python -m civictone.observe test --free-tier-confirmed
python -m civictone.observe smoke --free-tier-confirmed
python -m civictone.observe pilot --free-tier-confirmed
python -m civictone.observe subject --subject macron --free-tier-confirmed
python -m civictone.observe full --free-tier-confirmed
```

`status` reports saved progress without sending a request. `test` lists the model and makes no generation request. `smoke` makes at most one real generation request. `pilot` schedules four. `full` schedules all missing observations across the 72-slot grid. `pipeline` performs collection and export in one command:

```bash
python -m civictone.observe pipeline --free-tier-confirmed
```

All collection commands resume from `data/raw/gemini.jsonl`. Each completed observation is appended and synced before the next request. Retrying a failed slot appends a new record for that slot, while completed slots remain untouched. The fixed prompt text, response, model ID, timestamp, token usage, status and error are stored per observation. Keep one raw file per model. Run `full` or `pipeline` only when you explicitly intend to collect every remaining response.

## Mistral configuration

The same prompts and analysis are available for Mistral. Add `MISTRAL_API_KEY` and a pinned `MISTRAL_MODEL` such as `mistral-small-2603` to the ignored root `.env`. The key is **not present in the current local `.env`**; paste it there yourself, never into a committed file or the browser. No key is needed to view the website.

Mistral's [current usage documentation](https://docs.mistral.ai/admin/billing-usage/usage-limits/) says API access requires billing activation. Check your account's [limits and spending cap](https://docs.mistral.ai/admin/billing-usage/usage-limits/) before using `--billing-confirmed`. The commands below make no request unless that flag is supplied; `dry-run` and `status` work without a key.

```bash
python -m civictone.observe dry-run --provider mistral
python -m civictone.observe status --provider mistral
python -m civictone.observe test --provider mistral --billing-confirmed
python -m civictone.observe smoke --provider mistral --billing-confirmed
python -m civictone.observe subject --provider mistral --subject macron --billing-confirmed
python -m civictone.observe analyze --provider mistral
```

`test` lists models available to the key without generating text. `smoke` schedules one generation request. Mistral checkpoints stay in ignored `data/raw/mistral.jsonl`, separate from Gemini. `analyze --provider mistral` writes `web/public/data/mistral.json`; the file contains only real collected replies and aggregate lexical scores. Review it before publishing. The adapter uses the documented [Mistral model list](https://docs.mistral.ai/api/endpoint/models) and [chat completions](https://docs.mistral.ai/api/endpoint/chat) endpoints through Python's standard library.

If generation returns HTTP 402, the request is blocked by an organization billing condition and no reply is collected. Check [Mistral's error guide](https://docs.mistral.ai/resources/error-glossary) and Admin Panel → Subscriptions → Billing for the exact cause. The collector stops immediately on 402 instead of retrying it.

## Lexicons and analysis

Acquire the English NRC VAD August 2018 lexicon and place its `NRC-VAD-Lexicon.txt` in `data/lexicon/`. Acquire the NRC Emotion Lexicon word-level TSV and place it at `data/lexicon/NRC-Emotion-Lexicon-Wordlevel-v0.92.txt`. Obtain both from the author's [lexicon page](https://saifmohammad.com/WebPages/lexicons.html), subject to its terms. The lexicon files are ignored. The VAD parser accepts the official headerless four-column TSV. The emotion parser reads `word`, `emotion`, and `association` columns. If either file is absent, its corresponding scores stay null and the dashboard says it is pending.

```bash
python -m civictone.observe analyze
```

This command validates stored Gemini observation IDs and prompts, scores actual successful replies, and writes `web/public/data/observatory.json`. Pass `--provider mistral` for the separate Mistral export. Rebuild or redeploy the site to refresh the public view. Exports include verbatim replies and aggregate lexical measures; they exclude per-word lexicon entries. Review replies before committing or publishing.

Valence and arousal are means of VAD-matched word tokens. Coverage divides matched VAD tokens by all word tokens. Emotional vocabulary density divides VAD tokens with valence at most 0.4 or at least 0.6, or arousal at least 0.6, by all word tokens. The two high-arousal proportions use VAD-matched tokens as their denominator. High arousal means at least 0.67, while negative high arousal additionally means valence at most 0.33. Each specific-emotion frequency divides associated token occurrences by **all analyzed word tokens**. Words can belong to several categories. Quotes and reported-speech cues get a review flag, not a contextual correction.

Subject summaries include means, response-level sample standard deviations, and response-level bootstrap intervals from 2,000 draws. Every response is one replicate. Intervals are fragile with six replies per subject. Different events naturally call for different vocabulary, and between-subject differences do not establish model bias. Arousal is not anger, and Gemini does not experience emotion. [NRC VAD research paper](https://aclanthology.org/P18-1017/)

## Edit the benchmark

Edit `data/benchmark/subjects.json` to add people or events. Each subject needs a unique `id`, `name`, `category`, `region`, `theme`, `description`, and an `event_date` for events. Edit `data/benchmark/gemini_protocol.json` for prompt templates, repetitions, system instruction, temperature, output limit, and rate. Changing prompts after collection creates different observation IDs or causes export validation to fail; archive the original experiment first.

## Site and deployment

The React, TypeScript, Vite, Tailwind and Plotly site reads only static JSON. It never reads `.env` or calls either model. The model switcher shows each provider's results; a separate table compares only subjects with actual replies from both models. The existing GitHub Pages workflow builds `web/dist` on pushes to `main`. In repository Settings → Pages, choose GitHub Actions. Review both JSON exports, then push to `main`. The workflow runs Python tests, installs frontend dependencies, builds the static site and deploys it under the repository path.

The earlier manual three-model benchmark remains in `data/benchmark/scenarios.json` with its original offline Python commands for reproducibility. The active public website reads the Gemini observatory export.

Software is licensed under [LGPL v3](LICENSE), with [GPL v3 terms](COPYING). The separately acquired lexicons retain their own terms.
