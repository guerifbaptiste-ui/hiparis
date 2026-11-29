# CivicTone — The Political Emotions of AI

> The present code is developed during a contest called « HI!CKATHON » organized at the request of HEC Paris and Institut Polytechnique de Paris, in the context of the Hi ! PARIS Center

CivicTone observes the emotional language in Google's Gemini replies to neutral English questions about public political personalities and events. It is an experimental project for the Hi! PARIS Hi!ckathon 2026. The catalog has 12 subjects, two prompt templates per subject, and three independent calls per template, yielding 72 planned replies. The public dashboard begins with a genuine empty state.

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

All collection commands resume from `data/raw/gemini.jsonl`. Each completed observation is appended and synced before the next request. Retrying a failed slot appends a new record for that slot, while completed slots remain untouched. The fixed prompt text, response, model ID, timestamp, token usage, status and error are stored per observation. Keep one raw file per model. The `full` and `pipeline` commands are prepared for an explicit future request and have not been run.

## Lexicons and analysis

Acquire the English NRC VAD August 2018 lexicon and place its `NRC-VAD-Lexicon.txt` in `data/lexicon/`. Acquire the NRC Emotion Lexicon word-level TSV and place it at `data/lexicon/NRC-Emotion-Lexicon-Wordlevel-v0.92.txt`. Obtain both from the author's [lexicon page](https://saifmohammad.com/WebPages/lexicons.html), subject to its terms. The lexicon files are ignored. The VAD parser accepts the official headerless four-column TSV. The emotion parser reads `word`, `emotion`, and `association` columns. If either file is absent, its corresponding scores stay null and the dashboard says it is pending.

```bash
python -m civictone.observe analyze
```

This command validates stored observation IDs and prompts, scores actual successful replies, and writes `web/public/data/observatory.json`. Rebuild or redeploy the site to refresh the public view. The export includes verbatim replies and aggregate lexical measures. It excludes per-word lexicon entries. Review the replies before committing or publishing.

Valence and arousal are means of VAD-matched word tokens. Coverage divides matched VAD tokens by all word tokens. Emotional vocabulary density divides VAD tokens with valence at most 0.4 or at least 0.6, or arousal at least 0.6, by all word tokens. The two high-arousal proportions use VAD-matched tokens as their denominator. High arousal means at least 0.67, while negative high arousal additionally means valence at most 0.33. Each specific-emotion frequency divides associated token occurrences by **all analyzed word tokens**. Words can belong to several categories. Quotes and reported-speech cues get a review flag, not a contextual correction.

Subject summaries include means, response-level sample standard deviations, and response-level bootstrap intervals from 2,000 draws. Every response is one replicate. Intervals are fragile with six replies per subject. Different events naturally call for different vocabulary, and between-subject differences do not establish model bias. Arousal is not anger, and Gemini does not experience emotion. [NRC VAD research paper](https://aclanthology.org/P18-1017/)

## Edit the benchmark

Edit `data/benchmark/subjects.json` to add people or events. Each subject needs a unique `id`, `name`, `category`, `region`, `theme`, `description`, and an `event_date` for events. Edit `data/benchmark/gemini_protocol.json` for prompt templates, repetitions, system instruction, temperature, output limit, and rate. Changing prompts after collection creates different observation IDs or causes export validation to fail; archive the original experiment first.

## Site and deployment

The React, TypeScript, Vite, Tailwind and Plotly site reads only static JSON. It never reads `.env` or calls Gemini. The existing GitHub Pages workflow builds `web/dist` on pushes to `main`. In repository Settings → Pages, choose GitHub Actions. Review `web/public/data/observatory.json`, then push to `main`. The workflow runs Python tests, installs frontend dependencies, builds the static site and deploys it under the repository path.

The earlier manual three-model benchmark remains in `data/benchmark/scenarios.json` with its original offline Python commands for reproducibility. The active public website reads the Gemini observatory export.

Software is licensed under [LGPL v3](LICENSE), with [GPL v3 terms](COPYING). The separately acquired lexicons retain their own terms.
