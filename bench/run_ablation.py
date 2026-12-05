import sys
from functools import partial

from metrics import evaluate, load

from maskpipe.detectors.pattern import detect

CONFIGS = [
    ("regex-only", {"validate": False, "use_context": False}),
    ("+ validators", {"validate": True, "use_context": False}),
    ("+ context", {"validate": True, "use_context": True}),
    ("context, no validators", {"validate": False, "use_context": True}),
        ("+ names/address", {"validate": True, "use_context": True, "use_ner": True}),
]

path = sys.argv[1] if len(sys.argv) > 1 else "data/synthetic/dev.jsonl"
rows = load(path)
print(f"dataset: {path} ({len(rows)} samples)")
for name, kw in CONFIGS:
    res = evaluate(rows, partial(detect, **kw))
    print(f"\n== {name} ==")
    print("strict:", res["strict"])
    print("hard-negative FPR:", res["hard_negative_fpr"], "| leakage:", res["leakage_rate"])