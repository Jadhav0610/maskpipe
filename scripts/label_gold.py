"""Convert marked-up text to gold JSONL.

Mark entities as [[TYPE|value]], e.g.  call [[PHONE|98765 43210]] now.
Usage:
    python scripts/label_gold.py                       # gold_raw.txt -> gold.jsonl
    python scripts/label_gold.py RAW.txt OUT.jsonl     # any pair of files
Use \\n for newlines inside a sample. Lines starting with # are comments.
"""
import json
import re
import sys
from pathlib import Path

MARK = re.compile(r"\[\[([A-Z_]+)\|(.+?)\]\]")

raw = Path(sys.argv[1] if len(sys.argv) > 1 else "data/gold/gold_raw.txt")
dst = Path(sys.argv[2] if len(sys.argv) > 2 else "data/gold/gold.jsonl")

out = []
for i, line in enumerate(raw.read_text(encoding="utf-8").splitlines()):
    line = line.strip().replace("\\n", "\n")
    if not line or line.startswith("#"):
        continue
    text, ents, last = "", [], 0
    for m in MARK.finditer(line):
        text += line[last:m.start()]
        ents.append({"start": len(text), "end": len(text) + len(m.group(2)),
                     "type": m.group(1), "text": m.group(2)})
        text += m.group(2)
        last = m.end()
    text += line[last:]
    out.append({"id": i, "text": text, "entities": ents})

dst.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n", encoding="utf-8")
print(f"{len(out)} gold samples -> {dst}")