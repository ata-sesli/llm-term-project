# Gain and value - 20261205-195000-final-gemini-flash-lite (gemini-flash-lite-latest, method `turkishql`, n=60)

## Cost per query

| Item | Calculation | Value |
|---|---|---|
| Avg input tokens / question | mean over 60 questions (all LLM calls incl. corrections) | 1349 |
| Avg output tokens / question | same | 96 |
| API cost / query | 1349 × $0.3/1M + 96 × $2.5/1M | $0.000644 |
| Monthly queries | 20/day × 30 days | 600 |
| Monthly API cost | 600 × $0.000644 | $0.3865 |
| Local model (this run) | measured `cost_usd` | $0.0000 / query (electricity and hardware not included) |

## Speed and accuracy

| Item | Value |
|---|---|
| Answer time p50 / p95 | 4.0 s / 6.1 s |
| Execution accuracy turkishql | 73.3 % |
| Gain over few_shot | 73.3 − 63.3 = +10.0 pp |

## Manual answering vs. TurkishQL

| id | question | manual (s) | TurkishQL (s) | TurkishQL correct |
|---|---|---|---|---|
| q03 | Ankara'daki şubelerin adları neler? | 20 | 1.5 | yes |
| q08 | Ürünlerin ortalama liste fiyatı nedir? | 39 | 0.7 | yes |
| q14 | Toplam kaç sipariş iptal edildi? | 69 | 0.4 | yes |
| q20 | 2026 yılında şehirlere göre ciro | 203 | 0.7 | yes |
| q27 | Çankaya şubesindeki çalışanların adları ve görevleri | 150 | 5.9 | no |
| q33 | Cheescake'in fiyatı kaç lira? | 38 | 5.7 | yes |
| q38 | Son 30 günde kaç yeni müşteri kaydoldu? | 61 | 5.1 | yes |
| q44 | Soğuk içeceklerin 2025 yılındaki aylık satış adetleri | 322 | 5.6 | yes |
| q50 | Müşterilerin yaş gruplarına (18-25, 26-40, 41-60, 60 üstü) göre dağılımı | 315 | 1.2 | yes |
| q55 | En çok sipariş alan çalışan kim ve hangi şubede çalışıyor? | 222 | 6.0 | no |

Median manual time 110 s vs. median TurkishQL time 3.3 s → 33× faster; TurkishQL answered 8/10 of these correctly, so the time saving only holds for the correct answers (the user still has to check the SQL).
