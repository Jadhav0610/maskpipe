from fastapi.testclient import TestClient

from maskpipe.api import app
from maskpipe.validators.verhoeff import check_digit

client = TestClient(app)
AADHAAR = "23456789012" + check_digit("23456789012")
TEXT = "pan=ABCPE1234F mobile=98450 12345 mail rahul.k@example.com"
RAW = ["ABCPE1234F", "98450 12345", "rahul.k@example.com"]


def test_health_lists_profiles():
    body = client.get("/health").json()
    assert body["status"] == "ok" and "llm_prompt" in body["profiles"]


def test_scan_returns_spans_not_values():
    r = client.post("/scan", json={"text": TEXT})
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 3
    assert {s["type"] for s in body["detections"]} == {"PAN", "PHONE", "EMAIL"}
    for raw in RAW:
        assert raw not in r.text


def test_redact_hides_values():
    r = client.post("/redact", json={"text": TEXT, "profile": "logs"})
    body = r.json()
    assert r.status_code == 200 and not body["blocked"]
    for raw in RAW:
        assert raw not in body["text"]
    assert body["mapping"] is None


def test_reversible_roundtrip():
    r = client.post("/redact", json={"text": TEXT, "reversible": True}).json()
    assert "<PAN_1>" in r["text"] and r["mapping"]["<PAN_1>"] == "ABCPE1234F"
    back = client.post("/restore", json={"text": r["text"], "mapping": r["mapping"]}).json()
    assert back["text"] == TEXT


def test_block_rule_is_reported():
    r = client.post("/redact", json={"text": f"uid {AADHAAR}", "profile": "llm_prompt"}).json()
    assert r["blocked"] is True and AADHAAR not in r["text"]


def test_reversible_still_blocks_aadhaar():
    r = client.post("/redact", json={"text": f"uid {AADHAAR}", "profile": "llm_prompt",
                                     "reversible": True}).json()
    assert r["blocked"] is True and AADHAAR not in r["text"]


def test_unknown_profile_is_404():
    assert client.post("/scan", json={"text": "x", "profile": "nope"}).status_code == 404


def test_oversized_request_is_rejected():
    assert client.post("/scan", json={"text": "a" * 200_001}).status_code == 422


def test_api_audit_has_no_raw_values(tmp_path, monkeypatch):
    db = tmp_path / "api_audit.db"
    monkeypatch.setenv("MASKPIPE_AUDIT_DB", str(db))
    assert client.post("/redact", json={"text": TEXT}).status_code == 200
    blob = db.read_bytes()
    assert b"PAN" in blob
    for raw in RAW:
        assert raw.encode() not in blob