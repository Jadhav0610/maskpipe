"""Apply a policy profile to text: detect, decide an action per span, rewrite."""
from dataclasses import dataclass, field

from maskpipe.detectors.pattern import Detection, detect
from maskpipe.hashing import fingerprint, normalize


class TokenVault:
    """Reversible tokens: <PERSON_1>. Keep one vault per conversation so numbering is stable.

    The mapping holds the ORIGINAL values. Treat it as sensitive and never write it to logs.
    """

    def __init__(self):
        self._by_value = {}
        self._counters = {}
        self.mapping = {}

    def token_for(self, etype: str, value: str) -> str:
        key = (etype, normalize(etype, value))
        if key not in self._by_value:
            n = self._counters.get(etype, 0) + 1
            self._counters[etype] = n
            token = f"<{etype}_{n}>"
            self._by_value[key] = token
            self.mapping[token] = value
        return self._by_value[key]


@dataclass
class RedactResult:
    text: str
    detections: list = field(default_factory=list)
    actions: list = field(default_factory=list)
    blocked: bool = False


def restore(text: str, mapping: dict) -> str:
    """Put original values back into model output. Tokens a model rewrote stay as they are."""
    for token, original in mapping.items():
        text = text.replace(token, original)
    return text


def scan_text(text: str, profile) -> list:
    return detect(text, min_conf=profile.min_confidence, use_ner=profile.use_ner,
                  use_spacy=profile.use_spacy)


def _replacement(action, det, value, salt, vault):
    if action == "mask":
        return f"[{det.type}]"
    if action == "hash":
        # leading 'h' keeps hex digits from looking like a number if the output is rescanned
        return f"<{det.type}:h{fingerprint(salt, det.type, value, 10)}>"
    if action == "tokenize":
        return vault.token_for(det.type, value)
    return f"[BLOCKED:{det.type}]"


def redact_text(text, profile, salt, *, vault=None, audit=None, source="-", line_no=None):
    vault = vault if vault is not None else TokenVault()
    detections = scan_text(text, profile)
    out, last, actions, blocked = [], 0, [], False
    for det in detections:
        value = text[det.start:det.end]
        action = profile.action_for(det.type)
        blocked = blocked or action == "block"
        out.append(text[last:det.start])
        out.append(_replacement(action, det, value, salt, vault))
        last = det.end
        actions.append(action)
        if audit is not None:
            audit.record(source, profile.name, det, action,
                         fingerprint(salt, det.type, value), line_no)
    out.append(text[last:])
    return RedactResult("".join(out), detections, actions, blocked)


__all__ = ["Detection", "RedactResult", "TokenVault", "redact_text", "restore", "scan_text"]