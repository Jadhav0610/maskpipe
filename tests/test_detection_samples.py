import pytest

from maskpipe.detectors.pattern import detect


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Email: alex@example.com", "EMAIL"),
        ("Phone: 9876543210", "PHONE"),
        ("PAN: ABCDE1234F", "PAN"),
        ("IFSC: SBIN0001234", "IFSC"),
        ("Aadhaar: 234567890123", "AADHAAR"),
    ],
)
def test_pii_detection(text, expected):
    results = detect(text, use_context=False)
    assert any(item.type == expected for item in results)