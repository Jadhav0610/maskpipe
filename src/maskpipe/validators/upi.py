import re

_UPI = re.compile(r"^[a-zA-Z0-9._-]{2,256}@([a-zA-Z]{2,64})$")

# Common UPI handles. Verify against NPCI's published list and extend as needed.
# Handles not listed here are still accepted when the surrounding text mentions UPI/pay.
KNOWN_HANDLES = {
    "upi", "ybl", "ibl", "axl", "paytm", "oksbi", "okhdfcbank", "okicici", "okaxis",
    "apl", "sbi", "hdfcbank", "icici", "axisbank", "kotak", "yesbank", "pnb",
    "barodampay", "freecharge", "ikwik", "airtel", "postbank", "aubank", "idfcbank",
    "indus", "rbl", "federal", "fbl", "cnrb", "boi", "unionbank", "ptsbi", "pthdfc",
    "ptyes", "ptaxis", "jupiteraxis", "okbizaxis", "jio", "dbs", "sc", "hsbc",
}


def has_upi_shape(s: str) -> bool:
    return bool(_UPI.match(s.strip()))


def handle_of(s: str) -> str:
    return s.rsplit("@", 1)[-1].lower()


def is_upi(s: str) -> bool:
    """Strict check: valid shape AND a known handle."""
    return has_upi_shape(s) and handle_of(s) in KNOWN_HANDLES