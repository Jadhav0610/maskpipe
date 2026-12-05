import re

_PAN = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
# 4th character = holder type
_HOLDER_TYPES = set("PCHABGJLFT")

def is_pan(s: str) -> bool:
    s = s.strip().upper()
    return bool(_PAN.match(s)) and s[3] in _HOLDER_TYPES