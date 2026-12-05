import sys
from functools import partial

from metrics import evaluate, load

from maskpipe.detectors.pattern import detect

path = sys.argv[1] if len(sys.argv) > 1 else "data/synthetic/dev.jsonl"
rows = load(path)
for name, fn in [("regex-only", partial(detect, validate=False)),
                 ("regex+validators", partial(detect, validate=True))]:
    res = evaluate(rows, fn)
    print(f"\n== {name} on {path} ==")
    print("strict  (P, R, F1):", res["strict"])
    print("relaxed (P, R, F1):", res["relaxed"])
    print("hard-negative FPR:", res["hard_negative_fpr"], "| leakage:", res["leakage_rate"])