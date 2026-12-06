import re
from dataclasses import dataclass, replace

from maskpipe.detectors import ner
from maskpipe.detectors.context import score
from maskpipe.validators.gstin import is_gstin
from maskpipe.validators.ifsc import is_ifsc
from maskpipe.validators.pan import is_pan
from maskpipe.validators.phone import is_indian_mobile
from maskpipe.validators.upi import has_upi_shape, is_upi
from maskpipe.validators.verhoeff import is_aadhaar


@dataclass(frozen=True)
class Detection:
    start: int
    end: int
    type: str
    confidence: float = 1.0


# A number touching letters is an identifier, not PII. Aadhaar tolerates sloppy
# separators (space, dash, dot, double space); PAN is matched case-insensitively.
RULES = [
    ("GSTIN", r"(?<![A-Za-z0-9])\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z](?![A-Za-z0-9])", is_gstin),
    ("PAN", r"(?i:(?<![A-Za-z0-9])[A-Z]{5}\d{4}[A-Z](?![A-Za-z0-9]))", is_pan),
    ("IFSC", r"(?<![A-Za-z0-9])[A-Z]{4}0[A-Z0-9]{6}(?![A-Za-z0-9])", is_ifsc),
    ("AADHAAR", r"(?<![A-Za-z0-9])[2-9]\d{3}[ .\-]{0,2}\d{4}[ .\-]{0,2}\d{4}(?![A-Za-z0-9])", is_aadhaar),
    ("EMAIL", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", None),
    ("UPI", r"[\w.\-]{2,}@[A-Za-z]{2,}(?![\w.])", is_upi),
    ("PHONE", r"(?<![A-Za-z0-9])(?:\+?91[ -]?|0)?[6-9]\d{4}[ -]?\d{5}(?![A-Za-z0-9])", is_indian_mobile),
]
_COMPILED = [(t, re.compile(p), v) for t, p, v in RULES]

def detect(text, validate=True, use_context=True, min_conf=0.5, use_ner=False, use_spacy=False):
    """Find PII spans.

    validate    checksum / structure validators (Verhoeff, PAN holder type, GSTIN check char...)
    use_context keyword-window confidence scoring; matches below min_conf are dropped
    use_ner     gazetteer + cue based PERSON and ADDRESS detection
    use_spacy   also take PERSON spans from spaCy's pretrained model (needs en_core_web_sm)
    """
    cands = []
    for etype, rx, validator in _COMPILED:
        if etype == "UPI" and use_context:
            validator = has_upi_shape        # unknown handles are judged by context instead
        for m in rx.finditer(text):
            if validate and validator and not validator(m.group(0)):
                continue
            cands.append(Detection(m.start(), m.end(), etype))
    if use_context:
        cands = [replace(d, confidence=score(text, d)) for d in cands]
        cands = [d for d in cands if d.confidence >= min_conf]
    if use_ner or use_spacy:
        ner_found = [Detection(s, e, t, c) for s, e, t, c in ner.find(text, use_spacy=use_spacy)
                     if c >= min_conf]
        # NER spans are weaker than validated patterns: drop any that overlap one
        cands += [n for n in ner_found
                  if not any(n.start < p.end and p.start < n.end for p in cands)]
    cands.sort(key=lambda d: (d.start, -(d.end - d.start)))
    out, last_end = [], -1
    for d in cands:
        if d.start >= last_end:
            out.append(d)
            last_end = d.end
    return out