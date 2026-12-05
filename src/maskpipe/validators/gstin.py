import re

from .pan import is_pan

_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_SHAPE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")

def check_char(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14):
        v = _CHARS.index(ch) * (1 if i % 2 == 0 else 2)
        total += v // 36 + v % 36
    return _CHARS[(36 - total % 36) % 36]

def is_gstin(s: str) -> bool:
    s = s.strip().upper()
    if not _SHAPE.match(s):
        return False
    if not (1 <= int(s[:2]) <= 99) or not is_pan(s[2:12]):
        return False
    return check_char(s[:14]) == s[14]