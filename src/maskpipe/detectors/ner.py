import re
from functools import lru_cache
from pathlib import Path

GAZ = Path(__file__).resolve().parents[3] / "data" / "gazetteers"


@lru_cache
def _load(name):
    path = GAZ / name
    if not path.exists():
        return frozenset()
    lines = path.read_text(encoding="utf-8").splitlines()
    return frozenset(ln.strip().lower() for ln in lines if ln.strip() and not ln.startswith("#"))


_TOK = r"[A-Z][a-z]{1,}"
_NAME = rf"{_TOK}(?:\s+{_TOK}){{0,2}}"
_HONOR = re.compile(rf"\b(?:Mr|Mrs|Ms|Dr|Shri|Smt|Sri)\.?\s+({_NAME})")
_CTX = re.compile(rf"(?i:name\s*[:=-]|my name is|naam)\s*({_NAME})")
_SEQ = re.compile(rf"\b{_TOK}(?:\s+{_TOK}){{1,2}}\b")


def find_persons(text):
    firsts, lasts = _load("first_names.txt"), _load("surnames.txt")
    found = {}
    for rx in (_HONOR, _CTX):          # strong cues: accept directly
        for m in rx.finditer(text):
            found[(m.start(1), m.end(1))] = 0.8
    for m in _SEQ.finditer(text):      # weak cue: needs a gazetteer hit
        hits = sum(t in firsts or t in lasts for t in m.group(0).lower().split())
        if hits:
            found.setdefault((m.start(), m.end()), 0.6 if hits == 1 else 0.8)
    return [(s, e, "PERSON", c) for (s, e), c in found.items()]


@lru_cache
def _addr_rx():
    terms = sorted(_load("address_terms.txt"), key=len, reverse=True)
    if not terms:
        return None
    alt = "|".join(re.escape(t) for t in terms)
    return re.compile(
        r"(?:\b\d+[A-Za-z]?(?:/\d+)?[,\s]+)?"        # optional house number
        r"(?:[\w.'-]+[,\s]+){0,2}?"                    # up to 2 words before the term
        rf"\b(?:{alt})\b"                              # an address term
        r"(?:[,\s]+[\w.'-]+){0,4}",                    # up to 4 words after (area, city, PIN)
        re.IGNORECASE,
    )


def find_addresses(text):
    rx = _addr_rx()
    if rx is None:
        return []
    return [(m.start(), m.end(), "ADDRESS", 0.6) for m in rx.finditer(text)]


def find(text):
    return find_persons(text) + find_addresses(text)