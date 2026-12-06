"""Optional PERSON detection with a pretrained spaCy model (en_core_web_sm).

Used as an extra candidate source next to the rule-based detector. If spaCy or the
model is not installed, this module quietly returns nothing.
"""
from functools import lru_cache

from maskpipe.detectors.ner import NOT_NAMES, _clean_span

CONF = 0.6


@lru_cache
def _nlp():
    try:
        import spacy
        return spacy.load("en_core_web_sm", disable=["lemmatizer", "tagger", "parser", "attribute_ruler"])
    except (ImportError, OSError):
        return None


def find(text):
    nlp = _nlp()
    if nlp is None:
        return []
    out = []
    for ent in nlp(text).ents:
        if ent.label_ != "PERSON":
            continue
        cleaned = _clean_span(text, ent.start_char, ent.end_char)
        if cleaned and cleaned[2][0] not in NOT_NAMES:
            out.append((cleaned[0], cleaned[1], "PERSON", CONF))
    return out