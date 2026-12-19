"""Gazetteer + cue based detection of person names and postal addresses.

Not a statistical NER model. Rules are deliberately simple and inspectable:
- PERSON: honorific / cue word before a capitalised name, or a capitalised
  sequence containing at least one gazetteer name.
- ADDRESS: comma-separated chunks that end in a 6-digit PIN code and begin at
  a house/flat/plot-style marker (or an address-vocabulary word).
"""
import re
from functools import lru_cache
from pathlib import Path

GAZ = Path(__file__).resolve().parents[1] / "gazetteers"   # shipped inside the package

@lru_cache
def _load(name):
    path = GAZ / name
    if not path.exists():
        return frozenset()
    lines = path.read_text(encoding="utf-8").splitlines()
    return frozenset(ln.strip().lower() for ln in lines if ln.strip() and not ln.startswith("#"))


# ---------------------------------------------------------------- PERSON
_TOK = r"[A-Z][a-z]{1,}"
_NAME = rf"{_TOK}(?:[ \t]+{_TOK}){{0,2}}(?:[ \t]+[A-HJ-Z]\.?(?![\w/]))?"
_CUES = (r"(?i:name|naam|customer|beneficiary|applicant|patient|owner|nominee|cc|bcc|attn|"
         r"attention|contact|dear|hi|hello|hey|thanks|thank you|regards|sincerely|"
         r"owned by|referred by|called|my name is)")
_HONOR = re.compile(rf"\b(?:Mr|Mrs|Ms|Dr|Shri|Smt|Sri|Prof|Kumari)\b\.?[ \t]+({_NAME})")
_CUE = re.compile(rf"\b{_CUES}\b[ \t]*[:=,\-]?\s*({_NAME})")
_SEQ = re.compile(rf"\b{_TOK}(?:[ \t]+{_TOK}){{1,2}}\b")

NOT_NAMES = {
    "customer", "sir", "madam", "team", "all", "everyone", "user", "support", "admin",
    "sales", "service", "services", "manager", "client", "friends", "folks", "there",
    "again", "you", "sirs", "regards", "sincerely", "thanks",
}
STOP_LEAD = NOT_NAMES | {
    "mr", "mrs", "ms", "dr", "shri", "smt", "sri", "prof", "kumari", "dear", "hi", "hello",
    "hey", "thank", "contact", "patient", "beneficiary", "applicant", "nominee", "owner",
    "name", "cc", "attn", "please", "kindly", "ship", "send", "courier", "deliver",
    "dispatch", "call", "property", "referred", "called", "owned", "the", "this", "that",
}


def _clean_span(text, s, e):
    """Drop NOT_NAMES / STOP words from the edges of a capitalised span."""
    toks = [(m.start() + s, m.end() + s, m.group().lower())
            for m in re.finditer(r"[A-Za-z]+\.?", text[s:e])]
    while toks and toks[0][2].strip(".") in STOP_LEAD:
        toks.pop(0)
    while toks and toks[-1][2].strip(".") in STOP_LEAD:
        toks.pop()
    return (toks[0][0], toks[-1][1], [t[2].strip(".") for t in toks]) if toks else None


def find_persons(text, extra=()):
    firsts, lasts = _load("first_names.txt"), _load("surnames.txt")
    found = []  # (start, end, conf)
    for rx in (_HONOR, _CUE):
        for m in rx.finditer(text):
            cleaned = _clean_span(text, m.start(1), m.end(1))
            if not cleaned or cleaned[2][0] in NOT_NAMES:
                continue
            toks = cleaned[2]
            # "Mr X" is a strong signal on its own. A bare cue word ("name: Install" in a
            # YAML file) needs two name tokens or a gazetteer hit before we call it a person.
            if rx is _CUE and len(toks) < 2 and not any(t in firsts or t in lasts for t in toks):
                continue
            found.append((cleaned[0], cleaned[1], 0.8))
    for m in _SEQ.finditer(text):
        cleaned = _clean_span(text, m.start(), m.end())
        if not cleaned or len(cleaned[2]) < 2:
            continue
        hits = sum(t in firsts or t in lasts for t in cleaned[2])
        if hits:
            found.append((cleaned[0], cleaned[1], 0.6 if hits == 1 else 0.8))
    found.extend((s, e, c) for s, e, _, c in extra)
    found.sort(key=lambda x: (-x[2], x[0]))      # strongest evidence first, no overlaps
    kept = []
    for s, e, c in found:
        if not any(s < ke and ks < e for ks, ke, _ in kept):
            kept.append((s, e, c))
    return [(s, e, "PERSON", c) for s, e, c in kept]


# --------------------------------------------------------------- ADDRESS
_PIN = re.compile(r"(?<!\w)[1-9]\d{5}(?!\w)")
_START = re.compile(
    r"(?:\b(?:H\.?\s?No|Door\s+No|Flat|Plot|House|Shop|Room|SCO|Ward|Near|Opp|Behind|No)\b\.?[ \t]*[\w/-]*"
    r"|#[ \t]*\d[\w/-]*"
    r"|\b[A-Z]-\d+\b"
    r"|\b\d+(?:st|nd|rd|th)?[A-Za-z]?(?:[/-]\d+[A-Za-z]?)*\b)"
)
_CHUNK = re.compile(r"[^,:;|]+")


@lru_cache
def _term_words():
    words = set()
    for term in _load("address_terms.txt"):
        words.update(term.split())
    return frozenset(words)


def _words(chunk):
    return [w.strip(".,;:()'\"") for w in chunk.split()]


def _acceptable(chunk):
    ws = [w for w in _words(chunk) if w]
    if not ws or len(ws) > 8:
        return False
    terms = _term_words()
    return all(w[0].isupper() or any(c.isdigit() for c in w) or w.lower() in terms or w.startswith("#")
               for w in ws)


def _has_term(chunk):
    terms = _term_words()
    return any(w.lower() in terms for w in _words(chunk))


def find_addresses(text):
    out = []
    for pin in _PIN.finditer(text):
        line_start = text.rfind("\n", 0, pin.start()) + 1
        win = max(line_start, pin.start() - 200)
        seg = text[win:pin.start()]
        picked = []                                   # (start, end), right to left
        for m in reversed(list(_CHUNK.finditer(seg))):
            raw = m.group()
            cs = win + m.start() + (len(raw) - len(raw.lstrip()))
            ce = win + m.end() - (len(raw) - len(raw.rstrip()))
            chunk = text[cs:ce]
            if not chunk:
                continue
            if len(picked) >= 6:
                break
            if _acceptable(chunk):
                picked.append((cs, ce))
                continue
            mk = _START.search(chunk)                 # prose before a house marker: cut it off
            if mk and _acceptable(chunk[mk.start():]):
                picked.append((cs + mk.start(), ce))
            break
        picked.reverse()
        begin = next((i for i, (s, e) in enumerate(picked) if _START.match(text[s:e])), None)
        has_start = begin is not None
        if begin is None:
            begin = next((i for i, (s, e) in enumerate(picked) if _has_term(text[s:e])), None)
        if begin is None:
            continue
        sel = picked[begin:]
        has_term = any(_has_term(text[s:e]) for s, e in sel)
        if len(sel) >= 3 or (len(sel) >= 2 and has_start and has_term):
            out.append((sel[0][0], pin.end(), "ADDRESS", 0.7))
    return out


def find(text, use_spacy=False):
    extra = ()
    if use_spacy:
        from maskpipe.detectors import spacy_ner
        extra = spacy_ner.find(text)
    addresses = find_addresses(text)
    persons = [p for p in find_persons(text, extra)
               if not any(p[0] < a[1] and a[0] < p[1] for a in addresses)]
    return persons + addresses

