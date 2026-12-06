from maskpipe.detectors import ner
from maskpipe.detectors.pattern import detect
from maskpipe.validators.verhoeff import check_digit


def _aadhaar(prefix="23456789012"):
    return prefix + check_digit(prefix)


def types(text, **kw):
    return {d.type for d in detect(text, **kw)}


def test_aadhaar_sloppy_separators():
    n = _aadhaar()
    assert "AADHAAR" in types(f"Aadhaar: {n[:4]}  {n[4:8]} {n[8:]}")
    assert "AADHAAR" in types(f"Aadhaar number {n[:4]}.{n[4:8]}.{n[8:]}")


def test_pan_lowercase():
    assert "PAN" in types("pan no abcpe1234f")


def test_unknown_upi_handle_needs_context():
    assert "UPI" not in types("ssh deploy@zzbank")
    assert "UPI" in types("please pay via kavya.rao@zzbank today")


def test_known_upi_handle_still_works():
    assert "UPI" in types("Refund will be credited to someone@ybl")


def test_dispatch_code_is_not_aadhaar():
    assert "AADHAAR" not in types(f"Dispatch code {_aadhaar()} generated")
    assert "AADHAAR" not in types(f"Consignment no. {_aadhaar()} booked")


def test_snake_case_keys_count_as_context():
    assert "PHONE" in types("user_mobile=9876543210")


def test_plain_ten_digits_need_context():
    assert "PHONE" not in types("Total bytes transferred: 9123456780")
    assert "PHONE" in types("Mobile: 9123456780")


def test_address_needs_pin_and_structure():
    t = "Flat 302, Sai Krupa Apartments, Kothrud, Pune 411038"
    found = [(s, e) for s, e, ty, _ in ner.find(t) if ty == "ADDRESS"]
    assert found == [(0, len(t))]
    assert not [x for x in ner.find("the dashboard layout was updated after feedback")
                if x[2] == "ADDRESS"]
    assert not [x for x in ner.find("Deliver to Dharwad 580001") if x[2] == "ADDRESS"]


def test_person_span_excludes_honorific():
    t = "Shri Basavaraj Patil lives here"
    spans = [t[s:e] for s, e, ty, _ in ner.find(t) if ty == "PERSON"]
    assert spans == ["Basavaraj Patil"]


def test_person_from_cue_without_gazetteer():
    t = "Dear Xylophon Qwerty, your policy is active"
    assert [t[s:e] for s, e, ty, _ in ner.find(t) if ty == "PERSON"] == ["Xylophon Qwerty"]

def test_spacy_optional_person_source():
    import pytest

    pytest.importorskip("spacy")
    from maskpipe.detectors import spacy_ner

    if spacy_ner._nlp() is None:
        pytest.skip("en_core_web_sm not installed")
    t = "Zubair Lone met Gurmeet Arora in Mysuru."
    assert any(t[s:e] == "Zubair Lone" for s, e, _, _ in spacy_ner.find(t))