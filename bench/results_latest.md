Dataset: `data/synthetic/dev.jsonl` (1000 samples, 0.063 MB of text)

| System | Macro F1 (strict) | Macro F1 (relaxed) | Hard-neg FPR | Leakage | MB/s |
|---|---|---|---|---|---|
| regex only | 0.745 | 0.745 | 0.564 | 0.304 | 1.216 |
| maskpipe: + validators | 0.778 | 0.778 | 0.004 | 0.304 | 1.265 |
| maskpipe: + context | 0.777 | 0.777 | 0.000 | 0.306 | 0.616 |
| maskpipe: context, no validators | 0.777 | 0.777 | 0.000 | 0.306 | 0.608 |
| maskpipe: validators, no context, + names/address | 0.960 | 0.960 | 0.004 | 0.105 | 0.675 |
| maskpipe: full (rules + gazetteers) | 0.960 | 0.960 | 0.000 | 0.107 | 0.377 |
| maskpipe: full + spaCy | 0.966 | 0.968 | 0.040 | 0.033 | 0.008 |
| Presidio defaults | 0.257 | 0.269 | 0.238 | 0.497 | 0.004 |
| Presidio + Indian recognizers | 0.774 | 0.786 | 0.238 | 0.076 | 0.004 |

Strict F1 per entity:

| System | AADHAAR | ADDRESS | EMAIL | GSTIN | IFSC | PAN | PERSON | PHONE | UPI |
|---|---|---|---|---|---|---|---|---|---|
| regex only | 0.70 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| maskpipe: + validators | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| maskpipe: + context | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.99 | 1.00 |
| maskpipe: context, no validators | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.99 | 1.00 |
| maskpipe: validators, no context, + names/address | 1.00 | 0.97 | 1.00 | 1.00 | 1.00 | 1.00 | 0.68 | 1.00 | 1.00 |
| maskpipe: full (rules + gazetteers) | 1.00 | 0.97 | 1.00 | 1.00 | 1.00 | 1.00 | 0.68 | 0.99 | 1.00 |
| maskpipe: full + spaCy | 1.00 | 0.97 | 1.00 | 1.00 | 1.00 | 1.00 | 0.73 | 0.99 | 1.00 |
| Presidio defaults | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.43 | 0.89 | 0.00 |
| Presidio + Indian recognizers | 1.00 | 0.00 | 1.00 | 1.00 | 0.88 | 0.79 | 0.44 | 0.87 | 0.98 |
