"""US-3 unit tests. Claude is replaced by FakeLLM, so no API key and no cost."""

from app.classifier import classify, parse_response
from app.models import Category
from tests.conftest import FakeLLM


def test_parses_clean_json():
    r = parse_response('{"category": "maintenance", "confidence": 0.9}')
    assert r.category == Category.MAINTENANCE
    assert r.confidence == 0.9


def test_parses_json_with_text_around_it():
    r = parse_response('Here you go: {"category": "urgent", "confidence": 0.8} thanks')
    assert r.category == Category.URGENT


def test_unknown_category_means_zero_confidence():
    r = parse_response('{"category": "spam", "confidence": 0.99}')
    assert r.confidence == 0.0


def test_garbage_answer_means_zero_confidence():
    assert parse_response("I am not sure").confidence == 0.0


def test_confidence_out_of_range_is_rejected():
    assert parse_response('{"category": "quote", "confidence": 7}').confidence == 0.0


def test_api_failure_does_not_crash():
    r = classify(FakeLLM(fail=True), "שלום")
    assert r.confidence == 0.0


def test_subject_is_sent_with_message():
    llm = FakeLLM()
    classify(llm, "המצלמה לא עובדת", subject="תקלה")
    assert "תקלה" in llm.calls[0] and "המצלמה לא עובדת" in llm.calls[0]
