import sqlite3

from maskpipe.audit.trail import AuditTrail
from maskpipe.hashing import get_salt
from maskpipe.policy.engine import get_profile
from maskpipe.redact import redact_text

TEXT = "PAN ABCPE1234F mobile 98450 12345 mail rahul.k@example.com Mr Ramesh Gowda"
RAW = ["ABCPE1234F", "98450 12345", "9845012345", "rahul.k@example.com", "Ramesh Gowda", "Ramesh"]


def test_audit_never_contains_raw_values(tmp_path):
    db = tmp_path / "audit.db"
    with AuditTrail(db) as trail:
        redact_text(TEXT, get_profile("logs"), get_salt(), audit=trail, source="demo.log", line_no=7)
    blob = db.read_bytes()
    for raw in RAW:
        assert raw.encode() not in blob, f"raw value leaked into audit DB: {raw}"


def test_audit_rows_have_expected_fields(tmp_path):
    db = tmp_path / "audit.db"
    with AuditTrail(db) as trail:
        redact_text(TEXT, get_profile("logs"), get_salt(), audit=trail, source="demo.log", line_no=7)
    rows = sqlite3.connect(db).execute(
        "SELECT entity_type, action, line_no, confidence, length(value_hash) FROM detections").fetchall()
    assert {r[0] for r in rows} >= {"PAN", "PHONE", "EMAIL", "PERSON"}
    assert all(r[2] == 7 and r[3] > 0 and r[4] == 64 for r in rows)
    assert {r[1] for r in rows} <= {"mask", "hash"}