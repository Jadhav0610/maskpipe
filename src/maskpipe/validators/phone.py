import re

_MOBILE = re.compile(r"^(?:\+?91[\s-]?|0)?([6-9][0-9]{4}[\s-]?[0-9]{5})$")

def is_indian_mobile(s: str) -> bool:
    return bool(_MOBILE.match(s.strip()))