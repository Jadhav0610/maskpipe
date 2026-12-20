# maskpipe

![ci](https://github.com/Jadhav0610/maskpipe/actions/workflows/ci.yml/badge.svg)

Detect and redact Indian personal data (Aadhaar, PAN, GSTIN, IFSC, UPI IDs, phone numbers, emails, names and postal addresses) in logs, CSV/JSONL files and LLM prompts, with an audit trail that never stores the raw value.

> **What this is not.** maskpipe helps detect and minimise exposure of personal data. It is not "DPDP compliant", and no software can be: compliance depends on how an organisation collects, uses and protects data. All data in this repository is synthetic.

## See it work

Input (`examples/sample.log`, all identifiers are synthetic):

```
2026-12-07 10:14:22 INFO kyc submitted aadhaar=2345 6789 0124 pan=ABCPE1234F
2026-12-07 10:15:01 WARN payment failed upi=kavya.rao@ybl phone=+91 98450 12345
2026-12-07 10:16:40 INFO Dear Anitha Krishnamurthy, parcel to Flat 302, Sai Krupa Apartments, Kothrud, Pune 411038
2026-12-07 10:17:02 INFO order ORD9876543210 shipped
```

```
$ maskpipe scan examples
Scanned 1 file(s); 1 contain personal data (profile 'logs').
  AADHAAR  1
  ADDRESS  1
  PAN      1
  PERSON   1
  PHONE    1
  UPI      1

$ maskpipe redact examples --out clean
```

Output (`clean/sample.log`). Identifiers become stable salted pseudonyms, names and addresses are masked, and the order ID is left alone because it fails the Aadhaar checksum and sits next to the word "order":

```
2026-12-07 10:14:22 INFO kyc submitted aadhaar=<AADHAAR:h2a5f0b98e8> pan=<PAN:hcecf871626>
2026-12-07 10:15:01 WARN payment failed upi=<UPI:hd698ff3a01> phone=<PHONE:ha984daa8bf>
2026-12-07 10:16:40 INFO Dear [PERSON], parcel to [ADDRESS]
2026-12-07 10:17:02 INFO order ORD9876543210 shipped
```

Hash values depend on your secret salt (`MASKPIPE_SALT`). The same value always gets the same pseudonym, so you can count one person across logs without storing the value. Re-scanning the redacted folder finds nothing (`maskpipe scan clean --fail-on-found` exits 0), and the audit database `maskpipe_audit.db` contains types, positions, confidences, actions and hashes, never the values.

**Through the API** (run inside the Docker image):

```
POST /redact  {"text": "Dear Anitha Krishnamurthy, PAN ABCPE1234F", "profile": "logs"}
-> "Dear [PERSON], PAN <PAN:h665255108f>"

POST /redact  {"text": "Zubair Lone met Gurmeet Arora. PAN ABCPE1234F", "profile": "llm_prompt"}
-> "<PERSON_1> met <PERSON_2>. PAN <PAN_1>"
```

The second call uses the `llm_prompt` profile: values become reversible `<TYPE_n>` tokens, so an LLM never sees them and you can put them back into its answer. A prompt containing an Aadhaar number is blocked outright and never sent.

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

**Dev tooling:** a pre-commit hook (`.pre-commit-hooks.yaml`) and a GitHub Action (`action.yml`) fail a commit or build that contains personal data. Test fixtures and examples are skipped via `.maskpipeignore`.

## How detection works

1. **Pattern + validation.** Regexes find candidates. Validators reject impossible ones: Verhoeff for Aadhaar, holder-type letter for PAN, check character for GSTIN, structure for IFSC.
2. **Context scoring.** Words near a match raise or lower a confidence score ("aadhaar" up, "invoice" down). Confidence is tunable, not yes/no.
3. **Names and addresses.** Honorific and cue-word rules, plus gazetteers of Indian names and address vocabulary. Addresses are anchored on a 6-digit PIN code. Optional spaCy PERSON detection adds recall at a large speed cost.
4. **Policy engine.** A YAML file maps each entity type to an action (`mask`, `hash`, `tokenize`, `block`) per profile (`logs`, `llm_prompt`, `csv_export`).
5. **Audit trail.** SQLite records type, position, confidence, action, time and a salted HMAC of the value. The raw value is never stored; a test fails if it ever appears in the file.

## Results

Held-out gold set v2: 69 hand-labelled samples, written in different styles from the generator templates. Hard-negative FPR is the share of no-PII samples that triggered a detection. Leakage is the share of true PII spans with no detection covering them, i.e. what would still be in the text after redaction.

| System | Macro F1 (strict) | Macro F1 (relaxed) | Hard-neg FPR | Leakage | MB/s |
|---|---|---|---|---|---|
| regex only | 0.713 | 0.713 | 0.346 | 0.522 | 1.336 |
| + validators | 0.724 | 0.724 | 0.269 | 0.522 | 1.104 |
| + context | 0.728 | 0.728 | 0.192 | 0.536 | 0.548 |
| context, no validators | 0.717 | 0.717 | 0.269 | 0.536 | 0.559 |
| validators, no context, + names/address | 0.909 | 0.909 | 0.346 | 0.159 | 0.441 |
| **maskpipe (rules + gazetteers)** | **0.913** | 0.913 | 0.269 | 0.174 | 0.413 |
| maskpipe + spaCy | 0.909 | 0.922 | 0.308 | **0.087** | 0.008 |
| Presidio defaults | 0.225 | 0.283 | 0.231 | 0.478 | 0.003 |
| Presidio + Indian recognizers | 0.730 | 0.787 | 0.385 | 0.203 | 0.005 |

**API latency** (one local process, one keep-alive connection, sequential requests):

| Scenario | Requests | p50 (ms) | p95 (ms) | p99 (ms) |
|---|---|---|---|---|
| `/scan`, logs profile, ~170 chars | 300 | 1.8 | 2.7 | 3.1 |
| `/redact`, logs profile, ~170 chars | 300 | 2.3 | 3.0 | 3.5 |
| `/scan`, logs profile, ~2 KB | 300 | 4.2 | 5.2 | 5.9 |
| `/redact`, `llm_prompt` profile (spaCy on), ~170 chars | 300 | 10.1 | 13.8 | 15.9 |

What the ablations show: validators cut false positives from 0.35 to 0.27, context scoring from 0.27 to 0.19, and names/addresses cut leakage from 0.54 to 0.17. Presidio out of the box leaks 48%; with its own Indian recognizers plus regexes for IFSC and UPI it reaches 0.73 F1. Presidio has no postal-address recognizer, so excluding ADDRESS the comparison is roughly 0.82 vs 0.91.

Full per-entity tables are in `bench/results.md`. Reproduce with `python bench/run_benchmark.py data/gold/gold_v2.jsonl` and `python bench/bench_api.py`.

### Read these numbers with care

- 69 samples is small; differences of about 0.02 are noise.
- I wrote the detector and the gold sets, and configured the Presidio baselines (small spaCy model, default thresholds, no tuning). The gold sets were drafted with AI assistance and reviewed by me.
- Gold v1 guided development and is saturated (about 0.99 F1), so it is not reported as a result. Gold v2 influenced two small fixes (snake_case keywords, the `name:` cue rule), so a fresh held-out set is needed for any final claim.
- Throughput and latency are single-threaded on one laptop CPU.

### Where it still fails (gold v2, 19 errors)

| Failure class | Count | Example |
|---|---|---|
| Unseen names with no recognised cue word | 10 | `A/c holder Zubair Lone`, `Sold to: Bhavya Raghunath` |
| Checksum-valid 12-digit IDs in contexts outside the keyword list | 3 FP | `Meter no`, `Pallet id`, `Gate pass` |
| PAN-shaped part/lot codes | 2 FP | `Drawing no NMUAV5975C` |
| Names that are also brands or places | 2 FP | `Dr Reddy's Laboratories`, `Sri Lanka` |
| Address without a house marker; phone keyword out of range | 2 FN | `Sadashiv Peth, Pune 411030` |

Keyword context cannot generalise to every domain. The planned fix is per-profile thresholds that require a positive keyword for government IDs, and a trained NER model for names.

## Data

No real personal data is used. The development corpus is generated (Faker `en_IN` plus identifiers with valid checksums) into templates for logs, CSVs, emails, chats, Hinglish and OCR-noisy text, with hard negatives such as order IDs, checksum-failing 12-digit numbers and PIN codes. Gold sets are hand-labelled lists with identifiers that pass the checksums but belong to no one. `scripts/label_gold.py` converts the marked-up text into JSONL.

## Install and run

```bash
pip install -e ".[dev]"            # add ".[nlp]" and `python -m spacy download en_core_web_sm` for spaCy
pytest
python -m maskpipe scan .
uvicorn maskpipe.api:app --port 8000
```

Set `MASKPIPE_SALT` to a secret value in production. Hashes use HMAC-SHA256 with that salt, and low-entropy values such as phone numbers can be brute-forced by anyone who holds it.

**Docker** (built and tested; image is about 530 MB including spaCy and its English model):

```bash
docker build -t maskpipe .
docker run -d --name mp -e MASKPIPE_SALT=choose-a-secret -p 8000:8000 maskpipe
# then open http://127.0.0.1:8000/docs   (use 127.0.0.1, not 0.0.0.0)
```

## Layout

```
src/maskpipe/   detectors/ validators/ policy/ audit/ gazetteers/ redact.py guard.py api.py cli.py
bench/          metrics, ablations, Presidio baselines, API latency
tests/          unit tests, including "no raw value in the audit file"
examples/       a sample log to try the CLI on
data/gold/      hand-labelled evaluation sets
docs/           entity list, PII definition, design notes
```

Apache-2.0 licence.