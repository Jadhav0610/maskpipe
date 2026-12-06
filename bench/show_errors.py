import sys

from metrics import load

from maskpipe.detectors.pattern import detect

args = [a for a in sys.argv[1:] if not a.startswith("--")]
path = args[0] if args else "data/gold/gold.jsonl"
use_ner = "--ner" in sys.argv

out = []
for r in load(path):
    text = r["text"]
    gold = {(e["start"], e["end"], e["type"]) for e in r["entities"]}
    pred = {(d.start, d.end, d.type) for d in detect(text, use_ner=use_ner)}
    for s, e, t in sorted(pred - gold):
        out.append(f"FP {t:8} {text[s:e]!r}  <- {text[:70]!r}")
    for s, e, t in sorted(gold - pred):
        out.append(f"FN {t:8} {text[s:e]!r}  <- {text[:70]!r}")

print("\n".join(out))
with open("bench/errors_latest.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")