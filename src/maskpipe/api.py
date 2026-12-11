
"""FastAPI endpoints for Maskpipe PII detection and redaction."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from maskpipe.hashing import get_salt
from maskpipe.policy.engine import get_profile
from maskpipe.redact import TokenVault, redact_text, scan_text


app = FastAPI(
    title="Maskpipe API",
    description="PII detection and redaction API",
    version="1.0.0",
)


class TextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=100_000)
    profile: str = "logs"


def load_profile(profile_name: str):
    """Load a policy profile or return a clear API error."""
    try:
        return get_profile(profile_name)
    except (KeyError, ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def detection_to_dict(detection):
    """Convert a Detection object into JSON-friendly data."""
    return {
        "type": detection.type,
        "start": detection.start,
        "end": detection.end,
        "confidence": round(detection.confidence, 3),
    }


@app.get("/health")
def health():
    """Check whether the API is running."""
    return {"status": "healthy", "service": "maskpipe"}


@app.post("/scan")
def scan(request: TextRequest):
    """Detect PII without changing the original text."""
    profile = load_profile(request.profile)
    detections = scan_text(request.text, profile)

    return {
        "profile": profile.name,
        "total_detections": len(detections),
        "detections": [
            detection_to_dict(detection)
            for detection in detections
        ],
    }


@app.post("/redact")
def redact(request: TextRequest):
    """Apply the selected policy profile to the supplied text."""
    profile = load_profile(request.profile)

    result = redact_text(
        request.text,
        profile,
        get_salt(),
        vault=TokenVault(),
        source="api",
    )

    response = {
        "profile": profile.name,
        "total_detections": len(result.detections),
        "detections": [
            detection_to_dict(detection)
            for detection in result.detections
        ],
        "actions": result.actions,
        "blocked": result.blocked,
    }

    # Never return text for a request containing a blocked entity.
    if result.blocked:
        response["text"] = None
        response["message"] = "Request blocked by the selected security policy."
        return response

    response["text"] = result.text
    return response
