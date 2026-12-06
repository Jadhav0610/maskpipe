"""SQLite audit trail. Stores what was found and what was done, never the value itself."""
import sqlite3
from datetime import UTC, datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS detections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    source TEXT NOT NULL,
    profile TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    line_no INTEGER,
    start_offset INTEGER NOT NULL,
    end_offset INTEGER NOT NULL,
    confidence REAL NOT NULL,
    action TEXT NOT NULL,
    value_hash TEXT NOT NULL
)
"""


class AuditTrail:
    def __init__(self, path):
        self.path = str(path)
        self.conn = sqlite3.connect(self.path)
        self.conn.execute(SCHEMA)
        self.conn.commit()

    def record(self, source, profile, detection, action, value_hash, line_no=None):
        self.conn.execute(
            "INSERT INTO detections (ts, source, profile, entity_type, line_no, start_offset,"
            " end_offset, confidence, action, value_hash) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (datetime.now(UTC).isoformat(), str(source), profile, detection.type, line_no,
             detection.start, detection.end, float(detection.confidence), action, value_hash),
        )

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM detections").fetchone()[0]

    def close(self):
        self.conn.commit()
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()