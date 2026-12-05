# TurkishQL: Turkish Natural-Language Questions to Validated SQL

**Group No:** 2 · **Team:** SQLinguistics · **Topic:** 6 - Natural-Language Data Analysis (Text-to-SQL)
**Members (name - student ID):** Ata Sesli - 2309011010; Berke Durdu - 2309111017; Akif Kul - 220901590; Gabriel Kesler - 2309111041; Mert Can Karataş - 220901554; Mahmut Örnek - 220901545; Büşra Ceylan - 2309111011; Aleyna Öner - 2309111078
**Repository:** https://github.com/ata-sesli/llm-term-project · **Video:** ⟨YouTube unlisted / Drive link⟩

---

## 1. Problem and Scope

**Problem.** Owners and managers of small and medium-sized businesses in Turkey keep their sales in a database
(POS, e-commerce, ERP) but cannot write SQL. Answering a question such as *"Geçen ay hangi şube daha kârlıydı?"*
means waiting for an analyst or exporting data to a spreadsheet.

**Target user.** A Turkish-speaking business owner or store manager of a multi-branch retail/food chain.

**What TurkishQL does.** It accepts a Turkish question (with or without Turkish characters), produces a read-only
SQLite query, validates and executes it safely, repairs it automatically on failure, and shows the question, the
SQL, the result table and a chart.

**Success criteria.**
- Execution accuracy (strict) on our 60-question Turkish test set higher than every baseline (measured: 68.3 % vs. 43.3 % for the best baseline, final run `results/20261205-154140-final`).
- No write operation can ever reach the database (validator + read-only connection + authorizer).
- Median end-to-end latency below 5 s on a team laptop (measured: 1.4 s on an RTX 4060 laptop, 3.1 s on an RTX 4050 laptop in the final run); cost per query $0 with the local model.

**Why Turkish is hard for Text-to-SQL.** Agglutinative morphology (*şubelerimizdeki*, *kartıyla*), the dotted/dotless
i (`LOWER('İSTANBUL')` is wrong in SQLite), users typing without Turkish characters (*nilufer subesi*), Turkish
values against English schema names, and business terms (*ciro*, *kâr*, *sepet ortalaması*) that need a fixed SQL
definition.

## 2. Literature Review

Eleven sources, every one opened and checked (title, authors, venue, year, pages) on arXiv, the ACL Anthology, the
PVLDB, NeurIPS and ICLR proceedings pages and the ITU / Işık University research portals on 2026-12-03 and again on
2026-12-05 (R4). Numbers in brackets refer to section 9.

**Benchmarks and the task.** Spider [1] defined cross-domain Text-to-SQL: a model must answer questions over
databases it has never seen; the paper scores the predicted SQL by exact (component) match and leaves execution
accuracy out of its first version. TurkishQL scores by execution instead, as BIRD does (our EX strict / relaxed
metrics compare result sets, not SQL strings), because two different SQL strings can give the same correct answer. BIRD [2] moved the
task closer to real business databases: large, dirty values and questions that need external knowledge such as the
definition of a business term. These are exactly our problems (*Nilüfer Şubesi* vs *nilufer subesi*, *ciro*, *kâr*),
which is why TurkishQL links values against the database and adds a business glossary to the prompt.
TUR2SQL [11] is the first public cross-domain Turkish Text-to-SQL dataset (10,809 question-SQL pairs); its
experiments show that an English-centred neural parser (SQLNet) performs poorly on Turkish while ChatGPT does much
better. It confirms that Turkish needs its own handling and motivates our LLM-based design; we did not use the dataset
itself because it is not about our café-chain schema.

**Schema linking.** RAT-SQL [3] encodes the question and the schema jointly with relation-aware self-attention, so
that explicit links between question words and tables/columns guide the parser. Lei et al. [4] re-examined schema
linking on Spider and showed that with good linking even a simple model does well, so that linking is the crux of the task and most
remaining errors come from noise in the dataset. TurkishQL does linking as an explicit, inspectable step before the LLM (Turkish synonyms, suffix-tolerant matching, value
linking) and measures its effect with an ablation (`turkishql_no_linking`).

**Prompting large language models.** Rajkumar et al. [8] showed that an LLM prompted with the database schema can
already do zero-shot Text-to-SQL and that the way the schema is written in the prompt matters; our `zero_shot`
baseline follows this setting with `CREATE TABLE` statements. DIN-SQL [5] decomposes the problem into sub-tasks
(schema linking, classification, generation) and adds a self-correction step. DAIL-SQL [6] systematically compares
question representations and example selection/organisation and selects few-shot examples by similarity to the
question and to the expected SQL skeleton. TurkishQL takes the dynamic example selection idea from [6] (4 most similar
examples from our bank) and the separate linking step from [5]. CHESS [9] retrieves relevant entities and values
from the database and prunes the schema before generation, close to our value linking and pruned-schema prompt.

**Error correction.** Self-Debugging [7] lets an LLM repair its own program from execution feedback without extra
training, and reports gains on Spider among other code tasks. Our correction loop is a simple version of this idea:
the validator's or SQLite's exact error message (and, for invented values, the closest real values) is returned to the
model, up to two times.

**Model.** The Qwen2.5-Coder technical report [10] describes the open-source code model family we run locally with
Ollama (7B, 4-bit) and fine-tune with LoRA as an alternative method (section 3).

| # | Source | Venue | Used in TurkishQL for |
|---|---|---|---|
| 1 | Yu et al., Spider | EMNLP 2018 | task definition (cross-domain Text-to-SQL) |
| 2 | Li et al., BIRD | NeurIPS 2023 (Datasets & Benchmarks) | execution-based evaluation, value linking, business glossary |
| 3 | Wang et al., RAT-SQL | ACL 2020 | explicit schema linking |
| 4 | Lei et al., Re-examining schema linking | EMNLP 2020 | linking ablation |
| 5 | Pourreza & Rafiei, DIN-SQL | NeurIPS 2023 | decomposition + self-correction |
| 6 | Gao et al., DAIL-SQL | PVLDB 17(5), 2024 | dynamic few-shot selection |
| 7 | Chen et al., Self-Debugging | ICLR 2024 | execution-feedback repair loop |
| 8 | Rajkumar et al., LLM Text-to-SQL evaluation | arXiv 2022 | zero-shot baseline, schema format |
| 9 | Talaei et al., CHESS | arXiv 2024 | entity/value retrieval, schema pruning |
| 10 | Hui et al., Qwen2.5-Coder | arXiv 2024 (technical report) | the model we run and fine-tune |
| 11 | Kanburoğlu & Tek, TUR2SQL | UBMK 2023 (IEEE) | Turkish-specific related work |

## 3. Alternative Methods

Eight alternatives to the TurkishQL design (including two ablations) were implemented and measured (R5), all by
`python -m turkishql.evaluation.run` with the same safety checks (the fine-tuning, 3B and Gemini rows on other hardware or
services, see their notes).

| Approach | EX strict % | EX relaxed % | p50 latency (s) | LLM calls / q | Cost / q | Privacy | Implementation effort |
|---|---|---|---|---|---|---|---|
| Zero-shot prompting (`zero_shot`) | 26.7 | 31.7 | 2.06 | 1.0 | $0 (local) | data stays local | very low |
| Static few-shot (`few_shot`, our previous system) | 43.3 | 55.0 | 2.13 | 1.0 | $0 (local) | data stays local | low |
| Translate to English, then few-shot (`translate_en`) | 31.7 | 41.7 | 2.55 | 2.0 | $0 (local) | data stays local | low |
| **TurkishQL** (linking + glossary + dynamic few-shot + validation + correction) | **68.3** | **80.0** | 3.08 | 1.05 | $0 (local) | data stays local | medium |
| TurkishQL without linking (ablation) | 68.3 | 81.7 | 2.96 | 1.08 | $0 (local) | - | - |
| TurkishQL without correction (ablation) | 66.7 | 76.7 | 3.03 | 1.0 | $0 (local) | - | - |
| TurkishQL with `qwen2.5-coder:3b` (smaller local model)† | 66.7 | 80.0 | 0.71 | 1.02 | $0 (local) | data stays local | very low (other model tag) |
| TurkishQL with Gemini API (`gemini-flash-lite-latest`)† | 73.3 | 88.3 | 4.04 | 1.02 | $0 free tier / paid per token | schema, values and question sent to Google | very low (3 lines in `.env`) |
| TurkishQL + LoRA fine-tuned Qwen2.5-Coder-7B (1,285 synthetic pairs)* | 68.3 (base 66.7) | 83.3 (base 78.3) | 0.88 (A100) | 1.10 | $0 inference; ~15 min A100 training | data stays local | high (data generator + GPU) |

*First six rows: final run of 2026-12-05 with `qwen2.5-coder:7b` (Q4_K_M) via Ollama on a laptop RTX 4050 6 GB,
60 questions, frozen code `59b3c56`, run `results/20261205-154140-final`.*

*†Measured on 2026-12-05 with the same frozen code and data on an RTX 4060 laptop GPU (local models) and the Gemini free tier; see "Model choice" below. On the same machine and day the 7B model scored 65.0 / 76.7 % with TurkishQL.*

*\*Fine-tuning row: base and fine-tuned model measured on 2026-12-02 on the same server (Google Colab A100 40 GB,
vLLM, bf16, adapter loaded with `--enable-lora`), runs `results/20261202-225350-base7b` and
`results/20261202-225015-ft7b`; comparison in `results/finetune_comparison.md`. The difference is not significant
(McNemar p = 1.0). Details: `docs/FINETUNE_RESULTS.md`.*

Observations (final run, question-level differences and McNemar tests on the 60 questions):
- **The pipeline is what helps, not a single component.** TurkishQL beats our previous static few-shot design by
  25.0 points (68.3 vs 43.3 %; 16 questions only TurkishQL gets right, 1 only few-shot, p < 0.001) and zero-shot by
  41.6 points. The gap is largest on hard questions (44.4 % vs 16.7 % and 5.6 %) and on Turkish-specific
  categories: questions with typos 100 % vs 0 % for all prompting baselines, business-glossary questions 66.7 % vs
  16.7 %, value linking 66.7 % vs 16.7 %.
- **Translating to English first is the worst prompting option for Turkish data** (31.7 %, below plain few-shot):
  the translation changes values such as branch names and payment methods that must appear in the SQL literally.
- **Schema linking does not change accuracy on our 7-table schema** (68.3 % with and without it; each variant wins
  two questions, p = 1.0), but it cuts the prompt from 1,962 to 1,392 input tokens per question (−29 %). We count
  it as a cost and scaling gain, not an accuracy gain; it matters more for larger schemas.
- **The correction loop mainly prevents broken queries.** Without it 3 of 60 queries do not run (executable 95 %);
  with it all run (100 %). Its accuracy effect is one question (q31, 66.7 → 68.3 %, p = 1.0): without the loop the
  first query used a value that does not exist and was rejected, while in the full run the first query was already
  correct. The three repaired queries in the full run (q20, q52, q56) ran after repair but were still wrong.
- **Known linking gaps** (reported by the team, not fixed because the code was frozen for the final run; see
  section 7): the word "harcama" (spending) is not a glossary trigger, a misspelled category or product synonym
  does not bring its table into the prompt, and "en çok maaş alan kasiyer" does not link the branches table.

**Fine-tuning (alternative, measured).** Owner: Akif Kul. 1,427 synthetic Turkish question–SQL pairs (1,285 train /
142 validation) were generated by `scripts/make_train_set.py` from 80 templates (14 categories) filled with real
values of our database, including questions without Turkish characters (15 %) and with typos (8 %). Every SQL was
executed; pairs close to the test set were removed (question-stem Jaccard ≥ 0.5 or SQL-shape similarity ≥ 0.91), so
the 60 test questions were never trained on. Each example uses the exact TurkishQL prompt. `Qwen2.5-Coder-7B-Instruct`
was trained with LoRA (r = 16, alpha = 32, all attention/MLP projections, lr 1e-4, 1 epoch = 81 steps, effective
batch 16, bf16, loss only on the SQL) in 14.7 min on one A100 40 GB (`training/train_lora.py`,
`training/colab_train.ipynb`); validation loss 0.0065 → 0.0053. Result with the TurkishQL pipeline: 68.3 % strict /
83.3 % relaxed vs 66.7 % / 78.3 % for the base model on the same server; 6 questions fixed, 5 broken. Adapter:
https://huggingface.co/akifkulll/turkishql-qwen2.5-coder-7b-lora (weights are not stored in git, R8).

**Model choice (Section 6): open-source local vs. commercial API, measured.** The same pipeline was run with three
models on the same 60 questions on 2026-12-05, with the frozen code and data of the final run, all through the same
OpenAI-compatible client (only `.env` changes): two open-source models served by Ollama on one laptop GPU (NVIDIA
RTX 4060 Laptop, 8 GB) and one commercial API (Google Gemini, free tier, model alias `gemini-flash-lite-latest`).

| Model (where it runs) | Method | EX strict % | EX relaxed % | p50 / p95 latency (s) | Cost / query | Data leaves the machine |
|---|---|---|---|---|---|---|
| `qwen2.5-coder:7b`, 4-bit (local GPU) | TurkishQL | 65.0 | 76.7 | 1.42 / 4.06 | $0 | no |
| `qwen2.5-coder:3b`, 4-bit (local GPU) | TurkishQL | 66.7 | 80.0 | 0.71 / 1.99 | $0 | no |
| `gemini-flash-lite-latest` (Google cloud) | TurkishQL | 73.3 | 88.3 | 4.04 / 6.05* | $0 on the free tier we used (rate-limited); paid tier ≈ $0.00064 (section 6) | yes: question, pruned schema and value hints |
| `qwen2.5-coder:7b`, 4-bit (local GPU) | few-shot | 45.0 | 53.3 | 0.97 / 2.76 | $0 | no |
| `qwen2.5-coder:3b`, 4-bit (local GPU) | few-shot | 41.7 | 48.3 | 0.45 / 1.27 | $0 | no |
| `gemini-flash-lite-latest` (Google cloud) | few-shot | 63.3 | 75.0 | 1.84 / 6.25* | as above | yes |

Runs: `results/20261205-195939-final-local7b-rtx4060`, `results/20261205-195752-final-local3b-rtx4060`,
`results/20261205-195000-final-gemini-flash-lite`; question-level comparison and McNemar tests in
`results/model_choice_7b_vs_3b.md` and `results/model_choice_7b_vs_gemini.md`.
*The free tier sometimes answered HTTP 503 (overloaded) or 429 (rate limit); the client retried up to 8 times
(`LLM_MAX_RETRIES=8`), so Gemini's latency includes waiting for retries. One question (q18, TurkishQL) still failed
with HTTP 429 and was re-run once (`results/20261205-195744-retry-q18-gemini`, noted in the run file).

Findings:
- **The pipeline matters more than the model.** With plain few-shot prompting Gemini is clearly better than the
  local 7B model (63.3 vs 45.0 %; Gemini alone right on 17 questions, the 7B model alone on 6; McNemar p = 0.035).
  With the TurkishQL pipeline the gap is 8.3 points (73.3 vs 65.0 %; 7 vs 2 questions) and not significant
  (p = 0.18).
- **3B vs 7B.** With TurkishQL the 3B model is one question ahead overall (66.7 vs 65.0 %; 4 questions won, 3 lost,
  p = 1.0) at half the latency, but it is weaker on hard questions (27.8 vs 38.9 %), as it is with few-shot
  (11.1 vs 22.2 %).
- The 7B model scored 68.3 % in the final run on the team laptop (RTX 4050) and 65.0 % here on the same day with
  the same code and data (two questions net): runs at temperature 0 are not bit-identical across GPUs, so
  differences of one or two questions are noise.

**Justification.** We keep the local open-source `qwen2.5-coder:7b` with the TurkishQL pipeline as the product
default. (1) *Privacy:* a business's sales data, customer values and schema never leave its machine, while an API
receives the question, the schema and real database values with every query. (2) *Cost:* $0 per query and no
rate limits, versus a paid tier per token or a rate-limited free tier. (3) *Latency:* 1.4 s median locally versus
4.0 s (p95 6.1 s) on the free API tier during our run. (4) *Quality:* Gemini is 8.3 points better, but the
difference is not significant on 60 questions; the pipeline closes most of the gap that plain prompting leaves.
We prefer the 7B over the 3B model although their overall accuracy is within one question, because the 7B model is
better on hard questions with both methods, which are the ones a business owner cannot answer alone, and its 1.4 s
median is fast enough; on a weaker GPU the 3B model is a reasonable fallback. A team without a GPU, or one that
accepts sending data to a cloud provider, can switch to Gemini by changing three lines in `.env`.
Fine-tuning gave +1.7 points strict / +5.0 relaxed, within noise on 60 questions (one net question), at the cost of
a data generator and GPU training. We therefore keep the base model with the TurkishQL pipeline as the product;
the pipeline moves the same model from 23–27 % (zero-shot) to 68 %, fine-tuning adds 1–2 points on top.

## 4. Technical Architecture

![TurkishQL architecture](assets/architecture.png)

*Figure 1. TurkishQL architecture (`docs/assets/architecture.png`, generated from `docs/ARCHITECTURE.md`). Every box
is a file in the repository.*

TurkishQL is a single Python application. The Streamlit UI calls one pipeline object; everything except the LLM
call runs locally, without a GPU and without network access. The LLM is reached through one OpenAI-compatible HTTP
interface (`turkishql/llm.py`), so the same code runs against local Ollama, a vLLM server or a commercial API by
changing three lines in `.env`. A question passes through nine steps:

1. **Schema linking** (`linking.py`, `catalog.py`, `textutil.py`). The catalog describes the 7 tables with Turkish
   descriptions and synonyms (*şube, mağaza, dükkan → branches*) and a business glossary that fixes the SQL meaning
   of *ciro*, *kâr*, *sepet ortalaması*, *satış adedi*, *sipariş sayısı* and *yaş*. Matching is Turkish-aware:
   Turkish lowercasing (`I→ı`, `İ→i`), diacritic folding so *nilufer subesi* matches *Nilüfer Şubesi*, and
   suffix-tolerant prefix matching (*şubelerimizdeki → şube*). Words that must not match by prefix are marked as
   exact (*kâr* must not match *kartıyla*). Value linking compares the question with the distinct values of the
   categorical columns, with fuzzy matching (difflib, cutoff 0.86) for typos such as *Cheescake*. The linked tables
   are closed over the foreign-key graph (greedy Steiner tree) so that the JOIN path between them is always in the
   prompt. If nothing matches, the full schema is used.
2. **Dynamic few-shot selection** (`prompts.py`, `data/examples.jsonl`). The 4 most similar examples are chosen
   from a bank of 24 question–SQL pairs by word-stem overlap plus overlap of the linked tables. The bank is disjoint
   from the test set (checked by a unit test).
3. **Prompt construction** (`prompts.py`). The prompt contains only the linked tables' `CREATE TABLE` statements with
   Turkish column comments, the glossary rules that were triggered, the exact database values found in step 1, and
   precomputed date ranges for relative expressions (*geçen ay* = 2026-10-01 .. 2026-10-31) from a fixed reference
   date, so the model never computes dates itself.
4. **SQL generation** (`llm.py`). One chat call at temperature 0. The client records latency, input and output tokens
   and cost per call.
5. **Static validation** (`validator.py`). The reply is parsed with sqlglot into an abstract syntax tree. It is
   rejected unless it is exactly one read-only query (`SELECT`, `WITH … SELECT`, `UNION`); any write, DDL, `PRAGMA`,
   `ATTACH` or transaction node anywhere in the tree is an error; every table must exist in the catalog (or be a CTE);
   `date('now')` and `CURRENT_DATE` are forbidden. Finally, value validation checks every text literal compared with
   a categorical column (`=`, `!=`, `IN`) against the database and suggests the closest real values, which catches
   invented values such as *'Eskişehir Şubesi'* before execution.
6. **Sandboxed execution** (`db.py`). Even a query that passed validation runs in a sandbox that does not trust the
   validator: the SQLite file is opened read-only (`mode=ro` URI), `PRAGMA query_only` is set, and an SQLite
   authorizer allows only `SELECT`, `READ`, `FUNCTION` and `RECURSIVE` actions and denies everything else. A progress
   handler stops queries after 5 s and at most 1,000 rows are fetched. Two custom SQL functions, `TR_LOWER` and
   `TR_FOLD`, give correct Turkish case-insensitive comparisons, which SQLite's `LOWER` does not.
7. **Automatic correction** (`pipeline.py`). A validation error or an SQLite error is sent back to the LLM in the
   same conversation with the exact error message (and, for wrong values, the suggested real values). An empty
   result gets one extra attempt that asks the model to re-check its filters; if nothing better comes back, the empty
   answer is kept. At most 3 generations are made per question (the first one plus up to 2 repairs).
8. **Chart selection** (`charts.py`). A rule-based choice from the result's column types: a single number is shown as
   a metric, a time-like first column as a line chart (one line per category if there is one), a categorical column
   with a number as a bar chart, anything else as a table only.
9. **Answer summary** (`prompts.py`, `llm.py`). Optional: one more LLM call writes a 1–3 sentence Turkish summary of
   the result table.

**Safety.** No write can reach the data, for two independent reasons: the validator rejects it, and the read-only
connection with the authorizer cannot execute it even if the validator had a bug. Unit tests check that the
validator rejects `DELETE`, `UPDATE`, `DROP`, `INSERT`, `PRAGMA`, `ATTACH` and stacked statements, and that a
`DELETE` sent directly to the sandbox, bypassing the validator, fails and leaves the data unchanged.

**Interfaces.** The Streamlit application (`app.py`) is the user interface (described below). The same pipeline is
also available as an optional REST service (`api.py`, FastAPI): `GET /health`, `GET /methods`, `GET /schema` and
`POST /query`, which returns the SQL, the result rows, the chart choice, every attempt with its errors, the
linking result, timings, tokens and cost as JSON. The offline evaluation
(`evaluation/run.py`) runs the same pipeline over the 60-question test set; its results are shown in the app's
evaluation tab.

**Models.**

| Model | Provider / licence | Precision | Where it runs | Role |
|---|---|---|---|---|
| `qwen2.5-coder:7b` (Qwen2.5-Coder-7B-Instruct) | open source (Alibaba Qwen, Apache-2.0), served by Ollama | 4-bit quantized (Q4_K_M GGUF) | locally on the team laptops (NVIDIA RTX 4050 6 GB; RTX 4060 8 GB) | product model: SQL generation, correction, summary |
| Qwen2.5-Coder-7B-Instruct + our LoRA adapter | open source, adapter trained by the team (`akifkulll/turkishql-qwen2.5-coder-7b-lora`) | bf16 | vLLM server on an NVIDIA A100 40 GB (Google Colab) | measured alternative (section 3), not used in the product |
| `qwen2.5-coder:3b` (Qwen2.5-Coder-3B-Instruct) | open source (Alibaba Qwen), served by Ollama | 4-bit quantized (Q4_K_M GGUF) | locally (NVIDIA RTX 4060 Laptop, 8 GB) | measured smaller alternative (section 3), not used in the product |
| `gemini-flash-lite-latest` | commercial API (Google Gemini, free tier, OpenAI-compatible endpoint) | provider-managed | Google cloud | measured commercial alternative (section 3), not used in the product |

No embedding model is used: linking and example retrieval are lexical and run in milliseconds on the CPU.

**Deployment.** `pip install -r requirements.txt`, copy `.env.example` to `.env`, `streamlit run app.py`. The demo
database is generated deterministically (fixed seed) on the first start. A `Dockerfile` and `docker-compose.yml` run
the same application in a container.

### User interface

The interface is a Streamlit application (`app.py`) with a sidebar and four tabs. The main navigation and
user-facing controls are in Turkish; technical identifiers and some metric labels remain in English.

- **Sidebar.** Method selector (TurkishQL, the three baselines and the two ablations, so the user can switch the
  approach live), a toggle for the optional Turkish answer summary, eight one-click example questions, and the
  active model, endpoint and reference date ("today" for relative dates).
- **💬 Soru sor (ask).** A text box for a new question and a *Sorgula* button. The answer shows the question, the
  optional Turkish summary, the generated SQL, the result table (with CSV download) and the chart chosen by
  `charts.py` using rules: a single numeric cell becomes a metric; suitable time-series results become line charts;
  categorical results with numeric measures and 2–40 rows become bar charts. With one measure and an additional
  category column, a time-series chart can show a separate line per category. If no suitable chart is found,
  the table remains available with an explanatory caption. Errors are displayed with Turkish introductory messages
  and technical details; if the LLM endpoint cannot be reached, the app says which `.env`
  setting to check. Earlier questions of the session stay below as collapsible entries.
- **Pipeline adımları panel.** Under every answer an expander shows what the pipeline did: total time, number of LLM
  calls, input/output tokens and estimated cost; the linked tables and the words that matched them, the database
  values found (marked when a typo was corrected), the glossary rules used, the few-shot examples chosen, every
  generation attempt with its validation or SQLite error, and the full prompt sent to the LLM. This makes the
  correction loop visible during the demo.
- **⚖️ Yöntem karşılaştırma (compare).** Runs the same question with several methods side by side (default
  TurkishQL, few-shot, zero-shot), each with its SQL, table, chart, time, LLM calls, repairs and tokens.
  Results remain in session state across other UI interactions and are replaced when a new comparison is run.
  SQL blocks are formatted and line-wrapped for readability; this changes only their display, not the executed SQL.
- **📊 Değerlendirme (evaluation).** Reads any `results/*.json` run: overall table per method, a bar chart of EX
  strict / relaxed / executable, accuracy by difficulty, and every prediction of a chosen method.
- **🧭 Veritabanı (database).** For each of the 7 tables: Turkish description, row count, columns with type,
  relation and synonyms, and five sample rows; below, the business glossary.

The following screenshots were captured by Büşra Ceylan during local UI checks on 5 December 2026 with
`qwen2.5-coder:7b`. They illustrate individual interactions, not aggregate evaluation results. Relative dates
use the application's reference date of 30 November 2026, so "geçen ay" refers to October 2026.

![Question without Turkish characters, generated SQL, result table and chart](assets/ui_no_turkish_chars.png)

*Figure 2. Ask tab for "nilufer subesinde gecen ay en cok satilan 3 urun", typed without Turkish characters.
The generated SQL filters completed orders at Nilüfer Şubesi during October 2026 and sums product quantities.
The three returned products are displayed in both the result table and the automatically selected bar chart.
The optional Turkish summary is disabled.*

![Pipeline steps panel](assets/ui_pipeline.png)

*Figure 3. Pipeline details for the interaction in Figure 2. The panel shows the selected tables, value matches
for `branches.name = 'Nilüfer Şubesi'` and `branches.district = 'Nilüfer'`, the sales-quantity glossary rule,
retrieved examples and the generated SQL. This interaction completed with one LLM call and three result rows
on the first attempt; no automatic correction was needed. The displayed timings belong to this local demo.*

![TurkishQL and few-shot results for the same question](assets/ui_compare.png)

*Figure 4. Side-by-side comparison on the same question without Turkish characters. TurkishQL uses the database
value "Nilüfer Şubesi" and returns three products, while the few-shot query is rejected by the validator for
the unknown value "Nilufer". This is an illustrative success/failure case, not evidence of overall accuracy
or speed superiority; aggregate comparisons are reported in the evaluation sections.*

## 5. Implementation and Results

**Data.** Synthetic database of a fictional coffee & bakery chain generated with a fixed seed (`turkishql/seed.py`):
8 branches, 6 categories, 35 products, 600 customers, 36 employees, 22,541 orders, 49,197 order lines (2025-01-01 →
2026-11-30), with price increases, seasonality, discounts, cancellations and returns. No personal data.

**Test set.** 60 Turkish questions with gold SQL (`data/test_set.jsonl`): 15 easy, 27 medium, 18 hard; categories:
simple, filter, aggregation, join, group by, glossary terms, relative dates, time series, superlatives, nested
queries, comparisons, value linking, no Turkish characters, typos. Gold queries were executed and checked by Akif Kul: all 60 run on the database, results inspected, and no ties at
a top-N cutoff (a tie would make a correct answer look wrong).
The few-shot bank (24 examples) is disjoint from the test set (checked by a unit test). Before the final run, Akif
Kul compared every example with every test question (word-stem overlap of the questions and SQL-shape similarity,
the same measures as for the fine-tuning data) and replaced two examples that nearly gave away a test answer: one
had exactly the gold SQL of q41 (Altın members count), one differed from q21 only in `LIMIT`. The gold labels of
q50 (`'60 üstü'`) and q59 (`'Q1'`–`'Q4'`) were aligned with the wording of the questions.

**Metrics.** Execution accuracy (strict: same result multiset; row order only when the gold query orders; relaxed:
extra columns allowed), executable rate, number of repairs, p50/p95 latency, LLM calls, tokens, cost.

**Results.** Final run of 2026-12-05: `qwen2.5-coder:7b` (Q4_K_M) via Ollama on a laptop RTX 4050 6 GB, frozen code
and data `59b3c56`, all 6 methods on the 60 questions. Full tables (overall, by difficulty, by category, every
failure): `results/20261205-154140-final.md`.

| Method | Easy (n=15) | Medium (n=27) | Hard (n=18) | Overall EX strict | EX relaxed | Executable |
|---|---|---|---|---|---|---|
| TurkishQL | 80.0 | 77.8 | 44.4 | 68.3 | 80.0 | 100.0 |
| TurkishQL − correction | 80.0 | 74.1 | 44.4 | 66.7 | 76.7 | 95.0 |
| TurkishQL − linking | 86.7 | 74.1 | 44.4 | 68.3 | 81.7 | 100.0 |
| few_shot | 73.3 | 44.4 | 16.7 | 43.3 | 55.0 | 81.7 |
| translate_en | 60.0 | 37.0 | 0.0 | 31.7 | 41.7 | 68.3 |
| zero_shot | 60.0 | 22.2 | 5.6 | 26.7 | 31.7 | 66.7 |

Observations:
- TurkishQL is +25.0 points above the static few-shot design of our previous system (16 questions only TurkishQL
  answers correctly, 1 only few-shot) and +41.6 above zero-shot; the gap is largest on hard questions (44.4 vs 16.7 /
  5.6). Every TurkishQL query ran (executable 100 %), against 81.7 % for few-shot and 66.7 % for zero-shot.
- Translating the question to English first *hurts* (−11.6 points vs. few-shot; 9 questions lost, 2 gained):
  translation corrupts Turkish values ("Nilüfer", "Kredi Kartı") that must appear literally in the SQL.
- The correction loop mostly keeps queries runnable: without it 3 queries fail to execute (q20, q31, q52); with it
  all run. Its accuracy effect is one question (q31, +1.6 points): without the loop the first query used the
  non-existent value `'Eskişehir Şubesi'`, which value validation rejected but could not repair; in the full run the
  first query for q31 was already correct. The three queries repaired in the full run (q20, q52, q56) ran after
  repair, but none became correct under the strict metric (q52 is correct under the relaxed one).
- Schema linking does not change overall accuracy on this small 7-table schema (68.3 % with and without; each
  variant wins two questions), but it cuts the prompt from 1,962 to 1,392 input tokens per question (−29 %), which
  matters for cost with a paid API and for larger schemas.
- 9 of the 19 remaining strict errors are scoring artifacts, not wrong answers: 7 return the right rows with extra
  columns (q05, q10, q26, q42, q43, q52, q58; counted by EX relaxed) and 2 concatenate first and last name (q27, q55).
  After the gold labels of q50 and q59 were aligned with the question wording, both are answered correctly.
- **Methodology note:** value validation was added after inspecting the failures of a
  first run on the same test set (run `20261128-172013-qwen7b-full`: TurkishQL 65.0 %). The improvement is
  therefore measured on data that influenced the design; a held-out set would give an unbiased estimate.
- **Fine-tuning (A100 runs, TurkishQL method, base → fine-tuned):** easy 80.0 → 86.7, medium 77.8 → 74.1,
  hard 38.9 → 44.4. It fixed our business rules and phrasings (only completed orders, q34; same period last year,
  q54; exact branch names in a monthly series, q51) but over-applies template habits: `status = 'Tamamlandı'` where
  any order is meant (q48), `is_active = 1` (q18), extra columns (q35), customer city instead of branch city (q20).
- **4-bit quantization does not hurt:** before the q50/q59 label fix, on the same data version, the laptop's 4-bit
  model (run `20261128-174219-qwen7b-v2`) and the bf16 base model on the A100 both scored 66.7 % / 78.3 % with
  TurkishQL; the A100 answers in 0.8 s instead of 3.0 s (p50). The fine-tuning and A100 figures were measured on
  2026-12-02, before that fix (see section 3).

**Implementation details.** Python 3.11, Streamlit, sqlglot, SQLite, OpenAI-compatible client; temperature 0; max
2 repairs; 5 s query timeout; 1000-row limit; 29 offline unit tests (`pytest`).

## 6. Gain and Value

Every figure below comes from our own evaluation runs on the 60-question test set, mainly the final run `20261205-154140-final`
(`qwen2.5-coder:7b`, RTX 4050 laptop, 2026-12-05); the calculation is shown next to each one (R7). `python -m turkishql.evaluation.gain --run <run>.json --price-in <USD/1M> --price-out <USD/1M>`
reproduces the cost rows.

| Figure | Calculation | Value |
|---|---|---|
| Accuracy gain over our previous system | EX strict TurkishQL − EX strict static few-shot, same model, same 60 questions: 68.3 − 43.3 (final run) | **+25.0 pp** |
| Accuracy gain over zero-shot | 68.3 − 26.7 (final run) | **+41.6 pp** |
| Answer time per question (local 7B) | median / 95th percentile of the measured end-to-end `latency_ms` (final run, RTX 4050 6 GB) | **3.1 s / 9.5 s** |
| Cost per query, local model (product) | measured `cost_usd`; electricity and hardware not included | **$0** |
| Cost per query, Gemini API as used in this project | we used the **free tier** of the Gemini API (`gemini-flash-lite-latest`, no payment method); requests are rate-limited | **$0** |
| Cost per query if the free limits are exceeded (paid tier) | 1,349 input × $0.30/1M + 96 output × $2.50/1M (mean tokens per question incl. corrections, run `20261205-195000-final-gemini-flash-lite`; list price of Gemini 3.5 Flash-Lite on https://ai.google.dev/gemini-api/docs/pricing, read 2026-12-03)* | **$0.00064** |
| Monthly cost for a store owner asking 20 questions/day | 20 × 30 = 600 queries × $0.000644 | **$0.39 / month** on the paid tier; $0 local or on the free tier |
| Tokens saved by schema linking | 1,962 → 1,392 input tokens per question without vs. with linking (final run, ablation `turkishql_no_linking`) = −29 %; × $0.30/1M | **−569 tokens, −$0.00017 per query** on a paid API |
| Time to answer a question by hand vs. with TurkishQL | median of the 10 measured questions (`data/manual_timing.csv`): manual 109.5 s vs. TurkishQL 2.7 s (final run, RTX 4050) → 109.5 / 2.7 | **≈ 40× faster** (lower bound for the manual side, see below) |
| Unsafe queries reaching the database | write/DDL attempts blocked by the validator and the read-only authorizer (unit tests in `tests/test_core.py`) | **0** |
| Data that leaves the business | local model: none; Gemini: question, pruned schema and real values on every query, and on the free tier the content may be used to improve Google's products (pricing page, read 2026-12-03) | **0 bytes** with the product default |

*The documentation does not say which model the `gemini-flash-lite-latest` alias points to; we use the price of the
newest Flash-Lite model listed on the pricing page as the estimate.

**How the manual time was measured.** One team member (Mert Can Karataş) answered 10 test questions
(`data/manual_timing.csv`) by typing SQL into `scripts/manual_timing.py`, which shows the question, starts the clock
on Enter, runs each query read-only and stops the clock at the first result equal to the gold result; the person never
sees the gold answer during timing. The team member does not normally write SQL and **had studied the reference
queries of these questions beforehand**, so the times measure typing a known answer correctly, not working it out:
they are a *lower bound* for a person answering by hand. All 10 questions were measured (20–322 s, median 109.5 s,
1–8 queries until correct; `results/20261205-154140-final.gain.md`). Nine were timed on 2026-12-03; q55 was
interrupted that day and timed again on 2026-12-04 (222 s). q50 was timed against the earlier gold label `'60+'`; the
label was changed to the question's wording `'60 üstü'` later that day (section 5), which changes only the label text,
not the work. In the final run TurkishQL answered 7 of the 10 correctly (q20, q27 and q55 wrong), so the time saving
applies only when the answer is right, and the user still has to check the SQL.

| id | Question | Manual (s) | Queries until correct | TurkishQL (s), final run | TurkishQL correct |
|---|---|---|---|---|---|
| q03 | Ankara'daki şubelerin adları neler? | 20 | 1 | 1.8 | yes |
| q08 | Ürünlerin ortalama liste fiyatı nedir? | 39 | 1 | 1.1 | yes |
| q14 | Toplam kaç sipariş iptal edildi? | 69 | 2 | 1.7 | yes |
| q20 | 2026 yılında şehirlere göre ciro | 203 | 3 | 11.6 | no |
| q27 | Çankaya şubesindeki çalışanların adları ve görevleri | 150 | 2 | 2.7 | no |
| q33 | Cheescake'in fiyatı kaç lira? | 38 | 1 | 1.3 | yes |
| q38 | Son 30 günde kaç yeni müşteri kaydoldu? | 61 | 1 | 2.7 | yes |
| q44 | Soğuk içeceklerin 2025 yılındaki aylık satış adetleri | 322 | 8 | 6.9 | yes |
| q50 | Müşterilerin yaş gruplarına göre dağılımı | 315 | 4 | 6.2 | yes |
| q55 | En çok sipariş alan çalışan kim ve hangi şubede çalışıyor? | 222 | 6 | 5.4 | no |

**What this means for the user.** A business owner who cannot write SQL gets an answer to a new Turkish question in
about 3 s (median) instead of minutes, at no per-query cost and without sending business data anywhere, and the answer is correct
for 68 % of our test questions (final run), 25 points more often than with the prompting design of our previous system.
Even against a person who already knew the answers, TurkishQL was about 40 times faster (median); the questions that
need joins, the business definition of *ciro* or grouping (q20, q44, q50, q55) took the person 3½–5½ minutes. The SQL and the
result table are always shown, so a wrong answer can be noticed; section 7 discusses where the system still fails.

## 7. Limitations and Future Work

- Synthetic data and a single schema; accuracy on real, messier databases is likely lower.
- Lexical linking can link a value to the wrong column (e.g. "Bursa" is both a branch city and a customer city);
  the LLM must choose.
- Known schema-linking gaps (not fixed, code frozen for the final run): the word "harcama" (spending) is not a
  glossary trigger; a misspelled category or product name does not bring its table into the prompt; "en çok maaş
  alan kasiyer" does not link the branches table. Future fix: more glossary triggers, fuzzy matching on table
  synonyms, and a role-to-branch join hint.
- The correction loop can "repair" a correct empty result into a wrong one.
- Relative dates rely on a fixed reference date.
- **Failure example 1 (q53, "Her şubede en çok satılan ürün hangisi?"; still wrong in the final run).** The model
  grouped by branch and product but kept `ORDER BY ... LIMIT 1`, returning one row for the whole chain instead of one per branch (gold uses
  `RANK() OVER (PARTITION BY branch_id ...)`). Per-group top-k is beyond what the 7B model does reliably.
- **Failure example 2 (live demo, "Kadıköy ve Beşiktaş şubelerinin 2026 aylık cirosu").** The model read "aylık"
  as "this month" and returned November 2026 only, instead of a month-by-month series.
- Other failures (still wrong in the final run): "same period of the year" ignored (q54), zero rows not produced without a LEFT JOIN (q56),
  "average items per order" computed as average quantity (q36).
- Fine-tuning data is template-generated, so the model copies template habits (see section 5). Its validation loss
  (0.005) measures the template distribution, not real accuracy. The fine-tuned model also depends on our prompt
  (zero-shot executable rate 55 % vs 65 % for the base model) and once produced a degenerate repetition (q45), which
  the validator caught.
- Closest training example to the test set: the training set contains "Kadıköy ve Beşiktaş şubelerinin 2025 cirosunu karşılaştır" (and the 2026 version in
  validation). It asks for a yearly revenue total, not q51's monthly order counts, and passed the similarity filter, but
  it names the same two branches as q51, one of the questions fine-tuning fixed.
- 60 test questions cannot detect gains of a few points (one question = 1.7 points); several hundred are needed.
- Future work: embedding-based example retrieval, multi-turn follow-up questions, fine-tuning with more varied,
  partly human-written questions, support for PostgreSQL/MySQL.

## 8. Team and Roles

The table repeats the members sheet of the shared registration Excel (R9). Every member owns at least one technical
component.

| Member | Student ID | Role | Technical component owned | Report section(s) | Presentation / video part |
|---|---|---|---|---|---|
| Ata Sesli | 2309011010 | Team Leader / Project Manager | Core TurkishQL pipeline & automatic SQL correction loop (pipeline.py); integration of all components | Title page; 1 Problem and Scope; 8 Team and Roles | Slides 1–2, 9 · Video 0:00–0:15 |
| Berke Durdu | 2309111017 | Backend Developer | SQL safety layer: sqlglot validation (validator.py), read-only sandboxed SQLite execution (db.py), FastAPI service (api.py) | 4 Technical Architecture | Slide 5 · Video 0:30–0:50 |
| Akif Kul | 220901590 | Data Engineer | Synthetic café-chain database, schema catalog with Turkish synonyms, 60-question test set with gold SQL (seed.py, catalog.py, data/) (also: fine-tuning data generator, LoRA training and base-vs-fine-tuned evaluation - scripts/make_train_set.py, training/, scripts/compare_runs.py) | 5 Implementation and Results – data & test set | Slide 10 (AI usage) · Video: prepares and tests the demo questions |
| Gabriel Kesler | 2309111041 | Model / Retrieval Engineer | Turkish schema & value linking (linking.py, textutil.py); dynamic few-shot retrieval & prompt construction (prompts.py) | 3 Alternative Methods (incl. model choice) | Slide 4 · Video: writes the English narration script |
| Mert Can Karataş | 220901554 | DevOps / Deployment | Model serving & deployment: LLM client & config, Ollama, Docker (llm.py, config.py, Dockerfile); cost & latency study (gain.py) | 6 Gain and Value | Slide 8 · Video 1:40–2:00 |
| Mahmut Örnek | 220901545 | Evaluation & Testing | Evaluation harness (accuracy, latency, tokens, cost), baseline & ablation runs, unit tests (evaluation/, tests/) | 5 Implementation and Results – results; 7 Limitations and Future Work | Slide 7 · Video: editing, 2:00 timing check, evaluation results shown in the video |
| Büşra Ceylan | 2309111011 | Frontend / UI Developer | Streamlit web app & automatic chart selection (app.py, charts.py) | 4 Technical Architecture – UI part & demo screenshots | Slide 6 live demo · Video 0:50–1:40 (records video) |
| Aleyna Öner | 2309111078 | Research & Literature | Few-shot example bank & business glossary (data/examples.jsonl, GLOSSARY); architecture diagram & slide export (scripts/export_docs.py) | 2 Literature Review; 9 References and AI Usage Statement | Slide 3 · Video 0:15–0:30 |


## 9. References and AI Usage Statement

**References.** All checked on 2026-12-03 and again on 2026-12-05 against the publisher, arXiv or IEEE Xplore page given.

1. T. Yu, R. Zhang, K. Yang, et al. "Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain
   Semantic Parsing and Text-to-SQL Task." *EMNLP 2018*. https://arxiv.org/abs/1809.08887
2. J. Li, B. Hui, G. Qu, et al. "Can LLM Already Serve as A Database Interface? A BIg Bench for Large-Scale Database
   Grounded Text-to-SQLs." *NeurIPS 2023 (Datasets and Benchmarks)*. https://arxiv.org/abs/2305.03111
3. B. Wang, R. Shin, X. Liu, O. Polozov, M. Richardson. "RAT-SQL: Relation-Aware Schema Encoding and Linking for
   Text-to-SQL Parsers." *ACL 2020*. https://arxiv.org/abs/1911.04942
4. W. Lei, W. Wang, Z. Ma, et al. "Re-examining the Role of Schema Linking in Text-to-SQL." *EMNLP 2020*,
   pp. 6943–6954. https://aclanthology.org/2020.emnlp-main.564/
5. M. Pourreza, D. Rafiei. "DIN-SQL: Decomposed In-Context Learning of Text-to-SQL with Self-Correction."
   *NeurIPS 2023*. https://arxiv.org/abs/2304.11015
6. D. Gao, H. Wang, Y. Li, et al. "Text-to-SQL Empowered by Large Language Models: A Benchmark Evaluation."
   *PVLDB* 17(5): 1132–1145, 2024. https://doi.org/10.14778/3641204.3641221
7. X. Chen, M. Lin, N. Schärli, D. Zhou. "Teaching Large Language Models to Self-Debug." *ICLR 2024*.
   https://arxiv.org/abs/2304.05128
8. N. Rajkumar, R. Li, D. Bahdanau. "Evaluating the Text-to-SQL Capabilities of Large Language Models."
   arXiv:2204.00498, 2022. https://arxiv.org/abs/2204.00498
9. S. Talaei, M. Pourreza, Y.-C. Chang, et al. "CHESS: Contextual Harnessing for Efficient SQL Synthesis."
   arXiv:2405.16755, 2024. https://arxiv.org/abs/2405.16755
10. B. Hui, J. Yang, Z. Cui, et al. "Qwen2.5-Coder Technical Report." arXiv:2409.12186, 2024.
    https://arxiv.org/abs/2409.12186
11. A. B. Kanburoğlu, F. B. Tek. "TUR2SQL: A Cross-Domain Turkish Dataset For Text-to-SQL." *8th International
    Conference on Computer Science and Engineering (UBMK 2023)*, IEEE, pp. 206–211.
    https://doi.org/10.1109/UBMK59864.2023.10286686

Software and data: Streamlit, sqlglot, SQLite, Ollama, vLLM, Hugging Face PEFT; the database is synthetic
(`turkishql/seed.py`), no external dataset is used.

**AI Usage Statement (R10).** AI tools were used in the project as listed below, one row per use. The team member(s) column names who ran the tool (taken from the commit history); the last column states how the output was checked.

| Tool | What it was used for | Part of the project | Team member(s) | How the output was checked |
|---|---|---|---|---|
| Claude (Claude Code) | Analysed the design of our earlier prompting-based prototype and listed its weaknesses, which defined the baselines | Baselines (`few_shot`, `translate_en`), section 3 | Berke Durdu | Not taken on trust: the earlier design was re-implemented as the `few_shot` and `translate_en` baselines and measured on the same 60 questions (43.3 % and 31.7 % EX strict, section 3) |
| Claude (Claude Code) | Generated the first version of the TurkishQL code: linking, validator, sandbox, pipeline, baselines, evaluation runner, Streamlit UI, unit tests | `turkishql/`, `app.py`, `tests/` | Berke Durdu | 29 offline unit tests, including an "oracle" run that must score 100 % so the evaluation harness itself is tested; the whole pipeline measured on the 60-question test set (section 5) |
| Claude (Claude Code) | Drafted the synthetic data generator, the 60-question test set with gold SQL and the 24 few-shot examples | `turkishql/seed.py`, `data/` | Berke Durdu (generation), Akif Kul (gold-query check) | Every gold query executed on the database and its result inspected by Akif Kul (section 5); fixed random seed, so the database is reproducible; a unit test checks that the test set is valid and disjoint from the few-shot examples |
| Claude (Claude Code) | Drafted README, architecture description, this report skeleton and the presentation & video plan, suggested candidate papers | `README.md`, `docs/` | Berke Durdu | The suggested papers were not used as given: each reference was opened on its publisher / arXiv / DOI page and the list was rewritten from there (section 2, row of 3 December below); architecture description compared with the code |
| Claude (Claude Code) | Ran the first two evaluation runs on the team laptop (Ollama, qwen2.5-coder:7b), analysed the failures, added value validation, drafted the results and failure-example text | `results/`, `turkishql/validator.py`, report sections 3, 5, 6, 7 | Berke Durdu | All numbers read from `results/*.json`; the 7B run was repeated on 3 December on a second laptop (RTX 4060) with the same settings: 65.0 % vs 66.7 % EX strict (one question differs); failure examples in section 5 checked against the stored predictions |
| Claude (Claude Code) | Wrote the gain/value calculator, the manual-timing template, the diagram/slide export script and the first version of the 10 slides | `turkishql/evaluation/gain.py`, `scripts/export_docs.py`, `docs/slides/`, `docs/assets/` | Berke Durdu | The calculator writes every formula and input to `results/<run>.gain.md`; the section 6 figures were recomputed from those inputs; slide numbers are generated from the result files (not typed in) and every slide was viewed |
| Claude (Claude Code) | Wrote report section 4 (technical architecture), the Windows installation note and the English narration for video 0:30–0:50 | report section 4, `README.md`, `docs/SUNUM_VE_VIDEO.md` | Berke Durdu | Installation note comes from a clean-install test on Windows (`WinError 206`); section 4 compared with the code step by step (files, limits, safety layers), again on 3 December |
| Claude (Claude Code) | Recorded the live demo from the running app (final code), rendered the slides and assembled the silent 2:00 video track; the narration was recorded by the team | `scripts/video/`, video | Berke Durdu | Every segment watched; the demo is a real recording of the app with the frozen code; sped-up model waiting time is labelled on screen |
| Claude (Claude Code) | Drafted the fine-tuning data generator (80 templates, leakage filter), the LoRA training script, the Colab notebook and the run-comparison script; analysed base vs fine-tuned results and drafted the fine-tuning text; added the fine-tuning result to slide 4 and the AI rows to slide 10, and made the gain calculator skip partial runs | `scripts/make_train_set.py`, `training/`, `scripts/compare_runs.py`, `docs/FINETUNE_RESULTS.md`, `scripts/export_docs.py`, `turkishql/evaluation/gain.py`, report sections 3, 5, 7 | Akif Kul | Generated data reviewed by hand (samples, `data/train/report.md`), leakage thresholds tuned on per-template similarities, every SQL executed; training and evaluation run by Akif on Colab A100; numbers taken from the result files, flipped questions checked by hand |
| `Qwen2.5-Coder-7B-Instruct` + own LoRA adapter (vLLM) | Alternative model measured for the report (not used in the product) | `training/`, `results/*-ft7b.*` | Akif Kul | Execution accuracy on the 60-question test set vs the base model on the same server |
| Google Gemini API (`gemini-flash-lite-latest`, free tier) | Commercial model measured as an alternative (not used in the product) | `results/*-gemini-flash-lite.*`, report section 3 | Mert Can Karataş | Execution accuracy on the 60-question test set, same pipeline and checks as the local model |
| `qwen2.5-coder:3b` via Ollama | Smaller local model measured as an alternative (not used in the product) | `results/*-local3b-rtx4060.*`, report section 3 | Mert Can Karataş | Execution accuracy on the 60-question test set |
| Claude (Claude Code) | Installed Ollama, ran the 7B / 3B / Gemini evaluations (on 3 December and again on 5 December with the frozen code), updated section 6 to the final run, added the `LLM_MAX_RETRIES` setting, wrote the manual-timing stopwatch script, took the first UI screenshots (later replaced by Büşra Ceylan's), updated the architecture diagram and drafted the model-choice and gain-and-value text; before the manual timing it explained the reference SQL of the timed questions to Mert Can, which is why the manual times are reported as a lower bound (section 6) | `turkishql/llm.py`, `turkishql/config.py`, `scripts/manual_timing.py`, `data/manual_timing.csv`, `docs/`, `results/`, report sections 3, 6 | Mert Can Karataş | Every number in the report and on slide 8 cross-checked against `results/*.json` (and recomputed with `gain.py` / `compare_runs.py`); the manual times were measured by Mert Can himself (the script only runs the clock and checks the result); screenshots taken from the running app; text read and approved by Mert Can |
| `qwen2.5-coder:7b` via Ollama | Runtime component of the product: generates SQL, corrections, summaries | `turkishql/llm.py` | - | Measured by execution accuracy on the 60-question test set |
| Claude (Claude Code) | Compared the repository, report and slides with the assignment brief requirement by requirement; filled in student IDs from the team role table, checked the 10 candidate papers and found the Turkish source (TUR2SQL) via arXiv, ACL Anthology, PVLDB and NeurIPS/ICLR proceedings pages and the ITU research portal, drafted the literature review, reference list and user-interface description | `docs/REPORT_DRAFT.md` sections 2, 4 (UI), 5, 8, 9; `docs/team.csv`, `docs/slides/`, `README.md` | Mert Can Karataş | Each reference checked on its publisher / arXiv / DOI page (details copied from there, none from memory); UI description compared with the running app; every fix re-checked with the 29 unit tests, slides re-generated and viewed page by page; changes read and approved by Mert Can |
| Claude (Claude Code) | Updated the section 3 alternatives table to the final run, computed the question-level differences and McNemar tests between methods, drafted the section 3 observations (including the known schema-linking gaps referred to section 7) and aligned the model-choice figures with the final run | `docs/REPORT_DRAFT.md` section 3 | Gabriel Kesler | Every number compared one by one with `results/20261205-154140-final.md` and `.json`; McNemar counts checked against the per-question records; the linking gaps were not changed in code because the code was frozen for the final run; text read and approved by Gabriel |
| Claude (Claude Code) | Ran the final evaluation (all 6 methods, 60 questions, frozen code and data `59b3c56`) on the team laptop and committed the results | `results/20261205-154140-final.*` | Berke Durdu | 29 unit tests passed before the run; every final-run number in sections 1, 3, 5 and 6 compared with `results/20261205-154140-final.md` |
| Claude (Claude Code) | Updated sections 5 and 7 to the final run: results table, observations, scoring-artifact count, known linking gaps; confirmed that the failure examples are still wrong | report sections 5 and 7 | Mahmut Örnek | Results table and failure examples compared with `results/20261205-154140-final.md` and the per-question records in the `.json` file |
| Claude (claude.ai) | Checked all literature sources again (including the IEEE Xplore page of [11]) and corrected the Spider [1] and Lei et al. [4] sentences after comparing them with the papers | `docs/REPORT_DRAFT.md` section 2; references in section 9 (checked; internal note removed from [11]) | Aleyna Öner | Every reference opened by Aleyna on its publisher / ACL Anthology / IEEE Xplore / arXiv page; the corrected sentences compared with the papers' abstracts and the Spider evaluation section; changes read and approved by Aleyna |
| Codex (OpenAI) | Tested the Streamlit user interface for the UI part of the report: ran the app with the demo questions and checked the ask tab, the pipeline steps panel and the method-comparison tab | `app.py`, report section 4 (UI) | Büşra Ceylan | Test results checked by Büşra Ceylan in the running app (SQL, result table, chart and pipeline steps shown for each question) |
| Claude (Claude Code) | Compared the repository with the assignment brief and listed the remaining work; set up the git remote; reviewed and rewrote the per-person task list; status checks against the brief after merged PRs, listing outdated numbers and open items | Project planning and coordination, repository setup, task list | Ata Sesli | Unit tests (29) and the Streamlit app run after setup; `git status` after each repository step; every status finding checked against the files in the repository; task list read and approved by Ata before sharing |
| Claude (Claude Code) | Extracted the final-run figures, updated the section 5 results table and observations and the section 7 limitations (incl. Gabriel's linking-gaps item), drafted the PR text | `docs/REPORT_DRAFT.md` sections 5 and 7 | Mahmut Örnek | Every number compared with `results/20261205-154140-final.json` / `.md`; failure examples q53, q54, q56, q36 checked in the final-run predictions; PR diff read before merge |
