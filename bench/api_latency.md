| Scenario | Requests | p50 (ms) | p95 (ms) | p99 (ms) |
|---|---|---|---|---|
| /scan, logs profile, ~170 chars | 300 | 1.8 | 2.7 | 3.1 |
| /redact, logs profile, ~170 chars | 300 | 2.3 | 3.0 | 3.5 |
| /scan, logs profile, ~2 KB | 300 | 4.2 | 5.2 | 5.9 |
| /redact, llm_prompt profile (spaCy if installed), ~170 chars | 300 | 10.1 | 13.8 | 15.9 |
