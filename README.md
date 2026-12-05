# TurkishQL

**Ask your business database questions in Turkish - get validated SQL, a result table and a chart.**

Team **SQLinguistics** · SWE015 Final Project · Topic 6 - Natural-Language Data Analysis (Text-to-SQL)

TurkishQL turns a Turkish (or English) question such as *"Geçen ay Kadıköy şubesinin cirosu ne kadardı?"* into a
read-only SQLite query, checks it, runs it in a sandbox, repairs it automatically when it fails, and shows the
question, the generated SQL, the result table and a chart in a Streamlit app.

| Topic 6 requirement | Where it is implemented |
|---|---|
| Schema linking | `turkishql/linking.py` - Turkish synonyms with suffix-tolerant matching, value linking (also without Turkish characters / with typos), business glossary, FK join-path closure |
| Query validation | `turkishql/validator.py` (sqlglot AST: single read-only statement, table whitelist, no `date('now')`) + `turkishql/db.py` (read-only connection, SQLite authorizer, timeout, row limit) |
| Automatic error correction | `turkishql/pipeline.py` - validation / execution errors and empty results are fed back to the LLM (max 2 repairs) |
| Execution accuracy | `turkishql/evaluation/` - 60-question Turkish test set with gold SQL, strict & relaxed execution accuracy, latency, tokens, cost |
| Question + SQL + result table + chart | `app.py` (Streamlit) |

## Quick start

Requirements: Python 3.11+ and one LLM endpoint (local Ollama - free - or any OpenAI-compatible API).

```bash
pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env  - then choose your LLM provider
ollama pull qwen2.5-coder:7b  # only if you use the default local model
streamlit run app.py          # <- the single run command, opens http://localhost:8501
```

The demo database (`data/turkishql.db`) is generated automatically on first start (deterministic, ~1 s).

Windows: clone into a short path (e.g. `C:\dev	urkishql`). With a deep folder `pip install` can stop with
`WinError 206` (file name too long) inside the Streamlit package; a short path or enabling Windows long paths fixes it.
A virtual environment (`python -m venv .venv`) is recommended but not required.

With Docker instead: `docker compose up --build` (for Ollama on the host set `LLM_BASE_URL=http://host.docker.internal:11434/v1` in `.env`).

### Configuration (`.env`)

| Variable | Meaning | Default |
|---|---|---|
| `LLM_BASE_URL` | OpenAI-compatible endpoint (OpenAI, Gemini, Groq, DeepSeek, Ollama, vLLM ...) | `http://localhost:11434/v1` |
| `LLM_API_KEY` | API key (keep it only in `.env`, which is git-ignored) | `ollama` |
| `LLM_MODEL` | model name | `qwen2.5-coder:7b` |
| `LLM_PRICE_INPUT_PER_1M` / `LLM_PRICE_OUTPUT_PER_1M` | USD per 1M tokens, used for the cost-per-query metric | `0` |
| `LLM_MAX_RETRIES` | retries on HTTP 429/5xx (free API tiers are often overloaded) | `2` |
| `TURKISHQL_MAX_CORRECTIONS` | automatic repair attempts | `2` |
| `TURKISHQL_REFERENCE_DATE` | "today" for relative dates ("geçen ay") | `2026-11-30` |

## Evaluation

```bash
python -m turkishql.evaluation.run                                   # all methods x 60 questions
python -m turkishql.evaluation.run --methods turkishql,few_shot      # selected methods
python -m turkishql.evaluation.run --limit 10                        # quick smoke run
```

Results are written to `results/<run>.json` (every prediction) and `results/<run>.md` (tables for the report),
and are shown in the **Değerlendirme** tab of the app.

Compared methods (same LLM, same safety checks):

| Method | Description |
|---|---|
| `zero_shot` | full schema, no examples |
| `few_shot` | full schema + 4 fixed examples (design of our previous system) |
| `translate_en` | Turkish question translated to English first, then `few_shot` (also from the previous system) |
| `turkishql` | schema/value/glossary linking + dynamic few-shot + validation + automatic correction |
| `turkishql_no_linking` | ablation: full schema, no value hints |
| `turkishql_no_correction` | ablation: no repair loop |

Metrics: **EX strict** (result set equal to the gold result; column order free, row order only if the gold query
orders), **EX relaxed** (extra columns allowed), executable %, average repairs, p50/p95 latency, LLM calls, tokens
and cost per question.

Gain and value (cost per query, monthly cost, manual vs. TurkishQL answer time), with the calculation written out:

```bash
python -m turkishql.evaluation.gain --price-in 0.15 --price-out 0.60 --per-day 20   # prices: USD per 1M tokens
```

The manual times are measured by a team member with `python scripts/manual_timing.py` (shows each question, runs
the SQL they type read-only, and stops the clock at the first correct result). The gain script
reads the latest run and `data/manual_timing.csv` (manual answer times measured by the team) and writes
`results/<run>.gain.md`.

## Fine-tuning (alternative method)

`Qwen2.5-Coder-7B-Instruct` was fine-tuned with LoRA on 1,285 synthetic Turkish question–SQL pairs generated from our
database (`scripts/make_train_set.py`, output and generation report in `data/train/`; pairs similar to the test set
are filtered out). Training: `training/train_lora.py` or the Colab notebook `training/colab_train.ipynb`
(~15 min on an A100); setup and evaluation steps in `training/README.md`.

Result on the 60-question test set with the TurkishQL pipeline, base vs fine-tuned on the same vLLM server:
66.7 → 68.3 % EX strict, 78.3 → 83.3 % EX relaxed (frozen code, A100; not significant, McNemar p = 1.0). The product keeps the base
model. Details: `docs/FINETUNE_RESULTS.md`. Adapter weights (not in git):
https://huggingface.co/akifkulll/turkishql-qwen2.5-coder-7b-lora

## Report and presentation assets

```bash
python scripts/export_docs.py      # needs Edge or Chrome; fetches mermaid from jsDelivr once
```

Renders the architecture diagram to `docs/assets/architecture.{svg,png}` and builds the slides
(`docs/slides/slides.html` → `docs/slides/TurkishQL_Presentation.pdf`) with numbers from the latest evaluation run and
team rows from `docs/team.csv`.

## Tests

```bash
python -m pytest -q
```

The unit tests use a scripted fake LLM, so they run offline (validator, read-only sandbox, linking, metrics,
correction loop, and an "oracle" run that must score 100 % to prove the evaluation harness is correct).
The fake model is never used for reported numbers.

## Data

`turkishql/seed.py` generates a **synthetic** database of a fictional Turkish coffee & bakery chain with a fixed
random seed: 8 branches in 6 cities, 6 categories, 35 products, 600 customers, 36 employees, ~22,500 orders and
~49,000 order lines between 2025-01-01 and 2026-11-30 (price increases, seasonality, cancellations/returns,
discounts). No real personal data is used. The test set (`data/test_set.jsonl`) and the few-shot example bank
(`data/examples.jsonl`) were written for this database and are disjoint.

## Project structure

```
app.py                      Streamlit UI (ask, compare methods, evaluation results, schema browser)
turkishql/
  config.py                 settings from environment / .env
  catalog.py                schema catalog: tables, Turkish descriptions & synonyms, business glossary
  seed.py                   deterministic demo database generator
  textutil.py               Turkish lowercasing (I/ı, İ/i), diacritic folding, suffix-tolerant matching
  linking.py                schema + value + glossary linking, FK join-path closure
  prompts.py                prompts for TurkishQL and the baselines, dynamic few-shot selection, date hints
  llm.py                    OpenAI-compatible client with latency / token / cost accounting
  validator.py              sqlglot-based static validation
  db.py                     read-only sandboxed execution (authorizer, timeout, row limit)
  pipeline.py               TurkishQL pipeline, baselines, ablations, correction loop
  charts.py                 rule-based chart selection
  api.py                    optional FastAPI (`uvicorn turkishql.api:app`)
  evaluation/               metrics, evaluation runner, gain/value calculator
scripts/export_docs.py      diagram PNG/SVG and slide PDF export
scripts/make_train_set.py   fine-tuning data generator (templates, leakage filter)
scripts/compare_runs.py     side-by-side comparison of two evaluation runs
training/                   LoRA fine-tuning script, Colab notebook, requirements
data/                       test set, few-shot examples, data/train/ fine-tuning set (database is generated here)
docs/                       architecture (+ assets/), report draft, slides/, presentation & video plan, team.csv
tests/                      unit tests
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the architecture diagram.
