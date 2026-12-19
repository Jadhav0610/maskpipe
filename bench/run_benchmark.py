"""Full benchmark: baselines, maskpipe layers, ablations. Writes bench/results_latest.md.

    python bench/run_benchmark.py data/gold/gold_v2.jsonl
    python bench/run_benchmark.py data/synthetic/dev.jsonl --limit 1000
    python bench/run_benchmark.py data/synthetic/dev.jsonl --no-presidio
"""
import sys
import time
from functools import partial

from metrics import evaluate, load

from maskpipe.detectors.pattern import detect

args = [a for a in sys.argv[1:] if not a.startswith("--")]
path = args[0] if args else "data/gold/gold_v2.jsonl"
use_presidio = "--no-presidio" not in sys.argv
limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
if limit is not None:
    args = [a for a in args if a != str(limit)]
    path = args[0] if args else path

CONFIGS = [
    ("regex only", partial(detect, validate=False, use_context=False)),
    ("maskpipe: + validators", partial(detect, validate=True, use_context=False)),
    ("maskpipe: + context", partial(detect, validate=True, use_context=True)),
    ("maskpipe: context, no validators", partial(detect, validate=False, use_context=True)),
    ("maskpipe: validators, no context, + names/address",
     partial(detect, validate=True, use_context=False, use_ner=True)),
    ("maskpipe: full (rules + gazetteers)", partial(detect, use_ner=True)),
    ("maskpipe: full + spaCy", partial(detect, use_ner=True, use_spacy=True)),
]
if use_presidio:
    from presidio_baselines import presidio_default, presidio_india
    CONFIGS += [("Presidio defaults", presidio_default()),
                ("Presidio + Indian recognizers", presidio_india())]

rows = load(path)[:limit]
mb = sum(len(r["text"].encode("utf-8")) for r in rows) / 1e6
out = [f"Dataset: `{path}` ({len(rows)} samples, {mb:.3f} MB of text)", "",
       "| System | Macro F1 (strict) | Macro F1 (relaxed) | Hard-neg FPR | Leakage | MB/s |",
       "|---|---|---|---|---|---|"]
per_entity = []
for name, fn in CONFIGS:
    fn("warm up 98450 12345")                    # load models before timing
    t0 = time.perf_counter()
    res = evaluate(rows, fn)
    secs = time.perf_counter() - t0
    f1s = [v[2] for v in res["strict"].values()]
    f1r = [v[2] for v in res["relaxed"].values()]
    out.append(f"| {name} | {sum(f1s) / len(f1s):.3f} | {sum(f1r) / len(f1r):.3f} | "
               f"{res['hard_negative_fpr']:.3f} | {res['leakage_rate']:.3f} | {mb / secs:.3f} |")
    per_entity.append((name, res))

types = sorted({t for _, r in per_entity for t in r["strict"]})
out += ["", "Strict F1 per entity:", "", "| System | " + " | ".join(types) + " |",
        "|---|" + "---|" * len(types)]
for name, r in per_entity:
    out.append(f"| {name} | " + " | ".join(
        f"{r['strict'][t][2]:.2f}" if t in r["strict"] else "-" for t in types) + " |")

text = "\n".join(out)
print(text)
with open("bench/results_latest.md", "w", encoding="utf-8") as f:
    f.write(text + "\n")