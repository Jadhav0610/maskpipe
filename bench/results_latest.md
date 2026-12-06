Dataset: `data/synthetic/dev.jsonl` (3000 samples)

| Config | Macro F1 (strict) | Hard-neg FPR | Leakage |
|---|---|---|---|
| regex-only | 0.748 | 0.502 | 0.304 |
| + validators | 0.778 | 0.004 | 0.304 |
| + context | 0.777 | 0.000 | 0.307 |
| context, no validators | 0.777 | 0.000 | 0.307 |
| + names/address | 0.955 | 0.000 | 0.117 |
| + spaCy PERSON | 0.955 | 0.000 | 0.117 |

Strict F1 per entity:

| Config | AADHAAR | ADDRESS | EMAIL | GSTIN | IFSC | PAN | PERSON | PHONE | UPI |
|---|---|---|---|---|---|---|---|---|---|
| regex-only | 0.73 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| + validators | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| + context | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.99 | 1.00 |
| context, no validators | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.99 | 1.00 |
| + names/address | 1.00 | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 0.65 | 0.99 | 1.00 |
| + spaCy PERSON | 1.00 | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 0.65 | 0.99 | 1.00 |

Relaxed F1 per entity:

| Config | AADHAAR | ADDRESS | EMAIL | GSTIN | IFSC | PAN | PERSON | PHONE | UPI |
|---|---|---|---|---|---|---|---|---|---|
| regex-only | 0.73 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| + validators | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| + context | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.99 | 1.00 |
| context, no validators | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.99 | 1.00 |
| + names/address | 1.00 | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 0.65 | 0.99 | 1.00 |
| + spaCy PERSON | 1.00 | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 0.65 | 0.99 | 1.00 |
