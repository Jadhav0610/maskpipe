"""Salted fingerprints of detected values. Raw PII never goes into logs or the audit DB."""
import contextlib
import hashlib
import hmac
import os
import re
import secrets
from pathlib import Path

ENV_VAR = "MASKPIPE_SALT"


def get_salt() -> bytes:
    """Secret salt: env var MASKPIPE_SALT, else a random per-user file (created once)."""
    env = os.environ.get(ENV_VAR)
    if env:
        return env.encode("utf-8")
    path = Path.home() / ".maskpipe" / "salt"
    if path.exists():
        return path.read_text(encoding="utf-8").strip().encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    salt = secrets.token_hex(32)
    path.write_text(salt, encoding="utf-8")
    with contextlib.suppress(OSError):
        path.chmod(0o600)
    return salt.encode("utf-8")


def normalize(etype: str, value: str) -> str:
    """Canonical form so spaced and unspaced versions of one number get the same fingerprint."""
    if etype in {"AADHAAR", "PHONE"}:
        digits = re.sub(r"\D", "", value)
        return digits[-10:] if etype == "PHONE" else digits
    if etype in {"PAN", "GSTIN", "IFSC"}:
        return value.strip().upper()
    if etype in {"EMAIL", "UPI"}:
        return value.strip().lower()
    return " ".join(value.split()).lower()


def fingerprint(salt: bytes, etype: str, value: str, length: int | None = None) -> str:
    digest = hmac.new(salt, f"{etype}:{normalize(etype, value)}".encode(), hashlib.sha256).hexdigest()
    return digest[:length] if length else digest