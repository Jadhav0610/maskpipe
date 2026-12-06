from maskpipe.detectors.pattern import detect
from maskpipe.hashing import fingerprint, get_salt
from maskpipe.policy.engine import get_profile
from maskpipe.redact import TokenVault, redact_text, restore
from maskpipe.validators.verhoeff import check_digit

AADHAAR = "23456789012" + check_digit("23456789012")
SAMPLE = (f"Aadhaar {AADHAAR[:4]} {AADHAAR[4:8]} {AADHAAR[8:]}, PAN ABCPE1234F, "
          "mobile 98450 12345, mail rahul.k@example.com")
RAW_VALUES = [f"{AADHAAR[:4]} {AADHAAR[4:8]} {AADHAAR[8:]}", "ABCPE1234F", "98450 12345",
              "rahul.k@example.com"]


def test_logs_profile_leaves_no_raw_value():
    res = redact_text(SAMPLE, get_profile("logs"), get_salt())
    assert not res.blocked
    for raw in RAW_VALUES:
        assert raw not in res.text
    assert len(res.detections) == 4


def test_redacted_output_is_clean_when_rescanned():
    res = redact_text(SAMPLE, get_profile("logs"), get_salt())
    assert detect(res.text, min_conf=0.4) == []


def test_hash_is_stable_and_salt_dependent():
    a = fingerprint(b"salt-1", "PAN", "ABCPE1234F", 10)
    assert a == fingerprint(b"salt-1", "PAN", "abcpe1234f", 10)
    assert a != fingerprint(b"salt-2", "PAN", "ABCPE1234F", 10)


def test_same_value_gets_same_hash_in_output():
    p = get_profile("logs")
    one = redact_text("PAN ABCPE1234F", p, get_salt()).text
    two = redact_text("pan card abcpe1234f", p, get_salt()).text
    assert one.split()[-1] == two.split()[-1]


def test_tokenize_roundtrip():
    p = get_profile("csv_export")
    p = type(p)(p.name, p.min_confidence, p.use_ner, p.use_spacy, "tokenize", {})
    vault = TokenVault()
    text = "Contact Mr Ramesh Gowda on 98450 12345 or 98450 12345 again"
    res = redact_text(text, p, get_salt(), vault=vault)
    assert "Ramesh Gowda" not in res.text and "<PERSON_1>" in res.text
    assert res.text.count("<PHONE_1>") == 2          # same number, same token
    assert restore(res.text, vault.mapping) == text


def test_block_action_flags_the_text():
    res = redact_text(f"uid {AADHAAR} here", get_profile("llm_prompt"), get_salt())
    assert res.blocked
    assert AADHAAR not in res.text