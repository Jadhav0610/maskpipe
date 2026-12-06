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
    ("+ spaCy PERSON", {"validate": True, "use_context": True, "use_ner": True, "use_spacy": True}),
]

path = sys.argv[1] if len(sys.argv) > 1 else "data/synthetic/dev.jsonl"
rows = load(path)
results = [(name, evaluate(rows, partial(detect, **kw))) for name, kw in CONFIGS]

lines = [f"Dataset: `{path}` ({len(rows)} samples)", "",
         "| Config | Macro F1 (strict) | Hard-neg FPR | Leakage |", "|---|---|---|---|"]
for name, r in results:
    f1s = [v[2] for v in r["strict"].values()]
    lines.append(f"| {name} | {sum(f1s) / len(f1s):.3f} | "
                 f"{r['hard_negative_fpr']:.3f} | {r['leakage_rate']:.3f} |")

for key in ("strict", "relaxed"):
    types = sorted({t for _, r in results for t in r[key]})
    lines += ["", f"{key.capitalize()} F1 per entity:", "",
              "| Config | " + " | ".join(types) + " |", "|---|" + "---|" * len(types)]
    for name, r in results:
        cells = [f"{r[key][t][2]:.2f}" if t in r[key] else "-" for t in types]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")

out = "\n".join(lines)
print(out)
with open("bench/results_latest.md", "w", encoding="utf-8") as f:
    f.write(out + "\n")