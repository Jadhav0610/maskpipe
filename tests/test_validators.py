from maskpipe.validators.gstin import check_char, is_gstin
from maskpipe.validators.ifsc import is_ifsc
from maskpipe.validators.pan import is_pan
from maskpipe.validators.phone import is_indian_mobile
from maskpipe.validators.upi import is_upi


def test_pan():
    assert is_pan("ABCPE1234F")
    assert not is_pan("ABCZE1234F")   # invalid holder type
    assert not is_pan("ABCPE12345")

def test_gstin_roundtrip():
    body = "29ABCPE1234F1Z"          # synthetic
    assert is_gstin(body + check_char(body))
    bad = body + ("0" if check_char(body) != "0" else "1")
    assert not is_gstin(bad)

def test_ifsc():
    assert is_ifsc("ABCD0123456")
    assert not is_ifsc("ABCD1123456")

def test_phone():
    assert is_indian_mobile("+91 98765 43210")
    assert is_indian_mobile("9876543210")
    assert not is_indian_mobile("5876543210")   # must start 6-9
    assert not is_indian_mobile("12345")

def test_upi():
    assert is_upi("someone@ybl")
    assert not is_upi("someone@gmail")           # that's an email