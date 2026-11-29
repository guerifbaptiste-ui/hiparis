# CivicTone conventions

- Keep the shared Gemini/Mistral subject catalog and prompt protocol in `data/benchmark/`. Add subjects in JSON without changing the analysis or website.
- Keep `GEMINI_API_KEY` and `MISTRAL_API_KEY` in the ignored root `.env`. Use keys only in local Python. Never print or publish them. Keep provider-specific raw observations and licensed lexicons in ignored `data/raw/` and `data/lexicon/`.
- Confirm Gemini free-tier quota before passing `--free-tier-confirmed`. Mistral API use requires billing activation; check spending limits before passing `--billing-confirmed`. Never switch models within one experiment file. Do not run `full` or `pipeline` without an explicit user request.
- Export only reviewed responses and aggregate scores to the static website data directory. Do not publish synthetic fixtures as findings.
- Treat independent responses as replicates. Describe between-subject differences as descriptive and separate lexical measures from contextual interpretations.
- Run `bash scripts/check-python.sh` and `npm --prefix web run build` from the project root.
