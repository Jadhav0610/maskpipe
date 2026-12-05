"""Synthetic corpus generator. Every identifier here is synthetic, not real."""
import argparse
import json
import random
import re
import string
from collections import Counter
from pathlib import Path

from faker import Faker

from maskpipe.validators.gstin import check_char
from maskpipe.validators.upi import KNOWN_HANDLES
from maskpipe.validators.verhoeff import check_digit, is_valid

fake = Faker("en_IN")
STATE_CODES = [f"{i:02d}" for i in range(1, 38)]
UP = string.ascii_uppercase
DIG = string.digits


def digits(rng, n):
    return "".join(rng.choice(DIG) for _ in range(n))


# ---------- positive entities ----------
def gen_aadhaar(rng):
    payload = rng.choice("23456789") + digits(rng, 10)
    full = payload + check_digit(payload)
    style = rng.choice(["plain", "space", "dash"])
    if style == "plain":
        return full
    sep = " " if style == "space" else "-"
    return sep.join([full[:4], full[4:8], full[8:]])


def gen_pan_str(rng):
    return ("".join(rng.choice(UP) for _ in range(3)) + rng.choice("PCHABGJLFT")
            + rng.choice(UP) + digits(rng, 4) + rng.choice(UP))


def gen_gstin(rng):
    body = rng.choice(STATE_CODES) + gen_pan_str(rng) + rng.choice("123456789") + "Z"
    return body + check_char(body)


def gen_ifsc(rng):
    return ("".join(rng.choice(UP) for _ in range(4)) + "0"
            + "".join(rng.choice(UP + DIG) for _ in range(6)))


def gen_phone(rng):
    core = rng.choice("6789") + digits(rng, 9)
    return rng.choice([core, f"{core[:5]} {core[5:]}", f"+91 {core[:5]} {core[5:]}",
                       f"+91-{core}", f"0{core}"])


def gen_upi(rng):
    name = rng.choice([fake.first_name().lower(), fake.user_name()])
    return f"{name}@{rng.choice(sorted(KNOWN_HANDLES))}"


GEN = {
    "AADHAAR": gen_aadhaar,
    "PAN": gen_pan_str,
    "GSTIN": gen_gstin,
    "IFSC": gen_ifsc,
    "PHONE": gen_phone,
    "UPI": gen_upi,
    "EMAIL": lambda rng: fake.email(),
    "PERSON": lambda rng: fake.name(),
    "ADDRESS": lambda rng: fake.address().replace("\n", ", "),
}


# ---------- hard negatives (no label) ----------
def neg_num12(rng):
    while True:
        n = digits(rng, 12)
        if not is_valid(n):
            return n

def neg_valid12(rng):          # 12 digits that DO pass Verhoeff
    payload = rng.choice("23456789") + digits(rng, 10)
    return payload + check_digit(payload)


GEN.update({
    "NEG_ORDER": lambda rng: f"ORD{digits(rng, 10)}",
    "NEG_TXN": lambda rng: f"TXN{digits(rng, 12)}",
    "NEG_SKU": lambda rng: f"SKU-{rng.choice(UP)}{rng.choice(UP)}-{digits(rng, 5)}",
    "NEG_PIN": lambda rng: rng.choice("123456789") + digits(rng, 5),
    "NEG_PHONELIKE": lambda rng: rng.choice("12345") + digits(rng, 9),
    "NEG_NUM12": neg_num12,   # 12 digits, fails Verhoeff (e.g. UPI ref no.)
    "NEG_VALID12": neg_valid12,
    "NEG_PH10": lambda rng: rng.choice("6789") + digits(rng, 9),
})

# ---------- DEV templates (the gold set must NOT reuse these) ----------
TEMPLATES = {
    "log": [
        "2026-11-02 10:14:22 INFO kyc submitted aadhaar=<<AADHAAR>> pan=<<PAN>>",
        'ts=2026-11-02T10:15:01Z level=warn msg="payment failed" upi=<<UPI>> phone=<<PHONE>>',
        '{"event":"signup","email":"<<EMAIL>>","mobile":"<<PHONE>>"}',
        "ERROR gst lookup failed gstin=<<GSTIN>> ifsc=<<IFSC>>",
        "INFO user <<PERSON>> updated address to <<ADDRESS>>",
    ],
    "csv": [
        "<<PERSON>>,<<EMAIL>>,<<PHONE>>,<<AADHAAR>>",
        "<<PERSON>>,<<PAN>>,<<IFSC>>,<<UPI>>",
        "<<GSTIN>>,<<PERSON>>,<<ADDRESS>>",
    ],
    "chat": [
        "Hi, this is <<PERSON>>. My number is <<PHONE>>, please call back.",
        "Please verify my PAN <<PAN>> and Aadhaar <<AADHAAR>>.",
        "Send the refund to <<UPI>> or account IFSC <<IFSC>>.",
    ],
    "email": [
        "Dear <<PERSON>>,\nYour GSTIN <<GSTIN>> is registered. Contact <<EMAIL>>.",
        "Regards,\n<<PERSON>>\n<<ADDRESS>>\nPh: <<PHONE>>",
    ],
    "hinglish": [
        "mera aadhaar number hai <<AADHAAR>>, please update kar do",
        "mujhe <<UPI>> pe payment bhej do bhai",
        "meri PAN <<PAN>> hai, call karo <<PHONE>> par",
        "<<PERSON>> ka address hai <<ADDRESS>>, delivery kal tak karna",
    ],
    "negative": [
        "Order <<NEG_ORDER>> shipped, delivery PIN <<NEG_PIN>>",
        "Payment ok. UPI Ref No <<NEG_NUM12>> txn <<NEG_TXN>>",
        "Product <<NEG_SKU>> qty 3, support line ext <<NEG_PHONELIKE>>",
        "invoice id <<NEG_NUM12>> total 4500",
        "tracking number <<NEG_NUM12>> for <<NEG_ORDER>>",
        "Invoice no <<NEG_VALID12>> generated for the customer",
        "AWB <<NEG_VALID12>> picked up from warehouse",
        "Order ref <<NEG_PH10>> confirmed",
        "txn id <<NEG_PH10>> settled",
    ],
}
OCR_SOURCES = ["chat", "email", "log"]
PH = re.compile(r"<<([A-Z0-9_]+)>>")
OCR_MAP = {"o": "0", "l": "1", "i": "l", "e": "c", "a": "o", "s": "5"}


def ocr_noise(seg, rng, p=0.08):
    return "".join(OCR_MAP[c] if c in OCR_MAP and rng.random() < p else c for c in seg)


def render(template, rng, noisy=False):
    parts, ents, cursor, length = [], [], 0, 0
    for m in PH.finditer(template):
        lit = template[cursor:m.start()]
        lit = ocr_noise(lit, rng) if noisy else lit
        parts.append(lit)
        length += len(lit)
        etype = m.group(1)
        val = GEN[etype](rng)
        if not etype.startswith("NEG_"):
            ents.append({"start": length, "end": length + len(val),
                         "type": etype, "text": val})
        parts.append(val)
        length += len(val)
        cursor = m.end()
    tail = template[cursor:]
    parts.append(ocr_noise(tail, rng) if noisy else tail)
    return "".join(parts), ents


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data/synthetic/dev.jsonl")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    Faker.seed(a.seed)
    cats = ["log", "csv", "chat", "email", "hinglish", "negative", "ocr"]
    weights = [2, 1, 2, 1, 2, 3, 1]
    counts, rows = Counter(), []
    for i in range(a.n):
        cat = rng.choices(cats, weights)[0]
        src = rng.choice(OCR_SOURCES) if cat == "ocr" else cat
        text, ents = render(rng.choice(TEMPLATES[src]), rng, noisy=(cat == "ocr"))
        rows.append({"id": i, "category": cat, "text": text, "entities": ents})
        counts.update(e["type"] for e in ents)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(f"wrote {len(rows)} rows to {a.out}")
    print(dict(counts))

