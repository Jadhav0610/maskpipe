import re

_IFSC = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")

def is_ifsc(s: str) -> bool:
    return bool(_IFSC.match(s.strip().upper()))