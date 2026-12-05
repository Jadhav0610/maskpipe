from maskpipe.detectors.pattern import detect


def test_valid_aadhaar_detected_and_random_12_digit_not():
    assert any(d.type == "AADHAAR" for d in detect("id 2345 6789 0124 ok"))
    assert not any(d.type == "AADHAAR" for d in detect("ref 123456789012"))