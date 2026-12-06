Dataset: `data/gold/gold.jsonl` (121 samples)

| Config | Macro F1 (strict) | Hard-neg FPR | Leakage |
|---|---|---|---|
| regex-only | 0.711 | 0.378 | 0.398 |
| + validators | 0.725 | 0.216 | 0.415 |
| + context | 0.734 | 0.135 | 0.415 |
| context, no validators | 0.728 | 0.216 | 0.398 |
| + names/address | 0.831 | 0.324 | 0.154 |

Strict F1 per entity:

| Config | AADHAAR | ADDRESS | EMAIL | GSTIN | IFSC | PAN | PERSON | PHONE | UPI |
|---|---|---|---|---|---|---|---|---|---|
| regex-only | 0.70 | 0.00 | 1.00 | 0.91 | 1.00 | 0.90 | 0.00 | 0.93 | 0.95 |
| + validators | 0.81 | 0.00 | 1.00 | 1.00 | 1.00 | 0.90 | 0.00 | 0.93 | 0.88 |
| + context | 0.84 | 0.00 | 1.00 | 1.00 | 1.00 | 0.93 | 0.00 | 0.95 | 0.88 |
| context, no validators | 0.81 | 0.00 | 1.00 | 0.91 | 1.00 | 0.93 | 0.00 | 0.95 | 0.95 |
| + names/address | 0.84 | 0.18 | 1.00 | 1.00 | 1.00 | 0.93 | 0.69 | 0.95 | 0.88 |

Relaxed F1 per entity:

| Config | AADHAAR | ADDRESS | EMAIL | GSTIN | IFSC | PAN | PERSON | PHONE | UPI |
|---|---|---|---|---|---|---|---|---|---|
| regex-only | 0.70 | 0.00 | 1.00 | 0.91 | 1.00 | 0.90 | 0.00 | 0.93 | 0.95 |
| + validators | 0.81 | 0.00 | 1.00 | 1.00 | 1.00 | 0.90 | 0.00 | 0.93 | 0.88 |
| + context | 0.84 | 0.00 | 1.00 | 1.00 | 1.00 | 0.93 | 0.00 | 0.95 | 0.88 |
| context, no validators | 0.81 | 0.00 | 1.00 | 0.91 | 1.00 | 0.93 | 0.00 | 0.95 | 0.95 |
| + names/address | 0.84 | 0.73 | 1.00 | 1.00 | 1.00 | 0.93 | 0.77 | 0.95 | 0.88 |
