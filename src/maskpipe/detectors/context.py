import re

from maskpipe.validators.upi import KNOWN_HANDLES, handle_of

# Prior confidence for a validated match with no surrounding evidence.
BASE = {"GSTIN": 0.95, "EMAIL": 0.9, "UPI": 0.8, "PAN": 0.7,
        "AADHAAR": 0.6, "IFSC": 0.6, "PHONE": 0.4}
UNKNOWN_UPI_BASE = 0.4      # shape is right but handle not in KNOWN_HANDLES
FORMAT_BONUS = 0.2          # phone written like a phone: +91 / 0 prefix or a separator

POSITIVE = {
    "AADHAAR": ["aadhaar", "aadhar", "adhaar", "uidai", "uid", "आधार"],
    "PAN": ["pan", "pan card", "permanent account", "पैन"],
    "GSTIN": ["gstin", "gst"],
    "IFSC": ["ifsc", "bank", "branch"],
    "PHONE": ["phone", "mobile", "mob", "call", "whatsapp", "contact", "number", "ph",
              "cell", "tel", "फोन", "मोबाइल"],
    "UPI": ["upi", "pay", "paid", "vpa", "refund", "send", "sent"],
    "EMAIL": ["email", "mail"],
}
NEGATIVE = [
    "order", "ord", "txn", "transaction", "ref", "reference", "invoice", "tracking",
    "awb", "sku", "utr", "receipt", "serial", "ext",
    "dispatch", "consignment", "parcel", "shipment", "docket", "challan", "booking",
    "token", "voucher", "coupon", "batch", "part", "model", "product", "item",
    "bytes", "total", "amount", "balance", "points", "qty", "quantity", "count", "size",
]


def _rx(words):
    # Not \b: underscores must count as separators so user_mobile / aadhaar_no match.
    parts = [rf"(?<![A-Za-z0-9]){re.escape(w)}(?![A-Za-z0-9])" if w.isascii() else re.escape(w)
             for w in words]
    return re.compile("|".join(parts), re.IGNORECASE)


_POS = {k: _rx(v) for k, v in POSITIVE.items()}
_NEG = _rx(NEGATIVE)


def score(text, det, window=40, pos_boost=0.3, neg_penalty=0.4):
    """Confidence in [0, 1] for a pattern match, from its surrounding words."""
    value = text[det.start:det.end]
    left = text[max(0, det.start - window):det.start]
    right = text[det.end:det.end + 15]
    s = BASE[det.type]
    if det.type == "UPI" and handle_of(value) not in KNOWN_HANDLES:
        s = UNKNOWN_UPI_BASE
    if det.type == "PHONE" and (value.startswith(("+", "0")) or " " in value or "-" in value):
        s += FORMAT_BONUS
    if _POS[det.type].search(left + " " + right):
        s += pos_boost
    if _NEG.search(left):
        s -= neg_penalty
    return max(0.0, min(1.0, s))