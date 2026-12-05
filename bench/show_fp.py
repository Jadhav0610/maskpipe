import json

from maskpipe.detectors.pattern import detect

with open("data/synthetic/dev.jsonl", encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        gold = {(e["start"], e["end"]) for e in r["entities"]}
        for d in detect(r["text"]):
            if (d.start, d.end) not in gold:
                print(d.type, "|", r["text"])