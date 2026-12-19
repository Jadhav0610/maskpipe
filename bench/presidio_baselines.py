"""Presidio baselines for the benchmark (Presidio is used for comparison only, not by maskpipe).

  presidio-default   AnalyzerEngine with its default recognizers (spaCy en_core_web_sm)
  presidio+india     the same, plus Presidio's own Indian recognizers (Aadhaar, PAN, GSTIN)
                     and regex recognizers we add for IFSC and UPI handles
Presidio has no postal-address recognizer; its LOCATION entity is not an address, so
ADDRESS stays unmapped (recall 0) in both baselines.
"""
from presidio_analyzer import (
    AnalyzerEngine,
    Pattern,
    PatternRecognizer,
    RecognizerRegistry,
)
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_analyzer.predefined_recognizers import (
    InAadhaarRecognizer,
    InGstinRecognizer,
    InPanRecognizer,
)

from maskpipe.detectors.pattern import Detection
from maskpipe.validators.upi import KNOWN_HANDLES

MAP = {"PERSON": "PERSON", "EMAIL_ADDRESS": "EMAIL", "PHONE_NUMBER": "PHONE",
       "IN_AADHAAR": "AADHAAR", "IN_PAN": "PAN", "IN_GSTIN": "GSTIN",
       "IFSC": "IFSC", "UPI": "UPI"}


def _engine(extra_recognizers):
    nlp = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
    }).create_engine()
    registry = RecognizerRegistry()
    registry.load_predefined_recognizers(nlp_engine=nlp, languages=["en"])
    for rec in extra_recognizers:
        registry.add_recognizer(rec)
    return AnalyzerEngine(registry=registry, nlp_engine=nlp, supported_languages=["en"])


def _indian_recognizers():
    handles = "|".join(sorted(KNOWN_HANDLES))
    return [
        InAadhaarRecognizer(),
        InPanRecognizer(),
        InGstinRecognizer(),
        PatternRecognizer("IFSC", patterns=[Pattern("ifsc", r"\b[A-Z]{4}0[A-Z0-9]{6}\b", 0.6)]),
        PatternRecognizer("UPI", patterns=[Pattern("upi", rf"\b[\w.\-]{{2,}}@(?:{handles})\b", 0.7)]),
    ]


def _as_detector(engine):
    def detect(text):
        results = [r for r in engine.analyze(text=text, language="en") if r.entity_type in MAP]
        results.sort(key=lambda r: (-r.score, -(r.end - r.start), r.start))   # best evidence first
        kept = []
        for r in results:
            if not any(r.start < k.end and k.start < r.end for k in kept):
                kept.append(r)
        kept.sort(key=lambda r: r.start)
        return [Detection(r.start, r.end, MAP[r.entity_type], float(r.score)) for r in kept]
    return detect


def presidio_default():
    return _as_detector(_engine([]))


def presidio_india():
    return _as_detector(_engine(_indian_recognizers()))