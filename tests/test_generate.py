import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import generate_data as g

from maskpipe.validators.gstin import is_gstin
from maskpipe.validators.pan import is_pan
from maskpipe.validators.verhoeff import is_aadhaar


def test_positives_are_valid():
    rng = random.Random(1)
    for _ in range(300):
        assert is_aadhaar(g.gen_aadhaar(rng))
        assert is_pan(g.gen_pan_str(rng))
        assert is_gstin(g.gen_gstin(rng))


def test_negative_12digit_never_valid():
    rng = random.Random(2)
    assert not any(is_aadhaar(g.neg_num12(rng)) for _ in range(500))


def test_spans_match_text():
    rng = random.Random(3)
    for cat, temps in g.TEMPLATES.items():
        for t in temps:
            text, ents = g.render(t, rng, noisy=(cat == "chat"))
            for e in ents:
                assert text[e["start"]:e["end"]] == e["text"]