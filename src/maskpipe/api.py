"""HTTP service: /scan, /redact, /restore.

Request bodies are never logged or stored. The only thing returned from your text is
what you asked for: spans (type, position, confidence) or the redacted text.
Environment: MASKPIPE_SALT (secret), MASKPIPE_POLICY (custom policy YAML),
MASKPIPE_AUDIT_DB (write an audit trail), MASKPIPE_MAX_CHARS (request size limit).
"""
import dataclasses
import os
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from maskpipe.audit.trail import AuditTrail
from maskpipe.hashing import get_salt
from maskpipe.redact import TokenVault, redact_text, restore, scan_text

MAX_CHARS = int(os.environ.get("MASKPIPE_MAX_CHARS", "200000"))

app = FastAPI(
    title="maskpipe",
    version="0.1.0",
    description="Detect and redact Indian personal data. Helps minimise exposure; "
                "it does not make a system compliant with any law.",
)

@app.get("/", include_in_schema=False)
def root():
    return {"name": "maskpipe", "docs": "/docs", "health": "/health"}


@lru_cache
def _policy():
    from maskpipe.policy.engine import load_policy
    return load_policy(os.environ.get("MASKPIPE_POLICY") or None)


def _profile(name: str):
    profiles = _policy()
    if name not in profiles:
        raise HTTPException(404, f"unknown profile {name!r}; available: {', '.join(sorted(profiles))}")
    return profiles[name]


class ScanRequest(BaseModel):
    text: str = Field(max_length=MAX_CHARS)
    profile: str = "logs"


class RedactRequest(ScanRequest):
    reversible: bool = Field(
        False, description="Replace values with <TYPE_n> tokens and return the mapping "
                           "(original values) so the caller can restore them later.")


class RestoreRequest(BaseModel):
    text: str = Field(max_length=MAX_CHARS)
    mapping: dict[str, str]


class Span(BaseModel):
    type: str
    start: int
    end: int
    confidence: float
    action: str | None = None


class ScanResponse(BaseModel):
    profile: str
    count: int
    detections: list[Span]


class RedactResponse(BaseModel):
    profile: str
    text: str
    blocked: bool
    count: int
    detections: list[Span]
    mapping: dict[str, str] | None = None


class RestoreResponse(BaseModel):
    text: str


@app.get("/health")
def health():
    return {"status": "ok", "profiles": sorted(_policy())}


@app.get("/profiles")
def profiles():
    return {name: {"min_confidence": p.min_confidence, "use_spacy": p.use_spacy,
                   "default_action": p.default_action, "overrides": p.actions}
            for name, p in _policy().items()}


@app.post("/scan", response_model=ScanResponse)
def scan(req: ScanRequest):
    prof = _profile(req.profile)
    spans = [Span(type=d.type, start=d.start, end=d.end, confidence=round(d.confidence, 3),
                  action=prof.action_for(d.type)) for d in scan_text(req.text, prof)]
    return ScanResponse(profile=prof.name, count=len(spans), detections=spans)


@app.post("/redact", response_model=RedactResponse)
def redact(req: RedactRequest):
    prof = _profile(req.profile)
    if req.reversible:      # tokenize everything except what the policy blocks outright
        prof = dataclasses.replace(
            prof, default_action="tokenize",
            actions={k: v for k, v in prof.actions.items() if v == "block"})
    vault = TokenVault()
    audit_path = os.environ.get("MASKPIPE_AUDIT_DB")
    if audit_path:
        with AuditTrail(audit_path) as trail:
            res = redact_text(req.text, prof, get_salt(), vault=vault, audit=trail, source="api")
    else:
        res = redact_text(req.text, prof, get_salt(), vault=vault)
    spans = [Span(type=d.type, start=d.start, end=d.end, confidence=round(d.confidence, 3), action=a)
             for d, a in zip(res.detections, res.actions, strict=True)]
    return RedactResponse(profile=prof.name, text=res.text, blocked=res.blocked, count=len(spans),
                          detections=spans, mapping=vault.mapping if req.reversible else None)


@app.post("/restore", response_model=RestoreResponse)
def restore_text(req: RestoreRequest):
    return RestoreResponse(text=restore(req.text, req.mapping))


