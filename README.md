# maskpipe

![ci](https://github.com/Jadhav0610/maskpipe/actions/workflows/ci.yml/badge.svg)

Detect and redact Indian personal data (Aadhaar, PAN, GSTIN, IFSC, UPI IDs, phone numbers, emails, names and postal addresses) in logs, CSV/JSONL files and LLM prompts, with an audit trail that never stores the raw value.

> **What this is not.** maskpipe helps detect and minimise exposure of personal data. It is not "DPDP compliant", and no software can be: compliance depends on how an organisation collects, uses and protects data. All data in this repository is synthetic.

## Why

Existing PII tools are built around US and EU formats. Indian identifiers need their own handling: an Aadhaar number is 12 digits with a Verhoeff check digit, a PAN has a fixed structure and a holder-type letter, and a GSTIN embeds a PAN plus its own check character. Validating these is what separates a detector from a regex: a random 12-digit order ID fails the checksum.

## Three ways to use it

**CLI**

```bash
maskpipe scan ./logs --report report.json          # find, change nothing
maskpipe redact ./logs --out ./clean               # write redacted copies + audit trail
maskpipe check file1 file2                         # exit 1 if any file has personal data (pre-commit / CI)
```

**HTTP API** (`uvicorn maskpipe.api:app`): `POST /scan`, `POST /redact` (optionally reversible), `POST /restore`. Interactive docs at `/docs`.

**LLM prompt guard**

```python
from maskpipe.guard import PromptGuard

guard = PromptGuard()
safe_call = guard.wrap(my_llm_function)   # the model sees <PERSON_1>, <PAN_1>; you get the real values back
```

A prompt containing an Aadhaar number is blocked and never sent (policy-configurable).

**Dev tooling:** a pre-commit hook (`.pre-commit-hooks.yaml`) and a GitHub Action (`action.yml`) fail a commit or build that contains personal data. Test fixtures are skipped via `.maskpipeignore`.

## How detection works

1. **Pattern + validation.** Regexes find candidates. Validators reject impossible ones: Verhoeff for Aadhaar, holder-type letter for PAN, check character for GSTIN, structure for IFSC.
2. **Context scoring.** Words near a match raise or lower a confidence score ("aadhaar" up, "invoice" down). Confidence is tunable, not yes/no.
3. **Names and addresses.** Honorific and cue-word rules, plus gazetteers of Indian names and address vocabulary. Addresses are anchored on a 6-digit PIN code. Optional spaCy PERSON detection adds recall at a large speed cost.
4. **Policy engine.** A YAML file maps each entity type to an action (`mask`, `hash`, `tokenize`, `block`) per profile (`logs`, `llm_prompt`, `csv_export`).
5. **Audit trail.** SQLite records type, position, confidence, action, time and a salted HMAC of the value. The raw value is never stored; a test fails if it ever appears in the file.

## Results

Held-out gold set v2: 69 hand-labelled samples,