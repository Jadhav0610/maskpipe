"""Convert marked-up text to gold JSONL.
Mark entities as [[TYPE|value]] , e.g.  call [[PHONE|98765 43210]] now.
Input: data/gold/gold_raw.txt (one sample per line, use \\n for newlines)
"""
import json
import re
from pathlib import Path

MARK = re.compile(r"\[\[([A-Z_]+)\|(.+?)\]\]")

src = Path("data/gold/gold_raw.txt").read_text(encoding="utf-8").splitlines()
out = []
for i, line in enumerate(src):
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

Path("data/gold/gold.jsonl").write_text(
    "\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n", encoding="utf-8")
print(f"{len(out)} gold samples")