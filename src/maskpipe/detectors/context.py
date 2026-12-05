import re

BASE = {"GSTIN": 0.95, "EMAIL": 0.9, "UPI": 0.8, "PAN": 0.7,
        "AADHAAR": 0.6, "IFSC": 0.6, "PHONE": 0.5}

POSITIVE = {
    "AADHAAR": ["aadhaar", "aadhar", "adhaar", "uidai", "uid", "आधार"],
    "PAN": ["pan", "pan card", "permanent account", "पैन"],
    "GSTIN": ["gstin", "gst"],
    "IFSC": ["ifsc", "bank", "branch"],
    "PHONE": ["phone", "mobile", "mob", "call", "whatsapp", "contact", "number", "फोन", "मोबाइल"],
    "UPI": ["upi", "pay", "vpa"],
    "EMAIL": ["email", "mail"],
}
NEGATIVE = ["order", "ord", "txn", "transaction", "ref", "reference", "invoice",
            "tracking", "awb", "sku", "utr", "receipt", "serial", "ext"]


def _rx(words):
    parts = [rf"\b{re.escape(w)}\b" if w.isascii() else re.escape(w) for w in words]
    return re.compile("|".join(parts), re.IGNORECASE)


_POS = {k: _rx(v) for k, v in POSITIVE.items()}
_NEG = _rx(NEGATIVE)


def score(text, det, window=40, pos_boost=0.3, neg_penalty=0.4):
    left = text[max(0, det.start - window):det.start]
    right = text[det.end:det.end + 15]
    s = BASE[det.type]
    if _POS[det.type].search(left + " " + right):
        s += pos_boost
    if _NEG.search(left):
        s -= neg_penalty
    return max(0.0, min(1.0, s))