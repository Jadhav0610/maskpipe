from maskpipe.validators.verhoeff import check_digit, is_aadhaar, is_valid


def test_roundtrip():
    payload = "23456789012"
    full = payload + check_digit(payload)
    assert is_valid(full)
    assert is_aadhaar(full)

def test_single_digit_change_fails():
    payload = "23456789012"
    full = payload + check_digit(payload)
    bad = full[:-1] + str((int(full[-1]) + 1) % 10)
    assert not is_valid(bad)

def test_leading_digit_rule():
    # Aadhaar cannot start with 0 or 1
    payload = "01234567890"
    assert not is_aadhaar(payload + check_digit(payload))

def test_formatting_variants():
    payload = "23456789012"
    full = payload + check_digit(payload)
    spaced = f"{full[:4]} {full[4:8]} {full[8:]}"
    assert is_aadhaar(spaced)