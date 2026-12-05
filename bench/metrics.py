import json
from collections import Counter


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _overlap(a, b):
    return a[0] < b[1] and b[0] < a[1]


def evaluate(rows, detect_fn):
    tp, fp, fn = Counter(), Counter(), Counter()
    rtp, rfp, rfn = Counter(), Counter(), Counter()
    neg_docs = neg_fp_docs = leaked = total = 0
    for r in rows:
        gold = [(e["start"], e["end"], e["type"]) for e in r["entities"]]
        pred = [(d.start, d.end, d.type) for d in detect_fn(r["text"])]
        if not gold:
            neg_docs += 1
            neg_fp_docs += bool(pred)
        for g in gold:
            total += 1
            if g in pred:
                tp[g[2]] += 1
            else:
                fn[g[2]] += 1
            if any(p[2] == g[2] and _overlap(g[:2], p[:2]) for p in pred):
                rtp[g[2]] += 1
            else:
                rfn[g[2]] += 1
            if not any(_overlap(g[:2], p[:2]) for p in pred):
                leaked += 1          # no detection covers it: still in the text
        for p in pred:
            if p not in gold:
                fp[p[2]] += 1
            if not any(p[2] == g[2] and _overlap(g[:2], p[:2]) for g in gold):
                rfp[p[2]] += 1

    def prf(tp_, fp_, fn_):
        out = {}
        for t in sorted(set(tp_) | set(fp_) | set(fn_)):
            p = tp_[t] / (tp_[t] + fp_[t]) if tp_[t] + fp_[t] else 0.0
            rc = tp_[t] / (tp_[t] + fn_[t]) if tp_[t] + fn_[t] else 0.0
            f1 = 2 * p * rc / (p + rc) if p + rc else 0.0
            out[t] = (round(p, 3), round(rc, 3), round(f1, 3))
        return out

    return {
        "strict": prf(tp, fp, fn),
        "relaxed": prf(rtp, rfp, rfn),
        "hard_negative_fpr": round(neg_fp_docs / neg_docs, 4) if neg_docs else None,
        "leakage_rate": round(leaked / total, 4) if total else None,
    }