# Gain and value - 20261203-185049-gemini-flash-lite (gemini-flash-lite-latest, method `turkishql`, n=60)

## Cost per query

| Item | Calculation | Value |
|---|---|---|
| Avg input tokens / question | mean over 60 questions (all LLM calls incl. corrections) | 1335 |
| Avg output tokens / question | same | 96 |
| API cost / query | 1335 × $0.3/1M + 96 × $2.5/1M | $0.000640 |
| Monthly queries | 20/day × 30 days | 600 |
| Monthly API cost | 600 × $0.000640 | $0.3843 |
| Local model (this run) | measured `cost_usd` | $0.0000 / query (electricity and hardware not included) |

## Speed and accuracy

| Item | Value |
|---|---|
| Answer time p50 / p95 | 3.2 s / 14.4 s |
| Execution accuracy turkishql | 71.7 % |
| Gain over few_shot | 71.7 − 65.0 = +6.7 pp |

## Manual answering vs. TurkishQL

`data/manual_timing.csv` has no measured rows yet. A team member answers each listed question by hand (writing SQL in DB Browser for SQLite, or a spreadsheet pivot), times it with a stopwatch and enters `manual_seconds`, `manual_method` and `measured_by`. Then re-run this command.
