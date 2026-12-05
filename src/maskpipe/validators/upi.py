import re

_UPI = re.compile(r"^[a-zA-Z0-9._-]{2,256}@([a-zA-Z]{2,64})$")
# Extend from public NPCI handle lists. Without this list, every email matches.
KNOWN_HANDLES = {"upi", "ybl", "ibl", "axl", "paytm", "oksbi", "okhdfcbank",
                 "okicici", "okaxis", "apl", "sbi", "hdfcbank", "icici"}

def is_upi(s: str) -> bool:
    m = _UPI.match(s.strip())
    return bool(m) and m.group(1).lower() in KNOWN_HANDLES